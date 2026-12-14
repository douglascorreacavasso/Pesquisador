# -*- coding: utf-8 -*-
"""Motor V4 do Pesquisador (Claude, 02/12/2026; infraestrutura, não é aprendizado do Nerael).

Acrescenta ao motor V3 (que continua intacto em V3_AMPLIACAO\\motor_pesquisa.py):
  * muito mais fontes (fontes.py: catálogo novo + fontes aprendidas), cada uma lida pelo seu "mapa";
  * andamento ao vivo (callback) e botão de parar;
  * duplicidade em 3 níveis: mesmo texto (V3, trechos de 3 palavras), mesmo endereço conservador (esquema, host, porta, caminho, consulta e fragmento)
    e mesma obra (DOI confirmado); ao juntar, guarda TODAS as fontes;
  * aprendizado: domínios que já deram achados bons sobem na fila; páginas que anunciam buscador próprio (OpenSearch) viram
    sugestão de fonte nova;
  * leitura de página sem lxml (biblioteca padrão), porque a venv dos programas não tem lxml.
Toda leitura de rede continua passando por camada_busca.Buscador (robots, taxa, sem login, rotas, .onion só se ligado).
"""
import json
import os
import re
import sys
import time
from html.parser import HTMLParser
from urllib.parse import quote, urldefrag, urljoin, urlsplit, urlunsplit, parse_qsl, urlencode

AQUI = os.path.dirname(os.path.abspath(__file__))
V3 = os.path.abspath(os.path.join(AQUI, '..', '..', 'V3_AMPLIACAO'))
if V3 not in sys.path:
    sys.path.insert(0, V3)
import motor_pesquisa as mp  # noqa: E402
from . import fontes as FT  # noqa: E402
from .qualidade import relevancia, limite, url_valida, chave_obra
from .procedencia import chave_url, preservar
from .midias import complementar
from .evidencias import registrar as registrar_leitura

norm, tokens = mp.norm, mp.tokens
RASTREIO = re.compile(r'^(utm_|fbclid|gclid|ref$|ref_src|igshid|mc_|si$)')


def url_norm(u):
    """mesmo endereço escrito de jeitos diferentes vira uma chave só."""
    try:
        u = urldefrag(u)[0]
        p = urlsplit(u)
        host = (p.hostname or '').lower()
        if host.startswith('www.'):
            host = host[4:]
        if host.startswith('m.') and host.count('.') >= 2:
            host = host[2:]
        cam = re.sub(r'/(amp|index\.html?)$', '', p.path or '').rstrip('/')
        q = urlencode(sorted((k, v) for k, v in parse_qsl(p.query) if not RASTREIO.match(k)))
        return urlunsplit(('', host, cam, q, ''))[2:]
    except Exception:
        return u


class _Extrator(HTMLParser):
    """leitura de página só com a biblioteca padrão: título, texto dos parágrafos, links, imagens, vídeos e buscador OpenSearch."""
    PULA = {'script', 'style', 'noscript', 'nav', 'header', 'footer', 'aside', 'form', 'iframe', 'svg'}
    BLOCO = {'p', 'li', 'h1', 'h2', 'h3', 'td', 'blockquote', 'figcaption'}

    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base = base
        self.r = {'titulo': '', 'texto': '', 'links': [], 'imagens': [], 'videos': [], 'opensearch': [], 'descricao': ''}
        self._pula, self._bloco, self._txt, self._blocos = 0, 0, [], []
        self._a, self._atxt, self._tit = None, [], False

    def _abs(self, u):
        if not u:
            return None
        try:
            u = urldefrag(urljoin(self.base, u.strip()))[0]
            return u if url_valida(u) else None
        except (ValueError, TypeError, AttributeError):
            return None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title':
            self._tit = True
        if tag == 'meta':
            pr = (a.get('property') or a.get('name') or '').lower()
            if pr == 'og:image' and self._abs(a.get('content')):
                self.r['imagens'].append((self._abs(a.get('content')), 'og:image'))
            if pr in ('description', 'og:description') and not self.r['descricao']:
                self.r['descricao'] = (a.get('content') or '')[:300]
            if pr in ('og:video', 'og:video:url') and self._abs(a.get('content')):
                self.r['videos'].append((self._abs(a.get('content')), 'og:video'))
        if tag == 'link' and (a.get('type') or '').lower() == 'application/opensearchdescription+xml' and a.get('href'):
            u = self._abs(a['href'])
            if u:
                self.r['opensearch'].append(u)
        if tag == 'video' and a.get('src') and self._abs(a['src']):
            self.r['videos'].append((self._abs(a['src']), 'vídeo embutido'))
        if tag == 'iframe' and a.get('src'):
            u = self._abs(a['src'])
            if u and re.search(r'youtube|youtu\.be|vimeo|dailymotion|player', u, re.I):
                self.r['videos'].append((u, 'vídeo embutido'))
        if tag in self.PULA:
            self._pula += 1
        if self._pula:
            return
        if tag == 'img' and a.get('src') and self._abs(a['src']):
            self.r['imagens'].append((self._abs(a['src']), (a.get('alt') or '')[:120]))
        if tag == 'a' and a.get('href'):
            self._a, self._atxt = self._abs(a['href']), []
        if tag in self.BLOCO:
            self._bloco += 1
            if self._bloco == 1:
                self._txt = []

    def handle_endtag(self, tag):
        if tag == 'title':
            self._tit = False
        if tag in self.PULA and self._pula:
            self._pula -= 1
            return
        if self._pula:
            return
        if tag == 'a' and self._a:
            txt = ' '.join(''.join(self._atxt).split())[:120]
            self.r['links'].append((self._a, txt))
            if re.search(r'\.(mp4|webm|mkv|mov)(\?|$)', self._a, re.I):
                self.r['videos'].append((self._a, txt))
            self._a = None
        if tag in self.BLOCO and self._bloco:
            self._bloco -= 1
            if self._bloco == 0:
                t = ' '.join(''.join(self._txt).split())
                if len(t) >= 40:
                    self._blocos.append(t)

    def handle_data(self, d):
        if self._tit:
            self.r['titulo'] = (self.r['titulo'] + d).strip()[:200]
        if self._pula:
            return
        if self._a is not None:
            self._atxt.append(d)
        if self._bloco:
            self._txt.append(d)


def extrair(corpo, base, content_type=''):
    texto = re.sub(r'^\s*<\?xml[^>]*\?>', '', mp.decodificar(corpo, content_type))
    e = _Extrator(base)
    try:
        e.feed(texto)
        e.close()
    except Exception:
        pass
    e.r['texto'] = '\n'.join(e._blocos)
    r = e.r
    if mp.lxml is not None:
        try:
            rico = mp.extrair(corpo, base, content_type)
            for campo in ('titulo', 'texto'):
                if rico.get(campo):
                    r[campo] = rico[campo]
            r['links'] = list(dict.fromkeys(r['links'] + rico.get('links', [])))
        except (ValueError, TypeError, AttributeError):
            pass
    r['links'] = [(u, rotulo) for u, rotulo in r['links'] if url_valida(u)]
    try:
        return complementar(r, texto, base)
    except (ValueError, TypeError, AttributeError):
        return r


class Cancelado(Exception):
    pass


class Motor4(mp.Motor):
    """config extra: 'catalogo' (dict nome->fonte, já com aprendidas), 'dominios_bons' (dict host->nota 0..1), 'chaves' (nome->chave de API)."""

    def __init__(self, buscador, config=None, andamento=None):
        super().__init__(buscador, config)
        self.andamento = andamento or (lambda ev: None)
        self.parar = False

    def _ev(self, **k):
        try:
            self.andamento(k)
        except Exception:
            pass
        if self.parar:
            raise Cancelado()

    def _relevancia(self, texto, alvo_tok, obrig, excl):
        return relevancia(texto, alvo_tok, obrig, excl)

    def _fontes(self):
        todas = {}
        for k, f in mp.FONTES_CONHECIDAS.items():
            todas[k] = {**f, 'formato': 'v3', 'parser_v3': f['parser'], 'nome': FT.V3_NOMES.get(k, k)}
        todas.update(FT.CATALOGO)
        todas.update(self.cfg.get('catalogo') or {})
        return todas

    def pesquisar(self, alvo, quero=('texto',), obrigatorios=(), excluidos=(), sementes_extras=()):
        try:
            return self._pesquisar(alvo, quero, obrigatorios, excluidos, sementes_extras)
        except Cancelado:
            r = getattr(self, '_parcial', None) or {'alvo': alvo, 'achados': [], 'relatorio': {}}
            r['relatorio']['parou_por'] = 'parado pelo doug'
            r['decisao'] = 'parado'
            return r

    _DECOR = re.compile(r'(^|[/_.\-])(logo|logos|favicon|sprite|icon|icons|avatar|badge|og[-_]?image|opengraph|social[-_]?card|placeholder)([/_.\-]|$)'
                        r'|[-_]og\.(png|jpe?g|webp)|githubassets\.com|/static/(browse|images)/|gravatar\.com|/assets/(img|images)/(logo|brand)', re.I)

    @classmethod
    def _imagem_decorativa(cls, u):
        """06/12/2026 (achado na pesquisa de bolsa): o logotipo do arXiv, do Zenodo e o cartão do GitHub entravam como 'imagem' do assunto."""
        return bool(cls._DECOR.search(urlsplit(u).path + ('?' + urlsplit(u).query if urlsplit(u).netloc.endswith('githubassets.com') else '')) or cls._DECOR.search(u))

    def _limiar_texto(self, alvo_tok):
        """06/12/2026: com 4+ palavras fortes, 2 de 4 ('inteligência artificial') deixava passar página genérica; pede 3 de 4 (75%)."""
        base = self.cfg['limiar_alvo']
        return max(base, 0.75) if len(alvo_tok) >= 4 else base

    @staticmethod
    def _consultas_relaxadas(alvo, tok_forte):
        """frases mais curtas (até 3) para fonte que exige todas as palavras: as 2 primeiras, a primeira (em geral o nome próprio) e a mais longa. Mantém a ordem do pedido."""
        vistos, saida = {alvo.lower()}, []
        pal = [p for p in alvo.split() if p.lower().strip(',.;:') in set(tok_forte)] or alvo.split()
        for cand in (' '.join(pal[:2]), pal[0] if pal else '', max(pal, key=len) if pal else ''):
            c = cand.strip()
            if c and c.lower() not in vistos:
                vistos.add(c.lower())
                saida.append(c)
        return saida

    def _pesquisar(self, alvo, quero, obrigatorios, excluidos, sementes_extras):
        t0 = time.monotonic()
        if self.b.termo_recusado(alvo):
            return {'alvo': alvo, 'decisao': 'termo_recusado', 'achados': [], 'relatorio': {}}
        cfg = self.cfg
        alvo_tok = list(dict.fromkeys(tokens(alvo)))
        tok_forte = [t for t in alvo_tok if t not in mp.GENERICAS] or alvo_tok
        fontes = self._fontes()
        bons = cfg.get('dominios_bons') or {}
        rel = {'alvo': alvo, 'rodadas': [], 'paginas_lidas': 0, 'duplicadas_juntadas': 0, 'fora_do_alvo': 0, 'bytes_lidos': 0,
               'por_decisao': {}, 'por_fonte': {}, 'parou_por': '', 'duplicados': {'texto': 0, 'endereco': 0, 'obra': 0},
               'midia_fora_do_alvo': 0, 'fontes_sugeridas': [], 'dominios': {},
               'pedidos_paginas': 0, 'pedidos_fontes': 0, 'urls_invalidas': 0}
        achados, vistos, shing = [], set(), []
        chaves = {}            # chave de duplicidade -> índice do achado
        fila = []
        q = quote(alvo, safe='')
        self._parcial = {'alvo': alvo, 'decisao': 'parado', 'achados': achados, 'relatorio': rel}

        def juntar(idx, origem, url, nivel):
            a = achados[idx]
            if origem not in a['fontes']:
                a['fontes'].append(origem)
            if url != a['url'] and url not in a.setdefault('outros_enderecos', []):
                a['outros_enderecos'].append(url)
            rel['duplicados'][nivel] += 1
            rel['duplicadas_juntadas'] += 1

        def chaves_de(c, tipo):
            ks = ['u:' + chave_url(c['url'])]
            obra = chave_obra(c.get('chave')) or chave_obra(c['url'])
            if obra:
                ks.append('o:' + tipo + ':' + obra)
            return ks

        def candidato(c, tipo, origem, filtrar=True):
            if not url_valida(c.get('url')):
                rel['urls_invalidas'] += 1
                return
            ks = chaves_de(c, tipo)
            doi = chave_obra(c.get('chave')) or chave_obra(c['url'])
            registro = dict(c, tipo=tipo, fontes=[origem], trecho=c.get('descricao') or '', doi=doi[4:] if doi else '')
            dup = next((chaves[k] for k in ks if k in chaves), None)
            if dup is not None:
                juntar(dup, origem, c['url'], 'endereco' if ks[0] in chaves else 'obra')
                preservar(achados[dup], registro)
                for k in ks:
                    chaves.setdefault(k, dup)
                return
            if filtrar and self._rel_link(' '.join(str(c.get(k) or '') for k in ('titulo', 'descricao', 'url', 'pagina')), tok_forte) < cfg['limiar_midia']:
                rel['midia_fora_do_alvo'] += 1
                return
            if tipo != 'referencia':          # referência ainda vai ser lida na rodada 1 (vira texto completo)
                vistos.add(c['url'])
            achados.append({'tipo': tipo, 'url': c['url'], 'titulo': c.get('titulo', ''), 'trecho': c.get('descricao', '') or '', 'fontes': [origem],
                            'licenca': c.get('licenca', 'desconhecida'), 'pagina': c.get('pagina'), 'miniatura': c.get('miniatura'), 'relevancia': None,
                            'acesso': time.strftime('%Y-%m-%d %H:%M:%S'), 'baixado': False, 'dominio': (urlsplit(c['url']).hostname or ''),
                            'nota': 'só link e metadados; baixar passa pela quarentena item por item'})
            if doi:
                achados[-1]['doi'] = doi[4:]
            for k in ks:
                chaves[k] = len(achados) - 1
            self._ev(fase='achado', tipo=tipo, titulo=c.get('titulo', '')[:90], fonte=origem, total=len(achados))

        # ---- rodada 0: fontes principais
        escolhidas = [n for n in cfg['fontes'] if n in fontes]
        n0 = 0
        for i, nome in enumerate(escolhidas):
            rel['parou_por'] = limite(cfg, rel, time.monotonic() - t0)
            if rel['parou_por']:
                break
            f = fontes[nome]
            tipo = f['tipo']
            if tipo not in quero and not (tipo == 'produto' and 'texto' in quero):
                rel['por_fonte'][nome] = {'decisao': 'tipo_nao_pedido', 'bytes': 0}
                continue
            if f.get('chave'):
                ch = (cfg.get('chaves') or {}).get(nome)
                if not ch:
                    rel['por_fonte'][nome] = {'decisao': 'sem_chave', 'bytes': 0, 'detalhe': 'falta a chave da API (tela Fontes)'}
                    continue
                url = f['url'].replace('{q}', q).replace('{chave}', quote(ch))
            else:
                url = f['url'].replace('{q}', q)
            self._ev(fase='fonte', fonte=nome, nome=f.get('nome', nome), i=i + 1, de=len(escolhidas))
            rel['pedidos_fontes'] += 1
            reg = self.b.buscar_pagina(url)
            info = {'decisao': reg['decisao'], 'bytes': reg['bytes'], 'segundos': reg.get('segundos'), 'detalhe': str(reg.get('detalhe') or '')[:160]}
            rel['por_fonte'][nome] = info
            rel['bytes_lidos'] += reg['bytes']
            if reg['decisao'] not in ('lido', 'lido_truncado'):
                self._ev(fase='fonte_fim', fonte=nome, decisao=reg['decisao'], candidatos=0)
                continue
            try:
                if f['formato'] == 'v3':
                    cands = mp.PARSERS[f['parser_v3']](json.loads(reg['corpo'].decode('utf-8', 'replace')))
                else:
                    cands = FT.ler_resposta(f, reg['corpo'], reg['url_final'], alvo)
            except Exception as e:
                info['erro'] = 'resposta fora do formato esperado: ' + str(e)[:80]
                self._ev(fase='fonte_fim', fonte=nome, decisao='formato_inesperado', candidatos=0)
                continue
            if not cands and len(tok_forte) > 2 and f['formato'] != 'v3':
                # 06/12/2026 (achado na pesquisa de bolsa): Hugging Face, GitLab, Stack Overflow e npm exigem TODAS as palavras;
                # a frase inteira voltava vazia ('FinGPT financial large language model' = 0, 'FinGPT' = 20). Tenta com menos palavras.
                for termo in self._consultas_relaxadas(alvo, tok_forte):
                    rel['parou_por'] = limite(cfg, rel, time.monotonic() - t0)
                    if rel['parou_por']:
                        break
                    url2 = f['url'].replace('{q}', quote(termo, safe=''))
                    if f.get('chave'):
                        url2 = url2.replace('{chave}', quote((cfg.get('chaves') or {}).get(nome, '')))
                    rel['pedidos_fontes'] += 1
                    reg2 = self.b.buscar_pagina(url2)
                    rel['bytes_lidos'] += reg2['bytes']
                    if reg2['decisao'] not in ('lido', 'lido_truncado'):
                        continue
                    try:
                        cands = FT.ler_resposta(f, reg2['corpo'], reg2['url_final'], alvo)
                    except Exception:
                        cands = []
                    if cands:
                        info['relaxada'] = termo
                        break
            info['candidatos'] = len(cands)
            self._ev(fase='fonte_fim', fonte=nome, decisao=reg['decisao'], candidatos=len(cands))
            for c in cands:
                if not isinstance(c, dict) or not url_valida(c.get('url')):
                    rel['urls_invalidas'] += 1
                    continue
                c.setdefault('licenca', f.get('licenca', 'ver página'))
                n0 += 1
                if tipo in ('imagem', 'video', 'programa', 'produto'):
                    candidato(c, tipo, nome, filtrar=f.get('filtrar', f.get('parser_v3') != 'searxng'))
                else:
                    if c.get('descricao') and f['formato'] != 'v3' and self._rel_link(c.get('titulo', '') + ' ' + c['descricao'], tok_forte) >= cfg['limiar_alvo']:
                        candidato(c, 'referencia', nome)        # metadado de artigo/livro/discussão: já serve como achado
                    fila.append((c['url'], c.get('titulo', ''), 0, nome))
        for u in reversed(list(sementes_extras)):
            fila.insert(0, (u, '', 0, 'semente'))
        rel['rodadas'].append({'rodada': 0, 'candidatos': n0, 'novos_achados': len(achados)})

        # ---- rodadas de profundidade
        for rodada in range(1, cfg['rodadas'] + 1):
            if rel['parou_por']:
                break
            novos, proxima, lidas_nesta = 0, [], 0
            self._ev(fase='rodada', rodada=rodada, fila=len(fila))
            while fila:
                rel['parou_por'] = limite(cfg, rel, time.monotonic() - t0, paginas=True)
                if rel['parou_por']:
                    break
                url, titulo, prof, origem = fila.pop(0)
                if not url_valida(url):
                    rel['urls_invalidas'] += 1
                    continue
                ja = chaves.get('u:' + chave_url(url))
                if url in vistos or (ja is not None and achados[ja]['tipo'] == 'texto'):
                    continue
                vistos.add(url)
                self._ev(fase='lendo', url=url[:140], rodada=rodada, lidas=rel['paginas_lidas'], teto=cfg['max_paginas'])
                rel['pedidos_paginas'] += 1
                reg = self.b.buscar_pagina(url)
                rel['por_decisao'][reg['decisao']] = rel['por_decisao'].get(reg['decisao'], 0) + 1
                rel['bytes_lidos'] += reg['bytes']
                lidas_nesta += 1
                host = urlsplit(url).hostname or ''
                dom = rel['dominios'].setdefault(host, {'lidas': 0, 'no_alvo': 0})
                if reg['decisao'] not in ('lido', 'lido_truncado', 'lido_pagina_de_login'):
                    continue
                rel['paginas_lidas'] += 1
                dom['lidas'] += 1
                pg = extrair(reg['corpo'], reg['url_final'], reg.get('content_type', ''))
                for osd in pg.get('opensearch') or []:
                    if osd and osd not in rel['fontes_sugeridas']:
                        rel['fontes_sugeridas'].append(osd)
                pont, motivo = self._relevancia(pg['titulo'] + ' ' + pg['texto'], alvo_tok, obrigatorios, excluidos)
                if pont < self._limiar_texto(alvo_tok):
                    rel['fora_do_alvo'] += 1
                    continue
                tit_set = set(norm(pg['titulo']).split())
                foco = 'titulo' if any(t in tit_set for t in alvo_tok) else 'mencao'
                if foco == 'mencao':
                    ph = sum(1 for par in pg['texto'].split('\n') if sum(1 for t in alvo_tok if t in norm(par).split()) >= max(1, len(alvo_tok) // 2))
                    if ph < 2:
                        rel['fora_do_alvo'] += 1
                        continue
                texto_norm = norm(pg['texto'])
                sh = mp._shingles(texto_norm) if len(texto_norm.split()) >= 3 else set()
                dup = next((i for s, i in shing if sh and mp._jaccard(s, sh) >= cfg['limiar_duplicado']), None)
                dom['no_alvo'] += 1
                if dup is not None:
                    juntar(dup, url, url, 'texto')
                    registrar_leitura(achados[dup], url, origem, reg)
                    continue
                ref = chaves.get('u:' + chave_url(url))
                trecho = self._trecho(pg['texto'], alvo_tok)
                novo = {'tipo': 'texto', 'url': url, 'titulo': pg['titulo'], 'trecho': trecho, 'fontes': [url], 'licenca': 'ver página',
                        'relevancia': round(pont, 2), 'foco': foco, 'acesso': reg['quando'], 'sha256': reg['sha256'], 'rodada': rodada,
                        'classe': reg['classe'], 'rota': reg.get('rota'), 'dominio': host, 'descricao_site': pg.get('descricao', ''),
                        'miniatura': next((u for u, alt in pg['imagens'] if alt == 'og:image'), None), 'origem': origem}
                registrar_leitura(novo, url, origem, reg)
                if ref is not None and achados[ref]['tipo'] == 'referencia':       # a referência vira o texto completo
                    preservar(novo, achados[ref])
                    achados[ref] = novo
                    idx = ref
                else:
                    achados.append(novo)
                    idx = len(achados) - 1
                chaves['u:' + chave_url(url)] = idx
                shing.append((sh, idx))
                novos += 1
                self._ev(fase='achado', tipo='texto', titulo=pg['titulo'][:90], fonte=host, total=len(achados))
                for (u, alt) in pg['imagens']:
                    if not url_valida(u):
                        rel['urls_invalidas'] += 1
                        continue
                    if self._imagem_decorativa(u):
                        rel['midia_fora_do_alvo'] += 1          # logotipo/ícone/cartão de compartilhamento do site, não é foto do assunto
                        continue
                    if self._rel_link(u + ' ' + alt, alvo_tok) > 0 or alt == 'og:image':
                        candidato({'url': u, 'titulo': alt if alt != 'og:image' else pg['titulo'], 'pagina': url}, 'imagem', url, filtrar=False)
                for (u, alt) in pg['videos']:
                    candidato({'url': u, 'titulo': alt if alt not in ('vídeo embutido', 'og:video') else pg['titulo'], 'pagina': url}, 'video', url, filtrar=False)
                for (u, anc) in pg['links']:
                    if not url_valida(u):
                        rel['urls_invalidas'] += 1
                        continue
                    if u not in vistos and self._rel_link(u + ' ' + anc, alvo_tok) >= 0.34:
                        h = urlsplit(u).hostname or ''
                        bonus = (0.2 if h == host else 0) + 0.3 * bons.get(h, 0)        # domínio que já foi bom em outras pesquisas sobe
                        proxima.append((self._rel_link(u + ' ' + anc, alvo_tok) + bonus, u, anc, prof + 1, url))
            proxima.sort(key=lambda x: -x[0])
            fila = [(u, anc, p, o) for (_, u, anc, p, o) in proxima[:cfg['links_por_rodada']]]
            rel['rodadas'].append({'rodada': rodada, 'paginas_lidas': lidas_nesta, 'novos_achados_texto': novos, 'links_para_a_proxima': len(fila)})
            if rel['parou_por']:
                break
            if novos == 0:
                rel['parou_por'] = 'a rodada não trouxe nada novo'
                break
            if not fila:
                rel['parou_por'] = 'sem mais links ligados ao alvo'
                break
        rel['parou_por'] = rel['parou_por'] or 'rodadas acabaram'
        ordem = {'texto': 0, 'referencia': 1, 'produto': 2, 'video': 3, 'imagem': 4, 'programa': 5}
        achados.sort(key=lambda a: (ordem.get(a['tipo'], 9), a.get('foco') != 'titulo', -(a.get('relevancia') or 0)))
        rel['segundos'] = round(time.monotonic() - t0, 2)
        rel['achados_por_tipo'] = {}
        for a in achados:
            rel['achados_por_tipo'][a['tipo']] = rel['achados_por_tipo'].get(a['tipo'], 0) + 1
        rel['camada'] = self.b.relatorio()
        self._ev(fase='fim', total=len(achados), segundos=rel['segundos'])
        return {'alvo': alvo, 'decisao': 'ok', 'achados': achados, 'relatorio': rel}
