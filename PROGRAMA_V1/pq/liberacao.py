"""Release verified quarantine bytes without overwriting existing downloads."""
import hashlib
import hmac
import os
import re
import tempfile
from pathlib import Path


def copiar_verificado(arquivo, origem_pasta, destino_pasta, nome_base, ext, sha256):
    if not isinstance(sha256, str) or not re.fullmatch(r'[0-9a-fA-F]{64}', sha256):
        raise ValueError('SHA-256 inválido')
    if not isinstance(ext, str) or not re.fullmatch(r'\.[A-Za-z0-9]{1,12}', ext):
        raise ValueError('extensão inválida')
    origem = Path(origem_pasta).resolve(strict=True)
    fonte = Path(arquivo).resolve(strict=True)
    if not fonte.is_file() or origem not in fonte.parents:
        raise ValueError('arquivo fora da quarentena')
    destino = Path(destino_pasta)
    destino.mkdir(parents=True, exist_ok=True)
    nome = re.sub(r'[^\w\-. ]+', '_', str(nome_base))[:70].strip(' ._') or 'arquivo'
    if nome.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL', *('COM'+str(i) for i in range(1,10)), *('LPT'+str(i) for i in range(1,10))}:
        nome = '_' + nome
    fd, temporario = tempfile.mkstemp(prefix='.pq-', suffix='.tmp', dir=destino)
    try:
        digest = hashlib.sha256()
        with os.fdopen(fd, 'wb') as out, fonte.open('rb') as inp:
            for bloco in iter(lambda: inp.read(1024 * 1024), b''):
                digest.update(bloco)
                out.write(bloco)
            out.flush()
            os.fsync(out.fileno())
        if not hmac.compare_digest(digest.hexdigest(), sha256.lower()):
            raise ValueError('integridade da quarentena alterada; faça novo download')
        for i in range(1, 10001):
            alvo = destino / (nome + (f' ({i})' if i > 1 else '') + ext)
            try:
                # Hard link publishes the fully verified file without replacing another file.
                os.link(temporario, alvo)
                return str(alvo)
            except FileExistsError:
                continue
        raise OSError('limite de nomes duplicados atingido')
    finally:
        os.unlink(temporario)
