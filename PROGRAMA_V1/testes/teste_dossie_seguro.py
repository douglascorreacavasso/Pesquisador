import tempfile
import unittest
from pathlib import Path
from pq.dossie_seguro import link_seguro, foto_segura, MAX_FOTO, PNG


class DossieSeguro(unittest.TestCase):
    def test_link_http(self):
        self.assertIn('<a href="https://example.org/?a=1&amp;b=2"', link_seguro('https://example.org/?a=1&b=2'))

    def test_links_inseguros(self):
        for url in ('javascript:alert(1)', 'data:text/html,x', 'file:///tmp/x', '//example.org', 'https://u:p@example.org', 'https://example.org:99999', 'https://example.org/\nx', 'https://example.org\\x', 'https://[bad'):
            with self.subTest(url=url):
                self.assertNotIn('<a ', link_seguro(url))

    def test_escape(self):
        self.assertEqual(link_seguro('<script>'), '&lt;script&gt;')

    def test_fotos(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / 'fotos_sites'
            base.mkdir()
            (base / 'ok.png').write_bytes(PNG + b'fixture')
            (base / 'fake.png').write_bytes(b'not png')
            (base / 'big.png').write_bytes(PNG + b'x' * MAX_FOTO)
            (Path(d) / 'secret.png').write_bytes(PNG + b'secret')
            self.assertIn('data:image/png;base64,', foto_segura('/fotos/ok.png', d))
            for p in ('/fotos/fake.png', '/fotos/big.png', '/fotos/../secret.png', '/fotos/missing.png', '/fotos/' + str(Path(d) / 'secret.png'), None):
                with self.subTest(p=p):
                    self.assertEqual(foto_segura(p, d), '')

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as d:
            base = Path(d) / 'fotos_sites'
            base.mkdir()
            secret = Path(d) / 'secret.png'
            secret.write_bytes(PNG + b'secret')
            try:
                (base / 'link.png').symlink_to(secret)
            except OSError:
                self.skipTest('symlink unavailable')
            self.assertEqual(foto_segura('/fotos/link.png', d), '')


if __name__ == '__main__':
    unittest.main()
