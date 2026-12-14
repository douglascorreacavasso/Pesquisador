import unittest
from pq.historico import comparar


def ach(url, digest=None, *, titulo='Título', tipo='texto', final=None, truncado=False):
    return {'url': url, 'tipo': tipo, 'titulo': titulo, 'trecho': 'trecho',
            'extra': {'leituras': [{'url': url, 'url_final': final or url, 'sha256': digest,
                                    'decisao': 'lido', 'truncado': truncado}]}}


def comp(a, b):
    return comparar({'achados': a}, {'achados': b})


class Historico(unittest.TestCase):
    def test_presenca(self):
        r = comp([ach('a'), ach('b')], [ach('b'), ach('c')])
        self.assertEqual(r['contagens'], {'apareceu': 1, 'nao_reencontrado': 1, 'presente': 1})

    def test_url_e_tipo_exatos(self):
        r = comp([ach('https://a/x?q=1'), ach('https://a/z', tipo='imagem')], [ach('https://a/x?q=2'), ach('https://a/z')])
        self.assertEqual(r['contagens']['presente'], 0)

    def test_hashes_iguais_e_diferentes(self):
        self.assertEqual(comp([ach('a', 'A'*64)], [ach('a', 'a'*64)])['itens'][0]['corpo'], 'hashes_iguais')
        self.assertEqual(comp([ach('a', 'a'*64)], [ach('a', 'b'*64)])['itens'][0]['corpo'], 'hashes_diferentes')

    def test_truncado_legado_e_redirecionamento(self):
        for b in (ach('a', 'a'*64, truncado=True), ach('a', 'a'*64, final='b'), ach('a'), {'url':'a','tipo':'texto','extra': 'legado'}):
            self.assertEqual(comp([ach('a','a'*64)], [b])['itens'][0]['corpo'], 'nao_comparavel')

    def test_hash_de_alias_nao_atribuido(self):
        a = ach('a','a'*64)
        a['extra']['leituras'][0]['url'] = 'outro'
        self.assertEqual(comp([a], [ach('a','a'*64)])['itens'][0]['corpo'], 'nao_comparavel')

    def test_metadados_e_duplicatas(self):
        r = comp([ach('a'), ach('a')], [ach('a',titulo='Novo')])
        self.assertEqual(r['contagens']['presente'], 1)
        self.assertTrue(r['itens'][0]['metadados_diferentes'])

    def test_vazio(self):
        self.assertEqual(comp([], [])['itens'], [])

    def test_mil_enderecos(self):
        r = comp([ach(str(i)) for i in range(1000)], [ach(str(i)) for i in range(500,1500)])
        self.assertEqual(r['contagens'], {'apareceu': 500, 'nao_reencontrado': 500, 'presente': 500})


if __name__ == '__main__':
    unittest.main()
