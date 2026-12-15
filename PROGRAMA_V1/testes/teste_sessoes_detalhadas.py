import sqlite3
import tempfile
import unittest
from pathlib import Path
from pq import sessoes as S


class BancoTeste:
    def __init__(self, caminho):
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(S.ESQUEMA + '''
CREATE TABLE checkpoints_pesquisa(sessao TEXT PRIMARY KEY, quando TEXT NOT NULL, conteudo TEXT NOT NULL);
CREATE TABLE importacoes_checkpoint(sessao TEXT PRIMARY KEY, pesquisa_id INTEGER NOT NULL);
CREATE TABLE pesquisas(id INTEGER PRIMARY KEY AUTOINCREMENT);
''')

    def x(self, sql, args=()):
        with self.con:
            return self.con.execute(sql, args).lastrowid

    def q(self, sql, args=()):
        return [dict(r) for r in self.con.execute(sql, args)]


class SessoesDetalhadas(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.bd = BancoTeste(Path(pasta.name) / 'teste.sqlite')
        self.addCleanup(self.bd.con.close)

    def sessao(self, ident, instancia='antiga', estado='iniciada'):
        S.iniciar(self.bd, ident, instancia, 'tema', 'hoje')
        self.bd.x('UPDATE sessoes_pesquisa SET estado=? WHERE id=?', (estado, ident))

    def checkpoint(self, ident):
        self.bd.x('INSERT INTO checkpoints_pesquisa VALUES(?,?,?)', (ident, 'agora', 'conteudo privado'))

    def detalhes(self):
        return {r['id']: r for r in S.pendentes_detalhadas(self.bd, 'atual')}

    def test_sem_checkpoint(self):
        self.sessao('a')
        r = self.detalhes()['a']
        self.assertEqual(r['tem_checkpoint'], 0)
        self.assertIsNone(r['checkpoint_quando'])
        self.assertEqual(r['importacao'], 'nao_importado')

    def test_checkpoint_sem_expor_conteudo(self):
        self.sessao('a')
        self.checkpoint('a')
        r = self.detalhes()['a']
        self.assertEqual(r['tem_checkpoint'], 1)
        self.assertEqual(r['checkpoint_quando'], 'agora')
        self.assertNotIn('conteudo', r)
        self.assertNotIn('conteudo privado', str(r))

    def test_importacao_existente_e_excluida(self):
        self.sessao('a')
        self.checkpoint('a')
        pid = self.bd.x('INSERT INTO pesquisas DEFAULT VALUES')
        self.bd.x('INSERT INTO importacoes_checkpoint VALUES(?,?)', ('a', pid))
        self.assertEqual(self.detalhes()['a']['importacao'], 'importado')
        self.assertEqual(self.detalhes()['a']['pesquisa_recuperada'], pid)
        self.bd.x('DELETE FROM pesquisas WHERE id=?', (pid,))
        self.assertEqual(self.detalhes()['a']['importacao'], 'excluido')
        self.assertIsNone(self.detalhes()['a']['pesquisa_recuperada'])

    def test_filtra_ativa_e_salva(self):
        self.sessao('a', 'atual')
        self.sessao('b', 'atual', 'falha')
        self.sessao('c', 'antiga', 'salva')
        self.sessao('d')
        self.assertEqual(set(self.detalhes()), {'b', 'd'})

    def test_limite_ordem_e_sem_exclusao(self):
        with self.bd.con:
            self.bd.con.executemany('INSERT INTO sessoes_pesquisa(id,instancia,alvo,iniciada,estado) VALUES(?,?,?,?,?)',
                                    ((str(i), 'antiga', 'tema', 'hoje', 'falha') for i in range(1000)))
        self.assertEqual(list(self.detalhes()), [str(i) for i in range(999, 949, -1)])
        self.assertEqual(self.bd.q('SELECT count(*) AS n FROM sessoes_pesquisa')[0]['n'], 1000)


if __name__ == '__main__':
    unittest.main()
