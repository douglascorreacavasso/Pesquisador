"""Estado de tarefas de pesquisa, com tempo monotônico e conclusão explícita."""
import time


def iniciar(ident, alvo, aula=False):
    return {'id': ident, 'alvo': alvo, 'eventos': [], 'avisos': [], 'fim': False,
            'erro': '', 'pesquisa_id': None, 'parar': False, 'inicio': time.monotonic(),
            'aula': bool(aula), 'decisao': 'executando'}


def segundos(t):
    fim = t.get('fim_monotono')
    return round(max(0, (time.monotonic() if fim is None else fim) - t['inicio']), 1)


def finalizar(t):
    if t['fim']:
        return
    t['fim_monotono'] = time.monotonic()
    t.pop('motor', None)
    if t['erro']:
        t['decisao'] = 'erro'
    t['fim'] = True


def consultar(t, desde=0):
    # Captura o estado de conclusão antes do cursor: se ainda em execução,
    # o cliente fará outra consulta, sem perder eventos recém-publicados.
    fim = t['fim']
    n = len(t['eventos'])
    desde = max(0, min(n, int(desde or 0)))
    return {'eventos': t['eventos'][desde:n], 'n': n, 'fim': fim,
            'erro': t['erro'], 'pesquisa_id': t['pesquisa_id'],
            'avisos': list(t['avisos']), 'segundos': segundos(t),
            'decisao': t['decisao'] if fim else 'executando'}


def pertence(t, aula=False):
    """Só permite acompanhar ou cancelar uma tarefa no modo de origem."""
    return t is not None and t['aula'] == bool(aula)
