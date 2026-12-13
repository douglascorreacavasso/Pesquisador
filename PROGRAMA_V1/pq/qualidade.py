"""Regras puras de qualidade e orçamento do motor V4."""
import re
import unicodedata
from urllib.parse import urlsplit


def normalizar(texto):
    texto = unicodedata.normalize('NFKD', str(texto or '')).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', texto).strip()


def relevancia(texto, alvo, obrigatorios=(), excluidos=()):
    n = normalizar(texto)
    frase = ' ' + n + ' '
    palavras = set(n.split())
    def contem(termo):
        t = normalizar(termo)
        return bool(t) and (' ' + t + ' ') in frase
    if any(contem(x) for x in excluidos):
        return 0.0, 'termo excluído'
    if any(normalizar(x) and not contem(x) for x in obrigatorios):
        return 0.0, 'falta termo obrigatório'
    tokens = set(alvo)
    return (len(tokens & palavras) / len(tokens) if tokens else 0.0), ''


def limite(cfg, rel, segundos, paginas=False):
    if segundos >= cfg['max_segundos']:
        return 'teto de tempo'
    if rel['bytes_lidos'] >= cfg['max_bytes']:
        return 'teto de bytes'
    if paginas and rel.get('pedidos_paginas', 0) >= cfg['max_paginas']:
        return 'teto de páginas'
    return ''


def url_valida(url):
    if not isinstance(url, str) or not url or any(c.isspace() or ord(c) < 32 for c in url):
        return False
    try:
        p = urlsplit(url)
        return bool(p.scheme in ('http', 'https') and p.hostname and p.username is None and p.password is None and (p.port is None or 0 < p.port <= 65535) and '\\' not in url)
    except ValueError:
        return False


def chave_obra(valor):
    """Somente DOI reconhecível é identificador global; título sozinho não prova igualdade."""
    t = str(valor or '').strip().lower()
    t = re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)', '', t)
    return 'doi:' + t if re.fullmatch(r'10\.\d{4,9}/\S+', t) else ''
