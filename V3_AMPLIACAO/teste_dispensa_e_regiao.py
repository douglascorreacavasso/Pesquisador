# -*- coding: utf-8 -*-
import os, sys, json
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import camada_busca as cb, motor_pesquisa as mp, configuracao as cf
out = {}
# 1. APIs dispensadas do robots (autorizado)
b = cb.Buscador({**cf.CONFIG_DOUG})
m = mp.Motor(b, {'fontes': ['wikipedia_pt', 'commons', 'openverse'], 'rodadas': 1, 'max_paginas': 2})
r = m.pesquisar('Bambu Lab A1 mini', quero=('texto', 'imagem'))
out['dispensa'] = r['relatorio']['por_fonte']
print(out['dispensa'])
# 2. Tor com região de saída
emb = cf.novo_tor('br')
x = emb.iniciar(); out['tor_regiao_br'] = x; print(x)
if x['ok']:
    bt = cb.Buscador({'web_pelo_tor': True, 'tor_portas': [1], 'respeitar_robots': False, 'timeout': 90}); bt.tor_emb = emb
    w = bt.buscar_pagina('https://check.torproject.org/api/ip', rota='tor'); out['check'] = w['corpo'].decode()[:120]; print(out['check'])
emb.parar()
json.dump(out, open(os.path.join(AQUI, 'RESULTADO_DISPENSA_REGIAO.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
