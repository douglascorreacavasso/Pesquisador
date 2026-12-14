import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from pq.vagas import VagasPesquisa


class TesteVagas(unittest.TestCase):
    def setUp(self):
        self.v = VagasPesquisa()

    def test_modos_independentes(self):
        real = self.v.reservar()
        aula = self.v.reservar(True)
        for modo in (False, True):
            with self.assertRaisesRegex(ValueError, 'em andamento'):
                self.v.reservar(modo)
        self.v.liberar(real)
        self.v.liberar(aula)
        with self.v.ocupar(), self.v.ocupar(True):
            pass

    def test_falha_libera(self):
        with self.assertRaisesRegex(RuntimeError, 'falha'):
            with self.v.ocupar():
                raise RuntimeError('falha')
        with self.v.ocupar():
            pass

    def test_token_antigo_nao_libera_novo(self):
        antigo = self.v.reservar()
        self.v.liberar(antigo)
        novo = self.v.reservar()
        self.v.liberar(antigo)
        self.v.liberar(None)
        with self.assertRaises(ValueError):
            self.v.reservar()
        self.v.liberar(novo)

    def test_erro_de_admissao_nao_libera_ocupante(self):
        with self.v.ocupar():
            with self.assertRaises(ValueError):
                with self.v.ocupar():
                    self.fail('admissão incorreta')
            with self.assertRaises(ValueError):
                self.v.reservar()

    def test_concorrencia(self):
        # Todos disputam a vaga antes de o vencedor poder liberá-la.
        barreira = Barrier(8)
        def disputa(i):
            barreira.wait(timeout=5)
            try:
                token = self.v.reservar(i % 2 == 0)
            except ValueError:
                token = None
            barreira.wait(timeout=5)
            self.v.liberar(token)
            return token is not None
        with ThreadPoolExecutor(max_workers=8) as pool:
            for _ in range(100):
                self.assertEqual(sum(pool.map(disputa, range(8))), 2)
        with self.v.ocupar(), self.v.ocupar(True):
            pass


if __name__ == '__main__':
    unittest.main()
