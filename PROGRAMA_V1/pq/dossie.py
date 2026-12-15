# -*- coding: utf-8 -*-
"""Dossiê de uma pesquisa (documentação): um HTML só, que abre em qualquer navegador e imprime em PDF.
Tem: resumo em números, achados por tipo com fonte e licença, duplicados juntados, fotos dos sites (embutidas), downloads com laudo,
situação de cada fonte e as decisões de cada página. Claude, 02/12/2026."""
import html
from .dossie_seguro import link_seguro, foto_segura as _foto
from .evidencias import resumo as resumo_leituras
from .cobertura import classificar, resumir, ROTULOS

E = html.escape
NOMES = {'texto': 'Textos', 'referencia': 'Referências (artigos, livros, discussões)', 'produto': 'Produtos e anúncios', 'video': 'Vídeos', 'imagem': 'Imagens', 'programa': 'Programas'}


def _leituras(registros):
    registros = [r for r in registros if isinstance(r, dict)] if isinstance(registros, list) else []
    if not registros:
        return ''
    cont = resumo_leituras(registros)
    linhas = []
    for r in registros:
        linhas.append('<li>Pedido: ' + link_seguro(r.get('url')) +
                      '<br>Destino: ' + link_seguro(r.get('url_final')) +
                      '<br>Origem da descoberta: ' + E(str(r.get('origem') or '?')) +
                      ' · ' + E(str(r.get('quando') or '?')) +
                      ' · ' + E(str(r.get('decisao') or '?')) +
                      (' · conteúdo truncado' if r.get('truncado') else '') +
                      '<br>SHA-256 dos bytes recebidos: ' + E(str(r.get('sha256') or 'indisponível')) + '</li>')
    return (f'<details><summary>{len(registros)} leituras registradas · {cont["hosts"]} hosts finais · '
            f'{cont["hashes"]} hashes distintos</summary><p class="meta">Essas contagens não confirmam independência, '
            'veracidade ou concordância factual. Hash de resposta truncada identifica apenas os bytes recebidos.</p><ul>' +
            ''.join(linhas) + '</ul></details>')


def montar(p, downloads, dados, aula=False):
    rel = p.get('relatorio') or {}
    L = [f'''<!doctype html><html lang="pt-br"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Dossiê · {E(p["alvo"])}</title><style>
body{{font:15px/1.5 "Segoe UI",system-ui,sans-serif;background:#eef2f6;color:#1d2733;margin:0}}main{{max-width:980px;margin:0 auto;padding:28px 18px}}
h1{{margin:0 0 4px}}.sub{{color:#5b6b7c}}.cards{{display:grid;grid-template-columns:repeat(auto-fill,minmax(150px,1fr));gap:10px;margin:18px 0}}
.card{{background:#fff;border:1px solid #d6dee7;border-radius:12px;padding:12px}}.card b{{display:block;font-size:22px}}
.item{{background:#fff;border:1px solid #d6dee7;border-radius:12px;padding:12px 14px;margin:8px 0}}.item a{{color:#1f5f99;word-break:break-all}}
.meta{{color:#5b6b7c;font-size:13px}}.foto{{max-width:100%;border:1px solid #cfd8e2;border-radius:8px;margin-top:8px}}
table{{border-collapse:collapse;width:100%;background:#fff}}td,th{{border:1px solid #d6dee7;padding:6px 8px;text-align:left;font-size:13.5px}}
.aviso{{background:#fff6dd;border:1px solid #e8cf86;border-radius:10px;padding:10px 12px}}@media print{{body{{background:#fff}}}}</style></head><body><main>''']
    if aula:
        L.append('<p class="aviso"><b>DADOS FICTÍCIOS DO MODO AULA.</b> Nada aqui é real.</p>')
    L.append(f'<h1>Dossiê: {E(p["alvo"])}</h1><p class="sub">Pesquisa nº {p["id"]} · {E(p["quando"])} · feita pelo Pesquisador V4</p>')
    if p.get('estado') == 'recuperada_parcial':
        L.append('<p class="aviso"><b>CHECKPOINT PARCIAL RECUPERADO.</b> Não representa uma pesquisa concluída. Tempo, escopo e cobertura originais não registrados; novos indica a comparação com o histórico na importação.</p>')
    cards = [('Tempo', f'{rel.get("segundos", p.get("segundos", 0))} s'), ('Páginas lidas', rel.get('paginas_lidas', 0)),
             ('Achados', p.get('total', 0)), ('Novos (nunca vistos)', p.get('novos', 0)), ('Duplicados juntados', rel.get('duplicadas_juntadas', 0)),
             ('Fora do alvo', rel.get('fora_do_alvo', 0) + rel.get('midia_fora_do_alvo', 0)), ('Lido (bytes)', f'{rel.get("bytes_lidos", 0):,}'.replace(',', '.')),
             ('Parou por', rel.get('parou_por', ''))]
    if p.get('estado') == 'recuperada_parcial':
        cards = [('Achados recuperados', p.get('total', 0)), ('Novos na importação', p.get('novos', 0))]
    L.append('<div class="cards">' + ''.join(f'<div class="card"><span class="meta">{E(str(k))}</span><b>{E(str(v))}</b></div>' for k, v in cards) + '</div>')
    L.append('<h2>Cobertura documental</h2><p class="meta">Classificação dos registros disponíveis; não verifica novamente os bytes, a veracidade ou a independência das fontes.</p><ul>' +
             ''.join(f'<li>{E(ROTULOS[k])}: {v}</li>' for k, v in resumir(p.get('achados') or []).items()) + '</ul>')
    dup = rel.get('duplicados') or {}
    if dup:
        L.append(f'<p class="meta">Duplicidade: {dup.get("texto", 0)} pelo mesmo texto, {dup.get("endereco", 0)} pelo mesmo endereço, {dup.get("obra", 0)} pela mesma obra (critério da versão da pesquisa).</p>')
    por = {}
    for a in p.get('achados', []):
        por.setdefault(a['tipo'], []).append(a)
    for tipo in ('texto', 'referencia', 'produto', 'video', 'imagem', 'programa'):
        lst = por.get(tipo) or []
        if not lst:
            continue
        L.append(f'<h2>{NOMES.get(tipo, tipo)} ({len(lst)})</h2>')
        for a in lst:
            ex = a.get('extra') if isinstance(a.get('extra'), dict) else {}
            fontes = a.get('fontes') if isinstance(a.get('fontes'), list) else []
            aliases = ex.get('outros_enderecos') if isinstance(ex.get('outros_enderecos'), list) else []
            refs = ex.get('referencias_originais') if isinstance(ex.get('referencias_originais'), list) else []
            cobertura = classificar(a)
            L.append(f'<div class="item"><b>{E(a["titulo"] or a["url"])}</b><br>{link_seguro(a["url"])}'
                     f'<div class="meta">licença: {E(a.get("licenca") or "?")} · domínio: {E(a.get("dominio") or "")} · acesso: {E(ex.get("acesso", ""))}'
                     + (f' · <b>já visto em {E(a["visto_em"])}</b>' if a.get('ja_visto') else '') + '</div>'
                     + (f'<p>{E(a.get("trecho") or "")}</p>' if a.get('trecho') else '')
                     + (f'<div class="meta">{len(fontes)} fontes juntadas: ' + ', '.join(E(str(x)) for x in fontes) + '</div>' if len(fontes) > 1 else '')
                     + (f'<p class="meta">DOI: {E(str(ex["doi"]))}</p>' if ex.get('doi') else '')
                     + ('<details><summary>Endereços alternativos</summary><ul>' + ''.join('<li>' + link_seguro(u) + '</li>' for u in aliases) + '</ul></details>' if aliases else '')
                     + ('<details><summary>Referências originais</summary><ul>' + ''.join('<li>' + link_seguro(r.get('url')) + ' · ' + E(str(r.get('titulo') or '')) + ' · ' + E(str(r.get('trecho') or '')) + ' · licença dos metadados: ' + E(str(r.get('licenca') or '?')) + '</li>' for r in refs if isinstance(r, dict)) + '</ul></details>' if refs else '')
                     + '<p class="meta">' + E(ROTULOS[cobertura['estado']]) + '</p>'
                     + _leituras(ex.get('leituras') or [])
                     + _foto(a.get('foto_site'), dados) + '</div>')
    if downloads:
        L.append('<h2>Downloads (quarentena)</h2><table><tr><th>Arquivo</th><th>Tipo real</th><th>Tamanho</th><th>Risco</th><th>Antivírus</th><th>Estado</th></tr>')
        for x in downloads:
            an = x.get('analise') or {}
            L.append(f'<tr><td>{E(x["url"])}</td><td>{E(x["tipo_real"] or "")}</td><td>{x["bytes"]:,} B</td><td>{E(x["risco"] or "")}</td>'
                     f'<td>{E((an.get("antivirus") or {}).get("texto", ""))}</td><td>{E(x["estado"])}</td></tr>'.replace(',', '.'))
        L.append('</table>')
    L.append('<h2>Fontes consultadas</h2><table><tr><th>Fonte</th><th>Resultado</th><th>Candidatos</th><th>Detalhe</th></tr>')
    for k, v in (rel.get('por_fonte') or {}).items():
        L.append(f'<tr><td>{E(k)}</td><td>{E(str(v.get("decisao", "")))}</td><td>{v.get("candidatos", 0)}</td><td>{E(str(v.get("detalhe", "") or v.get("erro", "")))}</td></tr>')
    L.append('</table>')
    if rel.get('por_decisao'):
        L.append('<h2>Decisões por página</h2><p>' + ' · '.join(f'{E(k)}: {v}' for k, v in rel['por_decisao'].items()) + '</p>')
    L.append('<p class="meta">Achado de texto = trecho literal com a fonte. Nada aqui foi escrito por modelo de IA. Imagens e vídeos: só link e metadados; '
             'baixar passa pela quarentena item por item.</p></main></body></html>')
    return '\n'.join(L)
