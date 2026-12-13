# -*- coding: utf-8 -*-
"""Testes das 4 correções de 06/12/2026 (achadas ao pesquisar 'bolsa de valores'). Escrito pelo Claude. Uso: python teste_correcoes_06dez.py"""
import os, sys
AQUI = os.path.dirname(os.path.abspath(__file__))
for p in (os.path.join(AQUI, '..'), os.path.join(AQUI, '..', '..', 'V3_AMPLIACAO'), os.path.join(AQUI, '..', '..', '..', '_COMUM', '_NUCLEO_ROBOS')):
    sys.path.insert(0, os.path.abspath(p))
from pq.motor4 import Motor4 as M
import camada_busca as cb
ok = falhas = 0
def t(nome, cond):
    global ok, falhas
    print(('OK    ' if cond else 'FALHA ') + nome); ok += cond; falhas += (not cond)
# 1) frase longa: tenta menos palavras
r = M._consultas_relaxadas('FinGPT financial large language model', ['fingpt', 'financial', 'large', 'language', 'model'])
t('relaxa: primeira tentativa são as 2 primeiras palavras', r[0] == 'FinGPT financial')
t('relaxa: tenta só o nome próprio', 'FinGPT' in r)
t('relaxa: nunca repete a frase inteira', 'FinGPT financial large language model' not in r)
t('relaxa: no máximo 3 tentativas', len(r) <= 3)
# 2) logotipo/cartão de compartilhamento não é foto do assunto
for u in ['https://arxiv.org/static/browse/0.3.4/images/arxiv-logo-fb.png', 'https://zenodo.org/static/images/zenodo-og.png', 'https://opengraph.githubassets.com/abc/x/y', 'https://site.com/logo.png', 'https://site.com/favicon.ico']:
    t('decorativa: ' + u[:60], M._imagem_decorativa(u))
for u in ['https://upload.wikimedia.org/wikipedia/commons/4/45/TwitterSocialSentiment.png', 'https://site.com/fotos/candlestick-chart.jpg', 'https://site.com/catalogo/blog-post.jpg']:
    t('NÃO decorativa: ' + u[:60], not M._imagem_decorativa(u))
# 3) limiar de relevância
class F(M):
    def __init__(self): self.cfg = {'limiar_alvo': 0.5}
f = F()
t('limiar: 3 palavras continua 0,5', f._limiar_texto(['a', 'b', 'c']) == 0.5)
t('limiar: 4 palavras sobe para 0,75', f._limiar_texto(['a', 'b', 'c', 'd']) == 0.75)
# 4) GDELT pede 1 pedido a cada 5 s
t('gdelt: intervalo por host de 5,5 s na configuração padrão', cb.CONFIG_PADRAO['intervalos_host']['api.gdeltproject.org'] >= 5)
class Fake(cb.Buscador if hasattr(cb, 'Buscador') else object): pass
print(f'\nRESULTADO: {ok} de {ok + falhas} testes passaram, {falhas} falharam')
sys.exit(1 if falhas else 0)
