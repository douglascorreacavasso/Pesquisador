"""Validações puras para a camada de transporte."""
import ipaddress
import re
from urllib.parse import urlsplit, quote


def separar(url):
    if not isinstance(url, str) or not url or '\\' in url or any(ord(c) < 32 or ord(c) == 127 or c.isspace() for c in url):
        raise ValueError('endereço inválido')
    p = urlsplit(url)
    if p.scheme not in ('http', 'https') or not p.hostname or p.username is not None or p.password is not None or p.port == 0:
        raise ValueError('endereço HTTP(S) sem credenciais obrigatório')
    if '%' in p.hostname:
        raise ValueError('zona ou escape no host não permitido')
    return p


def host_ascii(host):
    host = host.lower().rstrip('.')
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    host = host.encode('idna').decode('ascii')
    if len(host) > 253 or not all(re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', x) for x in host.split('.')):
        raise ValueError('nome de site inválido')
    return host


def origem(p):
    return p.scheme, host_ascii(p.hostname), p.port or (443 if p.scheme == 'https' else 80)


def dispensa(url, prefixos):
    try:
        p = separar(url)
        for prefixo in prefixos:
            try:
                q = separar(prefixo)
                if q.query or q.fragment or origem(p) != origem(q):
                    continue
                caminho = q.path.rstrip('/')
                if not caminho or p.path == caminho or p.path.startswith(caminho + '/'):
                    return True
            except (ValueError, UnicodeError):
                continue
    except (ValueError, UnicodeError):
        pass
    return False


def alvo_http(url):
    p = separar(url)
    path = quote(p.path or '/', safe="/%:@!$&'()*+,;=-._~")
    return path + ('?' + quote(p.query, safe="/%?:@!$&'()*+,;=-._~") if p.query else '')


def ip_sensivel(valor):
    ip = ipaddress.ip_address(valor)
    ip = getattr(ip, 'ipv4_mapped', None) or ip
    return ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_multicast or ip.is_reserved
