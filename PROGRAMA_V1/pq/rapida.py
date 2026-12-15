"""Diário e checkpoints para pesquisa síncrona, sem dependência do motor."""
import logging
from . import checkpoints as CP, sessoes as SS


def executar(bd, ident, instancia, alvo, agora, buscar, guardar, aula=False):
    """buscar recebe callback de snapshot; guardar confirma a sessão na transação."""
    SS.iniciar(bd, ident, instancia, alvo, agora())
    avisos = []
    gravador = CP.Gravador(bd, ident, agora)

    def andamento(parcial, forcar=False):
        if not aula:
            try:
                if forcar:
                    gravador.finalizar(parcial, avisos)
                else:
                    gravador.tentar(parcial)
            except Exception:
                CP.avisar_falha(avisos)

    try:
        res = buscar(andamento)
        if not aula:
            gravador.finalizar(res, avisos)
        pid = guardar(res, avisos, ident)
        return pid, res, avisos
    except Exception:
        try:
            SS.falhar(bd, ident)
        except Exception:
            logging.getLogger(__name__).warning('Não foi possível atualizar o diário da pesquisa rápida.')
        raise
