"""Compara snapshots sem confundir ausência de achado com remoção da fonte."""
import re


def _indexar(pesquisa):
    grupos = {}
    diagnostico = dict(colecao_achados_invalida=0, achados_invalidos=0,
                       extras_invalidos=0, colecoes_leituras_invalidas=0,
                       leituras_invalidas=0, campos_nao_registrados=0)
    registros = pesquisa.get('achados')
    if registros is None:
        registros = []
    elif not isinstance(registros, list):
        diagnostico['colecao_achados_invalida'] += 1
        registros = []
    for a in registros:
        if not isinstance(a, dict):
            diagnostico['achados_invalidos'] += 1
            continue
        url, tipo = a.get('url'), a.get('tipo')
        if not isinstance(url, str) or not url or not isinstance(tipo, str) or not tipo:
            diagnostico['achados_invalidos'] += 1
            continue
        g = grupos.setdefault((tipo, url), {'titulos': set(), 'trechos': set(), 'hashes': set(), 'desconhecidos': set()})
        for campo, chave in (('titulo', 'titulos'), ('trecho', 'trechos')):
            valor = a.get(campo)
            if isinstance(valor, str):
                g[chave].add(valor)
            else:
                g['desconhecidos'].add(chave)
                diagnostico['campos_nao_registrados'] += 1
        ex = a.get('extra')
        if ex is None:
            continue
        if not isinstance(ex, dict):
            diagnostico['extras_invalidos'] += 1
            continue
        leituras = ex.get('leituras')
        if leituras is None:
            continue
        if not isinstance(leituras, list):
            diagnostico['colecoes_leituras_invalidas'] += 1
            continue
        for r in leituras:
            if not isinstance(r, dict):
                diagnostico['leituras_invalidas'] += 1
                continue
            if r.get('url') != url or r.get('truncado') is not False or r.get('decisao') != 'lido':
                continue
            final, digest = r.get('url_final'), r.get('sha256')
            if isinstance(final, str) and final and isinstance(digest, str) and re.fullmatch('[0-9a-fA-F]{64}', digest):
                g['hashes'].add((final, digest.lower()))
    return grupos, diagnostico


def _metadados(x, y):
    desconhecidos = x['desconhecidos'] | y['desconhecidos']
    comparaveis = {'titulos', 'trechos'} - desconhecidos
    if any(x[k] != y[k] for k in comparaveis):
        return True
    return None if desconhecidos else False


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
    a, diag_a = _indexar(anterior)
    b, diag_b = _indexar(atual)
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
            linha['metadados_diferentes'] = _metadados(x, y)
            linha['destinos'] = _destinos(x, y)
            estados = {d['estado'] for d in linha['destinos']}
            if 'hashes_diferentes' in estados:
                linha['corpo'] = 'hashes_diferentes'
            elif 'hashes_iguais' in estados:
                linha['corpo'] = 'hashes_iguais'
            cobertura[linha['corpo']] += 1
        itens.append(linha)
    return {'contagens': cont, 'itens': itens, 'cobertura_corpo': cobertura, 'escopo': _escopo(anterior, atual),
            'diagnostico': {'anterior': diag_a, 'atual': diag_b},
            'aviso': 'Comparação por tipo e endereço exato. Ausência não prova remoção; hash diferente não prova contradição factual.'}
