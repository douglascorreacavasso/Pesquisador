"""Compara snapshots sem confundir ausência de achado com remoção da fonte."""
import re


def _indexar(pesquisa):
    grupos = {}
    for a in pesquisa.get('achados') or []:
        if not isinstance(a, dict):
            continue
        url, tipo = a.get('url'), a.get('tipo')
        if not isinstance(url, str) or not url or not isinstance(tipo, str):
            continue
        g = grupos.setdefault((tipo, url), {'titulos': set(), 'trechos': set(), 'hashes': set()})
        g['titulos'].add(str(a.get('titulo') or ''))
        g['trechos'].add(str(a.get('trecho') or ''))
        ex = a.get('extra')
        if not isinstance(ex, dict):
            continue
        for r in ex.get('leituras') or []:
            if not isinstance(r, dict) or r.get('url') != url or r.get('truncado') is not False or r.get('decisao') != 'lido':
                continue
            final, digest = r.get('url_final'), r.get('sha256')
            if isinstance(final, str) and final and isinstance(digest, str) and re.fullmatch('[0-9a-fA-F]{64}', digest):
                g['hashes'].add((final, digest.lower()))
    return grupos


def _escopo(anterior, atual):
    diferencas, desconhecidos = [], []
    for k in ('alvo', 'quero', 'fontes'):
        x, y = anterior.get(k), atual.get(k)
        if k != 'alvo' and any(p.get('estado') == 'recuperada_parcial' for p in (anterior, atual)):
            desconhecidos.append(k)
            continue
        if k == 'alvo':
            valido = lambda v: isinstance(v, str) and bool(v.strip())
        else:
            valido = lambda v: isinstance(v, list) and all(isinstance(i, str) for i in v)
        if not valido(x) or not valido(y):
            desconhecidos.append(k)
        elif (x != y if k == 'alvo' else set(x) != set(y)):
            diferencas.append(k)
    return {'diferencas': diferencas, 'desconhecidos': desconhecidos,
            'aviso': 'A igualdade dos campos registrados não comprova configurações, cobertura ou condições de rede iguais.'}


def _destinos(x, y):
    antes, agora = {}, {}
    for final, digest in x['hashes']:
        antes.setdefault(final, set()).add(digest)
    for final, digest in y['hashes']:
        agora.setdefault(final, set()).add(digest)
    itens = []
    for final in sorted(antes.keys() | agora.keys()):
        a, b = antes.get(final, set()), agora.get(final, set())
        estado = 'nao_comparavel' if not a or not b else 'hashes_iguais' if a == b else 'hashes_diferentes'
        itens.append({'url_final': final, 'estado': estado, 'hashes_antes': sorted(a), 'hashes_agora': sorted(b)})
    return itens


def comparar(anterior, atual):
    a, b = _indexar(anterior), _indexar(atual)
    itens = []
    cont = dict(apareceu=0, nao_reencontrado=0, presente=0)
    cobertura = dict(hashes_iguais=0, hashes_diferentes=0, nao_comparavel=0)
    for tipo, url in sorted(a.keys() | b.keys()):
        x, y = a.get((tipo, url)), b.get((tipo, url))
        estado = 'apareceu' if x is None else 'nao_reencontrado' if y is None else 'presente'
        cont[estado] += 1
        linha = {'tipo': tipo, 'url': url, 'estado': estado,
                 'titulos_antes': sorted(x['titulos']) if x else [],
                 'titulos_agora': sorted(y['titulos']) if y else [],
                 'metadados_diferentes': None, 'corpo': 'nao_comparavel', 'destinos': []}
        if x is not None and y is not None:
            linha['metadados_diferentes'] = any(x[k] != y[k] for k in ('titulos', 'trechos'))
            linha['destinos'] = _destinos(x, y)
            estados = {d['estado'] for d in linha['destinos']}
            if 'hashes_diferentes' in estados:
                linha['corpo'] = 'hashes_diferentes'
            elif 'hashes_iguais' in estados:
                linha['corpo'] = 'hashes_iguais'
            cobertura[linha['corpo']] += 1
        itens.append(linha)
    return {'contagens': cont, 'itens': itens, 'cobertura_corpo': cobertura, 'escopo': _escopo(anterior, atual),
            'aviso': 'Comparação por tipo e endereço exato. Ausência não prova remoção; hash diferente não prova contradição factual.'}
