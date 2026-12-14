"""Limites dos pedidos de pesquisa, validados antes de iniciar operações."""
import re


def inteiro(valor, padrao, minimo, maximo, campo):
    if valor is None or valor == '':
        valor = padrao
    if isinstance(valor, str) and re.fullmatch(r'[+-]?[0-9]{1,20}', valor.strip()):
        valor = int(valor)
    if type(valor) is not int:
        raise ValueError(f'{campo}: informe um número inteiro.')
    return max(minimo, min(maximo, valor))


def limites(d, c, rapida=False):
    if rapida:
        return {
            'rodadas': inteiro(d.get('rodadas'), 1, 1, 2, 'rodadas'),
            'max_paginas': inteiro(d.get('max_paginas'), 8, 1, 25, 'max_paginas'),
            'max_segundos': inteiro(d.get('max_segundos'), 60, 1, 120, 'max_segundos'),
        }
    return {
        'rodadas': inteiro(d.get('rodadas'), c['rodadas'], 1, 6, 'rodadas'),
        'max_paginas': inteiro(d.get('max_paginas'), c['max_paginas'], 1, 200, 'max_paginas'),
        'max_segundos': inteiro(c['max_segundos'], 240, 20, 1800, 'max_segundos'),
    }
