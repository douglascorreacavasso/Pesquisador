import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from pq import ciclo, checkpoints as CP, rapida, sessoes as SS


class BancoTeste:
    def __init__(self, caminho):
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SS.ESQUEMA + CP.ESQUEMA)

    def x(self, sql, args=()):
        with self.con:
            self.con.execute(sql, args)

    def um(self, sql, args=()):
        r = self.con.execute(sql, args).fetchone()
        return dict(r) if r else None


class RapidaFalha(unittest.TestCase):
    def setUp(self):
        pasta = tempfile.TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        self.caminho = Path(pasta.name) / 'teste.sqlite'
        self.bd = BancoTeste(self.caminho)
        self.addCleanup(lambda: self.bd.con.close())

    def rodar(self, aula=False):
        motor = SimpleNamespace(parar=False)
        erro = RuntimeError('motor falhou')

        def buscar(andamento):
            def acao():
                motor._parcial['achados'].append({'tipo': 'texto', 'url': 'https://example.test/0'})
                andamento(motor._parcial)
                motor._parcial['achados'].extend({'tipo': 'texto', 'url': f'https://example.test/{i}'} for i in range(1, 1001))
                raise erro
            return ciclo.executar(motor, 'tema', acao, lambda parcial: andamento(parcial, forcar=True))

        with self.assertRaises(RuntimeError) as cm:
            rapida.executar(self.bd, 's', 'instancia', 'tema', lambda: 'hoje', buscar,
                            lambda *args: self.fail('não deve gravar pesquisa completa'), aula)
        self.assertIs(cm.exception, erro)
        self.assertIsNone(motor._parcial)
        self.assertEqual(self.bd.um('SELECT estado FROM sessoes_pesquisa')['estado'], 'falha')

    def test_recupera_ultimo_estado_apos_reabrir(self):
        self.rodar()
        self.bd.con.close()
        self.bd = BancoTeste(self.caminho)
        self.assertEqual(len(CP.recuperar(self.bd, 's', 'nova')['achados']), 1001)

    def test_aula_nao_grava_snapshot(self):
        self.rodar(aula=True)
        self.assertIsNone(self.bd.um('SELECT sessao FROM checkpoints_pesquisa'))


if __name__ == '__main__':
    unittest.main()
