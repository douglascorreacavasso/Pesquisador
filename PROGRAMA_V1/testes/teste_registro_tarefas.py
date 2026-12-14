import unittest
from concurrent.futures import ThreadPoolExecutor
from pq.registro_tarefas import RegistroTarefas


class TesteRegistro(unittest.TestCase):
    def setUp(self):
        self.agora = 100
        self.r = RegistroTarefas(3, 20, lambda: self.agora)

    def concluida(self, fim):
        return {'fim': True, 'fim_monotono': fim, 'pesquisa_id': 42}

    def test_retencao_por_quantidade(self):
        for i in range(5):
            self.r.adicionar(str(i), self.concluida(90+i))
        self.assertIsNone(self.r.get('0'))
        self.assertIsNone(self.r.get('1'))
        self.assertIsNotNone(self.r.get('2'))
        self.assertIsNotNone(self.r.get('4'))

    def test_expiracao(self):
        t = self.concluida(90)
        self.r.adicionar('a', t)
        self.agora = 109
        self.assertIs(self.r.get('a'), t)
        self.agora = 110
        self.assertIsNone(self.r.get('a'))
        self.assertEqual(t['pesquisa_id'], 42)

    def test_ativa_nao_expira(self):
        t = {'fim': False, 'inicio': 0, 'fim_monotono': 0}
        self.r.adicionar('ativa', t)
        for i in range(30):
            self.r.adicionar(str(i), self.concluida(95))
        self.agora = 10000
        self.assertIs(self.r.get('ativa'), t)

    def test_finalizacao_posterior(self):
        t = {'fim': False}
        self.r.adicionar('a', t)
        t.update(fim_monotono=100, fim=True)
        self.agora = 120
        self.assertIsNone(self.r.get('a'))

    def test_colisao_e_descarte_por_identidade(self):
        t = {'fim': False}
        self.r.adicionar('a', t)
        with self.assertRaises(ValueError):
            self.r.adicionar('a', {})
        self.r.descartar_nao_iniciada('a', dict(t))
        self.assertIs(self.r.get('a'), t)
        self.r.descartar_nao_iniciada('a', t)
        self.assertIsNone(self.r.get('a'))

    def test_concorrencia(self):
        r = RegistroTarefas(100, 20, lambda: 100)
        def trabalho(i):
            ident = str(i)
            t = {'fim': False, 'pesquisa_id': i}
            r.adicionar(ident, t)
            self.assertIs(r.get(ident), t)
            if i % 2 == 0:
                t.update(fim_monotono=99, fim=True)
            return t
        with ThreadPoolExecutor(max_workers=8) as pool:
            itens = list(pool.map(trabalho, range(1000)))
        for i in range(1, 1000, 2):
            self.assertIs(r.get(str(i)), itens[i])
        self.assertEqual(sum(r.get(str(i)) is not None for i in range(0, 1000, 2)), 100)

    def test_limites_invalidos(self):
        for args in ((0, 20), (1, 0), (-1, 20)):
            with self.assertRaises(ValueError):
                RegistroTarefas(*args)


if __name__ == '__main__':
    unittest.main()
