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
            # Só comparar o mesmo endereço final, sem presumir equivalência de redirecionamentos.
            final, digest = r.get('url_final'), r.get('sha256')
            if isinstance(final, str) and final and isinstance(digest, str) and re.fullmatch('[0-9a-fA-F]{64}', digest):
                g['hashes'].add((final, digest.lower()))
    return grupos


def comparar(anterior, atual):
    a, b = _indexar(anterior), _indexar(atual)
    itens = []
    cont = dict(apareceu=0, nao_reencontrado=0, presente=0)
    for tipo, url in sorted(a.keys() | b.keys()):
        x, y = a.get((tipo, url)), b.get((tipo, url))
        estado = 'apareceu' if x is None else 'nao_reencontrado' if y is None else 'presente'
        cont[estado] += 1
        linha = {'tipo': tipo, 'url': url, 'estado': estado,
                 'titulos_antes': sorted(x['titulos']) if x else [],
                 'titulos_agora': sorted(y['titulos']) if y else [],
                 'metadados_diferentes': None, 'corpo': 'nao_comparavel'}
        if x is not None and y is not None:
            linha['metadados_diferentes'] = any(x[k] != y[k] for k in ('titulos', 'trechos'))
            finais = {f for f, _ in x['hashes']} & {f for f, _ in y['hashes']}
            if finais:
                hx = {v for v in x['hashes'] if v[0] in finais}
                hy = {v for v in y['hashes'] if v[0] in finais}
                linha['corpo'] = 'hashes_iguais' if hx == hy else 'hashes_diferentes'
        itens.append(linha)
    return {'contagens': cont, 'itens': itens,
            'aviso': 'Comparação por tipo e endereço exato. Ausência não prova remoção; hash diferente não prova contradição factual.'}
