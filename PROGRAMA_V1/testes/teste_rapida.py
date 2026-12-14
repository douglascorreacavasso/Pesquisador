import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pq.banco import Banco
from pq import rapida as R, checkpoints as CP, sessoes as SS


class Rapida(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.bd = Banco(Path(pasta.name) / 'teste.sqlite')
        self.addCleanup(self.bd.con.close)
        self.res = {'alvo': 'tema', 'achados': [{'tipo': 'texto', 'url': f'https://example.test/{i}'} for i in range(1000)]}

    def buscar(self, andamento):
        andamento({'alvo': 'tema', 'achados': self.res['achados'][:1]})
        return self.res

    def guardar(self, res, avisos, ident):
        with self.bd.transacao():
            pid = self.bd.inserir('pesquisas', {'alvo': res['alvo'], 'total': len(res['achados'])})
            SS.concluir(self.bd, ident, pid)
        return pid

    def rodar(self, buscar=None, guardar=None, aula=False):
        return R.executar(self.bd, 's', 'instancia', 'tema', lambda: 'hoje', buscar or self.buscar, guardar or self.guardar, aula)

    def test_conclusao(self):
        pid, res, avisos = self.rodar()
        self.assertEqual(res, self.res)
        self.assertEqual(avisos, [])
        self.assertEqual(self.bd.um('SELECT estado,pesquisa_id FROM sessoes_pesquisa'), {'estado': 'salva', 'pesquisa_id': pid})
        self.assertEqual(SS.pendentes(self.bd, 'nova'), [])

    def test_falha_no_historico_preserva_mil_achados(self):
        def falhar(res, avisos, ident):
            with self.bd.transacao():
                pid = self.bd.inserir('pesquisas', {'alvo': 'tema'})
                SS.concluir(self.bd, ident, pid)
                raise OSError('falha simulada')
        with self.assertRaisesRegex(OSError, 'falha simulada'):
            self.rodar(guardar=falhar)
        self.assertEqual(self.bd.q('SELECT id FROM pesquisas'), [])
        self.assertEqual(SS.pendentes(self.bd, 'instancia')[0]['estado'], 'falha')
        self.assertEqual(len(CP.recuperar(self.bd, 's', 'instancia')['achados']), 1000)

    def test_falha_motor_preserva_parcial(self):
        def falhar(andamento):
            andamento({'alvo': 'tema', 'achados': self.res['achados'][:1]})
            raise RuntimeError('motor')
        with self.assertRaisesRegex(RuntimeError, 'motor'):
            self.rodar(buscar=falhar)
        self.assertEqual(len(CP.recuperar(self.bd, 's', 'instancia')['achados']), 1)

    def test_falha_checkpoint_nao_impede_historico(self):
        with patch.object(CP, 'TETO', 1):
            pid, _, avisos = self.rodar()
        self.assertEqual(avisos, [CP.AVISO_FALHA])
        self.assertEqual(self.bd.um('SELECT pesquisa_id FROM sessoes_pesquisa')['pesquisa_id'], pid)

    def test_aula_sem_checkpoint(self):
        self.rodar(aula=True)
        self.assertEqual(self.bd.q('SELECT * FROM checkpoints_pesquisa'), [])
        self.assertEqual(self.bd.um('SELECT estado FROM sessoes_pesquisa')['estado'], 'salva')

    def test_falha_diario_impede_inicio(self):
        SS.iniciar(self.bd, 's', 'anterior', 'outro', 'ontem')
        def nao_buscar(andamento):
            self.fail('não deveria iniciar')
        with self.assertRaises(Exception):
            self.rodar(buscar=nao_buscar)
        self.assertEqual(self.bd.um('SELECT alvo FROM sessoes_pesquisa')['alvo'], 'outro')

    def test_resultado_vazio(self):
        _, res, avisos = self.rodar(buscar=lambda andamento: {'alvo': 'tema', 'achados': []})
        self.assertEqual(res['achados'], [])
        self.assertEqual(avisos, [])
        self.assertEqual(self.bd.q('SELECT * FROM checkpoints_pesquisa'), [])


if __name__ == '__main__':
    unittest.main()
