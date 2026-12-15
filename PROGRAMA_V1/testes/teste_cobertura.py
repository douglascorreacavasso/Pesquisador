import copy
import unittest
from pq.cobertura import classificar, resumir

URL = 'https://example.test/a'


def leitura(**kw):
    return dict({'url': URL, 'url_final': URL, 'sha256': 'a'*64,
                 'decisao': 'lido', 'truncado': False}, **kw)


def achado(*leituras):
    return {'url': URL, 'extra': {'leituras': list(leituras)}}


class Cobertura(unittest.TestCase):
    def test_integral_com_redirecionamento(self):
        self.assertEqual(classificar(achado(leitura(url_final='https://outro.test/')))['estado'], 'completa')

    def test_truncada_e_prioridade(self):
        parcial = leitura(decisao='lido_truncado', truncado=True)
        self.assertEqual(classificar(achado(parcial))['estado'], 'truncada')
        r = classificar(achado(parcial, leitura()))
        self.assertEqual(r['estado'], 'completa')
        self.assertEqual((r['completas'], r['truncadas']), (1, 1))

    def test_hash_ausente_ou_invalido(self):
        for digest in (None, 'x'*64, 1, 'a'*63):
            with self.subTest(digest=digest):
                self.assertEqual(classificar(achado(leitura(sha256=digest)))['estado'], 'sem_hash')

    def test_decisao_e_truncamento_inconsistentes(self):
        for r in (leitura(truncado=None), leitura(truncado=0), leitura(truncado=True),
                  leitura(decisao='lido_pagina_de_login'), leitura(decisao='lido_truncado')):
            self.assertEqual(classificar(achado(r))['estado'], 'sem_hash')

    def test_alias_nao_e_leitura_direta(self):
        r = classificar(achado(leitura(url='https://example.test/b')))
        self.assertEqual(r['estado'], 'sem_leitura')
        self.assertEqual(r['relacionadas'], 1)

    def test_destino_invalido(self):
        for url in ('javascript:alert(1)', 'https://[', 'https://a:0/', 'https://u:p@a/', None):
            self.assertEqual(classificar(achado(leitura(url_final=url)))['estado'], 'sem_hash')

    def test_legado(self):
        for extra in (None, 5, 'legado', {'leituras': 5}, {'leituras': [None, 1, {}]}):
            self.assertEqual(classificar({'url': URL, 'extra': extra})['estado'], 'sem_leitura')

    def test_mil_achados_sem_mutacao(self):
        a = [achado(leitura()), achado(leitura(decisao='lido_truncado', truncado=True)),
             achado(leitura(sha256=None)), achado()] * 250
        original = copy.deepcopy(a)
        self.assertEqual(resumir(a), dict(completa=250, truncada=250, sem_hash=250, sem_leitura=250))
        self.assertEqual(a, original)


if __name__ == '__main__':
    unittest.main()
