"""Ciclo da pesquisa: cancelamento cooperativo e resumo consistente dos achados."""
import logging
import time


class Cancelado(Exception):
    pass


def verificar(parar):
    if parar:
        raise Cancelado()


def resumir(achados, rel, segundos):
    ordem = {'texto': 0, 'referencia': 1, 'produto': 2, 'video': 3, 'imagem': 4, 'programa': 5}
    achados.sort(key=lambda a: (ordem.get(a['tipo'], 9), a.get('foco') != 'titulo', -(a.get('relevancia') or 0)))
    rel['segundos'] = round(max(0, segundos), 2)
    rel['achados_por_tipo'] = {}
    for a in achados:
        tipo = a['tipo']
        rel['achados_por_tipo'][tipo] = rel['achados_por_tipo'].get(tipo, 0) + 1


def executar(motor, alvo, acao, ao_falhar=None):
    inicio = time.monotonic()
    motor._parcial = {'alvo': alvo, 'decisao': 'parado', 'achados': [], 'relatorio': {}}
    try:
        verificar(motor.parar)
        return acao()
    except Cancelado:
        r = motor._parcial
        rel = r['relatorio']
        rel['parou_por'] = 'parado pelo doug'
        r['decisao'] = 'parado'
        resumir(r['achados'], rel, time.monotonic() - inicio)
        try:
            rel['camada'] = motor.b.relatorio()
        except Exception as e:
            rel['camada_indisponivel'] = type(e).__name__
        return r
    except Exception:
        # O snapshot é disponibilizado antes de liberar a memória do motor.
        if ao_falhar is not None:
            try:
                ao_falhar(motor._parcial)
            except Exception:
                logging.getLogger(__name__).warning('Falha na tentativa de preservar o resultado parcial.')
        raise
    finally:
        # O resultado devolvido continua intacto; a próxima chamada não herda a sessão.
        motor._parcial = None
