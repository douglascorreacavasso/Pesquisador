# -*- coding: utf-8 -*-
"""Configuração do doug para o Pesquisador (única fonte; a camada continua com padrões seguros).
30/11/2026: o doug respondeu "Autorizado" às duas perguntas de 22/11 (tor.exe oficial na pasta e dispensa do robots.txt das APIs oficiais).
Lido assim: SÓ essas duas coisas. Proxy próprio e rede local NÃO foram respondidos: continuam vazios."""
import os

AQUI = os.path.dirname(os.path.abspath(__file__))

CONFIG_DOUG = {
    # robots.txt dispensado SÓ nestes endereços de API oficial (feitos para programas); User-Agent honesto e limite de taxa continuam valendo
    'robots_dispensado': ['https://pt.wikipedia.org/w/api.php', 'https://commons.wikimedia.org/w/api.php', 'https://api.openverse.org/'],
    'rotas': {},                 # proxies do doug: ainda não informados
    'lan_lista_branca': [],      # rede local: ainda não informada
    'onion_ligado': True,        # LIGADO em 01/12/2026 pelo doug ("pode ligar e manda ver"); desliga trocando para False
    'web_pelo_tor': False,
}

TOR_EXE = os.path.join(AQUI, 'tor_bundle', 'tor', 'tor.exe')


def novo_tor(regiao_saida=None):
    from tor_embutido import TorEmbutido
    return TorEmbutido(TOR_EXE, os.path.join(AQUI, 'tor_dados'), porta=9250, regiao_saida=regiao_saida)
