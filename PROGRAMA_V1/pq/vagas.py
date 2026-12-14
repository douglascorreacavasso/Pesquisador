"""Admissão de pesquisas por modo, compartilhada entre interface e API rápida."""
from contextlib import contextmanager
from threading import Lock


class VagasPesquisa:
    def __init__(self):
        self._trava = Lock()
        self._ocupadas = {}

    def reservar(self, aula=False):
        modo = bool(aula)
        with self._trava:
            if modo in self._ocupadas:
                nome = 'modo aula' if modo else 'modo real'
                raise ValueError(f'Já existe uma pesquisa em andamento no {nome}.')
            token = object()
            self._ocupadas[modo] = token
            return token

    def liberar(self, token):
        with self._trava:
            for modo in (False, True):
                if self._ocupadas.get(modo) is token and token is not None:
                    del self._ocupadas[modo]
                    return

    @contextmanager
    def ocupar(self, aula=False):
        token = self.reservar(aula)
        try:
            yield
        finally:
            self.liberar(token)
