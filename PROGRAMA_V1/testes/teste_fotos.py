import struct
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import zlib
from pq import fotos


def chunk(tipo, corpo):
    return struct.pack('>I', len(corpo)) + tipo + corpo + struct.pack('>I', zlib.crc32(tipo + corpo))


def png(w=2, h=2):
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) +
            chunk(b'IDAT', zlib.compress(b'\0' * 14)) + chunk(b'IEND', b''))


class Capturas(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pasta = Path(tmp.name)
        self.destino = self.pasta / 'foto.png'
        p = patch.object(fotos, 'navegador', return_value='chrome')
        p.start()
        self.addCleanup(p.stop)

    def executar(self, dados=None, retorno=0):
        def simular(args, **kwargs):
            if dados is not None:
                Path(next(a.split('=', 1)[1] for a in args if a.startswith('--screenshot='))).write_bytes(dados)
            return subprocess.CompletedProcess(args, retorno)
        with patch.object(fotos.subprocess, 'run', side_effect=simular):
            return fotos.fotografar('https://example.test/', self.destino)

    def test_publicacao_valida(self):
        r = self.executar(png())
        self.assertTrue(r['ok'])
        self.assertEqual(r['bytes'], len(png()))
        self.assertEqual(self.destino.read_bytes(), png())
        self.assertEqual(list(self.pasta.iterdir()), [self.destino])

    def test_nao_reutiliza_foto_antiga(self):
        self.destino.write_bytes(png())
        self.assertFalse(self.executar()['ok'])
        self.assertEqual(self.destino.read_bytes(), png())

    def test_nao_sobrescreve(self):
        self.destino.write_bytes(b'antiga')
        self.assertFalse(self.executar(png())['ok'])
        self.assertEqual(self.destino.read_bytes(), b'antiga')
        self.assertEqual(list(self.pasta.iterdir()), [self.destino])

    def test_retorno_nao_zero(self):
        self.assertFalse(self.executar(png(), retorno=1)['ok'])
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_rejeita_formatos_e_truncamentos(self):
        for dados in (b'x'*2000, png()[:-1], png()+b'x', png(5000,2), png(0,2), b'\x89PNG\r\n\x1a\n'+b'x'*fotos.TETO_PNG):
            self.assertFalse(self.executar(dados)['ok'])
            self.assertEqual(list(self.pasta.iterdir()), [])

    def test_crc_corrompido(self):
        dados = bytearray(png()); dados[29] ^= 1
        self.assertFalse(self.executar(dados)['ok'])
        self.assertFalse(self.destino.exists())

    def test_timeout(self):
        with patch.object(fotos.subprocess, 'run', side_effect=subprocess.TimeoutExpired('chrome', 45)):
            self.assertFalse(fotos.fotografar('https://example.test/', self.destino)['ok'])
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_url_invalida_nao_executa(self):
        with patch.object(fotos.subprocess, 'run') as run:
            for url in (None, 'file:///tmp/a', 'https://user:pass@example.test/', 'https://example.test/\n'):
                self.assertFalse(fotos.fotografar(url, self.destino)['ok'])
            run.assert_not_called()

    def test_falha_publicacao(self):
        with patch.object(fotos.os, 'link', side_effect=PermissionError):
            self.assertFalse(self.executar(png())['ok'])
        self.assertEqual(list(self.pasta.iterdir()), [])


if __name__ == '__main__':
    unittest.main()
