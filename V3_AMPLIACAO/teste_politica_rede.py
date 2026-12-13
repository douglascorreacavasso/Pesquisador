import unittest
from politica_rede import Pausas, retry_segundos, decisao_robots


class PoliticaRede(unittest.TestCase):
    def test_segundos(self):
        for valor, esperado in [('30', 30), ('0', 1), ('0008', 8), ('', 30), ('-1', 30), ('nan', 30)]:
            self.assertEqual(retry_segundos(valor, 0), esperado)
        self.assertEqual(retry_segundos('9' * 5000, 0), float('inf'))

    def test_data(self):
        self.assertEqual(retry_segundos('Thu, 01 Jan 1970 00:01:00 GMT', 10), 50)
        self.assertEqual(retry_segundos('Thu, 01 Jan 1970 00:01:00 GMT', 70), 1)

    def test_pausa(self):
        t = [100.0]
        p = Pausas(lambda: t[0])
        p.registrar('a.test', 429, {'retry-after': '120'}, 0)
        self.assertEqual(p.restante('a.test'), 120)
        self.assertEqual(p.restante('b.test'), 0)
        t[0] += 30
        p.registrar('a.test', 429, {'retry-after': '1'}, 0)
        self.assertEqual(p.restante('a.test'), 90)
        t[0] += 90
        self.assertEqual(p.restante('a.test'), 0)

    def test_503(self):
        p = Pausas(lambda: 10)
        p.registrar('a.test', 503, {}, 0)
        self.assertEqual(p.restante('a.test'), 0)
        p.registrar('a.test', 503, {'retry-after': '45'}, 0)
        self.assertEqual(p.restante('a.test'), 45)
        p.registrar('b.test', 429, {}, 0)
        self.assertEqual(p.restante('b.test'), 30)

    def test_robots(self):
        self.assertEqual(decisao_robots(200), 'interpretar')
        self.assertEqual(decisao_robots(200, True), 'nenhum')
        for codigo in (404, 410):
            self.assertEqual(decisao_robots(codigo), 'todos')
        for codigo in (204, 301, 401, 403, 429, 451, 500, 503):
            self.assertEqual(decisao_robots(codigo), 'nenhum')

    def test_limites(self):
        for i in range(1, 10001):
            self.assertEqual(retry_segundos(str(i), 0), i)


if __name__ == '__main__':
    unittest.main()
