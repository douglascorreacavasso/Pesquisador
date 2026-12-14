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


class CheckpointFinal(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.caminho = Path(self.dir.name) / 'teste.sqlite'
        self.bd = BancoTeste(self.caminho)
        self.addCleanup(lambda: self.bd.con.close())
        self.bd.x("INSERT INTO sessoes_pesquisa VALUES('s','antiga','iniciada')")
        self.instante = 0
        self.g = C.Gravador(self.bd, 's', lambda: str(self.instante), relogio=lambda: self.instante)
        self.avisos = []
        self.parcial = {'alvo': 'tema', 'achados': [self.achado(0)]}

    @staticmethod
    def achado(i):
        return {'tipo': 'texto', 'url': f'https://exemplo.test/{i}', 'trecho': 'trecho'}

    def test_ultimo_snapshot_ignora_intervalo_e_reabre(self):
        self.assertTrue(self.g.tentar(self.parcial))
        self.instante = 1
        self.parcial['achados'].extend(self.achado(i) for i in range(1, 1001))
        self.assertFalse(self.g.tentar(self.parcial))
        self.assertTrue(self.g.finalizar(self.parcial, self.avisos))
        self.bd.con.close()
        self.bd = BancoTeste(self.caminho)
        r = C.recuperar(self.bd, 's', 'nova')
        self.assertEqual(len(r['achados']), 1001)
        self.assertEqual(r['quando'], '1')
        self.assertEqual(self.avisos, [])

    def test_final_sem_evento_anterior(self):
        self.assertTrue(self.g.finalizar(self.parcial, self.avisos))
        self.assertEqual(len(C.recuperar(self.bd, 's', 'nova')['achados']), 1)

    def test_resultado_vazio_preserva_anterior(self):
        self.g.tentar(self.parcial)
        self.assertFalse(self.g.finalizar({'achados': []}, self.avisos))
        self.assertEqual(len(C.recuperar(self.bd, 's', 'nova')['achados']), 1)
        self.assertEqual(self.avisos, [])

    def test_teto_preserva_checkpoint_e_aviso_unico(self):
        self.g.tentar(self.parcial)
        self.instante = 1
        with patch.object(C, 'TETO', 1):
            self.assertFalse(self.g.finalizar(self.parcial, self.avisos))
            self.assertFalse(self.g.finalizar(self.parcial, self.avisos))
        self.assertEqual(self.avisos, [C.AVISO_FALHA])
        self.assertEqual(C.recuperar(self.bd, 's', 'nova')['quando'], '0')

    def test_falha_real_sqlite_preserva_anterior(self):
        self.g.tentar(self.parcial)
        self.bd.x("CREATE TRIGGER bloquear BEFORE UPDATE ON checkpoints_pesquisa BEGIN SELECT RAISE(ABORT,'falha simulada'); END")
        self.instante = 2
        self.assertFalse(self.g.finalizar(self.parcial, self.avisos))
        self.assertEqual(self.avisos, [C.AVISO_FALHA])
        self.assertEqual(C.recuperar(self.bd, 's', 'nova')['quando'], '0')

    def test_checkpoint_independente_da_transacao_final(self):
        self.g.finalizar(self.parcial, self.avisos)
        with self.assertRaises(RuntimeError):
            with self.bd.con:
                self.bd.con.execute("UPDATE sessoes_pesquisa SET estado='salva'")
                raise RuntimeError('gravação definitiva falhou')
        self.assertEqual(len(C.recuperar(self.bd, 's', 'nova')['achados']), 1)

    def test_sessao_salva_nao_modificada(self):
        self.g.tentar(self.parcial)
        self.bd.x("UPDATE sessoes_pesquisa SET estado='salva'")
        self.instante = 1
        self.g.finalizar(self.parcial, self.avisos)
        self.assertEqual(self.bd.um('SELECT quando FROM checkpoints_pesquisa')['quando'], '0')
        with self.assertRaises(ValueError):
            C.recuperar(self.bd, 's', 'nova')


if __name__ == '__main__':
    unittest.main()
