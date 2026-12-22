import importlib.util
import os
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from pq.banco import Banco
from pq.triagem import Triagem, ordenar


class TriagemTest(unittest.TestCase):
    def setUp(self):
        p=tempfile.TemporaryDirectory();self.addCleanup(p.cleanup)
        self.b=Banco(Path(p.name)/"teste.sqlite");self.addCleanup(self.b.con.close)
        self.a=Banco(Path(p.name)/"aula.sqlite");self.addCleanup(self.a.con.close)
        self.tr=Triagem(self.b)

    def criar(self,nome,bd=None):
        bd=bd or self.b
        pid=bd.inserir('pesquisas',{'alvo':nome})
        ids=[bd.inserir('achados',{'tipo':'texto','pesquisa_id':pid,'titulo':nome+' medida',
                                  'trecho':f'Aprender {nome} pela nota de bancada: índice {i}',
                                  'url':f'https://exemplo.invalid/{pid}/{i}'}) for i in range(3)]
        return pid,ids

    def test_feedback_integridade(self):
        pid,ids=self.criar("molas madeira")
        for x in (False,1,'sim',None):
            with self.assertRaises(ValueError):self.tr.feedback(pid,ids[0],2,x)
        with self.assertRaises(ValueError):self.tr.feedback(pid,999,2,True)
        with self.assertRaises(ValueError):self.tr.feedback(pid,ids[0],9,True)
        self.assertEqual(self.tr.feedback(pid,ids[0],2,True),{'novo':True})
        self.assertEqual(self.tr.feedback(pid,ids[0],2,True),{'novo':False})
        self.assertEqual(self.tr.feedback(pid,ids[0],1,True),{'novo':True})
        row=self.b.um("SELECT * FROM triagem_feedback")
        self.assertEqual(row['grau'],1);self.assertNotIn('madeira',str(row))
        self.assertEqual(self.a.q("SELECT * FROM triagem_feedback"),[])

    def test_manter_guardas(self):
        pid,docs=self.criar("molas madeira")
        self.assertEqual(self.tr.listar(pid)['estado'],'bm25_sem_feedback_suficiente')
        for nome in ["lente vidro","pressao agua","papel dobrado"]:
            p,x=self.criar(nome)
            for g,j in enumerate(x):self.tr.feedback(p,j,g,True)
        t=self.tr.listar(pid)
        self.assertEqual(t['estado'],'experimental')
        self.assertEqual(t['modelo']['topicos'],3)
        self.assertEqual({x['id'] for x in t['lista']},set(docs))
        p,_=self.criar("madeira molas")
        self.tr.feedback(pid,docs[0],2,True);self.tr.feedback(pid,docs[1],0,True)
        self.assertEqual(self.tr.listar(p)['modelo']['topicos'],3)

    def test_cobertura_sem_lexico_nao_promove(self):
        sem={'url':'https://a.invalid','titulo':'outro','trecho':'independente','extra':{'leituras':[
            {'url':'https://a.invalid','url_final':'https://a.invalid','sha256':'a'*64,'truncado':False,'decisao':'lido'}]}}
        com={'titulo':'madeira','trecho':'teste de dobra da madeira'}
        self.assertEqual(ordenar('madeira',[sem,com],{'pesos':[1,1,1,100,100,100]}),[1,0])

    def test_dispatch_real_sqlite_sem_nucleo_externo(self):
        # Somente o contrato da classe compartilhada externa é substituído;
        # o despacho api, flags, persistência e limpeza são do main.py real.
        nucleo=ModuleType('nucleo_app')
        nucleo.Programa=object;nucleo.preparar_saida_sem_console=Mock();nucleo.ja_aberto=Mock()
        spec=importlib.util.spec_from_file_location('main_triagem_teste',Path(__file__).resolve().parents[1]/'main.py')
        m=importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules,{'nucleo_app':nucleo}):spec.loader.exec_module(m)
        p=m.Pesquisador.__new__(m.Pesquisador);p.b=self.b;p.ba=self.a
        p.gep=SimpleNamespace(pedir=Mock())
        pid,docs=self.criar('papel dobra')
        d={'acao':'triagem_feedback','id':pid,'achado':docs[0],'grau':2,'confirmado':True}
        with patch.dict(os.environ,{'PQ_TRIAGEM_EXPERIMENTAL':'0'}):
            with self.assertRaisesRegex(ValueError,'desabilitada'):p.api('/api/pq',d)
        with patch.dict(os.environ,{'PQ_TRIAGEM_EXPERIMENTAL':'1'}):
            self.assertTrue(p.api('/api/pq',d)['novo'])
            self.assertFalse(p.api('/api/pq',d)['novo'])
            q=p.api('/api/pq',{'acao':'triagem_experimental','id':pid})
            self.assertEqual(len(q['lista']),3)
            a,adocs=self.criar('papel aula',self.a)
            self.assertTrue(p.api('/api/pq',d|{'id':a,'achado':adocs[0],'aula':True})['novo'])
        p.gep.pedir.assert_called_once()
        self.assertNotIn('papel',str(p.gep.pedir.call_args))
        self.assertNotIn('https://',str(p.gep.pedir.call_args))
        p.api('/api/pq',{'acao':'pesquisa_apagar','id':pid})
        self.assertEqual(self.b.q('SELECT * FROM triagem_feedback'),[])
