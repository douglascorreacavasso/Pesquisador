"""Publicação atômica de dossiês HTML, sem sobrescrever relatórios anteriores."""
import hashlib
import os
import tempfile
import time
import uuid


def publicar(pasta, pesquisa_id, conteudo):
    if type(pesquisa_id) is not int or pesquisa_id < 1:
        raise ValueError('Identificador de pesquisa inválido.')
    if not isinstance(conteudo, str) or not conteudo.strip():
        raise ValueError('Dossiê vazio ou inválido.')
    pasta = os.path.abspath(pasta)
    corpo = conteudo.encode('utf-8')
    prefixo = f'dossie_{pesquisa_id}_{time.strftime("%Y%m%d_%H%M%S")}_'
    fd, temporario = tempfile.mkstemp(prefix='.dossie-', suffix='.tmp', dir=pasta)
    try:
        with os.fdopen(fd, 'wb') as f:
            f.write(corpo)
            f.flush()
            os.fsync(f.fileno())
        # O hard link publica um arquivo já completo e nunca substitui outro.
        for _ in range(8):
            nome = prefixo + uuid.uuid4().hex + '.html'
            arquivo = os.path.join(pasta, nome)
            try:
                os.link(temporario, arquivo)
            except FileExistsError:
                continue
            return {'url': '/saida/' + nome, 'arquivo': arquivo,
                    'bytes': len(corpo), 'sha256': hashlib.sha256(corpo).hexdigest()}
        raise FileExistsError('Não foi possível gerar um nome único para o dossiê.')
    finally:
        os.unlink(temporario)
