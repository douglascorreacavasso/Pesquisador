import unittest
from pq.tarefas import iniciar, finalizar, pertence


class ModoTarefa(unittest.TestCase):
    def test_matriz_de_modos(self):
        for origem in (False, True):
            t = iniciar('id', 'tema', origem)
            for pedido in (False, True):
                self.assertEqual(pertence(t, pedido), origem == pedido)

    def test_inexistente(self):
        self.assertFalse(pertence(None, False))
        self.assertFalse(pertence(None, True))

    def test_concluida_mantem_modo(self):
        t = iniciar('id', 'tema', True)
        finalizar(t)
        self.assertTrue(pertence(t, True))
        self.assertFalse(pertence(t, False))

    def test_padrao_real(self):
        self.assertTrue(pertence(iniciar('id', 'tema')))
        self.assertFalse(pertence(iniciar('id', 'tema', True)))

    def test_mil_tarefas(self):
        for i in range(1000):
            t = iniciar(str(i), 'tema', bool(i % 2))
            self.assertTrue(pertence(t, bool(i % 2)))
            self.assertFalse(pertence(t, not bool(i % 2)))


if __name__ == '__main__':
    unittest.main()
