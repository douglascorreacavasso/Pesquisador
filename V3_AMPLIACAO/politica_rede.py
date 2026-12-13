"""Política de pausa por servidor e decisões conservadoras sobre robots.txt."""
import math
from datetime import timezone
from email.utils import parsedate_to_datetime


def retry_segundos(valor, agora, padrao=30):
    valor = str(valor or '').strip()
    if valor.isascii() and valor.isdigit():
        # Evita conversão de inteiros gigantes; não reduz uma pausa solicitada.
        return float('inf') if len(valor.lstrip('0')) > 12 else max(1, int(valor.lstrip('0') or '0'))
    try:
        dt = parsedate_to_datetime(valor)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return max(1, math.ceil(dt.timestamp() - agora))
    except (ValueError, TypeError, OverflowError, AttributeError):
        return padrao


class Pausas:
    def __init__(self, relogio):
        self.relogio = relogio
        self.ate = {}

    def registrar(self, host, status, cabecalhos, agora):
        valor = cabecalhos.get('retry-after')
        if status == 429 or (status == 503 and valor is not None):
            prazo = self.relogio() + retry_segundos(valor, agora)
            self.ate[host] = max(self.ate.get(host, 0), prazo)

    def restante(self, host):
        return max(0, self.ate.get(host, 0) - self.relogio())


def decisao_robots(status, truncado=False):
    if status == 200 and not truncado:
        return 'interpretar'
    if status in (404, 410):
        return 'todos'
    return 'nenhum'
