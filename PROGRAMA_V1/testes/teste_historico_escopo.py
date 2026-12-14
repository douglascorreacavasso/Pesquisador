import unittest
from pq.historico import comparar


def pesquisa(alvo='tema', quero=None, fontes=None, destinos=()):
    return {'alvo': alvo, 'quero': ['texto'] if quero is None else quero,
            'fontes': ['a', 'b'] if fontes is None else fontes,
            'achados': [{'tipo': 'texto', 'url': 'https://a.test/', 'extra': {'leituras': [
                {'url': 'https://a.test/', 'url_final': f'https://{host}.test/', 'sha256': digest*64,
                 'truncado': truncado, 'decisao': 'lido'} for host, digest, truncado in destinos]}}]}


class EscopoHistorico(unittest.TestCase):
    def test_ordem_nao_muda_escopo(self):
        r = comparar(pesquisa(), pesquisa(fontes=['b', 'a', 'a']))
        self.assertEqual(r['escopo']['diferencas'], [])
        self.assertEqual(r['escopo']['desconhecidos'], [])

    def test_diferencas_de_escopo(self):
        r = comparar(pesquisa(), pesquisa('outro', ['video'], ['c']))
        self.assertEqual(r['escopo']['diferencas'], ['alvo', 'quero', 'fontes'])

    def test_legado(self):
        r = comparar({}, pesquisa())
        self.assertEqual(r['escopo']['desconhecidos'], ['alvo', 'quero', 'fontes'])
        self.assertEqual(r['cobertura_corpo']['nao_comparavel'], 0)

    def test_destinos_parciais(self):
        r = comparar(pesquisa(destinos=[('b','a',False),('c','b',False)]),
                     pesquisa(destinos=[('b','a',False),('d','b',False)]))
        item = r['itens'][0]
        self.assertEqual(item['corpo'], 'hashes_iguais')
        self.assertEqual([d['estado'] for d in item['destinos']], ['hashes_iguais','nao_comparavel','nao_comparavel'])
        self.assertEqual(r['cobertura_corpo']['hashes_iguais'], 1)

    def test_destinos_divergentes(self):
        r = comparar(pesquisa(destinos=[('b','a',False),('c','b',False)]),
                     pesquisa(destinos=[('b','a',False),('c','c',False)]))
        self.assertEqual(r['itens'][0]['corpo'], 'hashes_diferentes')
        self.assertEqual(r['cobertura_corpo']['hashes_diferentes'], 1)
        self.assertEqual(r['itens'][0]['destinos'][1]['hashes_agora'], ['c'*64])

    def test_truncado_excluido(self):
        r = comparar(pesquisa(destinos=[('b','a',True)]), pesquisa(destinos=[('b','a',False)]))
        self.assertEqual(r['itens'][0]['corpo'], 'nao_comparavel')
        self.assertEqual(r['itens'][0]['destinos'][0]['hashes_antes'], [])

    def test_1000_destinos(self):
        a = pesquisa(destinos=[(f'h{i}','a',False) for i in range(1000)])
        b = pesquisa(destinos=[(f'h{i}','b',False) for i in range(500,1500)])
        r = comparar(a,b)
        estados = [d['estado'] for d in r['itens'][0]['destinos']]
        self.assertEqual(estados.count('hashes_diferentes'), 500)
        self.assertEqual(estados.count('nao_comparavel'), 1000)


if __name__ == '__main__':
    unittest.main()
