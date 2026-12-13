# -*- coding: utf-8 -*-
"""Cliente Tor EMBUTIDO no Pesquisador (22/11/2026, Claude, infraestrutura).

Por que isto e não "uma rede igual ao Tor feita do zero": a rede Tor funciona porque milhares de servidores de voluntários
(retransmissores) espalhados pelo mundo repassam o tráfego; um programa sozinho não cria isso. O que um programa PODE fazer é
carregar o cliente do Tor dentro de si, para o doug não precisar de navegador separado nem de nada aberto: o Pesquisador abre o
cliente na própria pasta, numa porta própria (9250, sem conflito com 9050/9150), usa para alcançar `.onion` (e, se o doug ligar,
a internet aberta por outra saída/região) e fecha ao terminar.

Isto NÃO baixa nem instala nada. O doug (ou o Claude, com o aval dele) coloca o `tor.exe` oficial na pasta do programa; sem ele,
`iniciar()` diz com clareza o que falta. O cliente roda só como CLIENTE: sem retransmitir tráfego de terceiros (ClientOnly,
sem ORPort, ExitRelay 0).

Região de saída (opcional): `regiao_saida='br'` pede ao Tor saídas nesse país (ExitNodes {br} + StrictNodes). Serve para ALCANÇAR
sites que só respondem a certas regiões. Não falsifica identidade (o User-Agent continua honesto) e a camada nunca troca de saída
para driblar bloqueio, login ou paywall.
"""
import os
import re
import subprocess
import threading
import time


class TorEmbutido:
    def __init__(self, exe, pasta_dados, porta=9250, regiao_saida=None, tempo_max=180, prefixo_comando=()):
        self.exe = exe
        self.pasta_dados = pasta_dados
        self.porta = int(porta)
        self.regiao_saida = regiao_saida
        self.tempo_max = tempo_max
        self.prefixo = list(prefixo_comando)     # só para teste: ['python.exe', 'tor_falso.py']
        self.proc = None
        self._ok = threading.Event()
        self.log = []

    def torrc(self):
        linhas = [f'SocksPort 127.0.0.1:{self.porta}', f'DataDirectory {os.path.join(self.pasta_dados, "dados")}',
                  'ClientOnly 1', 'ExitRelay 0', 'AvoidDiskWrites 1', 'Log notice stdout']
        dados = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(self.exe))), 'data')
        for nome, chave in (('geoip', 'GeoIPFile'), ('geoip6', 'GeoIPv6File')):
            if os.path.isfile(os.path.join(dados, nome)):
                linhas.append(f'{chave} {os.path.join(dados, nome)}')
        if self.regiao_saida:
            if not re.fullmatch(r'[a-z]{2}', self.regiao_saida):
                raise ValueError('regiao_saida deve ser um código de país de 2 letras, ex.: br')
            linhas += [f'ExitNodes {{{self.regiao_saida}}}', 'StrictNodes 1']
        return '\n'.join(linhas) + '\n'

    @property
    def pronto(self):
        return self.proc is not None and self.proc.poll() is None and self._ok.is_set()

    def iniciar(self):
        if not self.prefixo and not os.path.isfile(self.exe):
            return {'ok': False, 'detalhe': f'tor.exe não encontrado em {self.exe}. O cliente Tor oficial (Tor Expert Bundle, torproject.org) '
                                            'precisa ser colocado nessa pasta; baixar é decisão do doug, o Pesquisador não baixa sozinho.'}
        os.makedirs(self.pasta_dados, exist_ok=True)
        rc = os.path.join(self.pasta_dados, 'torrc')
        with open(rc, 'w', encoding='utf-8') as f:
            f.write(self.torrc())
        flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
        self.proc = subprocess.Popen(self.prefixo + [self.exe, '-f', rc], stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, errors='replace', creationflags=flags)
        threading.Thread(target=self._ler, daemon=True).start()
        fim = time.time() + self.tempo_max
        while time.time() < fim:
            if self._ok.is_set():
                return {'ok': True, 'detalhe': f'Tor embutido pronto na porta {self.porta}'}
            if self.proc.poll() is not None:
                return {'ok': False, 'detalhe': 'o Tor encerrou ao iniciar: ' + ' | '.join(self.log[-3:])}
            time.sleep(0.2)
        self.parar()
        return {'ok': False, 'detalhe': f'o Tor não chegou a 100% em {self.tempo_max} s (rede bloqueada ou sem internet?)'}

    def _ler(self):
        for linha in self.proc.stdout:
            self.log.append(linha.strip())
            if 'Bootstrapped 100%' in linha:
                self._ok.set()

    def parar(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self._ok.clear()
