import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from pq import checkpoints as C


class BancoTeste:
    def __init__(self, caminho):
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        self.con.executescript('CREATE TABLE IF NOT EXISTS sessoes_pesquisa(id TEXT PRIMARY KEY, instancia TEXT, estado TEXT);' + C.ESQUEMA)

    def x(self, sql, args=()):
        with self.con:
            self.con.execute(sql, args)

    def um(self, sql, args=()):
        r = self.con.execute(sql, args).fetchone()
        return dict(r) if r else None


class Integridade(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / 'teste.sqlite'
        self.bd = BancoTeste(self.caminho)
        self.addCleanup(lambda: self.bd.con.close())
        self.bd.x("INSERT INTO sessoes_pesquisa VALUES('s','antiga','iniciada')")
        self.parcial = {'alvo': 'tema', 'achados': [{'tipo': 'texto', 'url': 'https://example.test/', 'trecho': 'ação'}]}

    def gravar(self):
        C.gravar(self.bd, 's', self.parcial, 'hoje')

    def ler(self):
        return C.recuperar(self.bd, 's', 'nova')

    def alterar(self, dados):
        self.bd.x('UPDATE checkpoints_pesquisa SET conteudo=? WHERE sessao=?', (json.dumps(dados), 's'))

    def bruto(self):
        return json.loads(self.bd.um('SELECT conteudo FROM checkpoints_pesquisa')['conteudo'])

    def test_reabre_mil_achados(self):
        self.parcial['achados'] *= 1000
        self.gravar()
        self.bd.con.close()
        self.bd = BancoTeste(self.caminho)
        r = self.ler()
        self.assertEqual(r['integridade'], 'sha256_conferido')
        self.assertEqual(r['versao'], 1)
        self.assertEqual(r['achados'], self.parcial['achados'])
        self.assertEqual(self.bruto()['versao'], 2)

    def test_modificacao_valida_em_json_detectada(self):
        self.gravar()
        dados = self.bruto()
        dados['achados'][0]['trecho'] = 'outro'
        self.alterar(dados)
        with self.assertRaisesRegex(ValueError, 'corrompido'):
            self.ler()

    def test_hash_ausente_ou_invalido(self):
        self.gravar()
        original = self.bruto()
        for digest in (None, 'a'*64, 'é'*64):
            with self.subTest(digest=digest):
                self.alterar(dict(original, sha256=digest))
                with self.assertRaises(ValueError):
                    self.ler()
        original.pop('sha256')
        self.alterar(original)
        with self.assertRaises(ValueError):
            self.ler()

    def test_legado_sem_hash_e_campos_reservados(self):
        self.gravar()
        self.alterar(dict(self.parcial, versao=1, parcial=False, quando='falso'))
        r = self.ler()
        self.assertEqual(r['integridade'], 'legado_sem_hash')
        self.assertTrue(r['parcial'])
        self.assertEqual(r['quando'], 'hoje')

    def test_formato_invalido_e_nao_finito(self):
        self.gravar()
        for bruto in ('null', '[]', '{', '{"versao":true,"alvo":"tema","achados":[{}]}',
                      '{"versao":1,"alvo":"tema","achados":[{"r":1e999}]}',
                      '{"versao":1,"alvo":"tema","achados":[{"r":NaN}]}'):
            with self.subTest(bruto=bruto):
                self.bd.x('UPDATE checkpoints_pesquisa SET conteudo=?', (bruto,))
                with self.assertRaises(ValueError):
                    self.ler()

    def test_vinculo_com_sessao_e_data(self):
        self.gravar()
        self.bd.x("UPDATE checkpoints_pesquisa SET quando='outro dia'")
        with self.assertRaises(ValueError):
            self.ler()
        self.gravar()
        self.bd.x("INSERT INTO sessoes_pesquisa VALUES('outra','antiga','iniciada')")
        self.bd.x("UPDATE checkpoints_pesquisa SET sessao='outra'")
        with self.assertRaises(ValueError):
            C.recuperar(self.bd, 'outra', 'nova')

    def test_teto_leitura_e_preservacao(self):
        self.gravar()
        original = self.bruto()
        with patch.object(C, 'TETO', 1):
            with self.assertRaises(ValueError):
                self.gravar()
            with self.assertRaises(ValueError):
                self.ler()
        self.assertEqual(self.bruto(), original)
        self.assertEqual(self.ler()['integridade'], 'sha256_conferido')


if __name__ == '__main__':
    unittest.main()
