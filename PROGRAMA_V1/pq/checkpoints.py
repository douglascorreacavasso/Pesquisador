"""Snapshots parciais locais; não retomam a fila nem a rede."""
import hashlib
import hmac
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


def _json(dados):
    return json.dumps(dados, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(',', ':'))


def _digest(dados, sessao, quando):
    return hashlib.sha256(_json({'sessao': sessao, 'quando': quando, 'dados': dados}).encode('utf-8')).hexdigest()


def _sem_constante(valor):
    raise ValueError('Constante JSON inválida.')


def _decodificar(conteudo, sessao, quando):
    try:
        if not isinstance(conteudo, str) or len(conteudo.encode('utf-8')) > TETO:
            raise ValueError('Tamanho inválido.')
        dados = json.loads(conteudo, parse_constant=_sem_constante)
        if (not isinstance(dados, dict) or type(dados.get('versao')) is not int
                or dados['versao'] not in (1, 2) or not isinstance(dados.get('alvo'), str)
                or not isinstance(dados.get('achados'), list) or not dados['achados']
                or not all(isinstance(a, dict) for a in dados['achados'])):
            raise ValueError('Estrutura inválida.')
        corpo = {k: dados[k] for k in ('versao', 'alvo', 'achados')}
        # Valida também valores não finitos obtidos por expoentes JSON enormes.
        _json(corpo).encode('utf-8')
        if dados['versao'] == 2:
            digest = dados.get('sha256')
            if (not isinstance(digest, str) or len(digest) != 64 or not digest.isascii()
                    or not hmac.compare_digest(digest, _digest(corpo, sessao, quando))):
                raise ValueError('SHA-256 divergente ou ausente.')
            integridade = 'sha256_conferido'
        else:
            if 'sha256' in dados:
                raise ValueError('Versão incompatível com o hash.')
            integridade = 'legado_sem_hash'
    except (ValueError, TypeError, RecursionError, UnicodeError) as e:
        raise ValueError('Checkpoint inválido ou corrompido; conteúdo não recuperado.') from e
    # Mantém a versão do formato de exportação, independentemente da versão em disco.
    return {'versao': 1, 'alvo': corpo['alvo'], 'achados': corpo['achados'],
            'quando': quando, 'parcial': True, 'integridade': integridade}


def gravar(bd, sessao, parcial, quando):
    achados = [{k: a[k] for k in CAMPOS if k in a} for a in parcial['achados']]
    if not achados:
        return False
    corpo = {'versao': 2, 'alvo': parcial['alvo'], 'achados': achados}
    conteudo = _json(dict(corpo, sha256=_digest(corpo, sessao, quando)))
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
    return _decodificar(r['conteudo'], sessao, r['quando'])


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
