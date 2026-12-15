import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from pq.ciclo import executar, verificar


class CicloFalha(unittest.TestCase):
    def motor(self):
        return SimpleNamespace(parar=False, b=SimpleNamespace(relatorio=lambda: {}))

    def test_snapshot_antes_de_limpar(self):
        m = self.motor()
        erro = OSError('motor')
        recebidos = []

        def acao():
            m._parcial['achados'].extend({'tipo': 'texto', 'url': f'https://example.test/{i}'} for i in range(1000))
            raise erro

        def salvar(parcial):
            self.assertIs(parcial, m._parcial)
            recebidos.extend(parcial['achados'])

        with self.assertRaises(OSError) as cm:
            executar(m, 'tema', acao, salvar)
        self.assertIs(cm.exception, erro)
        self.assertEqual(len(recebidos), 1000)
        self.assertIsNone(m._parcial)

    def test_callback_falha_nao_mascara_erro(self):
        m = self.motor()
        erro = ValueError('original')
        def acao():
            raise erro
        salvar = Mock(side_effect=OSError('checkpoint'))
        with self.assertLogs('pq.ciclo', level='WARNING'), self.assertRaises(ValueError) as cm:
            executar(m, 'tema', acao, salvar)
        self.assertIs(cm.exception, erro)
        salvar.assert_called_once()
        self.assertIsNone(m._parcial)

    def test_sucesso_nao_dispara_callback(self):
        m = self.motor()
        salvar = Mock()
        res = {'decisao': 'ok'}
        self.assertIs(executar(m, 'tema', lambda: res, salvar), res)
        salvar.assert_not_called()
        self.assertIsNone(m._parcial)

    def test_cancelamento_nao_e_falha(self):
        m = self.motor()
        salvar = Mock()
        self.assertEqual(executar(m, 'tema', lambda: verificar(True), salvar)['decisao'], 'parado')
        salvar.assert_not_called()
        self.assertIsNone(m._parcial)

    def test_chamadas_antigas_e_nova_sessao(self):
        m = self.motor()
        def acao():
            m._parcial['achados'].append({'tipo': 'texto'})
            raise RuntimeError('falha')
        with self.assertRaises(RuntimeError):
            executar(m, 'antigo', acao)
        self.assertIsNone(m._parcial)
        salvar = Mock()
        with self.assertRaises(RuntimeError):
            executar(m, 'novo', acao, salvar)
        self.assertEqual(salvar.call_args.args[0]['alvo'], 'novo')
        self.assertEqual(len(salvar.call_args.args[0]['achados']), 1)


if __name__ == '__main__':
    unittest.main()
