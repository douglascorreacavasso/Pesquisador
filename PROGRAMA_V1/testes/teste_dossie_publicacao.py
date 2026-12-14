import hashlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import UUID
from pq.dossie_publicacao import publicar


class PublicacaoDossie(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.pasta = Path(self.tmp.name)

    def test_utf8_e_integridade(self):
        html = '<html>Pesquisa: ação, revisão 🔎</html>'
        r = publicar(self.pasta, 42, html)
        corpo = Path(r['arquivo']).read_bytes()
        self.assertEqual(corpo, html.encode('utf-8'))
        self.assertEqual(r['bytes'], len(corpo))
        self.assertEqual(r['sha256'], hashlib.sha256(corpo).hexdigest())
        self.assertEqual(r['url'], '/saida/' + Path(r['arquivo']).name)
        self.assertEqual(len(list(self.pasta.iterdir())), 1)

    def test_exportacoes_no_mesmo_segundo(self):
        with patch('pq.dossie_publicacao.time.strftime', return_value='20261214_010800'):
            a = publicar(self.pasta, 1, 'primeiro')
            b = publicar(self.pasta, 1, 'segundo')
        self.assertNotEqual(a['arquivo'], b['arquivo'])
        self.assertEqual(Path(a['arquivo']).read_text(), 'primeiro')
        self.assertEqual(Path(b['arquivo']).read_text(), 'segundo')

    def test_colisao_nao_sobrescreve(self):
        with patch('pq.dossie_publicacao.time.strftime', return_value='fixo'), patch('pq.dossie_publicacao.uuid.uuid4', side_effect=[UUID(int=1), UUID(int=1), UUID(int=2)]):
            a = publicar(self.pasta, 1, 'anterior')
            b = publicar(self.pasta, 1, 'novo')
        self.assertNotEqual(a['arquivo'], b['arquivo'])
        self.assertEqual(Path(a['arquivo']).read_text(), 'anterior')

    def test_colisoes_esgotadas(self):
        with patch('pq.dossie_publicacao.time.strftime', return_value='fixo'), patch('pq.dossie_publicacao.uuid.uuid4', return_value=UUID(int=1)):
            a = publicar(self.pasta, 1, 'anterior')
            with self.assertRaises(FileExistsError):
                publicar(self.pasta, 1, 'novo')
        self.assertEqual(Path(a['arquivo']).read_text(), 'anterior')
        self.assertEqual(len(list(self.pasta.iterdir())), 1)

    def test_falha_de_gravacao_limpa_temporario(self):
        with patch('pq.dossie_publicacao.os.fsync', side_effect=OSError('disco cheio')):
            with self.assertRaises(OSError):
                publicar(self.pasta, 1, 'conteúdo')
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_falha_de_publicacao_limpa_temporario(self):
        with patch('pq.dossie_publicacao.os.link', side_effect=PermissionError('sem permissão')):
            with self.assertRaises(PermissionError):
                publicar(self.pasta, 1, 'conteúdo')
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_validacao(self):
        for id_ in (0, -1, True, '../arquivo', None):
            with self.assertRaises(ValueError):
                publicar(self.pasta, id_, 'html')
        for corpo in (None, '', '  ', b'html'):
            with self.assertRaises(ValueError):
                publicar(self.pasta, 1, corpo)
        self.assertEqual(list(self.pasta.iterdir()), [])

    def test_100_exportacoes_concorrentes(self):
        def tarefa(i):
            corpo = f'<html>Relatório {i}</html>'
            r = publicar(self.pasta, 7, corpo)
            self.assertEqual(Path(r['arquivo']).read_text(), corpo)
            return r['arquivo']
        with patch('pq.dossie_publicacao.time.strftime', return_value='fixo'):
            with ThreadPoolExecutor(max_workers=8) as pool:
                arquivos = list(pool.map(tarefa, range(100)))
        self.assertEqual(len(set(arquivos)), 100)
        self.assertEqual(len(list(self.pasta.iterdir())), 100)


if __name__ == '__main__':
    unittest.main()
