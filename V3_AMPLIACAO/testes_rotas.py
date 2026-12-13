# -*- coding: utf-8 -*-
"""Testes das ROTAS (Tor embutido, proxies do doug, alternativas) - 22/11/2026, Claude, infraestrutura. Tudo local, nada sai do PC.
Uso: python -I testes_rotas.py"""
import base64
import json
import os
import socket
import sys
import tempfile
import threading

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import camada_busca as cb
import testes_camada_busca as T
import tor_embutido as te

CONTA = {'ok': 0, 'falha': 0}
FALHAS = []


def confere(nome, cond, detalhe=''):
    CONTA['ok' if cond else 'falha'] += 1
    if not cond:
        FALHAS.append(f'{nome} {detalhe}')
    print(('OK    ' if cond else 'FALHA ') + nome + (f'  [{detalhe}]' if detalhe and not cond else ''))


class SiteExtra(T.Site):
    def do_GET(self):
        if self.path == '/proibido':
            T.ACESSOS.append((self.headers.get('Host'), self.path, None, None))
            return self._resp(403, b'negado')
        if self.path == '/ua':
            return self._resp(200, (self.headers.get('User-Agent') or '').encode(), 'text/plain')
        return super().do_GET()


class ProxyFalso(threading.Thread):
    """SOCKS5 (com usuário/senha) ou HTTP CONNECT falso; liga tudo ao site local e anota nome pedido, credenciais e contagem."""

    def __init__(self, porta_site, tipo='socks5'):
        super().__init__(daemon=True)
        self.srv = socket.socket()
        self.srv.bind(('127.0.0.1', 0))
        self.srv.listen(10)
        self.porta, self.porta_site, self.tipo = self.srv.getsockname()[1], porta_site, tipo
        self.nomes, self.cred, self.conexoes = [], [], 0

    def run(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            self.conexoes += 1
            threading.Thread(target=self.atende, args=(c,), daemon=True).start()

    def atende(self, c):
        try:
            if self.tipo == 'socks5':
                c.recv(1)
                n = c.recv(1)[0]
                m = c.recv(n)
                if b'\x02' in m:
                    c.sendall(b'\x05\x02')
                    c.recv(1)
                    u = c.recv(c.recv(1)[0]).decode()
                    p = c.recv(c.recv(1)[0]).decode()
                    self.cred.append((u, p))
                    c.sendall(b'\x01\x00')
                else:
                    c.sendall(b'\x05\x00')
                c.recv(4)
                self.nomes.append(c.recv(c.recv(1)[0]).decode())
                c.recv(2)
                c.sendall(b'\x05\x00\x00\x01' + b'\x00' * 6)
            else:
                dados = b''
                while b'\r\n\r\n' not in dados:
                    dados += c.recv(1024)
                linhas = dados.decode().split('\r\n')
                self.nomes.append(linhas[0].split()[1].split(':')[0])
                for ln in linhas:
                    if ln.lower().startswith('proxy-authorization: basic '):
                        self.cred.append(tuple(base64.b64decode(ln.split()[-1]).decode().split(':', 1)))
                c.sendall(b'HTTP/1.1 200 Connection established\r\n\r\n')
            s = socket.create_connection(('127.0.0.1', self.porta_site))
            threading.Thread(target=T.Socks5Falso.ponte, args=(c, s), daemon=True).start()
            T.Socks5Falso.ponte(s, c)
        except Exception:
            c.close()


TOR_FALSO = r'''
import re, socket, sys, threading
rc = open(sys.argv[sys.argv.index('-f') + 1], encoding='utf-8').read()
porta = int(re.search(r'SocksPort 127.0.0.1:(\d+)', rc).group(1))
site = int(open(sys.argv[0] + '.site').read())
srv = socket.socket(); srv.bind(('127.0.0.1', porta)); srv.listen(5)
def ponte(a, b):
    try:
        while True:
            d = a.recv(4096)
            if not d: break
            b.sendall(d)
    except Exception: pass
    finally:
        for x in (a, b):
            try: x.shutdown(socket.SHUT_RDWR)
            except Exception: pass
def atende(c):
    c.recv(1); n = c.recv(1)[0]; m = c.recv(n)
    if b'\x02' in m:
        c.sendall(b'\x05\x02'); c.recv(1); c.recv(c.recv(1)[0]); c.recv(c.recv(1)[0]); c.sendall(b'\x01\x00')
    else: c.sendall(b'\x05\x00')
    c.recv(4); c.recv(c.recv(1)[0]); c.recv(2)
    c.sendall(b'\x05\x00\x00\x01' + b'\x00' * 6)
    s = socket.create_connection(('127.0.0.1', site))
    threading.Thread(target=ponte, args=(c, s), daemon=True).start(); ponte(s, c)
print('Bootstrapped 5% (conn)', flush=True)
print('Bootstrapped 100% (done): Done', flush=True)
while True:
    c, _ = srv.accept()
    threading.Thread(target=atende, args=(c,), daemon=True).start()
'''


def main():
    site = T.sobe(SiteExtra)
    ps = site.server_address[1]
    rel = T.Relogio()
    onion = 'b' * 56 + '.onion'
    dns = {'publico.teste': ['93.184.216.34']}
    res = lambda h, p: dns[h] if h in dns else (_ for _ in ()).throw(cb.ErroRede('dns', h))
    base_cfg = {'respeitar_robots': False, 'intervalo_web': 0, 'intervalo_onion': 0, 'intervalo_lan': 0}

    # 1. Tor embutido: sem o executável, diz o que falta e não baixa nada
    pasta = tempfile.mkdtemp(prefix='pesq_tor_')
    t0 = te.TorEmbutido(os.path.join(pasta, 'tor', 'tor.exe'), os.path.join(pasta, 'dados'))
    r = t0.iniciar()
    confere('Tor embutido sem tor.exe: avisa e NÃO baixa nada', not r['ok'] and 'decisão do doug' in r['detalhe'] and not os.path.exists(os.path.join(pasta, 'tor')))
    rc = te.TorEmbutido('x', pasta, regiao_saida='br').torrc()
    confere('torrc: só cliente, porta própria 9250, sem retransmitir', 'ClientOnly 1' in rc and 'ExitRelay 0' in rc and '127.0.0.1:9250' in rc and 'ORPort' not in rc)
    confere('torrc: região de saída pedida vira ExitNodes {br}', 'ExitNodes {br}' in rc and 'StrictNodes 1' in rc)
    try:
        te.TorEmbutido('x', pasta, regiao_saida='br}; Log').torrc()
        ok = False
    except ValueError:
        ok = True
    confere('região inválida (injeção no torrc) é recusada', ok)

    # 2. Tor embutido de mentira (um script Python no papel do tor.exe): sobe, serve .onion, para
    fake = os.path.join(pasta, 'tor_falso.py')
    open(fake, 'w', encoding='utf-8').write(TOR_FALSO)
    open(fake + '.site', 'w').write(str(ps))
    emb = te.TorEmbutido(sys.executable, os.path.join(pasta, 'dados'), porta=19250, tempo_max=30, prefixo_comando=[sys.executable, '-I', fake])
    emb.exe = fake
    emb.prefixo = [sys.executable, '-I']
    r = emb.iniciar()
    confere('Tor embutido (falso) chega a "Bootstrapped 100%"', r['ok'] and emb.pronto, str(r))
    b = cb.Buscador({**base_cfg, 'onion_ligado': True, 'tor_portas': [1]}, resolver=res, relogio=rel.agora, dormir=rel.dorme)
    b.tor_emb = emb
    pg = b.buscar_pagina(f'http://{onion}/ola')
    confere('.onion lido pelo Tor EMBUTIDO (nenhum Tor externo nas portas 9050/9150 usado)', pg['decisao'] == 'lido' and pg['rota'] == 'tor', str(pg['decisao']) + str(pg['detalhe']))
    confere('Pesquisador não precisa de navegador nem de Tor aberto à parte', cb.tor_disponivel({'tor_portas': [1]}) is None)
    pg = b.buscar_pagina('http://publico.teste/ola', rota='tor')
    confere('internet aberta pelo Tor fica DESLIGADA até o doug ligar', pg['decisao'] == 'rota_desligada')
    b.cfg['web_pelo_tor'] = True
    pg = b.buscar_pagina('http://publico.teste/ola', rota='tor')
    confere('com web_pelo_tor ligado, a internet aberta sai pela rota Tor', pg['decisao'] == 'lido' and pg['rota'] == 'tor', str(pg['decisao']))
    emb.parar()
    confere('Tor embutido para quando o Pesquisador pede', not emb.pronto)

    # 3. proxies do próprio doug
    pxs = ProxyFalso(ps, 'socks5')
    pxs.start()
    pxh = ProxyFalso(ps, 'http')
    pxh.start()
    rotas = {'socks_br': {'tipo': 'socks5', 'host': '127.0.0.1', 'porta': pxs.porta, 'usuario': 'meuuser', 'senha': 'minhasenha', 'regiao': 'br'},
             'http_us': {'tipo': 'http', 'host': '127.0.0.1', 'porta': pxh.porta, 'usuario': 'u2', 'senha': 'p2', 'regiao': 'us'},
             'morto': {'tipo': 'socks5', 'host': '127.0.0.1', 'porta': 1}}
    b = cb.Buscador({**base_cfg, 'rotas': rotas}, resolver=res, relogio=rel.agora, dormir=rel.dorme)
    pg = b.buscar_pagina('http://publico.teste/ola', rota='socks_br')
    confere('proxy SOCKS5 do doug: lê e entrega o NOME ao proxy (não resolve no PC)', pg['decisao'] == 'lido' and 'publico.teste' in pxs.nomes, str(pg['decisao']))
    confere('credencial do proxy dele vai só ao proxy dele', ('meuuser', 'minhasenha') in pxs.cred)
    pg = b.buscar_pagina('http://publico.teste/ola', rota='http_us')
    confere('proxy HTTP (CONNECT) do doug funciona', pg['decisao'] == 'lido' and 'publico.teste' in pxh.nomes and ('u2', 'p2') in pxh.cred, str(pg['decisao']))
    pg = b.buscar_pagina('http://publico.teste/ua', rota='socks_br')
    confere('identidade honesta: User-Agent do Pesquisador, sem fingir navegador de outra pessoa', pg['corpo'].decode().startswith('PesquisadorNerael'))
    pg = b.buscar_pagina('http://publico.teste/ola', rota='inexistente')
    confere('rota que não existe é recusada com clareza', pg['decisao'] == 'rota_desconhecida')

    # 4. alternativas: só quando a REDE falha
    b = cb.Buscador({**base_cfg, 'rotas': rotas, 'rotas_alternativas': ['socks_br']}, resolver=res, relogio=rel.agora, dormir=rel.dorme)
    pg = b.buscar_pagina('http://publico.teste/ola', rota='morto')
    confere('proxy fora do ar: tenta a rota alternativa e lê', pg['decisao'] == 'lido' and len(pg['rotas_tentadas']) == 2, str(pg.get('rotas_tentadas')) + str(pg['decisao']))
    antes = pxs.conexoes
    b = cb.Buscador({**base_cfg, 'rotas': rotas, 'rotas_alternativas': ['socks_br']}, resolver=res, relogio=rel.agora, dormir=rel.dorme)
    pg = b.buscar_pagina('http://publico.teste/proibido', rota='http_us')
    confere('403 do site: NÃO troca de rota para tentar de novo (isso seria driblar bloqueio)', pg['decisao'] == 'sem_permissao' and len(pg['rotas_tentadas']) == 1 and pxs.conexoes == antes, str(pg.get('rotas_tentadas')))
    # robots com Disallow também não gera troca de rota
    # 5. rede local ignora proxy
    b = cb.Buscador({**base_cfg, 'rotas': rotas, 'rota_padrao': 'socks_br', 'lan_lista_branca': ['127.0.0.0/8']}, relogio=rel.agora, dormir=rel.dorme)
    antes = pxs.conexoes
    pg = b.buscar_pagina(f'http://127.0.0.1:{ps}/ola')
    confere('rede local nunca sai por proxy (vai direto)', pg['decisao'] == 'lido' and pg['rota'] == 'direta' and pxs.conexoes == antes, str(pg['decisao']))

    total = CONTA['ok'] + CONTA['falha']
    print(f'\nRESULTADO: {CONTA["ok"]} de {total} testes passaram, {CONTA["falha"]} falharam')
    for f in FALHAS:
        print('  -', f)
    json.dump({'passaram': CONTA['ok'], 'total': total, 'falhas': FALHAS}, open(os.path.join(AQUI, 'RESULTADO_TESTES_ROTAS.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0 if not CONTA['falha'] else 1


if __name__ == '__main__':
    sys.exit(main())
