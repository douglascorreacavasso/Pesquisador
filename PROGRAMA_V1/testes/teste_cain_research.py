import json,os,sqlite3,subprocess,sys,tempfile,unittest
from contextlib import closing
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
from pq import cain_research as C

def example(category='sem_leitura'):
    url='https://example.test/doc'
    reads={'sem_leitura':[],'sem_hash':[{'url':url,'url_final':url}], 'truncada':[{'url':url,'url_final':url,'sha256':'a'*64,'decisao':'lido_truncado','truncado':True}], 'completa':[{'url':url,'url_final':url,'sha256':'b'*64,'decisao':'lido','truncado':False}]}
    return dict(decisao='ok',relatorio={},achados=[dict(tipo='texto',url=url,titulo='Fixture',leituras=reads[category])])
class CainResearch(unittest.TestCase):
    def test_preserves_complete_or_stopped(self):
        with patch.object(C,'propose',side_effect=AssertionError):
            self.assertIsNone(C.preparar(example('completa'),['texto']))
            partial=example();partial['decisao']='parado'
            self.assertIsNone(C.preparar(partial,['texto']))
            self.assertIsNone(C.preparar(example(),['imagem']))
    def test_category_plans_no_external(self):
        for cat in ('sem_leitura','sem_hash','truncada','sem_achados'):
            with self.subTest(category=cat):
                res=example() if cat=='sem_achados' else example(cat)
                if cat=='sem_achados':res['achados']=[]
                original=deepcopy(res)
                report=C.preparar(res,['texto'])
                self.assertEqual(res,original)
                self.assertEqual(report['estado'],'planos_de_revisao_propostos')
                self.assertEqual(len(report['planos']),2)
                self.assertTrue(all(p['categoria']==cat and p['verificado_estrutura'] and not p['executado'] for p in report['planos']))
                self.assertNotIn('example.test',json.dumps(report))
    def test_fallback(self):
        with patch.object(C,'propose',side_effect=OSError):
            self.assertEqual(C.preparar(example(),['texto'])['estado'],'motor_indisponivel')
    def test_separate_memory(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);db=p/'cain.sqlite';r=C.preparar(example(),['texto'])
            self.assertFalse(db.exists())
            self.assertTrue(C.registrar(db,r,'fixture-session'))
            self.assertTrue(C.registrar(db,r,'fixture-session'))
            with closing(sqlite3.connect(db)) as con:
                self.assertEqual(con.execute('SELECT COUNT(*) FROM plans').fetchone()[0],2)
                graph=json.loads(con.execute('SELECT state FROM graph').fetchone()[0])
                self.assertEqual(graph['projeto'],'pesquisador-cain')
                self.assertEqual(sum(a['acertos'] for a in graph['arestas']),4)
            self.assertFalse((p/'other.sqlite').exists())
    def test_entrypoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);dest=p/'report.json'
            cmd=[sys.executable,'-B',str(Path(__file__).resolve().parents[1]/'main.py'),'--autoteste-cain',str(dest)]
            subprocess.run(cmd,check=True)
            report=json.loads(dest.read_text('utf-8'))
            self.assertEqual(report['estado'],'planos_de_revisao_propostos')
            self.assertEqual(len(report['planos']),2)
            self.assertEqual(list(p.iterdir()),[dest])
if __name__=='__main__':unittest.main()
