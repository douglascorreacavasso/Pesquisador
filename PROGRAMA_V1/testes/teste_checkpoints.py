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
        self.con.executescript('CREATE TABLE IF NOT EXISTS sessoes_pesquisa(id TEXT PRIMARY KEY, instancia TEXT, estado TEXT);' + C.ESQUEMA + C.ESQUEMA)

    def x(self, sql, args=()):
        with self.con:
            self.con.execute(sql, args)

    def um(self, sql, args=()):
        r = self.con.execute(sql, args).fetchone()
        return dict(r) if r else None


class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.caminho = Path(self.dir.name) / 'teste.sqlite'
        self.bd = BancoTeste(self.caminho)
        self.addCleanup(lambda: self.bd.con.close())
        self.bd.x("INSERT INTO sessoes_pesquisa VALUES('s','antiga','iniciada')")
        self.parcial = {'alvo': 'tema', 'achados': [{'tipo': 'texto', 'url': 'https://a.test/', 'trecho': 'olá', 'config': 'não exportar'}]}

    def test_reabertura_e_campos(self):
        C.gravar(self.bd, 's', self.parcial, 'hoje')
        self.bd.con.close()
        self.bd = BancoTeste(self.caminho)
        r = C.recuperar(self.bd, 's', 'nova')
        self.assertTrue(r['parcial'])
        self.assertEqual(r['achados'][0]['trecho'], 'olá')
        self.assertNotIn('config', r['achados'][0])
        self.assertEqual(r['quando'], 'hoje')

    def test_sessao_atual_nao_exportada(self):
        C.gravar(self.bd, 's', self.parcial, 'hoje')
        with self.assertRaises(ValueError):
            C.recuperar(self.bd, 's', 'antiga')

    def test_falha_atual_exportavel(self):
        C.gravar(self.bd, 's', self.parcial, 'hoje')
        self.bd.x("UPDATE sessoes_pesquisa SET estado='falha'")
        self.assertEqual(len(C.recuperar(self.bd, 's', 'antiga')['achados']), 1)

    def test_salva_nao_exporta_nem_altera(self):
        C.gravar(self.bd, 's', self.parcial, 'hoje')
        self.bd.x("UPDATE sessoes_pesquisa SET estado='salva'")
        C.gravar(self.bd, 's', self.parcial, 'amanhã')
        self.assertEqual(self.bd.um('SELECT quando FROM checkpoints_pesquisa')['quando'], 'hoje')
        with self.assertRaises(ValueError):
            C.recuperar(self.bd, 's', 'nova')

    def test_teto_preserva_anterior(self):
        C.gravar(self.bd, 's', self.parcial, 'hoje')
        with patch.object(C, 'TETO', 1), self.assertRaises(ValueError):
            C.gravar(self.bd, 's', self.parcial, 'amanhã')
        self.assertEqual(C.recuperar(self.bd, 's', 'nova')['quando'], 'hoje')

    def test_intervalo_e_mil_achados(self):
        instante = [0]
        g = C.Gravador(self.bd, 's', lambda: str(instante[0]), relogio=lambda: instante[0])
        self.assertTrue(g.tentar(self.parcial))
        self.parcial['achados'] *= 1000
        instante[0] = 4
        self.assertFalse(g.tentar(self.parcial))
        instante[0] = 5
        self.assertTrue(g.tentar(self.parcial))
        self.assertEqual(len(C.recuperar(self.bd, 's', 'nova')['achados']), 1000)

    def test_vazio_e_inexistente(self):
        self.assertFalse(C.gravar(self.bd, 's', {'achados': []}, 'hoje'))
        with self.assertRaises(ValueError):
            C.recuperar(self.bd, 'ausente', 'nova')


if __name__ == '__main__':
    unittest.main()
