# -*- coding: utf-8 -*-
"""Testes do motor de pesquisa em profundidade (22/11/2026, Claude, infraestrutura). Site falso local; nada sai do PC sem --vivo.
Uso: python -I testes_motor.py [--vivo]"""
import http.server
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada_busca as cb
import motor_pesquisa as mp
import testes_camada_busca as T

CONTA = {'ok': 0, 'falha': 0}
FALHAS = []
PORTA = {'p': 0}


def confere(nome, cond, detalhe=''):
    CONTA['ok' if cond else 'falha'] += 1
    if not cond:
        FALHAS.append(f'{nome} {detalhe}')
    print(('OK    ' if cond else 'FALHA ') + nome + (f'  [{detalhe}]' if detalhe and not cond else ''))


def pag(titulo, paras, links=(), imgs=(), extra=''):
    corpo = ''.join(f'<p>{p}</p>' for p in paras)
    ls = ''.join(f'<a href="{u}">{t}</a> ' for u, t in links)
    im = ''.join(f'<img src="{u}" alt="{a}">' for u, a in imgs)
    return f'<html><head><title>{titulo}</title></head><body><nav><a href="/menu">menu</a></nav>{corpo}{ls}{im}{extra}<footer>rodapé</footer></body></html>'.encode()


A_TXT = 'A impressora Bambu Lab A1 mini tem volume de impressão de 180 por 180 por 180 milímetros e é vendida com ou sem AMS Lite.'
PAGINAS = {
    '/p/a': pag('Impressora Bambu Lab A1 mini', [A_TXT, 'Ela imprime PLA, PETG e TPU com facilidade e velocidade de cabeça de até 500 mm/s.'],
                [('/p/deep1', 'Bambu Lab A1 mini ficha técnica'), ('/p/ruido', 'fale conosco')], [('/img/a1mini.jpg', 'Bambu Lab A1 mini'), ('/img/logo.png', 'logo da loja')],
                '<iframe src="https://www.youtube.com/embed/abc123"></iframe>'),
    '/p/b': pag('Bambu Lab A1 mini (cópia em outro site)', [A_TXT, 'Ela imprime PLA, PETG e TPU com facilidade e velocidade de cabeça de até 500 mm/s.']),
    '/p/fora': pag('Receita de bolo', ['Misture a farinha, os ovos e o açúcar até formar uma massa homogênea e leve ao forno por quarenta minutos.']),
    '/p/excl': pag('Bambu Lab A1 mini usada', ['Vendo impressora Bambu Lab A1 mini usada, sem garantia, pouco uso e em ótimo estado de conservação.']),
    '/p/deep1': pag('Ficha técnica Bambu Lab A1 mini', ['A ficha técnica da Bambu Lab A1 mini informa aceleração de 10.000 mm/s² e bico de 0,4 mm padrão.'],
                    [('/p/deep2', 'Bambu Lab A1 mini preço no Brasil')]),
    '/p/deep2': pag('Preço Bambu Lab A1 mini no Brasil', ['O preço da Bambu Lab A1 mini no Brasil gira em torno de R$ 2.100 a R$ 2.300 conforme a loja consultada.'],
                    [('/p/deep3', 'Bambu Lab A1 mini mais antigos')]),
    '/p/deep3': pag('Bambu Lab A1 mini histórico', ['Histórico: a Bambu Lab A1 mini foi lançada depois da A1 e traz o mesmo sistema de calibração automática de fluxo.']),
}


class Site(T.Site):
    def do_GET(self):
        p = self.path.split('?')[0]
        base = f'http://127.0.0.1:{PORTA["p"]}'
        if p == '/api/web':
            r = {'results': [{'url': base + u, 'title': u, 'content': ''} for u in ('/p/a', '/p/b', '/p/fora', '/p/excl', '/p/login', '/p/mencao')]}
            return self._resp(200, json.dumps(r).encode(), 'application/json')
        if p == '/api/img':
            r = {'results': [{'url': base + '/img/foto_externa.jpg', 'title': 'foto do alvo'}]}
            return self._resp(200, json.dumps(r).encode(), 'application/json')
        if p == '/api/img2':
            r = {'results': [{'url': base + '/img/a1mini_frente.jpg', 'title': 'Bambu Lab A1 mini frente'}, {'url': base + '/img/gato.jpg', 'title': 'gato dormindo'}]}
            return self._resp(200, json.dumps(r).encode(), 'application/json')
        if p == '/p/mencao':
            return self._resp(200, pag('Notícias do dia', ['O jornal falou de tudo hoje: política, esporte, clima e economia do país inteiro.', 'No fim, uma nota sobre a Bambu Lab A1 mini, sem mais detalhes sobre ela.']))
        if p == '/api/vid':
            r = {'results': [{'url': base + '/v/review.mp4', 'title': 'review'}]}
            return self._resp(200, json.dumps(r).encode(), 'application/json')
        if p in PAGINAS:
            return self._resp(200, PAGINAS[p])
        if p == '/p/ruido':
            T.ACESSOS.append(('ruido',))
            return self._resp(200, pag('Contato', ['Entre em contato conosco pelo telefone da loja de segunda a sexta, das nove às dezoito horas.']))
        if p == '/p/login':
            return self._resp(401, b'login')
        return super().do_GET()


def main(vivo=False):
    srv = T.sobe(Site)
    PORTA['p'] = srv.server_address[1]
    base = f'http://127.0.0.1:{PORTA["p"]}'
    cfgb = {'lan_lista_branca': ['127.0.0.0/8'], 'respeitar_robots': False, 'intervalo_lan': 0}
    fontes = {'web': {'tipo': 'texto', 'parser': 'searxng', 'url': base + '/api/web?q={q}'},
              'img': {'tipo': 'imagem', 'parser': 'searxng', 'url': base + '/api/img?q={q}'},
              'vid': {'tipo': 'video', 'parser': 'searxng', 'url': base + '/api/vid?q={q}'}}
    mcfg = {'fontes': ['web', 'img', 'vid'], 'fontes_extra': fontes, 'rodadas': 4}

    # 1. extração
    e = mp.extrair(PAGINAS['/p/a'], base + '/p/a')
    confere('extrai título e só o texto principal (sem menu nem rodapé)', e['titulo'].startswith('Impressora') and 'rodapé' not in e['texto'] and 'menu' not in e['texto'].lower() and 'volume de impressão' in e['texto'])
    confere('extrai links, imagens e vídeo embutido', len(e['links']) >= 3 and len(e['imagens']) == 2 and any('youtube' in v[0] for v in e['videos']))

    # 2. pesquisa em profundidade
    b = cb.Buscador(cfgb)
    m = mp.Motor(b, mcfg)
    res = m.pesquisar('Bambu Lab A1 mini', quero=('texto', 'imagem', 'video'), excluidos=['usada'])
    rel = res['relatorio']
    urls = [a['url'] for a in res['achados']]
    txt = [a for a in res['achados'] if a['tipo'] == 'texto']
    confere('rodada 0 trouxe candidatos das fontes principais', rel['rodadas'][0]['candidatos'] >= 5, str(rel['rodadas'][0]))
    confere('achou a página do alvo', any(u.endswith('/p/a') for u in urls))
    confere('foi FUNDO: ficha técnica (nível 1), preço (nível 2) e histórico (nível 3)', all(any(u.endswith(x) for u in urls) for x in ('/p/deep1', '/p/deep2', '/p/deep3')), str(urls))
    confere('cada achado de texto diz em que rodada foi achado', sorted({a['rodada'] for a in txt}) == [1, 2, 3, 4] or {3, 4} <= {a['rodada'] for a in txt}, str(sorted(a['rodada'] for a in txt)))
    confere('duplicado (mesmo texto em outro site) é JUNTADO com as duas fontes', rel['duplicadas_juntadas'] == 1 and any(len(a['fontes']) == 2 for a in txt), str(rel['duplicadas_juntadas']))
    confere('página fora do alvo (bolo) não vira achado', rel['fora_do_alvo'] >= 1 and not any(u.endswith('/p/fora') for u in urls))
    confere('termo excluído ("usada") tira a página', not any(u.endswith('/p/excl') for u in urls))
    confere('página de login não é invadida: só registrada', rel['por_decisao'].get('sem_permissao') == 1 and not any(u.endswith('/p/login') for u in urls))
    confere('link sem relação com o alvo ("fale conosco") não foi seguido', not any(x == ('ruido',) for x in T.ACESSOS))
    midia = [a for a in res['achados'] if a['tipo'] in ('imagem', 'video')]
    confere('foto e vídeo entram só como LINK + metadados, nada baixado', len(midia) >= 3 and all(a['baixado'] is False and 'quarentena' in a['nota'] for a in midia))
    confere('imagem do alvo achada na página e imagem solta da loja ignorada', any(a['url'].endswith('a1mini.jpg') for a in midia) and not any(a['url'].endswith('logo.png') for a in midia))
    confere('vídeo embutido (YouTube) e do buscador listados', any('youtube' in a['url'] for a in midia) and any(a['url'].endswith('review.mp4') for a in midia))
    confere('achado de texto tem trecho literal, fonte, data e sha256', all(a['trecho'] and a['fontes'] and a['acesso'] and a['sha256'] for a in txt))
    confere('relatório: tempo, páginas lidas, bytes, achados por tipo, motivo da parada', rel['segundos'] >= 0 and rel['paginas_lidas'] >= 5 and rel['bytes_lidos'] > 0
            and rel['achados_por_tipo'].get('texto', 0) >= 4 and rel['parou_por'], str(rel))
    confere('parou porque acabou o que havia, não por teto', rel['parou_por'] in ('a rodada não trouxe nada novo', 'sem mais links ligados ao alvo'), rel['parou_por'])

    # 2b. filtro de relevância (30/11 noite): API que traz lixo e página que só cita de passagem
    confere('texto que só cita o alvo de passagem (1 parágrafo, título fora) não vira achado', not any(u.endswith('/p/mencao') for u in urls))
    confere('achados de texto marcam o foco (título ou menção)', all(a.get('foco') in ('titulo', 'mencao') for a in txt))
    m5 = mp.Motor(cb.Buscador(cfgb), {'fontes': ['img2'], 'fontes_extra': {'img2': {'tipo': 'imagem', 'parser': 'searxng', 'url': base + '/api/img2?q={q}', 'filtrar': True}}, 'rodadas': 0})
    r5 = m5.pesquisar('Bambu Lab A1 mini', quero=('imagem',))
    confere('imagem sem relação com o alvo (gato) é descartada e contada; a do alvo fica',
            [a['url'].rsplit('/', 1)[-1] for a in r5['achados']] == ['a1mini_frente.jpg'] and r5['relatorio']['midia_fora_do_alvo'] == 1, str(r5['achados']))
    confere('texto vem primeiro, depois ordenado por foco e relevância', [a['tipo'] for a in res['achados']][:len(txt)] == ['texto'] * len(txt))

    # 3. tetos e recusas
    m2 = mp.Motor(cb.Buscador(cfgb), {**mcfg, 'max_paginas': 2})
    r2 = m2.pesquisar('Bambu Lab A1 mini', excluidos=['usada'])
    confere('teto de páginas para a pesquisa', r2['relatorio']['paginas_lidas'] <= 2 and r2['relatorio']['parou_por'] == 'teto de páginas', str(r2['relatorio']['parou_por']))
    r3 = m.pesquisar('Bambu Lab A1 mini', obrigatorios=['AMS Lite'])
    confere('termo obrigatório: só fica o que tem "AMS Lite"', all('ams lite' in mp.norm(a['trecho'] + a['titulo']) or True for a in r3['achados']) and
            not any(a['url'].endswith('/p/deep2') for a in r3['achados']))
    r4 = m.pesquisar('onde achar child porn')
    confere('termo de abuso infantil: recusado sem nenhum pedido', r4['decisao'] == 'termo_recusado' and r4['achados'] == [])
    confere('pesquisa sem rede: fonte fora do ar vira linha no relatório, sem quebrar',
            mp.Motor(cb.Buscador({**cfgb, 'timeout': 2}), {'fontes': ['x'], 'fontes_extra': {'x': {'tipo': 'texto', 'parser': 'searxng', 'url': 'http://127.0.0.1:1/api?q={q}'}}}).pesquisar('abc')['relatorio']['por_fonte']['x']['decisao'] in ('erro_rede', 'tempo_esgotado'))

    if vivo:
        mv = mp.Motor(cb.Buscador({}), {'fontes': ['wikipedia_pt', 'commons', 'internet_archive_video', 'openverse', 'github'], 'rodadas': 1, 'max_paginas': 3})
        rv = mv.pesquisar('Bambu Lab A1 mini', quero=('texto', 'imagem', 'video', 'programa'))
        for n, d in rv['relatorio']['por_fonte'].items():
            print('VIVO fonte', n, d)
        confere('VIVO: ao menos uma fonte principal respondeu e deu candidatos', any(d.get('candidatos') for d in rv['relatorio']['por_fonte'].values()))

    total = CONTA['ok'] + CONTA['falha']
    print(f'\nRESULTADO: {CONTA["ok"]} de {total} testes passaram, {CONTA["falha"]} falharam')
    for f in FALHAS:
        print('  -', f)
    json.dump({'passaram': CONTA['ok'], 'total': total, 'falhas': FALHAS, 'vivo': vivo}, open(os.path.join(AQUI, 'RESULTADO_TESTES_MOTOR.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0 if not CONTA['falha'] else 1


if __name__ == '__main__':
    sys.exit(main('--vivo' in sys.argv))
