import copy
import unittest
from pq.historico import comparar


def ach(url='https://example.test/', **kw):
    return dict({'url': url, 'tipo': 'texto', 'titulo': 'Título', 'trecho': 'Trecho',
                 'extra': {'leituras': [{'url': url, 'url_final': url, 'sha256': 'a'*64,
                                         'decisao': 'lido', 'truncado': False}]}}, **kw)


def comp(a, b):
    return comparar({'achados': a}, {'achados': b})


class HistoricoLegado(unittest.TestCase):
    def test_colecoes_invalidas(self):
        for registros in (1, False, 'legado', {'url': 'x'}):
            r = comp(registros, [ach()])
            self.assertEqual(r['diagnostico']['anterior']['colecao_achados_invalida'], 1)
            self.assertEqual(r['contagens']['apareceu'], 1)

    def test_ignora_achados_invalidos(self):
        r = comp([None, 3, {}, {'url': 'x', 'tipo': ''}, ach()], [ach()])
        self.assertEqual(r['diagnostico']['anterior']['achados_invalidos'], 4)
        self.assertEqual(r['contagens']['presente'], 1)
        self.assertEqual(r['itens'][0]['corpo'], 'hashes_iguais')

    def test_leituras_malformadas(self):
        for leituras in (1, False, 'legado', {'url': 'x'}):
            r = comp([ach(extra={'leituras': leituras})], [ach()])
            self.assertEqual(r['diagnostico']['anterior']['colecoes_leituras_invalidas'], 1)
            self.assertEqual(r['itens'][0]['corpo'], 'nao_comparavel')

    def test_extras_e_leituras_mistas(self):
        a = ach()
        a['extra']['leituras'].extend([None, 5, 'legado'])
        r = comp([a, ach(extra=5)], [ach()])
        self.assertEqual(r['diagnostico']['anterior']['extras_invalidos'], 1)
        self.assertEqual(r['diagnostico']['anterior']['leituras_invalidas'], 3)
        self.assertEqual(r['itens'][0]['corpo'], 'hashes_iguais')

    def test_metadados_desconhecidos_nao_provam_diferenca(self):
        r = comp([ach(titulo=None)], [ach(titulo='Novo')])
        self.assertIsNone(r['itens'][0]['metadados_diferentes'])
        self.assertEqual(r['diagnostico']['anterior']['campos_nao_registrados'], 1)
        self.assertEqual(r['itens'][0]['titulos_antes'], [])

    def test_comparacao_parcial_ainda_detecta_diferenca_conhecida(self):
        r = comp([ach(titulo=None)], [ach(titulo='Novo', trecho='Outro')])
        self.assertIs(r['itens'][0]['metadados_diferentes'], True)

    def test_duplicata_incompleta_nao_gera_falsa_diferenca(self):
        r = comp([ach(), ach(titulo=123)], [ach()])
        self.assertIsNone(r['itens'][0]['metadados_diferentes'])
        self.assertEqual(r['contagens']['presente'], 1)

    def test_vazio_registrado_difere_de_ausente(self):
        self.assertIs(comp([ach(titulo='')], [ach()])['itens'][0]['metadados_diferentes'], True)
        self.assertIs(comp([ach()], [ach()])['itens'][0]['metadados_diferentes'], False)

    def test_mil_registros_mistos_sem_mutacao(self):
        a = [ach(str(i), extra={'leituras': i}) for i in range(1000)]
        b = [ach(str(i)) for i in range(1000)]
        copia = copy.deepcopy(a)
        r = comp(a, b)
        self.assertEqual(a, copia)
        self.assertEqual(r['contagens']['presente'], 1000)
        self.assertEqual(r['diagnostico']['anterior']['colecoes_leituras_invalidas'], 1000)
        self.assertEqual(r['cobertura_corpo']['nao_comparavel'], 1000)


if __name__ == '__main__':
    unittest.main()
