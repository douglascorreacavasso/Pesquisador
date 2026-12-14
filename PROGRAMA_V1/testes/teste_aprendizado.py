import unittest
from unittest.mock import Mock
from pq.aprendizado import registrar


class Aprendizado(unittest.TestCase):
    def test_filtra_antes_do_limite(self):
        aprender = Mock()
        dominios = {f'h{i}': {'no_alvo': int(i >= 15)} for i in range(40)}
        self.assertTrue(registrar(aprender, 'tema', dominios))
        _, nos, ligacoes = aprender.call_args.args
        self.assertEqual(len(nos), 13)
        self.assertEqual(nos[1][0], 'dominio:h15')
        self.assertEqual(nos[-1][0], 'dominio:h26')
        self.assertEqual(ligacoes, [(0, i, 'usa') for i in range(1, 13)])

    def test_sem_dominios(self):
        aprender = Mock()
        self.assertTrue(registrar(aprender, 'tema', {}))
        self.assertEqual(aprender.call_args.args[2], [])
        self.assertEqual(len(aprender.call_args.args[1]), 1)

    def test_falha_auxiliar(self):
        aprender = Mock(side_effect=RuntimeError('segredo'))
        avisar = Mock()
        with self.assertLogs('pq.aprendizado', level='WARNING') as logs:
            self.assertFalse(registrar(aprender, 'tema', {}, avisar))
        self.assertNotIn('segredo', str(logs.output))
        avisar.assert_called_once_with('Pesquisa salva; aprendizado auxiliar indisponível (RuntimeError).')

    def test_falha_do_aviso(self):
        with self.assertLogs('pq.aprendizado', level='WARNING'):
            self.assertFalse(registrar(Mock(side_effect=OSError()), 'tema', {}, Mock(side_effect=ValueError())))

    def test_sucesso_sem_aviso(self):
        avisar = Mock()
        self.assertTrue(registrar(Mock(), 'tema', {'x': {'no_alvo': 2}}, avisar))
        avisar.assert_not_called()

    def test_1000_distribuicoes_sem_arestas_invalidas(self):
        aprender = Mock()
        for i in range(1000):
            dominios = {f'h{j}': {'no_alvo': int((j+i)%7 < i%7)} for j in range(30)}
            self.assertTrue(registrar(aprender, 'tema', dominios))
            _, nos, ligacoes = aprender.call_args.args
            self.assertLessEqual(len(nos), 13)
            self.assertEqual(len(ligacoes), len(nos)-1)
            self.assertTrue(all(0 <= a < len(nos) and 0 <= b < len(nos) for a,b,_ in ligacoes))
            aprender.reset_mock()


if __name__ == '__main__':
    unittest.main()
