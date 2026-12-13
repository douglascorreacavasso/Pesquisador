# -*- coding: utf-8 -*-
"""Dados FICTÍCIOS do modo aula do Pesquisador (Claude, 02/12/2026).
Tudo aqui é inventado para ensinar; nada vai à internet. O modo aula usa um banco separado (DADOS\\aula.sqlite)."""
import base64
import random
import time

ALVO = 'garrafa térmica inox (exemplo)'


def _ach(tipo, titulo, url, trecho='', fontes=None, **k):
    return {'tipo': tipo, 'titulo': titulo, 'url': url, 'trecho': trecho, 'fontes': fontes or [url], 'licenca': k.pop('licenca', 'exemplo de aula'),
            'relevancia': k.pop('relevancia', 0.9), 'dominio': url.split('/')[2], 'acesso': time.strftime('%Y-%m-%d %H:%M:%S'), **k}


def achados(alvo):
    a = alvo or ALVO
    return [
        _ach('texto', f'{a.title()} — guia de compra (EXEMPLO)', 'https://exemplo-loja.test/guia-garrafa', 'Garrafa térmica de aço inox mantém a bebida quente por até 12 horas; a tampa com rosca evita vazamento. (texto fictício de aula)',
             fontes=['https://exemplo-loja.test/guia-garrafa', 'https://espelho-exemplo.test/guia'], foco='titulo', outros_enderecos=['https://espelho-exemplo.test/guia']),
        _ach('texto', 'Como escolher garrafa térmica (EXEMPLO)', 'https://blog-exemplo.test/escolher', 'Compare a capacidade (500 ml, 750 ml, 1 L), o material e a garantia. (texto fictício de aula)', foco='titulo'),
        _ach('referencia', 'Estudo: isolamento térmico a vácuo (EXEMPLO)', 'https://artigo-exemplo.test/10.0000/vacuo', 'Revista de Exemplo, 2024', licenca='metadados de exemplo'),
        _ach('produto', 'Garrafa Térmica Inox 1 L — R$ 79,90 (EXEMPLO)', 'https://mercado-exemplo.test/anuncio/1', '79.90', miniatura='/aula/img/produto.svg'),
        _ach('produto', 'Garrafa Térmica 750 ml Tampa Rosca — R$ 54,00 (EXEMPLO)', 'https://mercado-exemplo.test/anuncio/2', '54.00', miniatura='/aula/img/produto.svg'),
        _ach('video', 'Teste de 12 horas com garrafa térmica (EXEMPLO)', 'https://videos-exemplo.test/v/123', 'duração 4:12', miniatura='/aula/img/video.svg'),
        _ach('video', 'Unboxing garrafa inox (EXEMPLO)', 'https://videos-exemplo.test/v/456', 'duração 2:40', miniatura='/aula/img/video.svg'),
        _ach('imagem', 'Foto da garrafa em fundo branco (EXEMPLO)', 'https://imagens-exemplo.test/garrafa.png', '', miniatura='/aula/img/produto.svg', licenca='CC BY (exemplo)'),
        _ach('imagem', 'Garrafa ao ar livre (EXEMPLO)', 'https://imagens-exemplo.test/garrafa2.png', '', miniatura='/aula/img/produto.svg', licenca='CC0 (exemplo)'),
        _ach('programa', 'calculadora-termica (EXEMPLO)', 'https://codigo-exemplo.test/calculadora-termica', 'programinha que estima a perda de calor', licenca='MIT (exemplo)'),
    ]


def pesquisar(alvo, andamento, parar):
    fontes = ['wikipedia_pt', 'crossref', 'gdelt_noticias', 'mercado_livre', 'internet_archive_video', 'commons', 'github']
    rel = {'alvo': alvo, 'paginas_lidas': 0, 'bytes_lidos': 0, 'por_fonte': {}, 'duplicados': {'texto': 1, 'endereco': 2, 'obra': 1},
           'duplicadas_juntadas': 4, 'fora_do_alvo': 3, 'midia_fora_do_alvo': 5, 'fontes_sugeridas': ['https://blog-exemplo.test/opensearch.xml'],
           'dominios': {'exemplo-loja.test': {'lidas': 2, 'no_alvo': 2}, 'blog-exemplo.test': {'lidas': 3, 'no_alvo': 1}}, 'rodadas': []}
    for i, f in enumerate(fontes):
        if parar():
            break
        andamento({'fase': 'fonte', 'fonte': f, 'nome': f + ' (aula)', 'i': i + 1, 'de': len(fontes)})
        time.sleep(0.25)
        n = random.randint(3, 8)
        rel['por_fonte'][f] = {'decisao': 'lido', 'bytes': n * 900, 'candidatos': n}
        rel['bytes_lidos'] += n * 900
        andamento({'fase': 'fonte_fim', 'fonte': f, 'decisao': 'lido', 'candidatos': n})
    lista = achados(alvo)
    for k, a in enumerate(lista):
        if parar():
            break
        andamento({'fase': 'lendo', 'url': a['url'], 'rodada': 1, 'lidas': k, 'teto': len(lista)})
        time.sleep(0.15)
        andamento({'fase': 'achado', 'tipo': a['tipo'], 'titulo': a['titulo'], 'fonte': a['dominio'], 'total': k + 1})
        rel['paginas_lidas'] += 1
    rel['achados_por_tipo'] = {}
    for a in lista:
        rel['achados_por_tipo'][a['tipo']] = rel['achados_por_tipo'].get(a['tipo'], 0) + 1
    rel['parou_por'] = 'parado pelo doug' if parar() else 'rodadas acabaram (aula)'
    rel['segundos'] = 3.1
    andamento({'fase': 'fim', 'total': len(lista), 'segundos': 3.1})
    return {'alvo': alvo, 'decisao': 'ok', 'achados': lista, 'relatorio': rel}


SVG_PRODUTO = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 200 200"><rect width="200" height="200" fill="#e8eef4"/>
<rect x="78" y="40" width="44" height="130" rx="16" fill="#7a8ea6"/><rect x="84" y="26" width="32" height="20" rx="5" fill="#4a5b70"/>
<text x="100" y="192" font-size="12" text-anchor="middle" fill="#4a5b70" font-family="Segoe UI">EXEMPLO</text></svg>'''
SVG_VIDEO = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 180"><rect width="320" height="180" fill="#26323f"/>
<polygon points="140,60 140,120 190,90" fill="#dfe8f2"/><text x="160" y="165" font-size="13" text-anchor="middle" fill="#9fb2c7" font-family="Segoe UI">VÍDEO DE EXEMPLO</text></svg>'''
SVG_SITE = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 860"><rect width="1280" height="860" fill="#f3f6f9"/>
<rect width="1280" height="70" fill="#5b7288"/><rect x="60" y="120" width="520" height="40" fill="#c9d5e1"/><rect x="60" y="190" width="760" height="16" fill="#dde5ed"/>
<rect x="60" y="220" width="700" height="16" fill="#dde5ed"/><rect x="900" y="120" width="300" height="400" rx="12" fill="#e3eaf1"/>
<text x="640" y="800" font-size="40" text-anchor="middle" fill="#8597aa" font-family="Segoe UI">FOTO DE SITE FICTÍCIA (MODO AULA)</text></svg>'''


def arquivo_falso(url):
    """bytes de exemplo para a quarentena da aula: imagem boa, ou um 'programa' (MZ) para ensinar o alerta de risco."""
    if url.endswith('.png') or 'imagens-exemplo' in url:
        return base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='), 'image/png'
    if 'codigo-exemplo' in url:
        return b'MZ' + b'\x00' * 200 + b'programa de exemplo da aula', 'application/octet-stream'
    return ('<html><body><h1>Página de exemplo</h1><script>alert(1)</script></body></html>').encode(), 'text/html'
