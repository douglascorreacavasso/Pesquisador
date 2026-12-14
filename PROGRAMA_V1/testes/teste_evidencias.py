import unittest
from pq.evidencias import registrar, resumo


class Evidencias(unittest.TestCase):
    def test_redirecionamento_e_origem(self):
        a = {}
        r = registrar(a, 'https://a.test/x', 'catalogo', {'url_final': 'https://b.test/y', 'sha256': 'A'*64, 'quando': 'data', 'decisao': 'lido_truncado', 'truncado': True})
        self.assertEqual(r['url_final'], 'https://b.test/y')
        self.assertEqual(r['origem'], 'catalogo')
        self.assertEqual(r['sha256'], 'a'*64)
        self.assertTrue(r['truncado'])
        self.assertEqual(a['leituras'], [r])

    def test_repeticao_exata(self):
        a = {}
        for _ in range(100):
            registrar(a, 'https://a.test/x', 'catalogo', {})
        self.assertEqual(len(a['leituras']), 1)

    def test_preserva_leituras_distintas(self):
        a = {}
        for i in range(20):
            registrar(a, 'https://a.test/x', 'catalogo', {'quando': str(i), 'sha256': f'{i:064x}'})
        self.assertEqual(len(a['leituras']), 20)
        self.assertEqual(resumo(a['leituras']), {'hosts': 1, 'hashes': 20})

    def test_hosts_finais_e_conteudo_repetido(self):
        a = {}
        for host in ('b.test', 'B.TEST.', 'c.test'):
            registrar(a, 'https://a.test/x', 'fonte', {'url_final': 'https://'+host, 'sha256': 'b'*64})
        self.assertEqual(resumo(a['leituras']), {'hosts': 2, 'hashes': 1})

    def test_hash_ausente_ou_invalido(self):
        a = {}
        for i, digest in enumerate((None, 'xyz', 5, 'a'*63)):
            r = registrar(a, f'https://a.test/{i}', '', {'sha256': digest})
            self.assertNotIn('sha256', r)
        self.assertEqual(resumo(a['leituras']), {'hosts': 1, 'hashes': 0})

    def test_legado_e_registros_invalidos(self):
        self.assertEqual(resumo([]), {'hosts': 0, 'hashes': 0})
        self.assertEqual(resumo([None, 'texto', {'url_final': 'http://[', 'sha256': []}]), {'hosts': 0, 'hashes': 0})

    def test_1000_leituras(self):
        a = {}
        for i in range(1000):
            registrar(a, f'https://a.test/{i}', 'fonte', {'url_final': f'https://h{i%10}.test/p', 'sha256': f'{i%50:064x}'})
        self.assertEqual(len(a['leituras']), 1000)
        self.assertEqual(resumo(a['leituras']), {'hosts': 10, 'hashes': 50})


if __name__ == '__main__':
    unittest.main()
