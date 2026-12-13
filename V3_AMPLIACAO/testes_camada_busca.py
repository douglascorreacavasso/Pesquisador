# -*- coding: utf-8 -*-
"""Testes de comportamento da camada_busca (22/11/2026, Claude, infraestrutura). Tudo local: servidores falsos em 127.0.0.1,
um proxy SOCKS5 falso fazendo o papel do Tor, relógio falso. Nenhum pedido sai do PC (exceto com --vivo).
Uso: python -I testes_camada_busca.py [--vivo]"""
import http.server
import json
import os
import socket
import socketserver
import struct
import sys
import threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camada_busca as cb

CONTA = {'ok': 0, 'falha': 0}
FALHAS = []


def confere(nome, cond, detalhe=''):
    CONTA['ok' if cond else 'falha'] += 1
    if not cond:
        FALHAS.append(f'{nome} {detalhe}')
    print(('OK    ' if cond else 'FALHA ') + nome + (f'  [{detalhe}]' if detalhe and not cond else ''))


ACESSOS = []
ROBOTS = {'texto': 'User-agent: *\nDisallow: /privado/\n', 'status': 200}


class Site(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _resp(self, status, corpo=b'', tipo='text/html; charset=utf-8', extra=None):
        self.send_response(status)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(corpo)))
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        ACESSOS.append((self.headers.get('Host'), self.path, self.headers.get('Authorization'), self.headers.get('Cookie')))
        p = self.path
        if p == '/robots.txt':
            return self._resp(ROBOTS['status'], ROBOTS['texto'].encode(), 'text/plain')
        if p == '/ola':
            return self._resp(200, '<html><body>olá, página pública</body></html>'.encode())
        if p == '/privado/x':
            return self._resp(200, b'segredo')
        if p == '/login':
            return self._resp(401, b'precisa de senha')
        if p == '/paywall':
            return self._resp(402, b'pague')
        if p == '/formulario':
            return self._resp(200, b'<form><input type="password" name="s"></form>')
        if p == '/grande':
            return self._resp(200, b'a' * 5000, 'text/plain')
        if p == '/foto':
            return self._resp(200, b'\x89PNG....', 'image/png')
        if p == '/pesado':
            return self._resp(200, b'x', 'application/x-msdownload')
        if p == '/calma':
            return self._resp(429, b'', extra={'Retry-After': '30'})
        if p == '/salto-publico':
            return self._resp(302, b'', extra={'Location': 'http://exemplo-publico.teste/'})
        if p == '/salto-local':
            return self._resp(302, b'', extra={'Location': '/ola'})
        return self._resp(404, b'nada')


class Servidor(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def sobe(handler):
    s = Servidor(('127.0.0.1', 0), handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s


class Socks5Falso(threading.Thread):
    """Faz o papel do Tor: aceita SOCKS5 (com ou sem usuário/senha), lê o NOME pedido e liga ao site local de teste."""

    def __init__(self, porta_site):
        super().__init__(daemon=True)
        self.srv = socket.socket()
        self.srv.bind(('127.0.0.1', 0))
        self.srv.listen(5)
        self.porta = self.srv.getsockname()[1]
        self.porta_site = porta_site
        self.nomes, self.autenticou = [], []

    def run(self):
        while True:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.atende, args=(c,), daemon=True).start()

    def atende(self, c):
        try:
            c.recv(1)
            n = c.recv(1)[0]
            metodos = c.recv(n)
            if b'\x02' in metodos:
                c.sendall(b'\x05\x02')
                c.recv(1)
                u = c.recv(c.recv(1)[0])
                p = c.recv(c.recv(1)[0])
                self.autenticou.append((len(u), len(p)))
                c.sendall(b'\x01\x00')
            else:
                c.sendall(b'\x05\x00')
            c.recv(4)
            nome = c.recv(c.recv(1)[0]).decode()
            c.recv(2)
            self.nomes.append(nome)
            if nome.startswith('naoexiste'):
                c.sendall(b'\x05\xf0\x00\x01' + b'\x00' * 6)
                c.close()
                return
            c.sendall(b'\x05\x00\x00\x01' + b'\x00' * 6)
            s = socket.create_connection(('127.0.0.1', self.porta_site))
            a = threading.Thread(target=self.ponte, args=(c, s), daemon=True)
            a.start()
            self.ponte(s, c)
        except Exception:
            c.close()

    @staticmethod
    def ponte(a, b):
        try:
            while True:
                d = a.recv(4096)
                if not d:
                    break
                b.sendall(d)
        except Exception:
            pass
        finally:
            for x in (a, b):
                try:
                    x.shutdown(socket.SHUT_RDWR)
                except Exception:
                    pass


class Relogio:
    def __init__(self):
        self.t, self.dormiu = 1000.0, []

    def agora(self):
        return self.t

    def dorme(self, s):
        self.dormiu.append(s)
        self.t += s


def main(vivo=False):
    site = sobe(Site)
    porta = site.server_address[1]
    base = f'http://127.0.0.1:{porta}'
    rel = Relogio()
    cfg = {'lan_lista_branca': ['127.0.0.0/8'], 'intervalo_lan': 0.5}
    b = cb.Buscador(cfg, relogio=rel.agora, dormir=rel.dorme)

    # 1. classificação de endereços (resolvedor falso: nenhum DNS de verdade)
    dns = {'publico.teste': ['93.184.216.34'], 'intranet.local': ['192.168.0.10'], 'misto.teste': ['93.184.216.34', '10.0.0.5'],
           'rebind.teste': ['127.0.0.1']}
    res = lambda h, p: dns[h] if h in dns else (_ for _ in ()).throw(cb.ErroRede('dns', h))
    K = lambda u, c=None: cb.classificar_url(u, c, res)['classe']
    confere('classifica internet aberta', K('https://publico.teste/a') == 'web')
    confere('rede local fora da lista branca é bloqueada', K('http://intranet.local/') == 'bloqueado')
    confere('rede local na lista branca vira lan', K('http://intranet.local/', {'lan_lista_branca': ['intranet.local']}) == 'lan')
    confere('faixa CIDR na lista branca vale para IP literal', K('http://192.168.0.77/', {'lan_lista_branca': ['192.168.0.0/24']}) == 'lan')
    confere('IP literal local fora da lista é bloqueado', K('http://10.1.2.3/') == 'bloqueado')
    confere('nome que resolve para público e local ao mesmo tempo é bloqueado', K('http://misto.teste/') == 'bloqueado')
    confere('nome público que aponta para 127.0.0.1 (rebinding) é bloqueado', K('http://rebind.teste/') == 'bloqueado')
    confere('credenciais no endereço são recusadas', K('http://user:pw@publico.teste/') == 'bloqueado')
    confere('só http/https', K('ftp://publico.teste/') == 'bloqueado' and K('file:///C:/x') == 'bloqueado')
    onion = 'a' * 56 + '.onion'
    confere('onion v3 reconhecido', K(f'http://{onion}/') == 'onion')
    confere('onion v3 com subdomínio', K(f'http://www.{onion}/') == 'onion')
    confere('onion v2 (16 letras) recusado', K('http://expyuzz4wqqyqhjn.onion/') == 'bloqueado')

    # 2. página pública, cabeçalhos e nada de credencial
    r = b.buscar_pagina(base + '/ola')
    confere('lê página da rede local autorizada', r['decisao'] == 'lido' and r['status'] == 200 and r['bytes'] > 10, str(r['decisao']))
    confere('guarda sha256', bool(r['sha256']) and len(r['sha256']) == 64)
    confere('não manda Authorization nem Cookie', all(a[2] is None and a[3] is None for a in ACESSOS))

    # 3. robots.txt
    r = b.buscar_pagina(base + '/privado/x')
    confere('robots.txt: Disallow respeitado', r['decisao'] == 'bloqueado_robots' and not r['corpo'])
    ROBOTS['status'] = 500
    b2 = cb.Buscador(cfg, relogio=rel.agora, dormir=rel.dorme)
    confere('robots.txt com erro 5xx = não entra (RFC 9309)', b2.buscar_pagina(base + '/ola')['decisao'] == 'bloqueado_robots')
    ROBOTS['status'] = 404
    b3 = cb.Buscador(cfg, relogio=rel.agora, dormir=rel.dorme)
    confere('robots.txt 404 = pode entrar', b3.buscar_pagina(base + '/ola')['decisao'] == 'lido')
    ROBOTS['status'] = 200

    # 4. limite de taxa
    rel.dormiu.clear()
    b4 = cb.Buscador({**cfg, 'respeitar_robots': False, 'intervalo_lan': 3.0}, relogio=rel.agora, dormir=rel.dorme)
    b4.buscar_pagina(base + '/ola')
    b4.buscar_pagina(base + '/ola')
    confere('espera o intervalo entre dois pedidos ao mesmo site', rel.dormiu and abs(rel.dormiu[-1] - 3.0) < 1e-6, str(rel.dormiu))

    # 5. login, pagamento, formulário, 429: param e não insistem
    n0 = len(ACESSOS)
    r = b.buscar_pagina(base + '/login')
    confere('401 vira sem_permissao', r['decisao'] == 'sem_permissao' and 'login' in r['detalhe'])
    confere('401: um único pedido, sem nova tentativa', sum(1 for a in ACESSOS[n0:] if a[1] == '/login') == 1)
    confere('402 (pagamento) vira sem_permissao', b.buscar_pagina(base + '/paywall')['decisao'] == 'sem_permissao')
    r = b.buscar_pagina(base + '/formulario')
    confere('página com campo de senha é marcada e não é preenchida', r['decisao'] == 'lido_pagina_de_login' and r['tem_form_login'])
    r = b.buscar_pagina(base + '/calma')
    confere('429 vira limite_de_taxa e não insiste', r['decisao'] == 'limite_de_taxa' and '30' in r['detalhe'])

    # 6. tamanho e tipo
    b5 = cb.Buscador({**cfg, 'teto_bytes_lan': 1000}, relogio=rel.agora, dormir=rel.dorme)
    r = b5.buscar_pagina(base + '/grande')
    confere('teto de bytes corta e avisa', r['decisao'] == 'lido_truncado' and r['bytes'] == 1000 and r['truncado'])
    confere('imagem sem autorização não é baixada', b.buscar_pagina(base + '/foto')['decisao'] == 'midia_sem_autorizacao')
    confere('tipo executável não é aceito nem como mídia', b.buscar_pagina(base + '/pesado')['decisao'] in ('tipo_nao_permitido', 'midia_sem_autorizacao'))
    r = b.buscar_pagina(base + '/foto', aceitar_midia=True)
    confere('imagem com autorização do item vem', r['decisao'] == 'lido' and r['bytes'] > 0)
    q = b.salvar_quarentena(r, os.path.join(os.environ.get('TEMP', '.'), 'pesquisador_teste_quarentena'))
    confere('quarentena: nome provisório vira .quarentena com sha256', q and q['arquivo'].endswith('.quarentena') and os.path.exists(q['arquivo']))
    if q:
        os.remove(q['arquivo'])

    # 7. redirecionamento
    r = b.buscar_pagina(base + '/salto-publico')
    confere('redirecionamento rede local -> outro destino é revalidado', r['decisao'] in ('bloqueado', 'redirecionamento_bloqueado', 'erro_rede'), r['decisao'])
    confere('redirecionamento interno do mesmo site segue', b.buscar_pagina(base + '/salto-local')['decisao'] == 'lido')

    # 8. Tor / onion
    r = b.buscar_pagina(f'http://{onion}/ola')
    confere('onion vem DESLIGADO por padrão', r['decisao'] == 'onion_desligado')
    cfg_on = {**cfg, 'onion_ligado': True, 'tor_portas': [1]}      # porta 1: nada rodando = Tor ausente
    bo = cb.Buscador(cfg_on, relogio=rel.agora, dormir=rel.dorme)
    r = bo.buscar_pagina(f'http://{onion}/ola')
    confere('onion ligado mas sem Tor no PC: recusa e explica, sem tentar achar outro caminho', r['decisao'] == 'tor_ausente' and 'decisão do doug' in r['detalhe'])
    confere('sem Tor, nenhum pedido de rede foi feito', bo.pedidos == 0)
    socks = Socks5Falso(porta)
    socks.start()
    cfg_tor = {**cfg_on, 'tor_portas': [socks.porta], 'intervalo_onion': 0.0}
    bt = cb.Buscador(cfg_tor, relogio=rel.agora, dormir=rel.dorme)
    confere('detecta o proxy SOCKS5 do Tor rodando', cb.tor_disponivel(cfg_tor) == ('127.0.0.1', socks.porta))
    r = bt.buscar_pagina(f'http://{onion}/ola')
    confere('onion pelo proxy: lê a página', r['decisao'] == 'lido' and r['bytes'] > 10, str(r['decisao']) + str(r['detalhe']))
    confere('o NOME .onion foi entregue ao proxy (socks5h), não resolvido no PC', onion in socks.nomes)
    confere('circuito isolado: usuário/senha aleatórios enviados', bool(socks.autenticou) and all(a == (16, 16) for a in socks.autenticou))
    confere('onion respeita robots.txt também', bt.buscar_pagina(f'http://{onion}/privado/x')['decisao'] == 'bloqueado_robots')
    r = bt.buscar_pagina(f'http://{onion}/foto', aceitar_midia=True)
    confere('onion nunca baixa mídia, nem com aceitar_midia', r['decisao'] == 'midia_sem_autorizacao')
    r = bt.buscar_pagina('http://' + 'naoexiste'.ljust(56, 'a') + '.onion/')
    confere('serviço onion fora do ar vira erro legível', r['decisao'] == 'socks_240' and 'descritor' in r['detalhe'], r['decisao'])
    confere('limite de bytes do onion é menor que o da web', cb.CONFIG_PADRAO['teto_bytes_onion'] < cb.CONFIG_PADRAO['teto_bytes_web'])
    confere('intervalo do onion é maior que o da web', cb.CONFIG_PADRAO['intervalo_onion'] > cb.CONFIG_PADRAO['intervalo_web'])

    # 9. termos recusados
    confere('termo de abuso infantil é recusado antes de qualquer pedido', b.buscar_termo('onde achar child porn')['decisao'] == 'termo_recusado')
    confere('termo normal passa', b.buscar_termo('Bambu Lab A1 mini preço')['decisao'] == 'ok')

    # 10. relatório
    rep = b.relatorio()
    confere('relatório conta páginas, pedidos, bytes e decisões', rep['paginas'] > 5 and rep['pedidos_de_rede'] >= rep['paginas'] and 'sem_permissao' in rep['por_decisao'])

    if vivo:
        bv = cb.Buscador({})
        r = bv.buscar_pagina('https://example.com/')
        confere('VIVO: example.com lido pela internet aberta', r['decisao'] == 'lido' and r['classe'] == 'web', str(r['decisao']) + str(r['detalhe']))
        print('VIVO: tor rodando neste PC?', bool(cb.tor_disponivel()))

    total = CONTA['ok'] + CONTA['falha']
    print(f'\nRESULTADO: {CONTA["ok"]} de {total} testes passaram, {CONTA["falha"]} falharam')
    for f in FALHAS:
        print('  -', f)
    json.dump({'passaram': CONTA['ok'], 'total': total, 'falhas': FALHAS, 'vivo': vivo}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'RESULTADO_TESTES.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0 if not CONTA['falha'] else 1


if __name__ == '__main__':
    sys.exit(main('--vivo' in sys.argv))
