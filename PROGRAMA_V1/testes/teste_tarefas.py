import unittest
from unittest.mock import patch
from pq.tarefas import iniciar, segundos, finalizar, consultar


class Tarefas(unittest.TestCase):
    def test_tempo_congelado_ao_finalizar(self):
        with patch('pq.tarefas.time.monotonic', side_effect=[10, 12.3, 15.6]):
            t = iniciar('x', 'tema')
            self.assertEqual(segundos(t), 2.3)
            finalizar(t)
            self.assertEqual(segundos(t), 5.6)
            finalizar(t)
            self.assertEqual(consultar(t)['segundos'], 5.6)

    def test_libera_motor_e_preserva_resultado(self):
        t = iniciar('x', 'tema')
        t.update(motor=object(), pesquisa_id=42, decisao='parado')
        t['eventos'].append({'fase': 'achado'})
        finalizar(t)
        self.assertNotIn('motor', t)
        r = consultar(t)
        self.assertEqual(r['pesquisa_id'], 42)
        self.assertEqual(r['decisao'], 'parado')
        self.assertTrue(r['fim'])
        self.assertEqual(len(r['eventos']), 1)

    def test_falha_nao_aparece_como_sucesso(self):
        t = iniciar('x', 'tema')
        t.update(erro='falha', decisao='ok')
        finalizar(t)
        self.assertEqual(consultar(t)['decisao'], 'erro')

    def test_estado_em_andamento(self):
        t = iniciar('x', 'tema', True)
        t['decisao'] = 'ok'
        self.assertTrue(t['aula'])
        self.assertEqual(consultar(t)['decisao'], 'executando')
        self.assertFalse(consultar(t)['fim'])

    def test_cursor_incremental(self):
        t = iniciar('x', 'tema')
        cursor = 0
        recebidos = []
        for i in range(1000):
            t['eventos'].append({'i': i})
            if i % 17 == 0:
                r = consultar(t, cursor)
                cursor = r['n']
                recebidos.extend(r['eventos'])
        finalizar(t)
        r = consultar(t, cursor)
        recebidos.extend(r['eventos'])
        self.assertEqual(r['n'], 1000)
        self.assertEqual(recebidos, [{'i': i} for i in range(1000)])
        self.assertEqual(consultar(t, 9999)['eventos'], [])
        self.assertEqual(len(consultar(t, -1)['eventos']), 1000)

    def test_avisos_snapshot(self):
        t = iniciar('x', 'tema')
        r = consultar(t)
        t['avisos'].append('aviso')
        self.assertEqual(r['avisos'], [])
        self.assertEqual(consultar(t)['avisos'], ['aviso'])


if __name__ == '__main__':
    unittest.main()
