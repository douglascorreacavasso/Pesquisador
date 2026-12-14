import unittest
from concurrent.futures import ThreadPoolExecutor
from pq.registro_tarefas import RegistroTarefas


def tarefa(alvo, aula=False):
    return {'alvo': alvo, 'aula': aula, 'fim': False, 'motor': object(), 'eventos': []}


class RecuperarTarefas(unittest.TestCase):
    def setUp(self):
        self.r = RegistroTarefas(relogio=lambda: 100)

    def test_vazio(self):
        self.assertEqual(self.r.ativas(), [])
        self.assertEqual(self.r.ativas(True), [])

    def test_isola_modos(self):
        self.r.adicionar('r', tarefa('real'))
        self.r.adicionar('a', tarefa('aula', True))
        self.assertEqual(self.r.ativas(), [{'id': 'r', 'alvo': 'real'}])
        self.assertEqual(self.r.ativas(True), [{'id': 'a', 'alvo': 'aula'}])

    def test_exclui_concluida_sem_apagar(self):
        t = tarefa('tema')
        self.r.adicionar('r', t)
        t.update(fim=True, fim_monotono=99, pesquisa_id=42)
        self.assertEqual(self.r.ativas(), [])
        self.assertEqual(self.r.get('r')['pesquisa_id'], 42)

    def test_retorno_independente(self):
        t = tarefa('tema')
        self.r.adicionar('r', t)
        resumo = self.r.ativas()[0]
        resumo['alvo'] = 'alterado'
        self.assertEqual(t['alvo'], 'tema')
        self.assertEqual(set(resumo), {'id', 'alvo'})

    def test_descarta_inicializacao_falha(self):
        t = tarefa('tema')
        self.r.adicionar('r', t)
        self.r.descartar_nao_iniciada('r', t)
        self.assertEqual(self.r.ativas(), [])

    def test_1000_registros_concorrentes(self):
        def registrar(i):
            modo = bool(i % 2)
            ident = str(i)
            self.r.adicionar(ident, tarefa(ident, modo))
            self.assertIn({'id': ident, 'alvo': ident}, self.r.ativas(modo))
        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(registrar, range(1000)))
        self.assertEqual(len(self.r.ativas()), 500)
        self.assertEqual(len(self.r.ativas(True)), 500)
        self.assertEqual({x['id'] for x in self.r.ativas()} & {x['id'] for x in self.r.ativas(True)}, set())


if __name__ == '__main__':
    unittest.main()
