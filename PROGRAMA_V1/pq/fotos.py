# -*- coding: utf-8 -*-
"""Foto dos sites: abre a página no Edge sem janela (modo headless) e grava um PNG. Claude, 02/12/2026.
Só para endereços que vieram de uma pesquisa e que o robots.txt permite (conferido antes pela camada).
Usa perfil temporário próprio: nada de login, cookie ou senha do doug entra."""
import os
import shutil
import subprocess
import tempfile

EDGES = [r'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe', r'C:\Program Files\Microsoft\Edge\Application\msedge.exe',
         r'C:\Program Files\Google\Chrome\Application\chrome.exe']
LARGURA, ALTURA, TEMPO = 1280, 860, 45


def navegador():
    return next((e for e in EDGES if os.path.exists(e)), None)


def fotografar(url, destino):
    exe = navegador()
    if not exe:
        return {'ok': False, 'erro': 'não achei o Edge nem o Chrome neste PC'}
    if not url.startswith(('http://', 'https://')):
        return {'ok': False, 'erro': 'endereço não é de site'}
    perfil = tempfile.mkdtemp(prefix='pq_foto_')
    try:
        p = subprocess.run([exe, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--mute-audio', '--no-first-run', '--disable-extensions',
                            f'--user-data-dir={perfil}', f'--window-size={LARGURA},{ALTURA}', '--virtual-time-budget=8000',
                            f'--screenshot={destino}', url], capture_output=True, text=True, timeout=TEMPO,
                           creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if os.path.exists(destino) and os.path.getsize(destino) > 1000:
            return {'ok': True, 'arquivo': destino, 'bytes': os.path.getsize(destino)}
        return {'ok': False, 'erro': 'o navegador não gerou a foto: ' + (p.stderr or '')[-200:]}
    except subprocess.TimeoutExpired:
        return {'ok': False, 'erro': f'o site demorou mais de {TEMPO} s'}
    finally:
        shutil.rmtree(perfil, ignore_errors=True)
