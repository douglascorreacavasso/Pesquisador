"""Registra leituras efetivas, sem inferir independência ou veracidade das fontes."""
import re
from urllib.parse import urlsplit


def registrar(achado, url, origem, resposta):
    item = {'url': url, 'url_final': resposta.get('url_final') or url,
            'origem': str(origem or ''), 'quando': resposta.get('quando') or '',
            'truncado': bool(resposta.get('truncado')),
            'decisao': resposta.get('decisao') or ''}
    digest = resposta.get('sha256')
    if isinstance(digest, str) and re.fullmatch('[0-9a-fA-F]{64}', digest):
        item['sha256'] = digest.lower()
    lista = achado.setdefault('leituras', [])
    if item not in lista:
        lista.append(item)
    return item


def resumo(leituras):
    hosts, hashes = set(), set()
    for item in leituras:
        if not isinstance(item, dict):
            continue
        try:
            host = urlsplit(item.get('url_final') or '').hostname
            if host:
                hosts.add(host.lower().rstrip('.'))
        except (ValueError, TypeError, AttributeError):
            pass
        digest = item.get('sha256')
        if isinstance(digest, str) and re.fullmatch('[0-9a-fA-F]{64}', digest):
            hashes.add(digest.lower())
    return {'hosts': len(hosts), 'hashes': len(hashes)}
