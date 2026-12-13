"""Helpers for safe offline dossier rendering."""
import base64
import html
import os
from urllib.parse import urlsplit

MAX_FOTO = 5 * 1024 * 1024
PNG = b'\x89PNG\r\n\x1a\n'


def link_seguro(url):
    texto = str(url or '')
    rotulo = html.escape(texto)
    try:
        u = urlsplit(texto)
        if (u.scheme not in ('http', 'https') or not u.hostname or
                u.username is not None or u.password is not None or
                any(c.isspace() or ord(c) < 32 or ord(c) == 127 for c in texto) or '\\' in texto):
            return rotulo
        _ = u.port
    except ValueError:
        return rotulo
    return f'<a href="{rotulo}" rel="noreferrer noopener">{rotulo}</a>'


def foto_segura(caminho_web, dados):
    if not isinstance(caminho_web, str) or not caminho_web.startswith('/fotos/'):
        return ''
    base = os.path.realpath(os.path.join(dados, 'fotos_sites'))
    try:
        c = os.path.realpath(os.path.join(base, caminho_web[len('/fotos/'):]))
        if os.path.commonpath((base, c)) != base or not os.path.isfile(c):
            return ''
        with open(c, 'rb') as f:
            conteudo = f.read(MAX_FOTO + 1)
        if len(conteudo) > MAX_FOTO or not conteudo.startswith(PNG):
            return ''
    except (OSError, ValueError):
        return ''
    return '<img class="foto" alt="foto do site" src="data:image/png;base64,' + base64.b64encode(conteudo).decode('ascii') + '">'
