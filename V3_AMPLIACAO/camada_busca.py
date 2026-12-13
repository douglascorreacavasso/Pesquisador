# -*- coding: utf-8 -*-
"""Pesquisador V3 - camada de transporte e de regras (internet aberta, serviços .onion pela rede Tor e redes locais permitidas).

Infraestrutura escrita pelo Claude em 22/11/2026 (NÃO é aprendizado do Nerael). Só biblioteca padrão do Python:
nada foi instalado para escrever isto.

O que esta camada faz (e o que se recusa a fazer):
  * Classifica cada endereço: 'web' (internet aberta), 'onion' (só pela rede Tor), 'lan' (rede/intranet que o PC tem permissão
    de acessar, SÓ se o endereço estiver na lista branca do doug) ou 'bloqueado'.
  * Respeita robots.txt (RFC 9309: apenas 404/410 autorizam ausência; demais erros = não entra) e limite de taxa por site.
  * NUNCA entra com senha, cookie, token ou formulário: 401/402/403/407 e páginas de login viram "sem permissão", e param ali.
    Não há código aqui para burlar login, paywall, CAPTCHA ou segurança, e não deve haver.
  * Redirecionamento é revalidado a cada salto e não pode mudar de classe (internet -> rede local, ou .onion -> internet).
  * Endereço que resolve para rede local mas não está na lista branca é bloqueado (proteção contra SSRF / DNS rebinding):
    a conexão vai direto ao IP já conferido.
  * .onion: desligado por padrão (onion_ligado=False), só texto, nunca baixa imagem/vídeo/arquivo sozinho, e só abre se o Tor
    já estiver rodando no PC (127.0.0.1:9050 do tor.exe ou 9150 do Tor Browser). Esta camada NÃO instala nem inicia o Tor.
  * Termos de busca da lista de recusa (abuso sexual infantil) são recusados antes de qualquer pedido.

Uso:
    from camada_busca import Buscador
    b = Buscador({'lan_lista_branca': ['intranet.empresa.local', '192.168.0.0/24'], 'onion_ligado': False})
    r = b.buscar_pagina('https://pt.wikipedia.org/wiki/Tor_(rede_de_anonimato)')
    print(r['decisao'], r['status'], r['bytes'])

Cada pedido devolve um registro (dict) com decisão em texto claro; nada é lançado como exceção para quem chama.
"""
import hashlib
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import ssl
import struct
import time
from urllib import robotparser
from urllib.parse import urljoin, urlsplit
from regras_rede import separar, host_ascii, dispensa, alvo_http, ip_sensivel, origem
from politica_rede import Pausas, decisao_robots

VERSAO = 'PESQUISADOR_CAMADA_V3_2026-11-22'

CONFIG_PADRAO = {
    'user_agent': 'PesquisadorNerael/0.3 (pesquisa pessoal, uma pagina por vez, respeita robots.txt)',
    'intervalo_web': 2.0,          # segundos entre dois pedidos ao MESMO site
    'intervalos_host': {'api.gdeltproject.org': 5.5},   # 06/12/2026: o GDELT pede 1 pedido a cada 5 s; com 2 s respondia 'limite de taxa' em 7 de 12 pesquisas
    'intervalo_onion': 5.0,        # a rede Tor é de voluntários: mais devagar ainda
    'intervalo_lan': 0.5,
    'teto_bytes_web': 2_000_000,
    'teto_bytes_onion': 1_000_000,
    'teto_bytes_lan': 2_000_000,
    'timeout': 30.0,
    'max_redirecionamentos': 3,
    'robots_dispensado': [],       # prefixos de URL de APIs OFICIAIS que o doug autorizou a não passar pelo robots.txt (vazio = nenhuma)
    'respeitar_robots': True,      # vale também para .onion e rede local
    'onion_ligado': False,         # o doug liga de propósito (tela Configurações)
    'tor_portas': [9050, 9150],    # tor.exe e Tor Browser; só 127.0.0.1
    'rota_padrao': 'direta',       # direta | tor | nome de uma rota própria em 'rotas'
    'rotas': {},                   # proxies que o DOUG configurou: nome -> {tipo: socks5|http, host, porta, usuario, senha, regiao}
    'rotas_alternativas': [],      # tentadas SÓ quando a rede falha (timeout, recusou); NUNCA depois de 401/403/429/451 (isso seria driblar bloqueio)
    'web_pelo_tor': False,         # internet aberta pelo Tor (outra saída/região): o doug liga de propósito
    'tor_isolamento': True,        # circuito separado por pesquisa (usuário/senha SOCKS aleatórios, sem identificar ninguém)
    'lan_lista_branca': [],        # nomes, IPs ou faixas (CIDR) que o doug autorizou
    'tipos_texto': ['text/html', 'text/plain', 'application/json', 'application/xml', 'text/xml',
                    'application/xhtml+xml', 'application/rss+xml', 'application/atom+xml'],
    'tipos_midia_ok_na_web': False,   # imagem/vídeo/PDF: só com o modo 'midia' pedido pela tela e depois pela quarentena
    'termos_recusados': ['csam', 'child sexual abuse', 'child porn', 'pornografia infantil', 'abuso sexual infantil'],
}

_BASE32 = re.compile(r'^[a-z2-7]{56}$')
_FORM_SENHA = re.compile(rb'<input[^>]+type\s*=\s*["\']?password', re.I)
_TIPOS_MIDIA = ('image/', 'video/', 'audio/', 'application/pdf', 'application/zip', 'application/octet-stream')


class ErroRede(Exception):
    def __init__(self, tipo, detalhe=''):
        super().__init__(f'{tipo}: {detalhe}')
        self.tipo = tipo
        self.detalhe = detalhe


# ----------------------------------------------------------------------------- classificação de endereço
def _na_lista(alvo, lista):
    """alvo = nome ou IP. Casa nome exato/sufixo, IP exato ou faixa CIDR."""
    alvo = alvo.lower().rstrip('.')
    try:
        ip = ipaddress.ip_address(alvo)
    except ValueError:
        ip = None
    for item in lista:
        item = str(item).strip().lower().rstrip('.')
        if not item:
            continue
        if ip is not None:
            try:
                if ip in ipaddress.ip_network(item, strict=False):
                    return True
            except ValueError:
                pass
        elif alvo == item or alvo.endswith('.' + item):
            return True
    return False


def _resolver_padrao(host, porta):
    try:
        info = socket.getaddrinfo(host, porta, type=socket.SOCK_STREAM)
    except socket.gaierror as e:
        raise ErroRede('dns', str(e))
    return sorted({i[4][0] for i in info})


def classificar_url(url, cfg=None, resolver=None, porta_padrao=None):
    """Devolve {'classe': web|onion|lan|bloqueado, 'host', 'porta', 'tls', 'ips', 'motivo'}. Não faz pedido de rede (só DNS)."""
    cfg = {**CONFIG_PADRAO, **(cfg or {})}
    resolver = resolver or _resolver_padrao
    r = {'classe': 'bloqueado', 'host': None, 'porta': None, 'tls': False, 'ips': [], 'motivo': ''}
    try:
        sp = separar(url)
        host = host_ascii(sp.hostname)
        porta = sp.port or (443 if sp.scheme == 'https' else 80)
        r['tls'] = sp.scheme == 'https'
    except (ValueError, UnicodeError):
        r['motivo'] = 'endereço inválido ou não permitido'
        return r
    r['host'], r['porta'] = host, porta
    if host.endswith('.onion'):
        rotulos = host.split('.')
        if len(rotulos) >= 2 and _BASE32.match(rotulos[-2]):
            r['classe'] = 'onion'
            r['motivo'] = 'serviço onion v3 (só pela rede Tor)'
        else:
            r['motivo'] = '.onion inválido ou da versão 2 (desativada em 2021)'
        return r
    try:
        ips = [host] if _eh_ip(host) else resolver(host, porta)
    except ErroRede as e:
        r['motivo'] = f'nome não resolve ({e.detalhe})'
        return r
    r['ips'] = ips
    if not ips:
        r['motivo'] = 'nome sem endereços IP'
        return r
    try:
        privados = [i for i in ips if ip_sensivel(i) or not ipaddress.ip_address(i).is_global]
        if any(ip_sensivel(i) and not _na_lista(i, cfg['lan_lista_branca']) for i in ips):
            r['motivo'] = 'IP sensível exige autorização explícita por IP ou faixa'
            return r
    except (ValueError, TypeError):
        r['motivo'] = 'resposta DNS inválida'
        return r
    if privados:
        if len(privados) != len(ips):
            r['motivo'] = 'nome resolve para endereço público E local ao mesmo tempo (suspeito)'
            return r
        if _na_lista(host, cfg['lan_lista_branca']) or all(_na_lista(i, cfg['lan_lista_branca']) for i in ips):
            r['classe'] = 'lan'
            r['motivo'] = 'rede local na lista branca do doug'
        else:
            r['motivo'] = 'rede local FORA da lista branca (recusado)'
        return r
    r['classe'] = 'web'
    r['motivo'] = 'internet aberta'
    return r


def _eh_ip(s):
    try:
        ipaddress.ip_address(s)
        return True
    except ValueError:
        return False


# ----------------------------------------------------------------------------- Tor (SOCKS5 com nome resolvido pelo Tor)
_ERROS_SOCKS = {1: 'falha geral', 2: 'regra do Tor proibiu', 3: 'rede inalcançável', 4: 'site inalcançável', 5: 'recusou a conexão',
                6: 'tempo esgotado', 7: 'comando não suportado', 8: 'tipo de endereço não suportado',
                0xF0: 'descritor do onion não encontrado (serviço fora do ar?)', 0xF1: 'descritor do onion inválido',
                0xF2: 'ponto de introdução falhou', 0xF3: 'ponto de encontro falhou', 0xF4: 'endereço onion inválido',
                0xF5: 'o onion exige autorização do cliente (não tenho; paro aqui)', 0xF6: 'conexão ao onion falhou',
                0xF7: 'tempo esgotado ao esperar o serviço onion'}


def _receber(s, n):
    buf = b''
    while len(buf) < n:
        parte = s.recv(n - len(buf))
        if not parte:
            raise ErroRede('socks', 'proxy fechou a conexão no meio da negociação')
        buf += parte
    return buf


def abrir_socks5h(proxy, host, porta, timeout=30.0, isolamento=True, credenciais=None):
    """Conecta a host:porta pelo proxy SOCKS5 deixando o PROXY resolver o nome (socks5h): o nome .onion nunca vai ao DNS do PC."""
    try:
        s = socket.create_connection(proxy, timeout=timeout)
    except OSError as e:
        raise ErroRede('tor_ausente', f'sem resposta em {proxy[0]}:{proxy[1]} ({e})')
    try:
        s.settimeout(timeout)
        s.sendall(b'\x05\x01\x02' if (isolamento or credenciais) else b'\x05\x01\x00')
        v, metodo = _receber(s, 2)
        if v != 5:
            raise ErroRede('socks', 'resposta que não é SOCKS5')
        if metodo == 2:
            u, p = ((credenciais[0].encode(), credenciais[1].encode()) if credenciais
                    else (secrets.token_hex(8).encode(), secrets.token_hex(8).encode()))
            s.sendall(b'\x01' + bytes([len(u)]) + u + bytes([len(p)]) + p)
            if _receber(s, 2)[1] != 0:
                raise ErroRede('socks', 'proxy recusou o isolamento por circuito')
        elif metodo != 0:
            raise ErroRede('socks', f'método de autenticação {metodo} não suportado')
        nome = host.encode('idna')
        s.sendall(b'\x05\x01\x00\x03' + bytes([len(nome)]) + nome + struct.pack('>H', porta))
        v, resp, _, atyp = _receber(s, 4)
        if resp != 0:
            raise ErroRede('socks_' + str(resp), _ERROS_SOCKS.get(resp, f'código {resp}'))
        _receber(s, {1: 4, 4: 16}.get(atyp, 0) + 2) if atyp != 3 else _receber(s, _receber(s, 1)[0] + 2)
        return s
    except Exception:
        s.close()
        raise


def abrir_http_connect(proxy, host, porta, timeout=30.0, credenciais=None):
    """Túnel por proxy HTTP (CONNECT). O proxy é do doug; a senha dele é só do proxy dele, nunca de site."""
    try:
        s = socket.create_connection(proxy, timeout=timeout)
    except OSError as e:
        raise ErroRede('proxy_ausente', f'sem resposta em {proxy[0]}:{proxy[1]} ({e})')
    try:
        s.settimeout(timeout)
        CRLF = b'\r\n'
        cab = f'CONNECT {host}:{porta} HTTP/1.1' + '\r\n' + f'Host: {host}:{porta}' + '\r\n'
        if credenciais:
            import base64
            cab += 'Proxy-Authorization: Basic ' + base64.b64encode(f'{credenciais[0]}:{credenciais[1]}'.encode()).decode() + '\r\n'
        s.sendall((cab + '\r\n').encode())
        resp = b''
        while b'\r\n\r\n' not in resp and len(resp) < 8192:
            parte = s.recv(1024)
            if not parte:
                break
            resp += parte
        linha = resp.split(CRLF, 1)[0].decode('latin-1')
        if ' 200' not in linha:
            raise ErroRede('proxy_recusou', linha[:80])
        return s
    except Exception:
        s.close()
        raise


def tor_disponivel(cfg=None, tempo=1.5):
    """Procura um proxy SOCKS5 do Tor JÁ rodando em 127.0.0.1. Devolve ('127.0.0.1', porta) ou None. Não instala nem inicia nada."""
    cfg = {**CONFIG_PADRAO, **(cfg or {})}
    for porta in cfg['tor_portas']:
        try:
            with socket.create_connection(('127.0.0.1', porta), timeout=tempo) as s:
                s.settimeout(tempo)
                s.sendall(b'\x05\x01\x00')
                if s.recv(2) == b'\x05\x00':
                    return ('127.0.0.1', porta)
        except OSError:
            continue
    return None


# ----------------------------------------------------------------------------- pedido HTTP de baixo nível
class _Conn(http.client.HTTPConnection):
    def __init__(self, host, porta, fabrica_socket, tls, timeout):
        super().__init__(host, porta, timeout=timeout)
        self._fabrica, self._tls = fabrica_socket, tls

    def connect(self):
        s = self._fabrica()
        try:
            if self._tls:
                ctx = ssl.create_default_context()
                ctx.minimum_version = ssl.TLSVersion.TLSv1_2
                s = ctx.wrap_socket(s, server_hostname=self.host)
            self.sock = s
        except BaseException:
            s.close()
            raise


class Buscador:
    def __init__(self, config=None, resolver=None, relogio=time.monotonic, dormir=time.sleep):
        self.cfg = {**CONFIG_PADRAO, **(config or {})}
        self.resolver = resolver or _resolver_padrao
        self._relogio, self._dormir = relogio, dormir
        self._pausas = Pausas(relogio)
        self._ultimo = {}            # host -> instante do último pedido
        self._robots = {}            # (esquema, host, porta) -> ('todos'|'nenhum'|RobotFileParser)
        self._rota_atual = None
        self.tor_emb = None          # TorEmbutido (tor_embutido.py), se o doug autorizou
        self.pedidos = 0             # pedidos de rede feitos (inclui robots.txt) - para o relatório
        self.registro = []

    # -- regras gerais
    def termo_recusado(self, texto):
        t = (texto or '').lower()
        return any(x in t for x in self.cfg['termos_recusados'])

    def _esperar(self, host, classe):
        intervalo = max(self.cfg['intervalo_' + classe], (self.cfg.get('intervalos_host') or {}).get(host, 0))
        restante = self._pausas.restante(host)
        if restante > 60:
            raise ErroRede('site_em_pausa', 'servidor pediu pausa longa; não insisto')
        if restante:
            self._dormir(restante)
        agora = self._relogio()
        ult = self._ultimo.get(host)
        if ult is not None and agora - ult < intervalo:
            self._dormir(intervalo - (agora - ult))
        self._ultimo[host] = self._relogio()

    def _proxy_tor(self):
        emb = getattr(self, 'tor_emb', None)
        if emb is not None and emb.pronto:
            return ('127.0.0.1', emb.porta)
        return tor_disponivel(self.cfg)

    def _nome_rota(self, c):
        if c['classe'] == 'onion':
            return 'tor'                    # .onion só existe pelo Tor
        if c['classe'] == 'lan':
            return 'direta'                 # rede local nunca sai por proxy
        return self._rota_atual or self.cfg['rota_padrao']

    def _fabrica(self, c):
        rota = self._nome_rota(c)
        if rota == 'tor':
            if c['classe'] != 'onion' and not self.cfg['web_pelo_tor']:
                raise ErroRede('rota_desligada', 'internet aberta pelo Tor está desligada nas configurações')
            proxy = self._proxy_tor()
            if not proxy:
                raise ErroRede('tor_ausente', 'o Tor (embutido ou externo) não está rodando')
            return lambda: abrir_socks5h(proxy, c['host'], c['porta'], self.cfg['timeout'], self.cfg['tor_isolamento'])
        if rota != 'direta':
            r = self.cfg['rotas'].get(rota)
            if not r:
                raise ErroRede('rota_desconhecida', rota)
            cred = (r['usuario'], r.get('senha', '')) if r.get('usuario') else None
            prox = (r['host'], int(r['porta']))
            if r.get('tipo', 'socks5') == 'http':
                return lambda: abrir_http_connect(prox, c['host'], c['porta'], self.cfg['timeout'], cred)
            return lambda: abrir_socks5h(prox, c['host'], c['porta'], self.cfg['timeout'], False, cred)
        ip = c['ips'][0]            # conecta no IP que acabei de conferir (não resolve o nome de novo)
        return lambda: socket.create_connection((ip, c['porta']), timeout=self.cfg['timeout'])

    def _baixar(self, url, teto, aceitar_midia=False, robots=False):
        """Um pedido GET (com redirecionamentos revalidados). Devolve dict com status, cabeçalhos, corpo, truncado, url_final, classe."""
        atual, classe_inicial = url, None
        for salto in range(self.cfg['max_redirecionamentos'] + 1):
            c = classificar_url(atual, self.cfg, self.resolver)
            if c['classe'] == 'bloqueado':
                raise ErroRede('bloqueado', c['motivo'])
            if classe_inicial is None:
                classe_inicial = c['classe']
            elif c['classe'] != classe_inicial:
                raise ErroRede('redirecionamento_bloqueado', f'tentou mudar de {classe_inicial} para {c["classe"]}')
            if c['classe'] == 'onion' and not self.cfg['onion_ligado']:
                raise ErroRede('onion_desligado', 'o acesso a .onion está desligado nas configurações')
            if salto:
                if robots:
                    if origem(separar(atual)) != origem(separar(url)):
                        raise ErroRede('redirecionamento_bloqueado', 'robots.txt redirecionado para outra origem')
                elif not self._pode_entrar(atual, c['classe']):
                    raise ErroRede('bloqueado_robots', 'robots.txt do destino não permite')
            self._esperar(c['host'], c['classe'])
            self.pedidos += 1
            conn = _Conn(c['host'], c['porta'], self._fabrica(c), c['tls'], self.cfg['timeout'])
            try:
                path = alvo_http(atual)
                conn.request('GET', path, headers={'User-Agent': self.cfg['user_agent'], 'Accept-Encoding': 'identity',
                                                   'Accept': '*/*', 'DNT': '1', 'Connection': 'close'})
                resp = conn.getresponse()
                cab = {k.lower(): v for k, v in resp.getheaders()}
                self._pausas.registrar(c['host'], resp.status, cab, time.time())
                if resp.status in (301, 302, 303, 307, 308) and cab.get('location'):
                    proximo = urljoin(atual, cab['location'])
                    if c['tls'] and urlsplit(proximo).scheme != 'https':
                        raise ErroRede('redirecionamento_bloqueado', 'rebaixamento de HTTPS não permitido')
                    atual = proximo
                    continue
                tipo = cab.get('content-type', '').split(';')[0].strip().lower()
                corpo, truncado = b'', False
                if resp.status == 200:
                    eh_midia = tipo.startswith(_TIPOS_MIDIA)
                    if not robots and eh_midia and not aceitar_midia:
                        raise ErroRede('midia_sem_autorizacao', f'tipo {tipo}: só link e metadados; baixar passa pela quarentena item por item')
                    if not robots and tipo and not eh_midia and tipo not in self.cfg['tipos_texto']:
                        raise ErroRede('tipo_nao_permitido', tipo)
                    corpo = resp.read(teto + 1)
                    if len(corpo) > teto:
                        corpo, truncado = corpo[:teto], True
                return {'status': resp.status, 'cabecalhos': cab, 'corpo': corpo, 'truncado': truncado,
                        'url_final': atual, 'classe': c['classe'], 'tipo': tipo}
            except (socket.timeout, TimeoutError):
                raise ErroRede('tempo_esgotado', atual)
            except ssl.SSLError as e:
                raise ErroRede('erro_tls', str(e))
            except (OSError, http.client.HTTPException) as e:
                raise ErroRede('erro_rede', str(e))
            finally:
                conn.close()
        raise ErroRede('redirecionamento_bloqueado', 'redirecionamentos demais')

    # -- robots.txt (RFC 9309)
    def _pode_entrar(self, url, classe):
        if not self.cfg['respeitar_robots'] or dispensa(url, self.cfg['robots_dispensado']):
            return True
        sp = separar(url)
        chave = origem(sp)
        if chave not in self._robots:
            alvo = f'{sp.scheme}://{sp.netloc}/robots.txt'
            try:
                r = self._baixar(alvo, 500_000, robots=True)
                decisao = decisao_robots(r['status'], r['truncado'])
                if decisao == 'interpretar':
                    rp = robotparser.RobotFileParser()
                    try:
                        texto = r['corpo'].decode('utf-8-sig')
                        if '\x00' in texto:
                            raise ValueError('robots inválido')
                        rp.parse(texto.splitlines())
                        self._robots[chave] = rp
                    except (ValueError, UnicodeError):
                        self._robots[chave] = 'nenhum'
                elif decisao == 'todos':
                    self._robots[chave] = 'todos'
                elif r['status'] in (429, 503):
                    return False  # não cristalizar bloqueio temporário no cache
                else:
                    self._robots[chave] = 'nenhum'
            except ErroRede:
                raise   # site fora do ar / sem Tor / bloqueado: não entra (RFC 9309) e o registro mostra a causa verdadeira
        v = self._robots[chave]
        if v == 'todos':
            return True
        if v == 'nenhum':
            return False
        return v.can_fetch(self.cfg['user_agent'], url)

    # -- API principal
    def buscar_pagina(self, url, aceitar_midia=False, rota=None):
        t0 = time.time()
        reg = {'url': url, 'classe': None, 'decisao': None, 'status': None, 'bytes': 0, 'sha256': None, 'truncado': False,
               'tem_form_login': False, 'url_final': url, 'segundos': 0.0, 'quando': time.strftime('%Y-%m-%d %H:%M:%S'),
               'corpo': b'', 'detalhe': ''}
        try:
            c = classificar_url(url, self.cfg, self.resolver)
            reg['classe'] = c['classe']
            if c['classe'] == 'bloqueado':
                raise ErroRede('bloqueado', c['motivo'])
            if c['classe'] == 'onion' and not self.cfg['onion_ligado']:
                raise ErroRede('onion_desligado', 'acesso a .onion desligado nas configurações (liga o doug)')
            if c['classe'] == 'onion' and not self._proxy_tor():
                raise ErroRede('tor_ausente', 'Tor não está rodando neste PC; instalar é decisão do doug')
            teto = self.cfg['teto_bytes_' + c['classe']]
            # rotas: a principal e, SÓ se a rede falhar (timeout, recusou, proxy fora do ar), as alternativas. Bloqueio do site
            # (401/403/429/451, robots) NUNCA troca de rota: trocar de saída para driblar bloqueio não é feito aqui.
            ordem = [rota or self.cfg['rota_padrao']] + [x for x in self.cfg['rotas_alternativas'] if x != (rota or self.cfg['rota_padrao'])]
            if c['classe'] != 'web':
                ordem = ordem[:1]
            ultimo_erro, r = None, None
            for nome in ordem:
                self._rota_atual = nome
                reg['rota'] = self._nome_rota(c)
                reg.setdefault('rotas_tentadas', []).append(reg['rota'])
                try:
                    if not self._pode_entrar(url, c['classe']):
                        raise ErroRede('bloqueado_robots', 'robots.txt do site não permite (ou o site não respondeu)')
                    r = self._baixar(url, teto, aceitar_midia=aceitar_midia and c['classe'] != 'onion')
                    break
                except ErroRede as e:
                    ultimo_erro = e
                    if e.tipo not in ('erro_rede', 'tempo_esgotado', 'proxy_ausente', 'tor_ausente') and not e.tipo.startswith('socks_'):
                        raise
            self._rota_atual = None
            if r is None:
                raise ultimo_erro
            reg.update(status=r['status'], content_type=r['cabecalhos'].get('content-type', ''), url_final=r['url_final'], truncado=r['truncado'], corpo=r['corpo'],
                       bytes=len(r['corpo']), sha256=hashlib.sha256(r['corpo']).hexdigest() if r['corpo'] else None)
            if r['status'] in (401, 402, 403, 407, 451):
                reg['decisao'] = 'sem_permissao'
                reg['detalhe'] = {401: 'exige login', 402: 'exige pagamento', 403: 'acesso negado', 407: 'exige proxy autenticado', 451: 'indisponível por motivo legal'}[r['status']] + \
                                 '; não tento entrar, só registro'
            elif r['status'] == 429:
                reg['decisao'] = 'limite_de_taxa'
                reg['detalhe'] = 'o site pediu calma (Retry-After: %s); espero e não insisto' % r['cabecalhos'].get('retry-after', '?')
            elif r['status'] >= 500:
                reg['decisao'] = 'erro_servidor'
            elif r['status'] == 200:
                reg['tem_form_login'] = bool(_FORM_SENHA.search(r['corpo']))
                reg['decisao'] = 'lido_truncado' if r['truncado'] else ('lido_pagina_de_login' if reg['tem_form_login'] else 'lido')
                if reg['tem_form_login']:
                    reg['detalhe'] = 'a página tem campo de senha; não preencho nada'
            else:
                reg['decisao'] = f'status_{r["status"]}'
        except ErroRede as e:
            reg['decisao'], reg['detalhe'] = e.tipo, e.detalhe
        except Exception as e:
            reg['decisao'], reg['detalhe'] = 'erro_interno', type(e).__name__
        finally:
            self._rota_atual = None
        reg['segundos'] = round(time.time() - t0, 3)
        self.registro.append({k: v for k, v in reg.items() if k != 'corpo'})
        return reg

    def buscar_termo(self, termo):
        """Porta de entrada de um termo de busca: só a checagem de recusa. Quem consulta o buscador é a camada de fontes (SearXNG, Ahmia...)."""
        if self.termo_recusado(termo):
            return {'decisao': 'termo_recusado', 'detalhe': 'tema fora do que o Pesquisador faz; nenhum pedido foi feito'}
        return {'decisao': 'ok'}

    def salvar_quarentena(self, reg, pasta):
        """Grava o corpo com nome provisório (.baixando), confere o tamanho e o SHA-256 e só então dá o nome final. Não abre nem executa."""
        os.makedirs(pasta, exist_ok=True)
        if not reg.get('corpo'):
            return None
        sha = hashlib.sha256(reg['corpo']).hexdigest()
        prov = os.path.join(pasta, sha[:16] + '.baixando')
        with open(prov, 'wb') as f:
            f.write(reg['corpo'])
        if os.path.getsize(prov) != len(reg['corpo']):
            os.remove(prov)
            return None
        final = os.path.join(pasta, sha[:16] + '.quarentena')
        os.replace(prov, final)
        return {'arquivo': final, 'sha256': sha, 'estado': 'quarentena (Defender ainda não verificou)'}

    def relatorio(self):
        cont = {}
        for r in self.registro:
            cont[r['decisao']] = cont.get(r['decisao'], 0) + 1
        return {'versao': VERSAO, 'paginas': len(self.registro), 'pedidos_de_rede': self.pedidos,
                'bytes_lidos': sum(r['bytes'] for r in self.registro), 'por_decisao': cont}


if __name__ == '__main__':
    print(json.dumps({'versao': VERSAO, 'tor_rodando_neste_pc': bool(tor_disponivel())}, ensure_ascii=False))
