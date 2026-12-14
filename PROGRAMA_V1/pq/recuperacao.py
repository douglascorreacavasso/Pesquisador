"""Importação local, transacional e idempotente de checkpoints parciais."""
import math
from urllib.parse import urlsplit
from .checkpoints import recuperar
from .qualidade import url_valida

ESQUEMA = """
CREATE TABLE IF NOT EXISTS importacoes_checkpoint(
    sessao TEXT PRIMARY KEY, pesquisa_id INTEGER NOT NULL
);
"""
ESTADO = 'recuperada_parcial'
TIPOS = {'texto', 'referencia', 'produto', 'video', 'imagem', 'programa'}


def _achado(a):
    if not isinstance(a, dict) or not isinstance(a.get('tipo'), str) or a['tipo'] not in TIPOS or not url_valida(a.get('url')):
        raise ValueError('Checkpoint contém achado inválido; nada foi importado.')
    for k in ('titulo', 'trecho', 'licenca', 'acesso', 'doi'):
        if a.get(k) is not None and not isinstance(a[k], str):
            raise ValueError('Metadado inválido no checkpoint.')
    for k, tipo in (('fontes', str), ('outros_enderecos', str), ('leituras', dict), ('referencias_originais', dict)):
        v = a.get(k)
        if v is not None and (not isinstance(v, list) or not all(isinstance(x, tipo) for x in v)):
            raise ValueError('Lista de metadados inválida no checkpoint.')
    r = a.get('relevancia')
    if r is not None and (type(r) not in (int, float) or not math.isfinite(r) or not 0 <= r <= 1):
        raise ValueError('Relevância inválida no checkpoint.')
    return a


def importar(bd, sessao, instancia, normalizar):
    if not isinstance(sessao, str) or not sessao or len(sessao) > 64:
        raise ValueError('Identificador de sessão inválido.')
    with bd.transacao():
        previa = bd.um('SELECT pesquisa_id FROM importacoes_checkpoint WHERE sessao=?', (sessao,))
        if previa:
            pid = previa['pesquisa_id']
            if not bd.um('SELECT id FROM pesquisas WHERE id=?', (pid,)):
                raise ValueError('A pesquisa recuperada foi excluída; não será recriada automaticamente.')
            return {'pesquisa_id': pid, 'ja_importada': True}
        cp = recuperar(bd, sessao, instancia)
        s = bd.um('SELECT alvo FROM sessoes_pesquisa WHERE id=?', (sessao,))
        if not s or cp.get('alvo') != s['alvo'] or not isinstance(cp.get('alvo'), str) or not cp['achados']:
            raise ValueError('Checkpoint vazio ou incompatível com a sessão.')
        achados = [_achado(a) for a in cp['achados']]
        tipos = {}
        for a in achados:
            tipos[a['tipo']] = tipos.get(a['tipo'], 0) + 1
        rel = {'parcial': True, 'checkpoint_quando': cp['quando'], 'sessao_origem': sessao,
               'parou_por': 'checkpoint recuperado; execução incompleta', 'achados_por_tipo': tipos}
        pid = bd.inserir('pesquisas', {'alvo': cp['alvo'], 'quando': cp['quando'], 'quero': [], 'fontes': [],
                                       'total': len(achados), 'estado': ESTADO, 'relatorio': rel, 'parou_por': rel['parou_por']})
        novos = 0
        for a in achados:
            un = normalizar(a['url'])
            antes = bd.um('SELECT pesquisa_id FROM achados WHERE url_norm=? AND pesquisa_id<>? ORDER BY id LIMIT 1', (un, pid))
            novos += int(antes is None)
            extra = {k: a[k] for k in ('trecho', 'acesso', 'doi', 'leituras', 'outros_enderecos', 'referencias_originais') if a.get(k)}
            if url_valida(a.get('pagina')):
                extra['pagina'] = a['pagina']
            bd.inserir('achados', {'pesquisa_id': pid, 'tipo': a['tipo'], 'url': a['url'], 'url_norm': un,
                                   'titulo': (a.get('titulo') or '')[:300], 'trecho': (a.get('trecho') or '')[:600],
                                   'fontes': a.get('fontes') or [], 'licenca': a.get('licenca') or '',
                                   'miniatura': a['miniatura'] if url_valida(a.get('miniatura')) else '',
                                   'dominio': urlsplit(a['url']).hostname or '', 'relevancia': a.get('relevancia'),
                                   'ja_visto': int(antes is not None), 'visto_em': f"pesquisa {antes['pesquisa_id']}" if antes else '',
                                   'extra': extra})
        bd.atualizar('pesquisas', pid, {'novos': novos})
        bd.x('INSERT INTO importacoes_checkpoint(sessao,pesquisa_id) VALUES(?,?)', (sessao, pid))
        return {'pesquisa_id': pid, 'ja_importada': False}
