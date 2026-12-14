import unittest
from pq.limites_pedido import inteiro, limites


class LimitesPedido(unittest.TestCase):
    c = {'rodadas': 2, 'max_paginas': 20, 'max_segundos': 240}

    def test_padrao_normal(self):
        self.assertEqual(limites({}, self.c), self.c)

    def test_padrao_rapido(self):
        self.assertEqual(limites({}, self.c, True), {'rodadas': 1, 'max_paginas': 8, 'max_segundos': 60})

    def test_limites_normais(self):
        self.assertEqual(limites({'rodadas': 999, 'max_paginas': -5}, dict(self.c, max_segundos=9999)),
                         {'rodadas': 6, 'max_paginas': 1, 'max_segundos': 1800})

    def test_limites_rapidos(self):
        self.assertEqual(limites({'rodadas': 999, 'max_paginas': 999, 'max_segundos': 999}, self.c, True),
                         {'rodadas': 2, 'max_paginas': 25, 'max_segundos': 120})

    def test_strings_e_ausencia(self):
        for v in (None, ''):
            self.assertEqual(inteiro(v, 5, 1, 10, 'teste'), 5)
        self.assertEqual(inteiro(' +7 ', 5, 1, 10, 'teste'), 7)
        self.assertEqual(inteiro(0, 5, 1, 10, 'teste'), 1)

    def test_rejeita_tipos_invalidos(self):
        for v in (True, False, 1.5, 2.0, float('inf'), float('nan'), '1.5', 'NaN', '1e9', [], {}, '9'*1000):
            with self.subTest(valor=v), self.assertRaisesRegex(ValueError, 'teste'):
                inteiro(v, 5, 1, 10, 'teste')

    def test_limite_da_resposta(self):
        self.assertEqual(inteiro(None, 60, 1, 1000, 'limite'), 60)
        self.assertEqual(inteiro(-9, 60, 1, 1000, 'limite'), 1)
        self.assertEqual(inteiro(10**100, 60, 1, 1000, 'limite'), 1000)

    def test_10000_valores_deterministicos(self):
        for v in range(-5000, 5000):
            r = limites({'rodadas': v, 'max_paginas': v, 'max_segundos': v}, self.c, True)
            self.assertEqual(r, {'rodadas': max(1, min(2, v)), 'max_paginas': max(1, min(25, v)), 'max_segundos': max(1, min(120, v))})


if __name__ == '__main__':
    unittest.main()
