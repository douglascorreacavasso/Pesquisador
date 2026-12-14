import sqlite3
import tempfile
import unittest
from pathlib import Path
from pq import sessoes as S


class BancoTeste:
    def __init__(self, caminho):
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(S.ESQUEMA + S.ESQUEMA)

    def x(self, sql, args=()):
        return self.con.execute(sql, args).lastrowid

    def q(self, sql, args=()):
        return [dict(r) for r in self.con.execute(sql, args)]


class Sessoes(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.caminho = Path(self.dir.name) / 'dados.sqlite'
        self.bd = BancoTeste(self.caminho)
        self.addCleanup(lambda: self.bd.con.close())

    def iniciar(self, ident='a', instancia='antiga'):
        S.iniciar(self.bd, ident, instancia, 'tema', '2026-12-14 12:00:00')

    def test_reabertura(self):
        with self.bd.con:
            self.iniciar()
        self.bd.con.close()
        self.bd = BancoTeste(self.caminho)
        self.assertEqual(S.pendentes(self.bd, 'nova')[0]['id'], 'a')
        self.assertEqual(S.pendentes(self.bd, 'antiga'), [])

    def test_conclusao(self):
        with self.bd.con:
            self.iniciar()
            S.concluir(self.bd, 'a', 42)
        self.assertEqual(S.pendentes(self.bd, 'nova'), [])
        self.assertEqual(self.bd.q('SELECT estado,pesquisa_id FROM sessoes_pesquisa'), [{'estado': 'salva', 'pesquisa_id': 42}])

    def test_rollback_conclusao(self):
        with self.bd.con:
            self.iniciar()
        with self.assertRaises(RuntimeError):
            with self.bd.con:
                S.concluir(self.bd, 'a', 42)
                raise RuntimeError('transacao falhou')
        self.assertEqual(S.pendentes(self.bd, 'nova')[0]['estado'], 'iniciada')

    def test_falha_nao_sobrescreve_salva(self):
        with self.bd.con:
            self.iniciar()
            S.concluir(self.bd, 'a', 42)
            S.falhar(self.bd, 'a')
        self.assertEqual(S.pendentes(self.bd, 'nova'), [])

    def test_falha_visivel_mesma_instancia(self):
        with self.bd.con:
            self.iniciar()
            S.falhar(self.bd, 'a')
        self.assertEqual(S.pendentes(self.bd, 'antiga')[0]['estado'], 'falha')

    def test_colisao_preserva_original(self):
        with self.bd.con:
            self.iniciar()
        with self.assertRaises(sqlite3.IntegrityError):
            with self.bd.con:
                self.iniciar(instancia='nova')
        self.assertEqual(S.pendentes(self.bd, 'nova')[0]['id'], 'a')

    def test_limite_e_ordem(self):
        with self.bd.con:
            for i in range(1000):
                self.iniciar(str(i))
        r = S.pendentes(self.bd, 'nova')
        self.assertEqual(len(r), 50)
        self.assertEqual([x['id'] for x in r], [str(i) for i in range(999, 949, -1)])
        self.assertEqual(len(self.bd.q('SELECT id FROM sessoes_pesquisa')), 1000)

    def test_modos_em_bancos_distintos(self):
        aula = BancoTeste(Path(self.dir.name) / 'aula.sqlite')
        self.addCleanup(aula.con.close)
        with self.bd.con:
            self.iniciar()
        self.assertEqual(S.pendentes(aula, 'nova'), [])


if __name__ == '__main__':
    unittest.main()
