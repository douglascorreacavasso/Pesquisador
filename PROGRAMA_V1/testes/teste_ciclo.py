import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pq.ciclo import Cancelado, executar, resumir, verificar


class Ciclo(unittest.TestCase):
    def motor(self, parar=False, relatorio=lambda: {'pedidos': 1}):
        return SimpleNamespace(parar=parar, b=SimpleNamespace(relatorio=relatorio))

    def test_cancelamento_antes_de_iniciar(self):
        m = self.motor(True)
        m._parcial = {'alvo': 'antigo', 'achados': [{'tipo': 'texto'}]}
        r = executar(m, 'novo', lambda: self.fail('não deveria executar'))
        self.assertEqual(r['alvo'], 'novo')
        self.assertEqual(r['achados'], [])
        self.assertEqual(r['decisao'], 'parado')
        self.assertEqual(r['relatorio']['achados_por_tipo'], {})
        self.assertIsNone(m._parcial)

    def test_preserva_e_resume_parcial(self):
        m = self.motor()
        def acao():
            m._parcial['achados'].extend([{'tipo': 'video'}, {'tipo': 'texto', 'relevancia': .8}])
            m._parcial['relatorio']['bytes_lidos'] = 100
            verificar(True)
        with patch('pq.ciclo.time.monotonic', side_effect=[10, 13.456]):
            r = executar(m, 'tema', acao)
        self.assertEqual(r['relatorio']['segundos'], 3.46)
        self.assertEqual(r['relatorio']['bytes_lidos'], 100)
        self.assertEqual(r['relatorio']['achados_por_tipo'], {'texto': 1, 'video': 1})
        self.assertEqual(r['relatorio']['camada'], {'pedidos': 1})
        self.assertEqual(r['achados'][0]['tipo'], 'texto')
        self.assertIsNone(m._parcial)

    def test_falha_relatorio_nao_perde_parcial(self):
        def falha():
            raise OSError('falha')
        m = self.motor(relatorio=falha)
        r = executar(m, 'tema', lambda: verificar(True))
        self.assertEqual(r['decisao'], 'parado')
        self.assertEqual(r['relatorio']['camada_indisponivel'], 'OSError')

    def test_sucesso_nao_altera_resultado(self):
        m = self.motor()
        esperado = {'decisao': 'ok'}
        self.assertIs(executar(m, 'tema', lambda: esperado), esperado)
        self.assertIsNone(m._parcial)

    def test_erro_real_nao_e_mascarado(self):
        m = self.motor()
        def falha():
            raise ValueError('erro real')
        with self.assertRaisesRegex(ValueError, 'erro real'):
            executar(m, 'tema', falha)
        self.assertIsNone(m._parcial)

    def test_checkpoints_interrompem_pedidos(self):
        m = self.motor()
        pedidos = []
        def acao():
            for i in range(100):
                verificar(m.parar)
                pedidos.append(i)
                if i == 4:
                    m.parar = True
                verificar(m.parar)
        r = executar(m, 'tema', acao)
        self.assertEqual(pedidos, list(range(5)))
        self.assertEqual(r['decisao'], 'parado')

    def test_1000_achados_contagem_e_ordem(self):
        achados = [{'tipo': 'texto' if i % 2 else 'imagem', 'relevancia': i / 1000} for i in range(1000)]
        rel = {}
        resumir(achados, rel, 2.1)
        self.assertEqual(rel['achados_por_tipo'], {'texto': 500, 'imagem': 500})
        self.assertTrue(all(a['tipo'] == 'texto' for a in achados[:500]))
        self.assertEqual(achados[0]['relevancia'], .999)

    def test_verificar(self):
        verificar(False)
        with self.assertRaises(Cancelado):
            verificar(True)


if __name__ == '__main__':
    unittest.main()
