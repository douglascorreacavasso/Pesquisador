"""Registro de acompanhamento em memória; não modifica pesquisas persistidas."""
import threading
import time


class RegistroTarefas:
    def __init__(self, max_concluidas=100, validade=86400, relogio=time.monotonic):
        if max_concluidas < 1 or validade <= 0:
            raise ValueError('Limites de retenção inválidos.')
        self._itens = {}
        self._trava = threading.RLock()
        self._max = max_concluidas
        self._validade = validade
        self._relogio = relogio

    def _limpar(self):
        agora = self._relogio()
        concluidas = []
        for ident, t in self._itens.items():
            if t.get('fim') and t.get('fim_monotono') is not None:
                concluidas.append((t['fim_monotono'], ident))
        concluidas.sort(reverse=True)
        for i, (fim, ident) in enumerate(concluidas):
            if i >= self._max or agora - fim >= self._validade:
                del self._itens[ident]

    def adicionar(self, ident, tarefa):
        with self._trava:
            self._limpar()
            if ident in self._itens:
                raise ValueError('Identificador de tarefa repetido.')
            self._itens[ident] = tarefa

    def get(self, ident):
        with self._trava:
            self._limpar()
            return self._itens.get(ident)

    def descartar_nao_iniciada(self, ident, tarefa):
        with self._trava:
            if self._itens.get(ident) is tarefa:
                del self._itens[ident]

    def ativas(self, aula=False):
        """Resumo independente dos objetos internos, restrito ao modo solicitado."""
        with self._trava:
            self._limpar()
            return [{'id': ident, 'alvo': t['alvo']}
                    for ident, t in self._itens.items()
                    if not t['fim'] and t['aula'] == bool(aula)]
