# -*- coding: utf-8 -*-
"""Pesquisador V3: roda uma pesquisa completa (internet aberta + .onion pelo Tor embutido), do começo ao fim.
Uso: python -I pesquisar.py "alvo" [--onion URL.onion ...] [--fundo N] [--saida PASTA]
Tudo respeita camada_busca (robots, taxa, sem login, rotas). Escreve RELATORIO.md e achados.json na pasta de saída."""
import argparse, json, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import camada_busca as cb, motor_pesquisa as mp, configuracao as cf

ap = argparse.ArgumentParser()
ap.add_argument('alvo'); ap.add_argument('--onion', action='append', default=[]); ap.add_argument('--fundo', type=int, default=3)
ap.add_argument('--fontes', default='wikipedia_pt,internet_archive_texto,github,commons,openverse,internet_archive_video')
ap.add_argument('--max-paginas', type=int, default=20); ap.add_argument('--saida', default=os.path.join(AQUI, 'saidas'))
a = ap.parse_args()
quero = ('texto', 'imagem', 'video', 'programa')
cfg = dict(cf.CONFIG_DOUG)
b = cb.Buscador(cfg)
tor = None
t0 = time.time()
if cfg['onion_ligado'] and a.onion:
    tor = cf.novo_tor(); r = tor.iniciar(); print('Tor embutido:', r)
    b.tor_emb = tor if r['ok'] else None
try:
    m = mp.Motor(b, {'fontes': a.fontes.split(','), 'rodadas': a.fundo, 'max_paginas': a.max_paginas, 'max_segundos': 420})
    res = m.pesquisar(a.alvo, quero=quero, sementes_extras=a.onion)
finally:
    if tor: tor.parar()
os.makedirs(a.saida, exist_ok=True)
nome = time.strftime('%Y%m%d_%H%M%S')
json.dump({**res, 'achados': [{k: v for k, v in x.items()} for x in res['achados']]}, open(os.path.join(a.saida, f'achados_{nome}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
rel = res['relatorio']
L = [f'# Pesquisa: {a.alvo}', '', f'Tempo total {round(time.time()-t0,1)} s · páginas lidas {rel["paginas_lidas"]} · bytes lidos {rel["bytes_lidos"]} · duplicadas juntadas {rel["duplicadas_juntadas"]} · fora do alvo {rel["fora_do_alvo"]} · parou por: {rel["parou_por"]}',
     f'Achados por tipo: {rel["achados_por_tipo"]} · mídia/programa descartados por não ter a ver com o alvo: {rel.get("midia_fora_do_alvo", 0)}', f'Por fonte: {rel["por_fonte"]}', f'Decisões por página: {rel["por_decisao"]}', '']
for x in res['achados']:
    L.append(f'- [{x["tipo"]}{"/" + x["foco"] if x.get("foco") else ""}] {x.get("titulo","")[:80]} — {x["url"]} · rota {x.get("rota")} · classe {x.get("classe")} · licença {x.get("licenca")}')
    if x.get('trecho'):
        L.append(f'    > {x["trecho"][:220]}')
open(os.path.join(a.saida, f'RELATORIO_{nome}.md'), 'w', encoding='utf-8').write('\n'.join(L))
print('\n'.join(L[:8])); print('...'); print('arquivos em', a.saida)
