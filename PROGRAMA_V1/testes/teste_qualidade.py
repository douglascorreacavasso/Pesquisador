import unittest
from pq.qualidade import relevancia, limite, url_valida, chave_obra


class Qualidade(unittest.TestCase):
    def test_exclusao_inteira(self):
        self.assertEqual(relevancia('Arduino e sensor', ['arduino'], excluidos=['ar']), (1.0, ''))
        self.assertEqual(relevancia('Arduino e ar', ['arduino'], excluidos=['ar'])[0], 0.0)

    def test_frase_obrigatoria(self):
        self.assertEqual(relevancia('Inteligência artificial aplicada', ['aplicada'], ['inteligencia artificial'])[0], 1.0)
        self.assertEqual(relevancia('Inteligências artificiais aplicada', ['aplicada'], ['inteligencia artificial'])[0], 0.0)

    def test_vazios_e_repeticao(self):
        self.assertEqual(relevancia('gato', ['gato', 'gato', 'cao'], [''], [''])[0], 0.5)
        self.assertEqual(relevancia('gato', [])[0], 0.0)

    def test_limites(self):
        cfg = dict(max_segundos=10, max_bytes=100, max_paginas=2)
        rel = dict(bytes_lidos=99, pedidos_paginas=2)
        self.assertEqual(limite(cfg, rel, 0), '')
        self.assertEqual(limite(cfg, rel, 0, True), 'teto de páginas')
        self.assertEqual(limite(cfg, rel, 10), 'teto de tempo')
        self.assertEqual(limite(cfg, dict(bytes_lidos=100), 0), 'teto de bytes')

    def test_urls(self):
        for u in ('https://example.org/a', 'http://example.org:8080', 'https://exemplo.org/São'):
            self.assertTrue(url_valida(u), u)
        for u in (None, '', 'javascript:alert(1)', '//example.org', 'https://[bad', 'https://u:p@example.org', 'https://example.org:99999', 'https://example.org:0', 'https://example.org/a b', 'https://example.org\\bad'):
            self.assertFalse(url_valida(u), u)

    def test_doi(self):
        self.assertEqual(chave_obra('https://doi.org/10.1234/ABC'), chave_obra('10.1234/abc'))
        self.assertEqual(chave_obra('doi: 10.1234/ABC'), 'doi:10.1234/abc')
        self.assertEqual(chave_obra('título igual'), '')
        self.assertNotEqual(chave_obra('10.1234/abc'), chave_obra('10.1234/xyz'))


if __name__ == '__main__':
    unittest.main()
