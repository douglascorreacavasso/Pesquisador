# -*- coding: utf-8 -*-
"""Quarentena e laudo dos downloads (Claude, 02/12/2026).
Nada baixado é aberto nem executado. O laudo diz: tamanho, tipo que o site declarou, tipo REAL pelos primeiros bytes,
se a extensão bate, dimensões (imagem), sinais de risco (executável, macro, script, PDF com ação automática, compactado com
executável dentro), resultado do Windows Defender (ou que ele não pôde verificar) e de onde veio."""
import hashlib
import io
import os
import re
import shutil
import struct
import subprocess
import time
import zipfile
from urllib.parse import urlsplit

ASSINATURAS = [
    (b'\xff\xd8\xff', 'image/jpeg', '.jpg'), (b'\x89PNG\r\n\x1a\n', 'image/png', '.png'), (b'GIF87a', 'image/gif', '.gif'), (b'GIF89a', 'image/gif', '.gif'),
    (b'%PDF', 'application/pdf', '.pdf'), (b'PK\x03\x04', 'application/zip', '.zip'), (b'\x1aE\xdf\xa3', 'video/webm', '.webm'),
    (b'ID3', 'audio/mpeg', '.mp3'), (b'OggS', 'audio/ogg', '.ogg'), (b'fLaC', 'audio/flac', '.flac'), (b'MZ', 'application/x-msdownload', '.exe'),
    (b'\x7fELF', 'application/x-elf', ''), (b'Rar!', 'application/x-rar', '.rar'), (b'7z\xbc\xaf\x27\x1c', 'application/x-7z', '.7z'),
    (b'\x1f\x8b', 'application/gzip', '.gz'), (b'\xd0\xcf\x11\xe0', 'application/x-ole (Office antigo)', '.doc'),
]
PERIGOSAS = ('.exe', '.dll', '.scr', '.bat', '.cmd', '.com', '.js', '.jse', '.vbs', '.vbe', '.ps1', '.msi', '.lnk', '.hta', '.jar', '.wsf', '.reg', '.cpl')
DEFENDER = [r'C:\Program Files\Windows Defender\MpCmdRun.exe']


def tipo_real(b):
    if len(b) > 12 and b[4:8] == b'ftyp':
        marca = b[8:12].decode('latin-1', 'replace')
        return ('video/quicktime', '.mov') if marca.startswith('qt') else ('video/mp4', '.mp4')
    if b[:4] == b'RIFF' and b[8:12] == b'WEBP':
        return 'image/webp', '.webp'
    if b[:4] == b'RIFF' and b[8:12] == b'WAVE':
        return 'audio/wav', '.wav'
    for ass, t, e in ASSINATURAS:
        if b.startswith(ass):
            return t, e
    ini = b[:400].lstrip().lower()
    if ini.startswith((b'<!doctype html', b'<html')) or b'<head' in ini:
        return 'text/html', '.html'
    if ini.startswith(b'<svg') or (ini.startswith(b'<?xml') and b'<svg' in b[:1000].lower()):
        return 'image/svg+xml', '.svg'
    if ini.startswith((b'{', b'[')):
        return 'application/json', '.json'
    try:
        b[:2000].decode('utf-8')
        return 'text/plain', '.txt'
    except UnicodeDecodeError:
        return 'desconhecido', ''


def dimensoes(b, t):
    try:
        if t == 'image/png':
            return struct.unpack('>II', b[16:24])
        if t == 'image/gif':
            return struct.unpack('<HH', b[6:10])
        if t == 'image/jpeg':
            i = 2
            while i < len(b) - 9:
                if b[i] != 0xFF:
                    i += 1
                    continue
                m = b[i + 1]
                if m in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack('>HH', b[i + 5:i + 9])
                    return w, h
                i += 2 + struct.unpack('>H', b[i + 2:i + 4])[0]
    except Exception:
        pass
    return None


def sinais(b, t):
    s = []
    if t in ('application/x-msdownload', 'application/x-elf'):
        s.append(('alto', 'é um PROGRAMA executável: não abra; só serve para estudo em máquina separada'))
    if t == 'application/zip':
        try:
            z = zipfile.ZipFile(io.BytesIO(b))
            nomes = z.namelist()
            ruins = [n for n in nomes if n.lower().endswith(PERIGOSAS)]
            if ruins:
                s.append(('alto', f'compactado com {len(ruins)} executável(is) dentro: {", ".join(ruins[:4])}'))
            if any('vbaproject.bin' in n.lower() for n in nomes):
                s.append(('medio', 'documento do Office com MACRO (vbaProject): abrir só com macros desligadas'))
            s.append(('info', f'{len(nomes)} arquivo(s) dentro do compactado'))
        except zipfile.BadZipFile:
            s.append(('medio', 'diz ser .zip mas está corrompido'))
    if t == 'application/pdf':
        for padrao, txt in ((rb'/JavaScript', 'PDF com JavaScript dentro'), (rb'/OpenAction', 'PDF que faz algo sozinho ao abrir (OpenAction)'),
                            (rb'/Launch', 'PDF que tenta abrir outro programa (Launch)'), (rb'/EmbeddedFile', 'PDF com arquivo embutido')):
            if re.search(padrao, b):
                s.append(('medio', txt))
    if t in ('text/html', 'image/svg+xml') and re.search(rb'<script|javascript:|onload=|onerror=', b[:200000], re.I):
        s.append(('medio', 'tem código (script) dentro: ver só como texto'))
    if t == 'application/x-ole (Office antigo)':
        s.append(('medio', 'documento antigo do Office (pode ter macro)'))
    return s


def defender(caminho):
    exe = next((e for e in DEFENDER if os.path.exists(e)), None)
    if not exe:
        return {'feito': False, 'texto': 'Windows Defender não encontrado neste PC: arquivo NÃO verificado por antivírus'}
    try:
        p = subprocess.run([exe, '-Scan', '-ScanType', '3', '-File', caminho, '-DisableRemediation'], capture_output=True, text=True, timeout=90,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        saida = (p.stdout + p.stderr).strip()
        if p.returncode == 0 and 'found no threats' in saida.lower():
            return {'feito': True, 'limpo': True, 'texto': 'Windows Defender: nenhuma ameaça'}
        if p.returncode == 2 or 'threat' in saida.lower() and 'no threats' not in saida.lower():
            return {'feito': True, 'limpo': False, 'texto': 'Windows Defender ACHOU AMEAÇA: ' + saida[-200:]}
        return {'feito': False, 'texto': 'Windows Defender não conseguiu verificar (provavelmente desligado neste PC): ' + saida[-160:]}
    except Exception as e:
        return {'feito': False, 'texto': f'Windows Defender não respondeu ({type(e).__name__}): arquivo NÃO verificado'}


def laudo(corpo, url, tipo_declarado, caminho=None, verificar_av=True):
    t, ext_real = tipo_real(corpo)
    ext_url = os.path.splitext(urlsplit(url).path)[1].lower()
    sn = sinais(corpo, t)
    if ext_url and ext_real and ext_url not in (ext_real, '.jpeg' if ext_real == '.jpg' else '', '.htm' if ext_real == '.html' else ''):
        sn.append(('medio' if ext_url in PERIGOSAS or ext_real in PERIGOSAS else 'baixo', f'o nome diz {ext_url} mas o conteúdo é {ext_real or t}'))
    decl = (tipo_declarado or '').split(';')[0].strip()
    if decl and t != 'desconhecido' and decl.split('/')[0] != t.split('/')[0] and not (decl == 'application/octet-stream'):
        sn.append(('baixo', f'o site disse "{decl}", mas o conteúdo é "{t}"'))
    av = defender(caminho) if (caminho and verificar_av) else {'feito': False, 'texto': 'antivírus não chamado'}
    if av.get('feito') and av.get('limpo') is False:
        sn.append(('alto', av['texto']))
    niveis = [x[0] for x in sn]
    risco = 'alto' if 'alto' in niveis else 'medio' if 'medio' in niveis else 'baixo'
    d = dimensoes(corpo, t)
    return {'tipo_real': t, 'extensao': ext_real, 'extensao_no_nome': ext_url, 'dimensoes': f'{d[0]}×{d[1]} px' if d else '', 'sinais': sn, 'risco': risco,
            'antivirus': av, 'sha256': hashlib.sha256(corpo).hexdigest(), 'md5': hashlib.md5(corpo).hexdigest(), 'bytes': len(corpo)}


def liberar(arquivo, destino_pasta, nome_base, ext):
    os.makedirs(destino_pasta, exist_ok=True)
    nome = re.sub(r'[^\w\-. ]+', '_', nome_base)[:70].strip(' ._') or 'arquivo'
    alvo = os.path.join(destino_pasta, nome + ext)
    i = 2
    while os.path.exists(alvo):
        alvo = os.path.join(destino_pasta, f'{nome} ({i}){ext}')
        i += 1
    shutil.copyfile(arquivo, alvo)
    return alvo
