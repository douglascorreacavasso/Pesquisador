import hashlib
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from pq.liberacao import copiar_verificado


class Liberacao(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.q = self.base / 'quarentena'
        self.q.mkdir()
        self.out = self.base / 'saida'
        self.src = self.q / 'arquivo'
        self.src.write_bytes(b'fixture')
        self.hash = hashlib.sha256(b'fixture').hexdigest()

    def copiar(self, nome='teste', ext='.txt', sha=None, src=None):
        return Path(copiar_verificado(src or self.src, self.q, self.out, nome, ext, sha if sha is not None else self.hash))

    def test_ok(self):
        self.assertEqual(self.copiar().read_bytes(), b'fixture')
        self.assertTrue(self.src.exists())

    def test_alterado(self):
        self.src.write_bytes(b'alterado')
        with self.assertRaises(ValueError):
            self.copiar()
        self.assertEqual(list(self.out.iterdir()), [])

    def test_fora(self):
        fora = self.base / 'fora'
        fora.write_bytes(b'fixture')
        with self.assertRaises(ValueError):
            self.copiar(src=fora)

    def test_extensao(self):
        for ext in ('../x', '.a/b', '', '.txt:stream'):
            with self.subTest(ext=ext), self.assertRaises(ValueError):
                self.copiar(ext=ext)

    def test_hash_invalido(self):
        with self.assertRaises(ValueError):
            self.copiar(sha='x')

    def test_duplicado(self):
        a, b = self.copiar(), self.copiar()
        self.assertNotEqual(a, b)
        self.assertEqual(a.read_bytes(), b.read_bytes())

    def test_concorrencia(self):
        with ThreadPoolExecutor(max_workers=8) as pool:
            arquivos = list(pool.map(lambda _: self.copiar(), range(24)))
        self.assertEqual(len(set(arquivos)), 24)
        self.assertTrue(all(p.read_bytes() == b'fixture' for p in arquivos))
        self.assertFalse(list(self.out.glob('.pq-*')))

    def test_nome_reservado(self):
        self.assertEqual(self.copiar(nome='CON').name, '_CON.txt')

    def test_symlink_externo(self):
        fora = self.base / 'fora'
        fora.write_bytes(b'fixture')
        link = self.q / 'link'
        try:
            link.symlink_to(fora)
        except OSError:
            self.skipTest('symlink indisponível')
        with self.assertRaises(ValueError):
            self.copiar(src=link)


if __name__ == '__main__':
    unittest.main()
