# -*- coding: utf-8 -*-
"""Teste com o Tor DE VERDADE (30/11/2026): sobe o tor.exe oficial embutido, confere que a saída é uma saída Tor e tenta um .onion.
Usa a rede Tor (tráfego real, poucas requisições). Uso: python -I teste_tor_real.py"""
import json, os, sys, time
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada_busca as cb, tor_embutido as te

exe = os.path.join(AQUI, 'tor_bundle', 'tor', 'tor.exe')
emb = te.TorEmbutido(exe, os.path.join(AQUI, 'tor_dados'), porta=9250, tempo_max=240)
t0 = time.time()
r = emb.iniciar()
res = {'iniciar': r, 'segundos_ate_pronto': round(time.time() - t0, 1)}
print(res)
try:
    if r['ok']:
        b = cb.Buscador({'onion_ligado': True, 'web_pelo_tor': True, 'tor_portas': [1], 'timeout': 90, 'respeitar_robots': False})
        b.tor_emb = emb
        w = b.buscar_pagina('https://check.torproject.org/api/ip', rota='tor')
        res['web_pelo_tor'] = {k: w[k] for k in ('decisao', 'status', 'rota', 'segundos', 'detalhe')}
        res['web_pelo_tor']['corpo'] = w['corpo'][:200].decode('utf-8', 'replace')
        print(res['web_pelo_tor'])
        o = b.buscar_pagina('http://2gzyxa5ihm7nsggfxnu52rck2vv4rvmdlkiu3zzui5du4xyclen53wid.onion/')
        res['onion_torproject'] = {k: o[k] for k in ('decisao', 'status', 'classe', 'rota', 'segundos', 'detalhe', 'bytes')}
        print(res['onion_torproject'])
finally:
    emb.parar()
res['parou'] = not emb.pronto
json.dump(res, open(os.path.join(AQUI, 'RESULTADO_TOR_REAL.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
