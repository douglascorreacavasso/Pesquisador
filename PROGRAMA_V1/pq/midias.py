"""Extração complementar de metadados de mídia, sem executar HTML ou acessar rede."""
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit
import re

from .qualidade import url_valida

VIDEO = re.compile(r'\.(?:mp4|webm|mkv|mov|m4v|ogv|m3u8|mpd)$', re.I)
AUDIO = re.compile(r'\.(?:mp3|wav|ogg|oga|aac|m4a|flac)$', re.I)


class Midias(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.video = 0
        self.audio = 0
        self.r = {'imagens': [], 'videos': [], 'opensearch': [], 'descricao': ''}

    def absoluta(self, valor):
        if not isinstance(valor, str) or not valor.strip():
            return None
        try:
            u = urljoin(self.base, valor.strip())
            return u if url_valida(u) else None
        except ValueError:
            return None

    def adicionar(self, tipo, valor, rotulo):
        u = self.absoluta(valor)
        if u:
            self.r[tipo].append((u, rotulo))

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'meta':
            pr = (a.get('property') or a.get('name') or '').lower()
            if pr in ('og:image', 'og:image:url', 'og:image:secure_url', 'twitter:image'):
                self.adicionar('imagens', a.get('content'), 'og:image')
            if pr in ('og:video', 'og:video:url', 'og:video:secure_url'):
                self.adicionar('videos', a.get('content'), 'og:video')
            if pr in ('description', 'og:description') and not self.r['descricao']:
                self.r['descricao'] = (a.get('content') or '')[:300]
        if tag == 'link' and (a.get('type') or '').lower() == 'application/opensearchdescription+xml':
            u = self.absoluta(a.get('href'))
            if u and u not in self.r['opensearch']:
                self.r['opensearch'].append(u)
        if tag == 'img':
            for k in ('data-src', 'data-lazy-src', 'src'):
                self.adicionar('imagens', a.get(k), (a.get('alt') or '')[:120])
        if tag == 'video':
            self.video += 1
            self.adicionar('videos', a.get('src'), 'vídeo embutido')
        if tag == 'audio':
            self.audio += 1
        if tag in ('source', 'a'):
            u = self.absoluta(a.get('src') if tag == 'source' else a.get('href'))
            if u:
                path = urlsplit(u).path
                mime = (a.get('type') or '').lower()
                if not self.audio and not mime.startswith(('audio/', 'image/')) and not AUDIO.search(path) and (VIDEO.search(path) or mime.startswith('video/') or (tag == 'source' and self.video)):
                    self.adicionar('videos', u, 'vídeo embutido')

    def handle_endtag(self, tag):
        if tag == 'video':
            self.video = max(0, self.video - 1)
        if tag == 'audio':
            self.audio = max(0, self.audio - 1)


def complementar(resultado, texto, base):
    p = Midias(base)
    p.feed(texto)
    p.close()
    for tipo in ('imagens', 'videos'):
        itens = {}
        for u, rotulo in resultado.get(tipo, []) + p.r[tipo]:
            if not url_valida(u):
                continue
            if tipo == 'videos' and AUDIO.search(urlsplit(u).path):
                continue
            if u not in itens or (not itens[u] and rotulo):
                itens[u] = rotulo
        resultado[tipo] = list(itens.items())
    resultado['opensearch'] = list(dict.fromkeys(u for u in resultado.get('opensearch', []) + p.r['opensearch'] if url_valida(u)))[:3]
    resultado['descricao'] = resultado.get('descricao') or p.r['descricao']
    return resultado
