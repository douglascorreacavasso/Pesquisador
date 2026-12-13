import unittest
from pq.procedencia import chave_url, preservar


class Procedencia(unittest.TestCase):
    def test_portas(self):
        self.assertNotEqual(chave_url('https://site.test:8443/a'), chave_url('https://site.test/a'))
        self.assertEqual(chave_url('https://SITE.test:443/a'), chave_url('https://site.test/a'))

    def test_variantes(self):
        base = chave_url('https://site.test/a')
        for u in ('http://site.test/a', 'https://www.site.test/a', 'https://site.test/a/', 'https://site.test/a?ref=1', 'https://site.test/a#video'):
            self.assertNotEqual(chave_url(u), base)

    def test_query(self):
        self.assertNotEqual(chave_url('https://site.test/a?x='), chave_url('https://site.test/a'))
        self.assertNotEqual(chave_url('https://site.test/a?x=1&x=2'), chave_url('https://site.test/a?x=2&x=1'))

    def test_ipv6(self):
        self.assertEqual(chave_url('http://[::1]:8080'), 'http://[::1]:8080/')

    def test_promocao(self):
        anterior = dict(tipo='referencia', url='https://doi.org/10.1234/a', fontes=['crossref'], licenca='CC0', titulo='Artigo', trecho='Revista', doi='10.1234/a', outros_enderecos=['https://revista.test/a'])
        novo = dict(tipo='texto', url='https://revista.test/a', fontes=['https://revista.test/a'], licenca='ver página')
        preservar(novo, anterior)
        self.assertEqual(novo['fontes'], ['https://revista.test/a', 'crossref'])
        self.assertEqual(novo['outros_enderecos'], [anterior['url']])
        self.assertEqual(novo['referencias_originais'][0]['licenca'], 'CC0')
        self.assertEqual(novo['licenca'], 'ver página')
        self.assertEqual(novo['doi'], '10.1234/a')
        preservar(novo, anterior)
        self.assertEqual(len(novo['referencias_originais']), 1)

    def test_historico(self):
        r = {'url': 'https://site.test/a', 'titulo': 'A'}
        novo = {'url': 'https://site.test/b', 'fontes': ['a']}
        preservar(novo, {'url': 'https://site.test/c', 'fontes': ['a', 'b'], 'referencias_originais': [r]})
        self.assertEqual(novo['fontes'], ['a', 'b'])
        self.assertEqual(novo['referencias_originais'], [r])


if __name__ == '__main__':
    unittest.main()
