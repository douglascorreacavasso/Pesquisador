import unittest
from regras_rede import separar, host_ascii, dispensa, alvo_http, ip_sensivel


class RegrasRede(unittest.TestCase):
    def test_endereco(self):
        for u in ('https://[bad', 'http://@site.test', 'http://site.test:0', 'http://site.test:99999', 'http://site.test/\r\n', 'http://[fe80::1%25eth0]', 'http://site.test\\x'):
            with self.subTest(u=u), self.assertRaises(ValueError):
                separar(u)

    def test_host(self):
        self.assertEqual(host_ascii('São.Example'), 'xn--so-sia.example')
        self.assertEqual(host_ascii('::1'), '::1')
        for h in ('-bad.test', 'bad..test', 'a'*64 + '.test'):
            with self.assertRaises((ValueError, UnicodeError)):
                host_ascii(h)

    def test_escopo(self):
        cfg = ['https://api.example.org/v1']
        self.assertTrue(dispensa('https://api.example.org:443/v1/a?q=1', cfg))
        for u in ('https://api.example.org.evil.test/v1', 'http://api.example.org/v1', 'https://api.example.org:8443/v1', 'https://api.example.org/v10', 'https://api.example.org/other'):
            self.assertFalse(dispensa(u, cfg))

    def test_query_escapes(self):
        self.assertEqual(alvo_http('https://example.org/São?q=ação&x=%2F#frag'), '/S%C3%A3o?q=a%C3%A7%C3%A3o&x=%2F')

    def test_ip(self):
        for i in ('127.0.0.1', '169.254.169.254', '0.0.0.0', '224.0.0.1', '::1', '::ffff:127.0.0.1'):
            self.assertTrue(ip_sensivel(i))
        self.assertFalse(ip_sensivel('192.168.0.10'))
        self.assertFalse(ip_sensivel('8.8.8.8'))

    def test_fuzz_escopo(self):
        for i in range(10000):
            self.assertFalse(dispensa(f'https://api.example.org.e{i}.test/v1', ['https://api.example.org/v1']))
            self.assertFalse(dispensa(f'https://api.example.org/v1{i}x', ['https://api.example.org/v1']))


if __name__ == '__main__':
    unittest.main()
