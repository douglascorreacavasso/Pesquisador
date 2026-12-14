import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from pq.banco import Banco
from pq import checkpoints as CP, sessoes as SS, recuperacao as R


def achado(i):
    return {'tipo': 'texto', 'url': f'https://exemplo.test/{i}', 'titulo': f'Título {i}',
            'trecho': 'trecho literal', 'fontes': ['teste'], 'relevancia': .75}


class Recuperacao(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.path = Path(self.dir.name) / 'real.sqlite'
        self.bd = Banco(self.path)
        self.addCleanup(lambda: self.bd.con.close())

    def preparar(self, achados, instancia='anterior', sessao='a'):
        SS.iniciar(self.bd, sessao, instancia, 'tema', '2026-12-14 12:00:00')
        CP.gravar(self.bd, sessao, {'alvo': 'tema', 'achados': achados}, '2026-12-14 12:01:00')

    def importar(self, sessao='a'):
        return R.importar(self.bd, sessao, 'atual', lambda u: u)

    def test_mil_achados_e_reabertura(self):
        self.preparar([achado(i) for i in range(1000)])
        self.bd.con.close()
        self.bd = Banco(self.path)
        r = self.importar()
        p = self.bd.um('SELECT * FROM pesquisas WHERE id=?', (r['pesquisa_id'],))
        self.assertEqual(p['estado'], R.ESTADO)
        self.assertEqual(p['total'], 1000)
        self.assertEqual(p['relatorio']['achados_por_tipo'], {'texto': 1000})
        self.assertEqual(len(self.bd.q('SELECT * FROM achados')), 1000)
        self.assertEqual(self.bd.q('SELECT * FROM dominios'), [])
        self.assertEqual(self.bd.q('SELECT * FROM uso_fontes'), [])
        self.assertEqual(len(CP.recuperar(self.bd, 'a', 'atual')['achados']), 1000)

    def test_idempotencia_concorrente(self):
        self.preparar([achado(1)])
        with ThreadPoolExecutor(max_workers=8) as pool:
            respostas = list(pool.map(lambda _: self.importar(), range(32)))
        self.assertEqual(len({r['pesquisa_id'] for r in respostas}), 1)
        self.assertEqual(sum(not r['ja_importada'] for r in respostas), 1)
        self.assertEqual(len(self.bd.q('SELECT * FROM pesquisas')), 1)
        self.assertEqual(len(self.bd.q('SELECT * FROM achados')), 1)

    def test_rollback_em_falha_de_gravacao(self):
        self.preparar([achado(1), achado(2)])
        original = self.bd.inserir
        def inserir(tabela, d):
            if tabela == 'achados' and d['url'].endswith('/2'):
                raise OSError('falha simulada')
            return original(tabela, d)
        with patch.object(self.bd, 'inserir', side_effect=inserir), self.assertRaises(OSError):
            self.importar()
        for tabela in ('pesquisas', 'achados', 'importacoes_checkpoint'):
            self.assertEqual(self.bd.q('SELECT * FROM ' + tabela), [])
        self.assertFalse(self.importar()['ja_importada'])

    def test_modo_e_sessao_ativa(self):
        self.preparar([achado(1)], instancia='atual')
        with self.assertRaises(ValueError):
            self.importar()
        aula = Banco(Path(self.dir.name) / 'aula.sqlite')
        self.addCleanup(aula.con.close)
        with self.assertRaises(ValueError):
            R.importar(aula, 'a', 'nova', lambda u: u)

    def test_sessao_concluida(self):
        self.preparar([achado(1)])
        SS.concluir(self.bd, 'a', 99)
        with self.assertRaises(ValueError):
            self.importar()

    def test_checkpoint_invalido(self):
        a = achado(1)
        a['url'] = 'javascript:alert(1)'
        self.preparar([achado(2), a])
        with self.assertRaises(ValueError):
            self.importar()
        self.assertEqual(self.bd.q('SELECT * FROM pesquisas'), [])

    def test_preserva_evidencia_e_historico(self):
        a = achado(1)
        a['leituras'] = [{'url': a['url'], 'sha256': 'a'*64}]
        a['miniatura'] = 'javascript:alert(1)'
        self.bd.inserir('achados', {'pesquisa_id': 999, 'url_norm': a['url']})
        self.preparar([a])
        pid = self.importar()['pesquisa_id']
        r = self.bd.um('SELECT * FROM achados WHERE pesquisa_id=?', (pid,))
        self.assertEqual(r['extra']['leituras'], a['leituras'])
        self.assertEqual(r['miniatura'], '')
        self.assertEqual(r['ja_visto'], 1)

    def test_exclusao_nao_ressuscita_pesquisa(self):
        self.preparar([achado(1)])
        pid = self.importar()['pesquisa_id']
        self.bd.x('DELETE FROM pesquisas WHERE id=?', (pid,))
        with self.assertRaisesRegex(ValueError, 'excluída'):
            self.importar()
        self.assertEqual(self.bd.q('SELECT * FROM pesquisas'), [])


if __name__ == '__main__':
    unittest.main()
