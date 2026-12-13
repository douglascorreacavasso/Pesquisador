import sqlite3
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from pq.transacoes import transacao, executar


class Transacoes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'teste.sqlite'
        self.con = sqlite3.connect(self.path, check_same_thread=False)
        self.addCleanup(self.con.close)
        self.trava = threading.RLock()
        self.con.execute('PRAGMA journal_mode=WAL')
        self.con.execute('CREATE TABLE t (v INTEGER UNIQUE)')
        self.con.commit()

    def inserir(self, v):
        return executar(self.con, self.trava, 'INSERT INTO t VALUES (?)', (v,))

    def valores(self):
        with closing(sqlite3.connect(self.path)) as outra:
            return [r[0] for r in outra.execute('SELECT v FROM t ORDER BY v')]

    def test_commit(self):
        with transacao(self.con, self.trava):
            self.inserir(1)
            self.inserir(2)
            self.assertEqual(self.valores(), [])
        self.assertEqual(self.valores(), [1, 2])

    def test_rollback(self):
        with self.assertRaises(sqlite3.IntegrityError):
            with transacao(self.con, self.trava):
                self.inserir(1)
                self.inserir(1)
        self.assertEqual(self.valores(), [])
        self.inserir(2)
        self.assertEqual(self.valores(), [2])

    def test_aninhada(self):
        with transacao(self.con, self.trava):
            self.inserir(1)
            with self.assertRaises(ValueError):
                with transacao(self.con, self.trava):
                    self.inserir(2)
                    raise ValueError('falha interna')
            self.inserir(3)
        self.assertEqual(self.valores(), [1, 3])

    def test_rollback_externo(self):
        with self.assertRaises(RuntimeError):
            with transacao(self.con, self.trava):
                with transacao(self.con, self.trava):
                    self.inserir(1)
                raise RuntimeError('falha externa')
        self.assertEqual(self.valores(), [])

    def test_gravacao_isolada(self):
        self.inserir(1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.inserir(1)
        self.assertFalse(self.con.in_transaction)
        self.inserir(2)
        self.assertEqual(self.valores(), [1, 2])

    def test_concorrencia(self):
        def trabalho(i):
            try:
                with transacao(self.con, self.trava):
                    self.inserir(i * 2)
                    self.inserir(i * 2 + 1)
                    if i % 2:
                        raise ValueError('falha sintética')
            except ValueError:
                pass
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(trabalho, range(100)))
        esperado = [v for i in range(0, 100, 2) for v in (i * 2, i * 2 + 1)]
        self.assertEqual(self.valores(), esperado)


if __name__ == '__main__':
    unittest.main()
