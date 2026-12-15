"""Cobertura documental dos achados; não mede veracidade ou independência."""
import re
from urllib.parse import urlsplit

ROTULOS = {
    'completa': 'Leitura integral registrada com hash',
    'truncada': 'Leitura truncada registrada com hash',
    'sem_hash': 'Leitura direta sem corpo verificável',
    'sem_leitura': 'Sem leitura direta registrada',
}


def _url_valida(url):
    if not isinstance(url, str) or not url or any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in url) or '\\' in url:
        return False
    try:
        p = urlsplit(url)
        return bool(p.scheme in ('http', 'https') and p.hostname and p.username is None
                    and p.password is None and (p.port is None or p.port > 0))
    except ValueError:
        return False


def classificar(achado):
    extra = achado.get('extra')
    leituras = extra.get('leituras') if isinstance(extra, dict) else None
    registros = leituras if isinstance(leituras, list) else []
    diretas = relacionadas = completas = truncadas = 0
    url = achado.get('url')
    for r in registros:
        if not isinstance(r, dict) or not _url_valida(r.get('url')):
            continue
        if r['url'] != url:
            relacionadas += 1
            continue
        diretas += 1
        digest = r.get('sha256')
        if not _url_valida(r.get('url_final')) or not isinstance(digest, str) or not re.fullmatch('[0-9a-fA-F]{64}', digest):
            continue
        if r.get('decisao') == 'lido' and r.get('truncado') is False:
            completas += 1
        elif r.get('decisao') == 'lido_truncado' and r.get('truncado') is True:
            truncadas += 1
    estado = ('completa' if completas else 'truncada' if truncadas else
              'sem_hash' if diretas else 'sem_leitura')
    return {'estado': estado, 'diretas': diretas, 'relacionadas': relacionadas,
            'completas': completas, 'truncadas': truncadas}


def resumir(achados):
    totais = dict.fromkeys(ROTULOS, 0)
    for a in achados:
        if isinstance(a, dict):
            totais[classificar(a)['estado']] += 1
    return totais
