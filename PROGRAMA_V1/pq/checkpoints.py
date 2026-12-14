"""Snapshots parciais locais; não retomam a fila nem a rede."""
import json
import time

ESQUEMA = """
CREATE TABLE IF NOT EXISTS checkpoints_pesquisa(
    sessao TEXT PRIMARY KEY, quando TEXT NOT NULL, conteudo TEXT NOT NULL
);
"""
TETO = 8 * 1024 * 1024
CAMPOS = ('tipo', 'url', 'titulo', 'trecho', 'fontes', 'licenca', 'pagina',
          'miniatura', 'dominio', 'relevancia', 'doi', 'leituras', 'outros_enderecos',
          'referencias_originais', 'acesso')


def gravar(bd, sessao, parcial, quando):
    achados = [{k: a[k] for k in CAMPOS if k in a} for a in parcial['achados']]
    if not achados:
        return False
    conteudo = json.dumps({'versao': 1, 'alvo': parcial['alvo'], 'achados': achados},
                          ensure_ascii=False, allow_nan=False)
    if len(conteudo.encode('utf-8')) > TETO:
        raise ValueError('Checkpoint acima do limite de 8 MiB.')
    bd.x("INSERT INTO checkpoints_pesquisa(sessao,quando,conteudo) "
         "SELECT id,?,? FROM sessoes_pesquisa WHERE id=? AND estado='iniciada' "
         "ON CONFLICT(sessao) DO UPDATE SET quando=excluded.quando,conteudo=excluded.conteudo",
         (quando, conteudo, sessao))
    return True


def recuperar(bd, sessao, instancia):
    r = bd.um("SELECT c.quando,c.conteudo FROM checkpoints_pesquisa c "
              "JOIN sessoes_pesquisa s ON s.id=c.sessao WHERE s.id=? AND "
              "(s.estado='falha' OR (s.estado='iniciada' AND s.instancia<>?))", (sessao, instancia))
    if not r:
        raise ValueError('Checkpoint indisponível para esta sessão.')
    dados = json.loads(r['conteudo'])
    if dados.get('versao') != 1 or not isinstance(dados.get('achados'), list):
        raise ValueError('Formato de checkpoint inválido.')
    return {'quando': r['quando'], 'parcial': True, **dados}


class Gravador:
    def __init__(self, bd, sessao, agora, intervalo=5, relogio=time.monotonic):
        self.bd, self.sessao, self.agora = bd, sessao, agora
        self.intervalo, self.relogio = intervalo, relogio
        self.ultimo = None

    def tentar(self, parcial):
        if not parcial or not parcial['achados']:
            return False
        agora = self.relogio()
        if self.ultimo is not None and agora - self.ultimo < self.intervalo:
            return False
        # Limita tentativas também quando há erro de disco ou tamanho.
        self.ultimo = agora
        return gravar(self.bd, self.sessao, parcial, self.agora())

    def finalizar(self, parcial, avisos):
        """Última tentativa antes de gravar o histórico, mesmo dentro do intervalo.

        Não descarta o snapshot anterior nem impede o salvamento definitivo.
        Deve ser chamada fora da transação que grava o histórico.
        """
        try:
            return gravar(self.bd, self.sessao, parcial, self.agora())
        except Exception:
            avisar_falha(avisos)
            return False


AVISO_FALHA = 'Checkpoint indisponível; a pesquisa continua e o último checkpoint permanece.'


def avisar_falha(avisos):
    if AVISO_FALHA not in avisos:
        avisos.append(AVISO_FALHA)
