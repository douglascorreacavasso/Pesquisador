"""Identidade conservadora de URL e preservação de referências da pesquisa."""
from urllib.parse import urlsplit, urlunsplit


def chave_url(url):
    """Não confunde serviços, portas, caminhos, parâmetros ou fragmentos distintos."""
    p = urlsplit(url)
    host = (p.hostname or '').lower()
    if ':' in host:
        host = '[' + host + ']'
    porta = p.port
    if porta is not None and porta != {'http': 80, 'https': 443}.get(p.scheme):
        host += ':' + str(porta)
    return urlunsplit((p.scheme, host, p.path or '/', p.query, p.fragment))


def unicos(*grupos):
    return list(dict.fromkeys(x for grupo in grupos for x in grupo if isinstance(x, str) and x))


def preservar(destino, anterior):
    """Mantém a origem bibliográfica ao promover referência a texto ou unir achados."""
    destino['fontes'] = unicos(destino.get('fontes') or [], anterior.get('fontes') or [])
    destino['outros_enderecos'] = [u for u in unicos(destino.get('outros_enderecos') or [], anterior.get('outros_enderecos') or [], [anterior.get('url')]) if u != destino.get('url')]
    registros = destino.setdefault('referencias_originais', [])
    for r in anterior.get('referencias_originais') or []:
        if r not in registros:
            registros.append(r)
    if anterior.get('tipo') == 'referencia':
        r = {k: anterior[k] for k in ('url', 'titulo', 'trecho', 'licenca', 'pagina', 'miniatura', 'acesso', 'doi') if anterior.get(k)}
        if r and r not in registros:
            registros.append(r)
    if not destino.get('doi') and anterior.get('doi'):
        destino['doi'] = anterior['doi']
    return destino
