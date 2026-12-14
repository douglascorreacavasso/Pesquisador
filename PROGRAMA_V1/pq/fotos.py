# -*- coding: utf-8 -*-
"""Captura em perfil temporário e publicação sem sobrescrita, após validação estrutural PNG.
A pré-verificação de rede é feita pelo chamador; o navegador não usa a camada_busca.
"""
import os
import struct
import subprocess
import tempfile
import zlib

EDGES = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
         r'C:\Program Files\Google\Chrome\Application\chrome.exe']
LARGURA, ALTURA, TEMPO = 1280, 860, 45
TETO_PNG = 5 * 1024 * 1024


def navegador():
    return next((e for e in EDGES if os.path.exists(e)), None)


def validar_png(arquivo):
    """Verifica assinatura, dimensões, limites, estrutura e CRC; não decodifica pixels."""
    with open(arquivo, 'rb') as f:
        dados = f.read(TETO_PNG + 1)
    if len(dados) > TETO_PNG or not dados.startswith(b'\x89PNG\r\n\x1a\n'):
        raise ValueError('PNG inválido ou acima de 5 MiB')
    pos, idat = 8, False
    while pos + 12 <= len(dados):
        n, tipo = struct.unpack_from('>I4s', dados, pos)
        fim = pos + 12 + n
        if fim > len(dados):
            break
        corpo = dados[pos+8:fim-4]
        crc = struct.unpack_from('>I', dados, fim-4)[0]
        if zlib.crc32(tipo + corpo) != crc:
            raise ValueError('CRC de PNG inválido')
        if pos == 8:
            if tipo != b'IHDR' or n != 13:
                raise ValueError('Cabeçalho PNG inválido')
            w, h = struct.unpack_from('>II', corpo)
            if not (1 <= w <= 4096 and 1 <= h <= 4096 and w*h <= 8_000_000):
                raise ValueError('Dimensões PNG inválidas')
        elif tipo == b'IHDR':
            raise ValueError('Cabeçalho PNG duplicado')
        if tipo == b'IDAT' and n:
            idat = True
        if tipo == b'IEND':
            if n == 0 and idat and fim == len(dados):
                return len(dados)
            break
        pos = fim
    raise ValueError('PNG incompleto ou inválido')


def fotografar(url, destino):
    from .qualidade import url_valida
    if not url_valida(url):
        return {'ok': False, 'erro': 'endereço não é de site HTTP(S) válido'}
    exe = navegador()
    if not exe:
        return {'ok': False, 'erro': 'não achei o Edge nem o Chrome neste PC'}
    destino = os.path.abspath(destino)
    try:
        with tempfile.TemporaryDirectory(prefix='pq_foto_') as perfil, tempfile.TemporaryDirectory(prefix='.captura-', dir=os.path.dirname(destino)) as pasta:
            temporario = os.path.join(pasta, 'captura.png')
            p = subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--mute-audio', '--no-first-run', '--disable-extensions',
                                f'--user-data-dir={perfil}', f'--window-size={LARGURA},{ALTURA}', '--virtual-time-budget=8000',
                                f'--screenshot={temporario}', url], capture_output=True, timeout=TEMPO,
                               creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if p.returncode != 0:
                return {'ok': False, 'erro': f'o navegador encerrou com código {p.returncode}'}
            tamanho = validar_png(temporario)
            # Publica somente a captura completa; não substitui arquivos anteriores.
            os.link(temporario, destino)
            return {'ok': True, 'arquivo': destino, 'bytes': tamanho}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'erro': f'o site demorou mais de {TEMPO} s'}
    except (OSError, ValueError) as e:
        return {'ok': False, 'erro': f'captura não publicada ({type(e).__name__})'}
