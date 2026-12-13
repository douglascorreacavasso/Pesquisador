# -*- coding: utf-8 -*-
"""Pesquisador V3 - motor de pesquisa em PROFUNDIDADE (22/11/2026, Claude, infraestrutura; não é aprendizado do Nerael).

Fluxo pedido pelo doug: "sai procurando nos principais e depois vai fundo, cada vez mais fundo, trazendo os dados de acordo com a pesquisa".
  Rodada 0  fontes principais (APIs/buscadores configurados) -> candidatos (texto, imagem, vídeo, programa)
  Rodada 1+ lê as páginas candidatas, tira só o texto principal, confere se é do alvo; das páginas do alvo tira links, imagens e vídeos
            e aprofunda pelos links mais ligados ao alvo
  Para quando: rodadas acabaram, uma rodada não trouxe nada novo, ou bateu o teto de páginas, bytes ou tempo.
Toda leitura passa por camada_busca.Buscador (robots, taxa, sem login, rotas, lista branca, .onion só se ligado).
Foto e vídeo: só LINK + metadados (título, fonte, data de acesso); baixar é item por item pela quarentena, não aqui.
Achado = trecho literal com fonte e data; nada é gerado por modelo. Duplicados: texto normalizado + similaridade por trechos de 3 palavras
(Jaccard); ao juntar, guarda todas as fontes. Só biblioteca padrão + lxml (já no .venv).
"""
import hashlib
import json
import re
import time
import unicodedata
from urllib.parse import quote, urljoin, urldefrag, urlsplit

try:
    import lxml.html
except Exception:        # sem lxml o motor ainda funciona, só com leitura mais pobre
    lxml = None

GENERICAS = {'project', 'projeto', 'file', 'arquivo', 'image', 'imagem', 'foto', 'photo', 'video', 'logo'}   # palavras que sozinhas não provam que é do alvo
PARADAS = {'de', 'da', 'do', 'das', 'dos', 'e', 'o', 'a', 'os', 'as', 'em', 'no', 'na', 'para', 'com', 'um', 'uma', 'por', 'the', 'of', 'and'}

# Fontes principais prontas. 'url' recebe {q} já codificado. Parsers: wikipedia, commons, internet_archive, openverse, github, searxng.
# Ficam LIGADAS só as que o doug escolher (config 'fontes'); conferir termos de cada uma antes de uso pesado.
FONTES_CONHECIDAS = {
    'wikipedia_pt': {'tipo': 'texto', 'parser': 'wikipedia', 'url': 'https://pt.wikipedia.org/w/api.php?action=query&list=search&srsearch={q}&format=json&utf8=1&srlimit=8'},
    'commons': {'tipo': 'imagem', 'parser': 'commons', 'url': 'https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrnamespace=6&gsrsearch={q}&gsrlimit=8&prop=imageinfo&iiprop=url|extmetadata&format=json&utf8=1'},
    'internet_archive_video': {'tipo': 'video', 'parser': 'internet_archive', 'url': 'https://archive.org/advancedsearch.php?q={q}+AND+mediatype%3Amovies&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=licenseurl&rows=8&output=json'},
    'internet_archive_texto': {'tipo': 'texto', 'parser': 'internet_archive', 'url': 'https://archive.org/advancedsearch.php?q={q}+AND+mediatype%3Atexts&fl%5B%5D=identifier&fl%5B%5D=title&fl%5B%5D=licenseurl&rows=8&output=json'},
    'openverse': {'tipo': 'imagem', 'parser': 'openverse', 'url': 'https://api.openverse.org/v1/images/?q={q}&page_size=8'},
    'github': {'tipo': 'programa', 'parser': 'github', 'url': 'https://api.github.com/search/repositories?q={q}&per_page=8'},
}

CFG_MOTOR = {
    'limiar_midia': 0.5, 'rodadas': 3, 'max_paginas': 30, 'max_segundos': 300, 'max_bytes': 20_000_000,
    'links_por_rodada': 12, 'limiar_alvo': 0.5, 'limiar_duplicado': 0.8, 'trecho_max': 400,
    'fontes': ['wikipedia_pt'], 'fontes_extra': {},     # fontes_extra: nome -> {tipo, parser, url} (ex.: SearXNG local)
}


def norm(s):
    s = unicodedata.normalize('NFKD', s or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+', ' ', s).strip()


def tokens(s):
    return [t for t in norm(s).split() if t not in PARADAS and len(t) >= 2]


def _shingles(txt):
    p = txt.split()
    return {hash(' '.join(p[i:i + 3])) for i in range(max(0, len(p) - 2))} or {hash(txt)}


def _jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


# ----------------------------------------------------------------------------- leitura da página
def decodificar(corpo, content_type=''):
    """bytes -> texto: charset do cabeçalho, depois do <meta>, depois UTF-8, por fim cp1252 (nunca deixa a acentuação virar lixo)."""
    cands = []
    m = re.search(r'charset=([\w\-]+)', content_type or '', re.I) or re.search(rb'''<meta[^>]+charset=["']?([\w\-]+)''', corpo[:4096], re.I)
    if m:
        cands.append(m.group(1).decode() if isinstance(m.group(1), bytes) else m.group(1))
    cands += ['utf-8', 'cp1252']
    for c in cands:
        try:
            return corpo.decode(c)
        except (LookupError, UnicodeDecodeError):
            continue
    return corpo.decode('utf-8', 'replace')


def extrair(corpo, base, content_type=''):
    """Texto principal (sem menus), título, links, imagens e vídeos. Nada é executado: só se lê o HTML."""
    r = {'titulo': '', 'texto': '', 'links': [], 'imagens': [], 'videos': []}
    if not corpo or lxml is None:
        return r
    try:
        txt = re.sub(r'^\s*<\?xml[^>]*\?>', '', decodificar(corpo, content_type))
        doc = lxml.html.fromstring(txt)
    except Exception:
        return r
    t = doc.xpath('//title')
    r['titulo'] = (t[0].text_content().strip() if t else '')[:200]

    def absoluta(u):
        u = urldefrag(urljoin(base, (u or '').strip()))[0]
        return u if urlsplit(u).scheme in ('http', 'https') else None
    for a in doc.xpath('//a[@href]'):
        u = absoluta(a.get('href'))
        if u:
            r['links'].append((u, a.text_content().strip()[:120]))
            if re.search(r'\.(mp4|webm|mkv|mov)(\?|$)', u, re.I):
                r['videos'].append((u, a.text_content().strip()[:120]))
    for im in doc.xpath('//img[@src]'):
        u = absoluta(im.get('src'))
        if u:
            r['imagens'].append((u, (im.get('alt') or '')[:120]))
    for m in doc.xpath('//meta[@property="og:image"]/@content'):
        u = absoluta(m)
        if u:
            r['imagens'].append((u, 'og:image'))
    for v in doc.xpath('//video/@src | //video/source/@src | //iframe/@src'):
        u = absoluta(v)
        if u and (re.search(r'\.(mp4|webm)(\?|$)', u, re.I) or re.search(r'youtube|youtu\.be|vimeo|player', u, re.I)):
            r['videos'].append((u, 'vídeo embutido'))
    for el in doc.xpath('//script|//style|//noscript|//nav|//header|//footer|//aside|//form|//iframe'):
        el.getparent().remove(el) if el.getparent() is not None else None
    blocos = [e.text_content().strip() for e in doc.xpath('//p|//li|//h1|//h2|//h3|//td')]
    r['texto'] = '\n'.join(b for b in blocos if len(b) >= 40)
    return r


# ----------------------------------------------------------------------------- parsers das fontes principais (JSON -> candidatos)
def _p_wikipedia(d):
    return [{'url': 'https://pt.wikipedia.org/wiki/' + quote(x['title'].replace(' ', '_')), 'titulo': x['title'], 'licenca': 'CC BY-SA (Wikipédia)'}
            for x in d.get('query', {}).get('search', [])]


def _p_commons(d):
    out = []
    for p in (d.get('query', {}).get('pages') or {}).values():
        ii = (p.get('imageinfo') or [{}])[0]
        meta = ii.get('extmetadata') or {}
        if ii.get('url'):
            out.append({'url': ii['url'], 'titulo': p.get('title', ''), 'licenca': (meta.get('LicenseShortName') or {}).get('value', 'ver página do arquivo'),
                        'pagina': ii.get('descriptionurl')})
    return out


def _p_ia(d):
    return [{'url': 'https://archive.org/details/' + x['identifier'], 'titulo': x.get('title', x['identifier']), 'licenca': x.get('licenseurl') or 'não informada'}
            for x in d.get('response', {}).get('docs', []) if x.get('identifier')]


def _p_openverse(d):
    return [{'url': x.get('url'), 'titulo': x.get('title') or '', 'licenca': ('CC ' + (x.get('license') or '?').upper() + ' ' + (x.get('license_version') or '')).strip(),
             'pagina': x.get('foreign_landing_url')} for x in d.get('results', []) if x.get('url')]


def _p_github(d):
    return [{'url': x['html_url'], 'titulo': x['full_name'], 'descricao': x.get('description') or '', 'licenca': (x.get('license') or {}).get('spdx_id') or 'sem licença declarada'} for x in d.get('items', [])]


def _p_searxng(d):
    return [{'url': x.get('url'), 'titulo': x.get('title') or '', 'licenca': 'ver página', 'trecho_api': x.get('content', '')}
            for x in d.get('results', []) if x.get('url')]


PARSERS = {'wikipedia': _p_wikipedia, 'commons': _p_commons, 'internet_archive': _p_ia, 'openverse': _p_openverse, 'github': _p_github, 'searxng': _p_searxng}


class Motor:
    def __init__(self, buscador, config=None):
        self.b = buscador
        self.cfg = {**CFG_MOTOR, **(config or {})}

    # -- relevância
    def _relevancia(self, texto, alvo_tok, obrig, excl):
        n = norm(texto)
        conj = set(n.split())
        if any(norm(x) in n for x in excl):
            return 0.0, 'termo excluído'
        if not all(norm(o) in n for o in obrig):
            return 0.0, 'falta termo obrigatório'
        return (sum(1 for t in alvo_tok if t in conj) / len(alvo_tok) if alvo_tok else 0.0), ''

    def pesquisar(self, alvo, quero=('texto',), obrigatorios=(), excluidos=(), sementes_extras=()):
        t0 = time.time()
        if self.b.termo_recusado(alvo):
            return {'alvo': alvo, 'decisao': 'termo_recusado', 'achados': [], 'relatorio': {}}
        cfg = self.cfg
        alvo_tok = tokens(alvo)
        fontes = {**FONTES_CONHECIDAS, **cfg['fontes_extra']}
        rel = {'alvo': alvo, 'rodadas': [], 'paginas_lidas': 0, 'duplicadas_juntadas': 0, 'fora_do_alvo': 0, 'bytes_lidos': 0,
               'por_decisao': {}, 'por_fonte': {}, 'parou_por': ''}
        achados, vistos, shing = [], set(), []          # shing: (conjunto de trechos, índice do achado)
        fila = []                                       # candidatos de página para ler: (url, titulo, profundidade, origem, pontos)
        q = quote(alvo)

        def candidato_midia(c, tipo, origem, filtrar=False):
            if not c.get('url') or c['url'] in vistos:
                return
            if filtrar and self._rel_link(' '.join(str(c.get(k) or '') for k in ('titulo', 'descricao', 'url', 'pagina')), [t for t in alvo_tok if t not in GENERICAS] or alvo_tok) < cfg['limiar_midia']:
                rel['midia_fora_do_alvo'] = rel.get('midia_fora_do_alvo', 0) + 1     # a API trouxe, mas não tem a ver com o alvo
                return
            vistos.add(c['url'])
            achados.append({'tipo': tipo, 'url': c['url'], 'titulo': c.get('titulo', ''), 'trecho': '', 'fontes': [origem],
                            'licenca': c.get('licenca', 'desconhecida'), 'pagina': c.get('pagina'), 'relevancia': None,
                            'acesso': time.strftime('%Y-%m-%d %H:%M:%S'), 'baixado': False,
                            'nota': 'só link e metadados; baixar passa pela quarentena item por item'})

        # ---- rodada 0: fontes principais
        n0 = 0
        for nome in cfg['fontes']:
            f = fontes.get(nome)
            if not f or (f['tipo'] not in quero and not (f['tipo'] == 'texto' and 'texto' in quero)):
                continue
            reg = self.b.buscar_pagina(f['url'].replace('{q}', q))
            rel['por_fonte'][nome] = {'decisao': reg['decisao'], 'bytes': reg['bytes']}
            rel['bytes_lidos'] += reg['bytes']
            if reg['decisao'] not in ('lido', 'lido_truncado'):
                continue
            try:
                cands = PARSERS[f['parser']](json.loads(reg['corpo'].decode('utf-8', 'replace')))
            except Exception as e:
                rel['por_fonte'][nome]['erro'] = 'resposta fora do formato esperado: ' + str(e)[:80]
                continue
            rel['por_fonte'][nome]['candidatos'] = len(cands)
            for c in cands:
                n0 += 1
                if f['tipo'] in ('imagem', 'video', 'programa'):
                    candidato_midia(c, f['tipo'], nome, filtrar=f.get('filtrar', f['parser'] != 'searxng'))
                else:
                    fila.append((c['url'], c.get('titulo', ''), 0, nome))
        for u in reversed(list(sementes_extras)):       # sementes dadas pelo doug vão na FRENTE da fila
            fila.insert(0, (u, '', 0, 'semente'))
        rel['rodadas'].append({'rodada': 0, 'candidatos': n0, 'novos_achados': len(achados)})

        # ---- rodadas de profundidade
        for rodada in range(1, cfg['rodadas'] + 1):
            novos = 0
            proxima = []
            lidas_nesta = 0
            while fila:
                if rel['paginas_lidas'] >= cfg['max_paginas']:
                    rel['parou_por'] = 'teto de páginas'
                    break
                if time.time() - t0 > cfg['max_segundos']:
                    rel['parou_por'] = 'teto de tempo'
                    break
                if rel['bytes_lidos'] >= cfg['max_bytes']:
                    rel['parou_por'] = 'teto de bytes'
                    break
                url, titulo, prof, origem = fila.pop(0)
                if url in vistos:
                    continue
                vistos.add(url)
                reg = self.b.buscar_pagina(url)
                rel['por_decisao'][reg['decisao']] = rel['por_decisao'].get(reg['decisao'], 0) + 1
                rel['bytes_lidos'] += reg['bytes']
                lidas_nesta += 1
                if reg['decisao'] not in ('lido', 'lido_truncado', 'lido_pagina_de_login'):
                    continue
                rel['paginas_lidas'] += 1
                pg = extrair(reg['corpo'], reg['url_final'], reg.get('content_type', ''))
                pont, motivo = self._relevancia(pg['titulo'] + ' ' + pg['texto'], alvo_tok, obrigatorios, excluidos)
                if pont < cfg['limiar_alvo']:
                    rel['fora_do_alvo'] += 1
                    continue
                tit_set = set(norm(pg['titulo']).split())
                foco = 'titulo' if any(t in tit_set for t in alvo_tok) else 'mencao'
                if foco == 'mencao':      # só citado de passagem: precisa aparecer em pelo menos 2 parágrafos
                    ph = sum(1 for par in pg['texto'].split('\n') if sum(1 for t in alvo_tok if t in norm(par).split()) >= max(1, len(alvo_tok) // 2))
                    if ph < 2:
                        rel['fora_do_alvo'] += 1
                        continue
                norm_txt = norm(pg['texto'])
                sh = _shingles(norm_txt)
                dup = next((i for s, i in shing if _jaccard(s, sh) >= cfg['limiar_duplicado']), None)
                if dup is not None:
                    if origem not in achados[dup]['fontes'] or url != achados[dup]['url']:
                        achados[dup]['fontes'].append(url)
                    rel['duplicadas_juntadas'] += 1
                    continue
                trecho = self._trecho(pg['texto'], alvo_tok)
                achados.append({'tipo': 'texto', 'url': url, 'titulo': pg['titulo'], 'trecho': trecho, 'fontes': [url], 'licenca': 'ver página',
                                'relevancia': round(pont, 2), 'foco': foco, 'acesso': reg['quando'], 'sha256': reg['sha256'], 'rodada': rodada,
                                'classe': reg['classe'], 'rota': reg.get('rota')})
                shing.append((sh, len(achados) - 1))
                novos += 1
                for (u, alt) in pg['imagens']:
                    if self._rel_link(u + ' ' + alt, alvo_tok) > 0 or alt == 'og:image':
                        candidato_midia({'url': u, 'titulo': alt, 'pagina': url}, 'imagem', url)
                for (u, alt) in pg['videos']:
                    candidato_midia({'url': u, 'titulo': alt, 'pagina': url}, 'video', url)
                for (u, anc) in pg['links']:
                    if u not in vistos and self._rel_link(u + ' ' + anc, alvo_tok) >= 0.34:
                        proxima.append((self._rel_link(u + ' ' + anc, alvo_tok) + (0.2 if urlsplit(u).netloc == urlsplit(url).netloc else 0), u, anc, prof + 1, url))
            proxima.sort(key=lambda x: -x[0])
            fila = [(u, anc, p, o) for (_, u, anc, p, o) in proxima[:cfg['links_por_rodada']]]
            rel['rodadas'].append({'rodada': rodada, 'paginas_lidas': lidas_nesta, 'novos_achados_texto': novos, 'links_para_a_proxima': len(fila)})
            if rel['parou_por']:
                break
            if novos == 0 and rodada > 0:
                rel['parou_por'] = 'a rodada não trouxe nada novo'
                break
            if not fila:
                rel['parou_por'] = 'sem mais links ligados ao alvo'
                break
        rel['parou_por'] = rel['parou_por'] or 'rodadas acabaram'
        achados.sort(key=lambda a: (a['tipo'] != 'texto', a.get('foco') != 'titulo', -(a.get('relevancia') or 0)))
        rel['segundos'] = round(time.time() - t0, 2)
        rel['achados_por_tipo'] = {}
        for a in achados:
            rel['achados_por_tipo'][a['tipo']] = rel['achados_por_tipo'].get(a['tipo'], 0) + 1
        rel['camada'] = self.b.relatorio()
        return {'alvo': alvo, 'decisao': 'ok', 'achados': achados, 'relatorio': rel}

    @staticmethod
    def _rel_link(txt, alvo_tok):
        n = set(norm(txt).split())
        return sum(1 for t in alvo_tok if t in n) / len(alvo_tok) if alvo_tok else 0.0

    def _trecho(self, texto, alvo_tok):
        for par in texto.split('\n'):
            if sum(1 for t in alvo_tok if t in norm(par).split()) >= max(1, len(alvo_tok) // 2):
                return par[:self.cfg['trecho_max']]
        return texto[:self.cfg['trecho_max']]
