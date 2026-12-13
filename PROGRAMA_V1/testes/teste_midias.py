import unittest
from pq.midias import complementar


class MidiasTest(unittest.TestCase):
    def extrair(self, texto, anterior=None):
        return complementar(anterior or {}, texto, 'https://example.org/a/')

    def test_lazy(self):
        r = self.extrair('<img data-src="foto.png" src="data:image/png;base64,x" alt="sensor">')
        self.assertEqual(r['imagens'], [('https://example.org/a/foto.png', 'sensor')])

    def test_video(self):
        r = self.extrair('<video><source src="clip" type="video/mp4"></video><a href="x.m3u8?token=1">stream</a>')
        self.assertEqual(len(r['videos']), 2)

    def test_audio_picture(self):
        r = self.extrair('<audio><source src="clip" type="audio/mp4"></audio><picture><source src="foto.webp"></picture><source src="x.mp3">')
        self.assertEqual(r['videos'], [])

    def test_meta(self):
        r = self.extrair('<meta name="description" content="Descrição"><meta property="og:image:secure_url" content="/foto.png"><meta property="og:video:secure_url" content="/video.mp4">')
        self.assertEqual(r['descricao'], 'Descrição')
        self.assertEqual(len(r['imagens']), 1)
        self.assertEqual(len(r['videos']), 1)

    def test_invalidos(self):
        r = self.extrair('<img src="https://[bad"><img src="javascript:alert(1)"><link type="application/opensearchdescription+xml" href="file:///x"><img src="ok.png">')
        self.assertEqual(len(r['imagens']), 1)
        self.assertEqual(r['opensearch'], [])

    def test_merge(self):
        r = self.extrair('<img src="/foto.png" alt="sensor"><link type="application/opensearchdescription+xml" href="/search.xml">', {'imagens': [('https://example.org/foto.png', '')], 'videos': [('https://example.org/audio.mp3', 'vídeo')]})
        self.assertEqual(r['imagens'], [('https://example.org/foto.png', 'sensor')])
        self.assertEqual(r['videos'], [])
        self.assertEqual(r['opensearch'], ['https://example.org/search.xml'])


if __name__ == '__main__':
    unittest.main()
