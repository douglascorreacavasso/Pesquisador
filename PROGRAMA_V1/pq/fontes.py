# -*- coding: utf-8 -*-
"""Fontes do Pesquisador V4 (Claude, 02/12/2026; infraestrutura, não é aprendizado do Nerael).

Três jeitos de uma fonte existir:
  1. as 6 da V3 (parsers originais de motor_pesquisa.py, sem mudança);
  2. o catálogo novo abaixo (APIs públicas conferidas ao vivo em 02/12: algumas o robots.txt do site proíbe para programas;
     essas ficam marcadas 'robots' e só entram se o doug ligar a dispensa delas, uma por uma, na tela Fontes);
  3. fontes APRENDIDAS: o doug cola um endereço de busca com {q}, ou o programa acha um buscador num site (OpenSearch);
     o programa testa, descobre sozinho onde estão a lista, o link, o título e a descrição, e guarda esse "mapa".
Cada fonte vira candidatos {url, titulo, descricao, miniatura, licenca, pagina}.
"""
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import quote, urljoin, urlsplit

# --------------------------------------------------------------------------------------------- catálogo novo
# mapa: lista = caminho até a lista de itens; url/titulo/desc/mini = caminho dentro do item (a.b; lista pega o 1º);
# modelo = monta o link com campos do item ({id}); formato: json | atom | rss | html
CATALOGO = {
    'crossref': {'nome': 'Crossref (artigos científicos)', 'tipo': 'texto', 'formato': 'json', 'url': 'https://api.crossref.org/works?query={q}&rows=8',
                 'mapa': {'lista': 'message.items', 'url': 'URL', 'titulo': 'title', 'desc': 'container-title', 'chave': 'DOI'}, 'licenca': 'metadados CC0 (Crossref)'},
    'openalex': {'nome': 'OpenAlex (artigos e autores)', 'tipo': 'texto', 'formato': 'json', 'url': 'https://api.openalex.org/works?search={q}&per_page=8',
                 'mapa': {'lista': 'results', 'url': 'doi|id', 'titulo': 'display_name', 'desc': 'primary_location.source.display_name', 'chave': 'doi'}, 'licenca': 'metadados CC0 (OpenAlex)'},
    'hacker_news': {'nome': 'Hacker News (discussões de tecnologia)', 'tipo': 'texto', 'formato': 'json', 'url': 'https://hn.algolia.com/api/v1/search?query={q}&hitsPerPage=8',
                    'mapa': {'lista': 'hits', 'url': 'url|story_url', 'titulo': 'title|story_title', 'desc': 'author'}, 'licenca': 'ver página'},
    'stackoverflow': {'nome': 'Stack Overflow (perguntas e respostas)', 'tipo': 'texto', 'formato': 'json',
                      'url': 'https://api.stackexchange.com/2.3/search/advanced?q={q}&site=stackoverflow&pagesize=8&order=desc&sort=relevance',
                      'mapa': {'lista': 'items', 'url': 'link', 'titulo': 'title', 'desc': 'tags'}, 'licenca': 'CC BY-SA (Stack Exchange)'},
    'gdelt_noticias': {'nome': 'GDELT (notícias do mundo, 65 línguas)', 'tipo': 'texto', 'formato': 'json',
                       'url': 'https://api.gdeltproject.org/api/v2/doc/doc?query={q}&mode=artlist&format=json&maxrecords=10',
                       'mapa': {'lista': 'articles', 'url': 'url', 'titulo': 'title', 'desc': 'domain', 'mini': 'socialimage'}, 'licenca': 'ver página da notícia'},
    'commons_video': {'nome': 'Wikimedia Commons (vídeos)', 'tipo': 'video', 'formato': 'v3', 'parser_v3': 'commons',
                      'url': 'https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch=filetype:video%20{q}&gsrlimit=8&prop=imageinfo&iiprop=url|extmetadata&format=json&utf8=1'},
    'npm': {'nome': 'npm (pacotes JavaScript)', 'tipo': 'programa', 'formato': 'json', 'url': 'https://registry.npmjs.org/-/v1/search?text={q}&size=8',
            'mapa': {'lista': 'objects', 'url': 'package.links.npm', 'titulo': 'package.name', 'desc': 'package.description'}, 'licenca': 'ver pacote'},
    'gitlab': {'nome': 'GitLab (projetos)', 'tipo': 'programa', 'formato': 'json', 'url': 'https://gitlab.com/api/v4/projects?search={q}&per_page=8&order_by=star_count',
               'mapa': {'lista': '', 'url': 'web_url', 'titulo': 'name_with_namespace', 'desc': 'description', 'mini': 'avatar_url'}, 'licenca': 'ver projeto'},
    'huggingface': {'nome': 'Hugging Face (modelos de IA)', 'tipo': 'programa', 'formato': 'json', 'url': 'https://huggingface.co/api/models?search={q}&limit=8',
                    'mapa': {'lista': '', 'modelo': 'https://huggingface.co/{id}', 'titulo': 'id', 'desc': 'pipeline_tag'}, 'licenca': 'ver ficha do modelo'},
    # ---- APIs oficiais que o robots.txt do site proíbe para programas: só com a dispensa do doug (uma por uma)
    'wikipedia_en': {'nome': 'Wikipédia em inglês', 'tipo': 'texto', 'formato': 'json', 'robots': True, 'prefixo': 'https://en.wikipedia.org/w/api.php',
                     'url': 'https://en.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&format=json&utf8=1&srlimit=8',
                     'mapa': {'lista': 'query.search', 'modelo': 'https://en.wikipedia.org/wiki/{title}', 'titulo': 'title', 'desc': 'snippet'}, 'licenca': 'CC BY-SA (Wikipédia)'},
    'wikidata': {'nome': 'Wikidata (fatos estruturados)', 'tipo': 'texto', 'formato': 'json', 'robots': True, 'prefixo': 'https://www.wikidata.org/w/api.php',
                 'url': 'https://www.wikidata.org/w/api.php?action=wbsearchentities&search={q}&language=pt&format=json&limit=8',
                 'mapa': {'lista': 'search', 'url': 'concepturi', 'titulo': 'label', 'desc': 'description'}, 'licenca': 'CC0 (Wikidata)'},
    'arxiv': {'nome': 'arXiv (pré-publicações científicas)', 'tipo': 'texto', 'formato': 'atom', 'robots': True, 'prefixo': 'https://export.arxiv.org/api/',
              'url': 'https://export.arxiv.org/api/query?search_query=all:{q}&max_results=8', 'licenca': 'ver artigo'},
    'openlibrary': {'nome': 'Open Library (livros)', 'tipo': 'texto', 'formato': 'json', 'robots': True, 'prefixo': 'https://openlibrary.org/search.json',
                    'url': 'https://openlibrary.org/search.json?q={q}&limit=8',
                    'mapa': {'lista': 'docs', 'modelo': 'https://openlibrary.org{key}', 'titulo': 'title', 'desc': 'author_name'}, 'licenca': 'ver livro'},
    'duckduckgo': {'nome': 'DuckDuckGo (respostas rápidas)', 'tipo': 'texto', 'formato': 'json', 'robots': True, 'prefixo': 'https://api.duckduckgo.com/',
                   'url': 'https://api.duckduckgo.com/?q={q}&format=json&no_html=1',
                   'mapa': {'lista': 'RelatedTopics', 'url': 'FirstURL', 'titulo': 'Text', 'desc': 'Text', 'mini': 'Icon.URL'}, 'licenca': 'ver página'},
    'dailymotion': {'nome': 'Dailymotion (vídeos)', 'tipo': 'video', 'formato': 'json', 'robots': True, 'prefixo': 'https://api.dailymotion.com/',
                    'url': 'https://api.dailymotion.com/videos?search={q}&fields=id,title,url,thumbnail_360_url,duration&limit=8',
                    'mapa': {'lista': 'list', 'url': 'url', 'titulo': 'title', 'mini': 'thumbnail_360_url', 'desc': 'duration'}, 'licenca': 'ver vídeo'},
    'mercado_livre': {'nome': 'Mercado Livre (anúncios e preços)', 'tipo': 'produto', 'formato': 'json', 'robots': True, 'prefixo': 'https://api.mercadolibre.com/',
                      'url': 'https://api.mercadolibre.com/sites/MLB/search?q={q}&limit=10',
                      'mapa': {'lista': 'results', 'url': 'permalink', 'titulo': 'title', 'desc': 'price', 'mini': 'thumbnail'}, 'licenca': 'ver anúncio',
                      'aviso': 'desde 2025 a busca pública do Mercado Livre pode pedir chave; se voltar 401/403 fica registrado e não insisto'},
    # ---- com chave do próprio doug (vazia = desligada)
    'youtube': {'nome': 'YouTube (com chave da API do doug)', 'tipo': 'video', 'formato': 'json', 'chave': True, 'prefixo': 'https://www.googleapis.com/youtube/',
                'url': 'https://www.googleapis.com/youtube/v3/search?part=snippet&type=video&maxResults=8&q={q}&key={chave}',
                'mapa': {'lista': 'items', 'modelo': 'https://www.youtube.com/watch?v={id.videoId}', 'titulo': 'snippet.title', 'desc': 'snippet.channelTitle',
                         'mini': 'snippet.thumbnails.medium.url'}, 'licenca': 'ver vídeo (YouTube)'},
}

V3_NOMES = {'wikipedia_pt': 'Wikipédia em português', 'commons': 'Wikimedia Commons (imagens)', 'internet_archive_video': 'Internet Archive (vídeos)',
            'internet_archive_texto': 'Internet Archive (textos e livros)', 'openverse': 'Openverse (imagens livres)', 'github': 'GitHub (programas)'}


# --------------------------------------------------------------------------------------------- leitura por mapa
def pegar(obj, caminho):
    """caminho 'a.b|c' = tenta a.b, senão c. Lista no meio do caminho: usa o 1º item."""
    if not caminho:
        return obj
    for alt in caminho.split('|'):
        v = obj
        for parte in alt.split('.'):
            if isinstance(v, list):
                v = v[0] if v else None
            if isinstance(v, dict):
                v = v.get(parte)
            else:
                v = None
                break
        if isinstance(v, list):
            v = ', '.join(str(x) for x in v[:3]) if v and not isinstance(v[0], (dict, list)) else (v[0] if v else None)
        if v not in (None, '', []):
            return v
    return None


def _modelo(m, item):
    def troca(mt):
        v = pegar(item, mt.group(1))
        return quote(str(v).replace(' ', '_'), safe='/:') if v is not None else ''
    return re.sub(r'\{([\w.]+)\}', troca, m)


def _limpa(t):
    return re.sub(r'<[^>]+>', '', str(t or '')).replace('&quot;', '"').replace('&amp;', '&').strip()


def ler_json(dados, mapa, base=''):
    lista = pegar(dados, mapa.get('lista', '')) if mapa.get('lista') else dados
    if isinstance(lista, dict):
        lista = [lista]
    out = []
    for it in (lista or [])[:30]:
        if not isinstance(it, dict):
            continue
        if 'Topics' in it and isinstance(it['Topics'], list):      # DuckDuckGo agrupa tópicos
            out += ler_json(it['Topics'], {**mapa, 'lista': ''}, base)
            continue
        url = _modelo(mapa['modelo'], it) if mapa.get('modelo') else pegar(it, mapa.get('url', 'url'))
        if not url or not isinstance(url, str):
            continue
        url = urljoin(base, url)
        if not url.startswith(('http://', 'https://')):
            continue
        c = {'url': url, 'titulo': _limpa(pegar(it, mapa.get('titulo', 'title')))[:200], 'descricao': _limpa(pegar(it, mapa.get('desc', '')) if mapa.get('desc') else '')[:300]}
        if mapa.get('mini'):
            mi = pegar(it, mapa['mini'])
            if isinstance(mi, str) and mi.startswith('http'):
                c['miniatura'] = mi
        if mapa.get('chave'):
            ch = pegar(it, mapa['chave'])
            if ch:
                c['chave'] = str(ch).lower().replace('https://doi.org/', '')
        out.append(c)
    return out


def ler_atom_rss(corpo):
    out = []
    try:
        raiz = ET.fromstring(corpo)
    except ET.ParseError:
        return out
    ns = {'a': 'http://www.w3.org/2005/Atom'}
    for e in raiz.findall('.//a:entry', ns):
        link = e.find('a:link[@rel="alternate"]', ns)
        if link is None:
            link = e.find('a:link', ns)
        url = link.get('href') if link is not None else (e.findtext('a:id', '', ns))
        out.append({'url': url, 'titulo': ' '.join((e.findtext('a:title', '', ns)).split())[:200], 'descricao': ' '.join((e.findtext('a:summary', '', ns)).split())[:300]})
    for it in raiz.iter('item'):
        out.append({'url': (it.findtext('link') or '').strip(), 'titulo': (it.findtext('title') or '').strip()[:200], 'descricao': _limpa(it.findtext('description'))[:300]})
    return [c for c in out if c['url'].startswith('http')]


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self._a, self._txt = [], None, []
        self.opensearch = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'a' and a.get('href'):
            self._a, self._txt = a['href'], []
        if tag == 'link' and (a.get('type') or '').lower() == 'application/opensearchdescription+xml' and a.get('href'):
            self.opensearch.append(a['href'])

    def handle_data(self, d):
        if self._a is not None:
            self._txt.append(d)

    def handle_endtag(self, tag):
        if tag == 'a' and self._a is not None:
            self.links.append((self._a, ' '.join(''.join(self._txt).split())[:160]))
            self._a = None


def ler_html(corpo, base, termo):
    """página de resultados de um buscador qualquer: fica com links cujo texto tem as palavras do termo e que saem da página de busca."""
    p = _Links()
    try:
        p.feed(corpo.decode('utf-8', 'replace'))
    except Exception:
        return []
    pal = [w for w in re.findall(r'\w+', termo.lower()) if len(w) > 2]
    host = urlsplit(base).netloc
    out, vistos = [], set()
    for href, txt in p.links:
        u = urljoin(base, href)
        if not u.startswith('http') or u in vistos or len(txt) < 8:
            continue
        if pal and not any(w in txt.lower() for w in pal):
            continue
        if urlsplit(u).netloc == host and re.search(r'[?&](q|s|query|search)=', u):
            continue                                   # outra página de busca, não resultado
        vistos.add(u)
        out.append({'url': u, 'titulo': txt, 'descricao': ''})
    return out[:20]


def achar_opensearch(corpo, base):
    p = _Links()
    try:
        p.feed(corpo.decode('utf-8', 'replace'))
    except Exception:
        return []
    return [urljoin(base, h) for h in p.opensearch][:3]


def modelo_de_opensearch(xml_bytes):
    """descrição OpenSearch -> endereço de busca com {q}. Prefere resultado em JSON/RSS/Atom; senão HTML."""
    try:
        raiz = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return None, None
    melhor = None
    for u in raiz.iter():
        if u.tag.endswith('Url') and u.get('template'):
            tipo = (u.get('type') or '').lower()
            nota = 3 if 'json' in tipo and 'suggest' not in tipo else 2 if ('rss' in tipo or 'atom' in tipo) else 1 if 'html' in tipo else 0
            if 'suggestions' in tipo:
                continue
            if not melhor or nota > melhor[0]:
                melhor = (nota, u.get('template'), tipo)
    if not melhor:
        return None, None
    modelo = re.sub(r'\{searchTerms\}', '{q}', melhor[1])
    modelo = re.sub(r'\{[\w:]+\?\}', '', modelo)           # parâmetros opcionais
    nome = next((x.text for x in raiz.iter() if x.tag.endswith('ShortName')), '') or urlsplit(modelo).netloc
    return modelo, nome


# --------------------------------------------------------------------------------------------- aprender o mapa de uma API nova
CHAVES_URL = ('url', 'link', 'href', 'html_url', 'web_url', 'permalink', 'FirstURL', 'uri', 'concepturi', 'canonical_url')
CHAVES_TIT = ('title', 'titulo', 'name', 'nome', 'full_name', 'label', 'display_name', 'headline', 'Text')
CHAVES_DESC = ('description', 'descricao', 'snippet', 'summary', 'abstract', 'content', 'excerpt', 'body', 'text')
CHAVES_MINI = ('thumbnail', 'thumbnail_url', 'image', 'image_url', 'picture', 'avatar_url', 'socialimage', 'thumb')


def _listas(obj, caminho='', prof=0):
    """todas as listas de objetos dentro do JSON, com o caminho até elas."""
    if prof > 4:
        return
    if isinstance(obj, list) and obj and isinstance(obj[0], dict):
        yield caminho, obj
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _listas(v, f'{caminho}.{k}' if caminho else k, prof + 1)


def _campos(item, prefixo='', prof=0):
    if prof > 2 or not isinstance(item, dict):
        return
    for k, v in item.items():
        c = f'{prefixo}.{k}' if prefixo else k
        if isinstance(v, dict):
            yield from _campos(v, c, prof + 1)
        else:
            yield c, k, v


def aprender_mapa(dados):
    """olha a resposta e descobre: qual lista tem os resultados, e em cada item onde estão link, título, descrição e miniatura.
    Devolve (mapa, explicação) ou (None, motivo)."""
    melhor = None
    for cam, lista in _listas(dados):
        amostra = lista[:5]
        pont = {}
        for it in amostra:
            for c, k, v in _campos(it):
                if isinstance(v, str) and re.match(r'https?://', v):
                    peso = 3 if k in CHAVES_URL else (2 if k.lower() in CHAVES_MINI or re.search(r'\.(jpe?g|png|webp|gif)(\?|$)', v, re.I) else 1)
                    tipo = 'mini' if peso == 2 else 'url'
                    pont[(tipo, c)] = pont.get((tipo, c), 0) + peso
                elif isinstance(v, str) and 3 < len(v) < 300:
                    if k in CHAVES_TIT or k.lower() in CHAVES_TIT:
                        pont[('titulo', c)] = pont.get(('titulo', c), 0) + 3
                    elif k.lower() in CHAVES_DESC or len(v) > 60:
                        pont[('desc', c)] = pont.get(('desc', c), 0) + (2 if k.lower() in CHAVES_DESC else 1)
                    else:
                        pont[('titulo', c)] = pont.get(('titulo', c), 0) + 0.2
        escolha = {}
        for tipo in ('url', 'titulo', 'desc', 'mini'):
            cands = sorted(((v, c) for (t, c), v in pont.items() if t == tipo), reverse=True)
            if cands:
                escolha[tipo] = cands[0][1]
        if 'url' not in escolha:
            continue
        nota = len(lista) + 3 * len(escolha)
        if not melhor or nota > melhor[0]:
            melhor = (nota, cam, escolha, len(lista))
    if not melhor:
        return None, 'não achei nenhuma lista de resultados com links dentro da resposta'
    _, cam, esc, n = melhor
    mapa = {'lista': cam, **esc}
    exp = (f'achei {n} resultados em "{cam or "(raiz)"}"; link em "{esc["url"]}"' + (f', título em "{esc["titulo"]}"' if 'titulo' in esc else '')
           + (f', descrição em "{esc["desc"]}"' if 'desc' in esc else '') + (f', miniatura em "{esc["mini"]}"' if 'mini' in esc else ''))
    return mapa, exp


def ler_resposta(fonte, corpo, base, termo):
    """corpo cru -> candidatos, usando o formato da fonte."""
    fmt = fonte.get('formato', 'json')
    if fmt == 'json':
        return ler_json(json.loads(corpo.decode('utf-8', 'replace')), fonte['mapa'], base)
    if fmt in ('atom', 'rss'):
        return ler_atom_rss(corpo)
    if fmt == 'html':
        return ler_html(corpo, base, termo)
    raise ValueError('formato desconhecido: ' + fmt)


def detectar_formato(corpo, content_type=''):
    ct = (content_type or '').lower()
    ini = corpo[:200].lstrip()
    if 'json' in ct or ini[:1] in (b'{', b'['):
        return 'json'
    if b'<feed' in corpo[:600] or 'atom' in ct:
        return 'atom'
    if b'<rss' in corpo[:600] or 'rss' in ct:
        return 'rss'
    return 'html'
