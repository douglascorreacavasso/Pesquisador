# -*- coding: utf-8 -*-
"""PESQUISADOR V4 (projeto 18) — pesquisa online em profundidade, base de pesquisa do Vendedor (VA) e do Marketing.
Escrito pelo Claude em 02/12/2026 (infraestrutura minha, não aprendizado do Nerael). Janela própria (base comum _NUCLEO_ROBOS).

Uso:  PESQUISADOR.bat   |   python main.py --sem-janela   (só o servidor: http://127.0.0.1:47910/)
Motor: pq\\motor4.py (estende V3_AMPLIACAO\\motor_pesquisa.py, que continua igual). Rede: V3_AMPLIACAO\\camada_busca.py (robots, taxa, sem login).
Dados: DADOS\\pesquisador.sqlite (real) e DADOS\\aula.sqlite (modo aula, fictício). Quarentena: DADOS\\quarentena. Fotos: DADOS\\fotos_sites.
Outros programas chamam: POST /api/pq {"acao":"pesquisa_rapida", ...} (ver INTERFACE.md).
"""
def janela_desktop(win):
    """Windows. Reutiliza o cabeçalho do aplicativo, sem título duplicado."""
    import sys
    if sys.platform != 'win32' or not hasattr(win.events, 'before_show'):
        return win

    def comando_janela_v2(action):
        import ctypes as c
        from ctypes import wintypes as w
        u = c.WinDLL('user32')
        h = w.HWND(win.native.Handle.ToInt64())
        if action in ('min', 'max', 'close'):
            cmd = {'min':0xf020,'max':0xf120 if u.IsZoomed(h) else 0xf030,'close':0xf060}
            u.PostMessageW(h, 0x112, cmd[action], 0)
        elif action == 'move':
            u.PostMessageW(h, 0xA1, 2, 0)
        elif win.resizable and not u.IsZoomed(h):
            hit = {'w':10,'e':11,'n':12,'nw':13,'ne':14,'s':15,'sw':16,'se':17}
            if action in hit:
                u.PostMessageW(h, 0xA1, hit[action], 0)

    attached = False
    def attach():
        nonlocal attached
        if attached:
            return
        from System.Drawing import Region
        from System.Drawing.Drawing2D import GraphicsPath
        from System.Windows.Forms import FormWindowState, FormBorderStyle, Screen
        form = win.native
        def resize(*args):
            if form.IsDisposed or form.WindowState == FormWindowState.Minimized:
                return
            w, h = int(form.Width), int(form.Height)
            if min(w, h) < 64:
                return
            if form.WindowState == FormWindowState.Maximized:
                form.Region = None
                return
            r = min(30, round(14 * int(getattr(form, 'DeviceDpi', 96)) / 96))
            shape = GraphicsPath()
            try:
                shape.AddArc(0, 0, 2*r, 2*r, 180, 90)
                shape.AddArc(w-2*r, 0, 2*r, 2*r, 270, 90)
                shape.AddLine(w, r, w, h)
                shape.AddLine(w, h, 0, h)
                shape.CloseFigure()
                form.Region = Region(shape)
            finally:
                shape.Dispose()
        def monitor(*args):
            if form.WindowState == FormWindowState.Normal:
                form.MaximizedBounds = Screen.FromControl(form).WorkingArea
        form.FormBorderStyle = getattr(FormBorderStyle, 'None')
        attached = True
        form.Resize += resize
        form.LocationChanged += monitor
        monitor()
        resize()

    def loaded():
        if not win.evaluate_js(r"""
(() => {
 if (document.getElementById('desktop-controls-v2')) return true;
 const api = window.pywebview?.api;
 if (!api?.comando_janela_v2) return false;
 const send = action => api.comando_janela_v2(action);
 const box = document.createElement('div');
 box.id = 'desktop-controls-v2';
 box.setAttribute('role','group');
 box.setAttribute('aria-label','Janela');
 box.style.cssText='display:flex;align-items:center;gap:4px;position:fixed;right:10px;top:8px;z-index:2147483646;color:#fff;user-select:none';
 const grip=document.createElement('span');
 grip.textContent='⠿';
 grip.title='Arrastar janela';
 grip.style.cssText='cursor:move;font:20px/28px Segoe UI Symbol,sans-serif;padding:0 4px;color:inherit';
 box.append(grip);
 for (const [act,icon,label] of [['min','−','Minimizar'],['max','□','Maximizar ou restaurar'],['close','×','Fechar']]) {
   const b=document.createElement('button');
   b.type='button'; b.title=label; b.setAttribute('aria-label',label);
   b.textContent=icon;
   b.style.cssText='all:initial;box-sizing:border-box;display:grid;place-items:center;width:30px;height:30px;cursor:pointer;font:16px/1 Segoe UI,sans-serif;color:inherit;border:1px solid #8886;border-radius:8px;background:#8882';
   b.onmouseenter=()=>b.style.background=act==='close'?'#c03232':'#8885';
   b.onmouseleave=()=>b.style.background='#8882';
   b.onfocus=()=>b.style.outline='2px solid currentColor';
   b.onblur=()=>b.style.outline='';
   b.onclick=e=>{e.stopPropagation();send(act)};
   box.append(b);
 }
 document.body.append(box);
 let head;
 function sync(){
   const next=document.querySelector('header') || document.querySelector('header,.topbar,.topo,.top,.titulo');
   if(next && next!==head){
     head=next;
     head.style.setProperty('padding-right','148px','important');
     head.style.setProperty('box-sizing','border-box','important');
     if(getComputedStyle(head).display==='flex') head.style.flexWrap='wrap';
   }
   const bounds=head?.getBoundingClientRect();
   box.style.top=(bounds && bounds.top>=-1 && bounds.top<32 ? Math.max(5,bounds.top+(Math.min(62,bounds.height)-30)/2):7)+'px';
   box.style.color=head?getComputedStyle(head).color:'white';
   box.style.background=(!bounds || bounds.bottom<34 || bounds.top>32)?'#202329':'transparent';
   if(box.style.background==='#202329'||box.style.background==='rgb(32, 35, 41)') box.style.color='white';
   box.style.borderRadius='8px';
   box.hidden=!!document.fullscreenElement;
   box.style.display=box.hidden?'none':'flex';
 }
 sync();
 window.addEventListener('resize',sync);
 document.addEventListener('fullscreenchange',sync);
 window.addEventListener('scroll',sync,{passive:true});
 new MutationObserver(()=>{if(!head?.isConnected)sync();if(!box.isConnected)document.body.append(box)}).observe(document.body,{childList:true,subtree:true});
 document.addEventListener('mousedown',e=>{
   if(e.button!==0 || e.target.closest('button,input,textarea,a,select,[role=button],[onclick],[contenteditable],label,canvas,svg,.chip,[data-action]'))return;
   if(e.target===grip || e.target===head || (head?.contains(e.target)&&e.target.matches('h1,h2,.brand,.marca,strong,small'))){
     e.preventDefault();send(e.detail===2?'max':'move');
   }
 });
 for(const [edge,style] of Object.entries({n:'top:0;left:6px;right:6px;height:4px',s:'bottom:0;left:6px;right:6px;height:4px',w:'left:0;top:6px;bottom:6px;width:4px',e:'right:0;top:6px;bottom:6px;width:4px',sw:'left:0;bottom:0',se:'right:0;bottom:0',nw:'left:0;top:0',ne:'right:0;top:0'})){
   const el=document.createElement('div');
   el.style.cssText='position:fixed;z-index:2147483647;cursor:'+edge+'-resize;'+style+(edge.length===2?';width:9px;height:9px':'');
   el.onmousedown=e=>{if(!e.button){e.preventDefault();send(edge)}};
   document.body.append(el);
 }
 return true;
})()

"""):
            return
        from System import Action
        win.native.Invoke(Action(attach))

    win.expose(comando_janela_v2)
    win.events.loaded += loaded
    return win




def _rodar_com_topo(programa, sem_janela=False):
    import sys
    if sem_janela or sys.platform != "win32":
        return programa.rodar(sem_janela=sem_janela)
    try:
        import webview
    except ImportError:
        return programa.rodar(sem_janela=sem_janela)
    criar = webview.create_window
    def primeira(*args, **kwargs):
        # Só a janela inicial. Preservar pop-ups e o núcleo compartilhado.
        webview.create_window = criar
        return janela_desktop(criar(*args, **kwargs))
    webview.create_window = primeira
    try:
        return programa.rodar(sem_janela=sem_janela)
    finally:
        if webview.create_window is primeira:
            webview.create_window = criar


import os
import subprocess
import sys
import threading
import time
import uuid
from urllib.parse import quote, urlsplit

AQUI = os.path.dirname(os.path.abspath(__file__))
NUCLEO = os.environ.get('PESQUISADOR_NUCLEO_DIR') or os.path.abspath(os.path.join(AQUI, '..', '..', '_COMUM', '_NUCLEO_ROBOS'))
V3 = os.path.abspath(os.path.join(AQUI, '..', 'V3_AMPLIACAO'))
for p in (NUCLEO, AQUI, V3):
    if p not in sys.path:
        sys.path.insert(0, p)
try:
    from nucleo_app import Programa, preparar_saida_sem_console, ja_aberto  # noqa: E402
except ModuleNotFoundError as _erro_nucleo:
    if getattr(_erro_nucleo, 'name', '') != 'nucleo_app':
        raise
    sys.stderr.write(
        "Nucleo comum (nucleo_app) nao encontrado em:\n  %s\n"
        "Este programa abre a janela pelo _NUCLEO_ROBOS.\n"
        "Aponte a pasta com a variavel PESQUISADOR_NUCLEO_DIR, ou copie\n"
        "a pasta _COMUM/_NUCLEO_ROBOS para dois niveis acima de PROGRAMA_V1.\n" % NUCLEO)
    raise SystemExit(2)
import camada_busca as cb  # noqa: E402
import configuracao as CF3  # noqa: E402
from pq import aula as AU  # noqa: E402
from pq import fontes as FT  # noqa: E402
from pq import fotos as FO  # noqa: E402
from pq import motor4 as M4  # noqa: E402
from pq import quarentena as QU  # noqa: E402
from pq.banco import Banco, agora  # noqa: E402
from pq.aprendizado import registrar as registrar_aprendizado  # noqa: E402
from pq.limites_pedido import limites, inteiro  # noqa: E402
from pq import tarefas as TF  # noqa: E402
from pq.registro_tarefas import RegistroTarefas  # noqa: E402
from pq.vagas import VagasPesquisa  # noqa: E402
from pq import sessoes as SS  # noqa: E402
from pq import checkpoints as CP  # noqa: E402
from pq import rapida as PR  # noqa: E402
from pq import recuperacao as RC  # noqa: E402
from pq import cobertura as CO  # noqa: E402

PORTA = int(os.environ.get('PQ_PORTA', '47910'))
VERSAO = '4.0'
FONTES_PADRAO = ['wikipedia_pt', 'internet_archive_texto', 'github', 'commons', 'openverse', 'internet_archive_video', 'commons_video', 'crossref',
                 'openalex', 'hacker_news', 'stackoverflow', 'gdelt_noticias', 'npm', 'gitlab', 'huggingface']
CFG_PADRAO = {'rodadas': 2, 'max_paginas': 20, 'max_segundos': 240, 'teto_download_mb': 60, 'miniaturas_web': True, 'rota_padrao': 'direta',
              'rotas': {}, 'rotas_alternativas': [], 'web_pelo_tor': False, 'onion_ligado': bool(CF3.CONFIG_DOUG.get('onion_ligado')), 'regiao_tor': '',
              'fontes_ligadas': FONTES_PADRAO, 'dispensas': [], 'chaves': {}, 'verificar_antivirus': True, 'foto_auto': False, 'intervalo_web': 2.0}
TIPOS = ('texto', 'imagem', 'video', 'programa', 'produto')


class Pesquisador(Programa):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        if os.environ.get('PQ_DADOS'):
            self.dados = os.environ['PQ_DADOS']
            self.saida = os.path.join(self.dados, 'SAIDA')
        for sub in ('quarentena', 'downloads_liberados', 'fotos_sites', 'aula_quarentena'):
            os.makedirs(os.path.join(self.dados, sub), exist_ok=True)
        os.makedirs(self.saida, exist_ok=True)
        self.b = Banco(os.path.join(self.dados, 'pesquisador.sqlite'))
        self.ba = Banco(os.path.join(self.dados, 'aula.sqlite'))
        self.instancia_pesquisa = uuid.uuid4().hex
        self.tarefas = RegistroTarefas()
        self.vagas_pesquisa = VagasPesquisa()
        self.tor = None
        self._semear_aula()

    # ------------------------------------------------------------------ servidor: fotos e imagens da aula
    def criar_servidor(self):
        srv = super().criar_servidor()
        Base, prog = srv.RequestHandlerClass, self

        class Com(Base):
            def do_GET(self):
                from urllib.parse import unquote, urlparse
                p = unquote(urlparse(self.path).path)
                if p.startswith('/aula/img/'):
                    svg = {'produto.svg': AU.SVG_PRODUTO, 'video.svg': AU.SVG_VIDEO, 'site.svg': AU.SVG_SITE}.get(p.rsplit('/', 1)[-1])
                    return self._responder(200 if svg else 404, svg or {'erro': 'não achei'}, 'image/svg+xml' if svg else 'application/json')
                if p.startswith('/fotos/'):
                    base = os.path.realpath(os.path.join(prog.dados, 'fotos_sites'))
                    alvo = os.path.realpath(os.path.join(base, p[len('/fotos/'):]))
                    if not alvo.startswith(base + os.sep) or not os.path.isfile(alvo):
                        return self._responder(404, {'erro': 'foto não encontrada'})
                    with open(alvo, 'rb') as f:
                        return self._responder(200, f.read(), 'image/png')
                return super().do_GET()
        srv.RequestHandlerClass = Com
        return srv

    # ------------------------------------------------------------------ util
    def _bd(self, d):
        return self.ba if d.get('aula') else self.b

    def cfg(self, bd=None):
        c = dict(CFG_PADRAO)
        c.update((bd or self.b).cfg('config', {}) or {})
        return c

    def catalogo(self, bd):
        cat = {}
        for r in bd.q('SELECT * FROM fontes_aprendidas'):
            f = dict(r['def'] or {})
            f.update({'nome': f.get('nome') or r['nome'], 'aprendida': True})
            cat[r['nome']] = f
        return cat

    def buscador(self, c, extra=None):
        dispensa = list(CF3.CONFIG_DOUG.get('robots_dispensado', []))
        for n in c.get('dispensas', []):
            f = FT.CATALOGO.get(n)
            if f and f.get('prefixo'):
                dispensa.append(f['prefixo'])
        rotas = dict(CF3.CONFIG_DOUG.get('rotas') or {})
        rotas.update(c.get('rotas') or {})
        conf = {'robots_dispensado': dispensa, 'rotas': rotas, 'rota_padrao': c.get('rota_padrao') or 'direta',
                'rotas_alternativas': [r for r in c.get('rotas_alternativas', []) if r in rotas or r == 'direta'],
                'lan_lista_branca': CF3.CONFIG_DOUG.get('lan_lista_branca', []), 'onion_ligado': bool(c.get('onion_ligado')),
                'web_pelo_tor': bool(c.get('web_pelo_tor')), 'intervalo_web': float(c.get('intervalo_web') or 2.0)}
        if conf['rota_padrao'] not in ('direta', 'tor') and conf['rota_padrao'] not in rotas:
            conf['rota_padrao'] = 'direta'
        conf.update(extra or {})
        return cb.Buscador(conf)

    def aprender(self, entrada, nos, arestas=()):
        try:
            self.gep.pedir({'acao': 'episodio', 'entrada': entrada, 'origem': 'uso_programa',
                            'nos': [{'nome': n[0], 'texto': n[1], 'camada': n[2] if len(n) > 2 else 'pesquisa'} for n in nos],
                            'arestas': [{'de': x[0], 'para': x[1], 'tipo': x[2] if len(x) > 2 else 'gera'} for x in arestas]}, espera=5)
        except Exception:
            pass

    # ------------------------------------------------------------------ rotas
    def api(self, rota, d):
        if rota != '/api/pq':
            return super().api(rota, d)
        acao = str(d.get('acao', ''))
        f = getattr(self, 'a_' + acao, None)
        if not f:
            raise ValueError('ação desconhecida: ' + acao)
        return f(d)

    # ---- painel e recentes
    def a_painel(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        um = lambda s: (bd.um(s) or {}).get('n', 0)
        return {'pesquisas': um('SELECT COUNT(*) n FROM pesquisas'), 'achados': um('SELECT COUNT(*) n FROM achados'),
                'fontes_ligadas': len(c['fontes_ligadas']), 'fontes_total': len(self._todas_fontes(bd)),
                'aprendidas': um('SELECT COUNT(*) n FROM fontes_aprendidas'), 'sugeridas': um("SELECT COUNT(*) n FROM fontes_sugeridas WHERE estado='nova'"),
                'downloads': um('SELECT COUNT(*) n FROM downloads'), 'quarentena': um("SELECT COUNT(*) n FROM downloads WHERE estado='quarentena'"),
                'duplicados': um("SELECT COALESCE(SUM(json_extract(relatorio,'$.duplicadas_juntadas')),0) n FROM pesquisas"),
                'dominios_bons': um('SELECT COUNT(*) n FROM dominios WHERE nota>=0.5'), 'aprende': self.gep.ok, 'versao': VERSAO,
                'onion': c['onion_ligado'], 'rota': c['rota_padrao'], 'exemplos': um('SELECT COUNT(*) n FROM pesquisas WHERE exemplo=1'),
                'ultimas': bd.q('SELECT id, alvo, quando, total, novos, segundos FROM pesquisas ORDER BY id DESC LIMIT 6')}

    def a_recentes(self, d):
        return self._bd(d).q('SELECT id, alvo, quando, total, segundos, exemplo, estado FROM pesquisas ORDER BY id DESC LIMIT 20')

    # ---- fontes
    def _todas_fontes(self, bd):
        todas = {}
        for k, f in M4.mp.FONTES_CONHECIDAS.items():
            todas[k] = {'nome': FT.V3_NOMES.get(k, k), 'tipo': f['tipo'], 'origem': 'V3 (testada desde 22/11)', 'url': f['url']}
        for k, f in FT.CATALOGO.items():
            todas[k] = {'nome': f['nome'], 'tipo': f['tipo'], 'origem': 'catálogo 02/12', 'url': f['url'], 'robots': bool(f.get('robots')),
                        'chave': bool(f.get('chave')), 'aviso': f.get('aviso', '')}
        for k, f in self.catalogo(bd).items():
            todas[k] = {'nome': f.get('nome', k), 'tipo': f.get('tipo', 'texto'), 'origem': 'aprendida', 'url': f.get('url'), 'mapa': f.get('mapa'),
                        'formato': f.get('formato')}
        return todas

    def a_fontes(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        uso = {r['nome']: r for r in bd.q('SELECT * FROM uso_fontes')}
        apr = {r['nome']: r for r in bd.q('SELECT * FROM fontes_aprendidas')}
        out = []
        for k, f in self._todas_fontes(bd).items():
            u = uso.get(k, {})
            out.append({**f, 'id': k, 'ligada': k in c['fontes_ligadas'], 'dispensa': k in c['dispensas'], 'tem_chave': bool(c['chaves'].get(k)),
                        'usos': u.get('usos', 0), 'ok': u.get('ok', 0), 'candidatos': u.get('candidatos', 0), 'ultimo': u.get('ultimo', ''),
                        'decisao': u.get('decisao', ''), 'explicacao': (apr.get(k) or {}).get('explicacao', '')})
        return {'fontes': out, 'sugeridas': bd.q("SELECT * FROM fontes_sugeridas ORDER BY quando DESC LIMIT 50")}

    def _gravar_cfg(self, bd, **mud):
        c = self.cfg(bd)
        c.update(mud)
        bd.cfg_gravar('config', c)
        return c

    def a_fonte_ligar(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        lig = [x for x in c['fontes_ligadas'] if x != d['id']] + ([d['id']] if d.get('ligada') else [])
        self._gravar_cfg(bd, fontes_ligadas=lig)
        return {'ligadas': lig}

    def a_fonte_dispensa(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        if d['id'] not in FT.CATALOGO or not FT.CATALOGO[d['id']].get('robots'):
            raise ValueError('essa fonte não precisa de dispensa')
        dis = [x for x in c['dispensas'] if x != d['id']] + ([d['id']] if d.get('ligada') else [])
        self._gravar_cfg(bd, dispensas=dis)
        return {'dispensas': dis}

    def a_fonte_chave(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        ch = dict(c['chaves'])
        if d.get('chave'):
            ch[d['id']] = str(d['chave']).strip()
        else:
            ch.pop(d['id'], None)
        self._gravar_cfg(bd, chaves=ch)
        return {'ok': True}

    def a_fonte_aprender(self, d):
        """o doug cola um endereço de busca com {q} (ou o programa achou um buscador): testa, descobre o mapa e guarda."""
        bd = self._bd(d)
        modelo = str(d.get('url', '')).strip()
        termo = str(d.get('termo_teste') or 'brasil').strip()
        if '{q}' not in modelo:
            raise ValueError('o endereço precisa ter {q} no lugar da palavra pesquisada (ex.: https://site.com/busca?q={q})')
        if not modelo.startswith(('http://', 'https://')):
            raise ValueError('o endereço precisa começar com http:// ou https://')
        nome = (str(d.get('nome') or '').strip() or (urlsplit(modelo).hostname or 'fonte'))[:60]
        ident = 'apr_' + ''.join(ch for ch in nome.lower() if ch.isalnum())[:30]
        if d.get('aula'):
            mapa, exp, fmt, n = {'lista': 'resultados', 'url': 'link', 'titulo': 'titulo'}, 'achei 8 resultados em "resultados" (exemplo de aula)', 'json', 8
        else:
            b = self.buscador(self.cfg(bd))
            reg = b.buscar_pagina(modelo.replace('{q}', quote(termo)))
            if reg['decisao'] not in ('lido', 'lido_truncado'):
                raise ValueError(f'o site não deixou ler ({reg["decisao"]}: {reg.get("detalhe") or ""}). Nada foi guardado.')
            fmt = FT.detectar_formato(reg['corpo'], reg.get('content_type', ''))
            if fmt == 'json':
                import json as _j
                mapa, exp = FT.aprender_mapa(_j.loads(reg['corpo'].decode('utf-8', 'replace')))
                if not mapa:
                    raise ValueError('não entendi a resposta: ' + exp)
                n = len(FT.ler_json(_j.loads(reg['corpo'].decode('utf-8', 'replace')), mapa, reg['url_final']))
            else:
                mapa = {}
                n = len(FT.ler_resposta({'formato': fmt}, reg['corpo'], reg['url_final'], termo))
                exp = f'resposta em {fmt.upper()}: achei {n} resultados ' + ('pelos itens do feed' if fmt != 'html' else 'pelos links que têm a palavra pesquisada')
            if n == 0:
                raise ValueError(f'li a resposta ({fmt}) mas não achei resultados com "{termo}". Tente outra palavra de teste.')
        tipo = d.get('tipo') if d.get('tipo') in TIPOS else 'texto'
        bd.x('INSERT INTO fontes_aprendidas(nome, def, criada, testes, ok, ultimo, explicacao, origem) VALUES(?,?,?,?,?,?,?,?) '
             'ON CONFLICT(nome) DO UPDATE SET def=excluded.def, testes=testes+1, ok=ok+1, ultimo=excluded.ultimo, explicacao=excluded.explicacao',
             (ident, __import__('json').dumps({'nome': nome, 'tipo': tipo, 'formato': fmt, 'url': modelo, 'mapa': mapa, 'licenca': 'ver página'}, ensure_ascii=False),
              agora(), 1, 1, agora(), exp, d.get('origem', 'doug')))
        c = self.cfg(bd)
        if ident not in c['fontes_ligadas']:
            self._gravar_cfg(bd, fontes_ligadas=c['fontes_ligadas'] + [ident])
        if d.get('sugerida'):
            bd.x("UPDATE fontes_sugeridas SET estado='aprendida' WHERE url=?", (d['sugerida'],))
        if not d.get('aula'):
            self.aprender(f'fonte nova aprendida: {nome}', [('fonte:' + ident, f'{nome} {modelo} {exp}', 'fontes'), ('formato:' + fmt, fmt, 'fontes')], [(0, 1, 'usa')])
        return {'id': ident, 'nome': nome, 'formato': fmt, 'explicacao': exp, 'resultados_no_teste': n}

    def a_fonte_apagar(self, d):
        bd = self._bd(d)
        if not str(d.get('id', '')).startswith('apr_'):
            raise ValueError('só fontes aprendidas podem ser apagadas (as do catálogo você desliga)')
        bd.x('DELETE FROM fontes_aprendidas WHERE nome=?', (d['id'],))
        c = self.cfg(bd)
        self._gravar_cfg(bd, fontes_ligadas=[x for x in c['fontes_ligadas'] if x != d['id']])
        return {'ok': True}

    def a_sugerida_testar(self, d):
        """uma página anunciou buscador próprio (OpenSearch): lê a descrição e aprende a fonte."""
        bd = self._bd(d)
        url = d['url']
        if d.get('aula'):
            return self.a_fonte_aprender({**d, 'url': 'https://blog-exemplo.test/busca?q={q}', 'nome': 'Blog de exemplo', 'sugerida': url})
        reg = self.buscador(self.cfg(bd)).buscar_pagina(url)
        if reg['decisao'] not in ('lido', 'lido_truncado'):
            bd.x("UPDATE fontes_sugeridas SET estado='não deixou ler' WHERE url=?", (url,))
            raise ValueError(f'não consegui ler a descrição do buscador ({reg["decisao"]})')
        modelo, nome = FT.modelo_de_opensearch(reg['corpo'])
        if not modelo:
            bd.x("UPDATE fontes_sugeridas SET estado='sem modelo' WHERE url=?", (url,))
            raise ValueError('a descrição não tem endereço de busca utilizável')
        return self.a_fonte_aprender({**d, 'url': modelo, 'nome': nome, 'sugerida': url, 'origem': 'opensearch'})

    def a_sugerida_ignorar(self, d):
        self._bd(d).x("UPDATE fontes_sugeridas SET estado='ignorada' WHERE url=?", (d['url'],))
        return {'ok': True}

    # ---- pesquisa (tarefa em segundo plano)
    def a_pesquisar(self, d):
        alvo = ' '.join(str(d.get('alvo', '')).split())[:200]
        if len(alvo) < 2:
            raise ValueError('escreva o que quer pesquisar')
        bd = self._bd(d)
        c = self.cfg(bd)
        quero = [t for t in (d.get('quero') or ['texto', 'imagem', 'video']) if t in TIPOS] or ['texto']
        fontes = [f for f in (d.get('fontes') or c['fontes_ligadas'])]
        tid = uuid.uuid4().hex
        t = TF.iniciar(tid, alvo, d.get('aula'))
        conf = {'fontes': fontes, **limites(d, c), 'chaves': c['chaves'], 'catalogo': self.catalogo(bd),
                'dominios_bons': {r['host']: r['nota'] for r in bd.q('SELECT host, nota FROM dominios WHERE nota>0')}}
        vaga = self.vagas_pesquisa.reservar(t['aula'])
        registrada = False
        try:
            SS.iniciar(bd, tid, self.instancia_pesquisa, alvo, agora())
            registrada = True
            self.tarefas.adicionar(tid, t)
            threading.Thread(target=self._rodar, args=(t, bd, c, conf, alvo, quero, d, vaga), daemon=True).start()
        except Exception:
            try:
                self.tarefas.descartar_nao_iniciada(tid, t)
                if registrada:
                    self._registrar_falha_sessao(bd, tid)
            finally:
                self.vagas_pesquisa.liberar(vaga)
            raise
        return {'tarefa': tid}

    def _registrar_falha_sessao(self, bd, tid):
        try:
            SS.falhar(bd, tid)
        except Exception:
            import logging
            logging.getLogger(__name__).warning('Não foi possível atualizar o diário da pesquisa.')

    def _rodar(self, t, bd, c, conf, alvo, quero, d, vaga):
        gravador = CP.Gravador(bd, t['id'], agora)
        def andamento(ev):
            ev['t'] = TF.segundos(t)
            t['eventos'].append(ev)
            motor = t.get('motor')
            if motor is not None:
                try:
                    gravador.tentar(getattr(motor, '_parcial', None))
                except Exception:
                    CP.avisar_falha(t['avisos'])
        tor = None
        try:
            if t['aula']:
                res = AU.pesquisar(alvo, andamento, lambda: t['parar'])
            else:
                b = self.buscador(c)
                sementes = [s.strip() for s in (d.get('sementes') or []) if str(s).strip().startswith('http')]
                if c['onion_ligado'] and any('.onion' in s for s in sementes):
                    andamento({'fase': 'aviso', 'texto': 'abrindo o Tor embutido para os endereços .onion…'})
                    tor = CF3.novo_tor(c.get('regiao_tor') or None)
                    r = tor.iniciar()
                    b.tor_emb = tor if r.get('ok') else None
                    andamento({'fase': 'aviso', 'texto': 'Tor embutido: ' + ('pronto' if r.get('ok') else 'não abriu: ' + str(r.get('erro', '')))})
                m = M4.Motor4(b, conf, andamento,
                              ao_falhar=lambda parcial: gravador.finalizar(parcial, t['avisos']))
                t['motor'] = m
                if t['parar']:
                    m.parar = True
                res = m.pesquisar(alvo, quero=tuple(quero), obrigatorios=[x for x in (d.get('obrigatorios') or []) if x],
                                  excluidos=[x for x in (d.get('excluidos') or []) if x], sementes_extras=sementes)
            if not t['aula']:
                # Grava fora da transação definitiva: o checkpoint deve sobreviver
                # mesmo se a persistência do histórico falhar em seguida.
                gravador.finalizar(res, t['avisos'])
            t['pesquisa_id'] = self._guardar(bd, alvo, quero, conf['fontes'], res, aula=t['aula'], avisar=t['avisos'].append, sessao=t['id'])
            t['decisao'] = res.get('decisao', 'ok')
        except Exception as e:
            import traceback
            traceback.print_exc()
            t['erro'] = f'{type(e).__name__}: {e}'
            self._registrar_falha_sessao(bd, t['id'])
        finally:
            if tor:
                try:
                    tor.parar()
                except Exception:
                    pass
            try:
                TF.finalizar(t)
            finally:
                self.vagas_pesquisa.liberar(vaga)

    def _guardar(self, bd, alvo, quero, fontes, res, aula=False, avisar=None, sessao=None):
        rel = res.get('relatorio') or {}
        ach = res.get('achados') or []
        with bd.transacao():
            pid = bd.inserir('pesquisas', {'alvo': alvo, 'quando': agora(), 'quero': list(quero), 'fontes': list(fontes), 'segundos': rel.get('segundos', 0),
                                           'total': len(ach), 'parou_por': rel.get('parou_por', ''), 'relatorio': rel, 'estado': res.get('decisao', 'ok')})
            novos = 0
            for a in ach:
                un = M4.url_norm(a['url'])
                antes = bd.um('SELECT pesquisa_id, (SELECT alvo FROM pesquisas WHERE id=achados.pesquisa_id) alvo FROM achados WHERE url_norm=? AND pesquisa_id<>? ORDER BY id LIMIT 1', (un, pid))
                novos += 0 if antes else 1
                extra = {k: a.get(k) for k in ('trecho', 'pagina', 'foco', 'rodada', 'classe', 'rota', 'sha256', 'outros_enderecos', 'descricao_site', 'acesso', 'origem', 'doi', 'referencias_originais', 'leituras') if a.get(k)}
                bd.inserir('achados', {'pesquisa_id': pid, 'tipo': a['tipo'], 'url': a['url'], 'url_norm': un, 'titulo': (a.get('titulo') or '')[:300],
                                       'trecho': (a.get('trecho') or '')[:600], 'fontes': a.get('fontes') or [], 'licenca': a.get('licenca') or '',
                                       'miniatura': a.get('miniatura') or '', 'dominio': a.get('dominio') or (urlsplit(a['url']).hostname or ''),
                                       'relevancia': a.get('relevancia'), 'ja_visto': 1 if antes else 0,
                                       'visto_em': f"pesquisa {antes['pesquisa_id']} ({antes['alvo']})" if antes else '', 'extra': extra})
            bd.atualizar('pesquisas', pid, {'novos': novos})
            # aprendizado: domínios e fontes
            for host, v in (rel.get('dominios') or {}).items():
                r = bd.um('SELECT lidas, no_alvo FROM dominios WHERE host=?', (host,)) or {'lidas': 0, 'no_alvo': 0}
                li, na = r['lidas'] + v.get('lidas', 0), r['no_alvo'] + v.get('no_alvo', 0)
                nota = round(na / li, 3) if li >= 2 else 0
                bd.x('INSERT INTO dominios(host,lidas,no_alvo,nota,ultima) VALUES(?,?,?,?,?) ON CONFLICT(host) DO UPDATE SET lidas=?, no_alvo=?, nota=?, ultima=?',
                     (host, li, na, nota, agora(), li, na, nota, agora()))
            for nome, v in (rel.get('por_fonte') or {}).items():
                ok = 1 if v.get('decisao') in ('lido', 'lido_truncado') else 0
                bd.x('INSERT INTO uso_fontes(nome,usos,ok,candidatos,ultimo,decisao) VALUES(?,1,?,?,?,?) ON CONFLICT(nome) DO UPDATE SET usos=usos+1, ok=ok+?, '
                     'candidatos=candidatos+?, ultimo=?, decisao=?', (nome, ok, v.get('candidatos', 0), agora(), v.get('decisao', ''), ok, v.get('candidatos', 0), agora(), v.get('decisao', '')))
            for u in rel.get('fontes_sugeridas') or []:
                bd.x('INSERT OR IGNORE INTO fontes_sugeridas(url, pesquisa_id, quando) VALUES(?,?,?)', (u, pid, agora()))
            if sessao is not None:
                SS.concluir(bd, sessao, pid)
        if not aula:
            registrar_aprendizado(self.aprender, alvo, rel.get('dominios') or {}, avisar)
        return pid

    def a_checkpoint_importar(self, d):
        return RC.importar(self._bd(d), d.get('id'), self.instancia_pesquisa, M4.url_norm)

    def a_checkpoint_recuperar(self, d):
        return CP.recuperar(self._bd(d), d.get('id'), self.instancia_pesquisa)

    def a_sessoes_pendentes(self, d):
        return SS.pendentes_detalhadas(self._bd(d), self.instancia_pesquisa)

    def a_tarefas_ativas(self, d):
        return self.tarefas.ativas(d.get('aula'))

    def a_tarefa(self, d):
        t = self.tarefas.get(d.get('id'))
        if not TF.pertence(t, d.get('aula')):
            raise ValueError('Acompanhamento indisponível neste modo: tarefa inexistente, expirada ou programa reaberto. Consulte o histórico de pesquisas salvas.')
        return TF.consultar(t, d.get('desde'))

    def a_parar(self, d):
        t = self.tarefas.get(d.get('id'))
        if not TF.pertence(t, d.get('aula')):
            raise ValueError('Tarefa indisponível neste modo.')
        if not t['fim']:
            t['parar'] = True
            motor = t.get('motor')
            if motor is not None:
                motor.parar = True
        return {'ok': True}

    def a_pesquisa(self, d):
        bd = self._bd(d)
        with bd.transacao():
            p = bd.um('SELECT * FROM pesquisas WHERE id=?', (d['id'],))
            if not p:
                raise ValueError('pesquisa não encontrada')
            p['achados'] = bd.q('SELECT * FROM achados WHERE pesquisa_id=? ORDER BY id', (d['id'],))
        totais = dict.fromkeys(CO.ROTULOS, 0)
        for achado in p['achados']:
            achado['cobertura'] = CO.classificar(achado)
            totais[achado['cobertura']['estado']] += 1
        p['cobertura_documental'] = totais
        return p

    def a_comparar_historico(self, d):
        from pq.historico import comparar
        a, b = d.get('anterior'), d.get('atual')
        if type(a) is not int or type(b) is not int or min(a, b) < 1 or a >= b:
            raise ValueError('Selecione duas pesquisas distintas em ordem de criação.')
        bd = self._bd(d)
        with bd.transacao():
            anterior = self.a_pesquisa({'id': a, 'aula': bool(d.get('aula'))})
            atual = self.a_pesquisa({'id': b, 'aula': bool(d.get('aula'))})
        return {**comparar(anterior, atual),
                'anterior': {k: anterior[k] for k in ('id', 'alvo', 'quando')},
                'atual': {k: atual[k] for k in ('id', 'alvo', 'quando')}}

    def a_pesquisa_apagar(self, d):
        bd = self._bd(d)
        with bd.transacao():
            bd.x('DELETE FROM achados WHERE pesquisa_id=?', (d['id'],))
            bd.x('DELETE FROM pesquisas WHERE id=?', (d['id'],))
        return {'ok': True}

    def a_pesquisa_exemplo(self, d):
        self._bd(d).atualizar('pesquisas', d['id'], {'exemplo': 1 if d.get('exemplo') else 0, 'nota': str(d.get('nota', ''))[:400]})
        return {'ok': True}

    def a_exemplos(self, d):
        return self._bd(d).q('SELECT id, alvo, quando, total, nota, quero FROM pesquisas WHERE exemplo=1 ORDER BY id DESC')

    def a_achado_guardar(self, d):
        self._bd(d).atualizar('achados', d['id'], {'guardado': 1 if d.get('guardado', True) else 0})
        return {'ok': True}

    def a_videos(self, d):
        return self._bd(d).q("SELECT a.*, p.alvo FROM achados a JOIN pesquisas p ON p.id=a.pesquisa_id WHERE a.tipo='video' ORDER BY a.id DESC LIMIT 200")

    def a_duplicados(self, d):
        bd = self._bd(d)
        juntados = bd.q("SELECT a.id, a.titulo, a.url, a.fontes, a.extra, p.alvo FROM achados a JOIN pesquisas p ON p.id=a.pesquisa_id "
                        "WHERE json_array_length(a.fontes) > 1 ORDER BY a.id DESC LIMIT 200")
        repetidos = bd.q("SELECT a.id, a.titulo, a.url, a.visto_em, p.alvo FROM achados a JOIN pesquisas p ON p.id=a.pesquisa_id WHERE a.ja_visto=1 ORDER BY a.id DESC LIMIT 200")
        return {'juntados': juntados, 'repetidos': repetidos}

    def a_dominios(self, d):
        return self._bd(d).q('SELECT * FROM dominios ORDER BY nota DESC, no_alvo DESC LIMIT 200')

    # ---- foto do site
    def a_foto_site(self, d):
        bd = self._bd(d)
        a = bd.um('SELECT * FROM achados WHERE id=?', (d['id'],))
        if not a:
            raise ValueError('achado não encontrado')
        if d.get('aula'):
            bd.atualizar('achados', a['id'], {'foto_site': '/aula/img/site.svg'})
            return {'foto': '/aula/img/site.svg', 'segundos': 0.4}
        url = (a.get('extra') or {}).get('pagina') or a['url']
        b = self.buscador(self.cfg(bd))
        try:
            classe = cb.classificar_url(url, b.cfg)
            if classe['classe'] != 'web':
                raise ValueError('foto só de sites da internet aberta (não .onion nem rede local)')
            if not b._pode_entrar(url, 'web'):
                raise ValueError('o robots.txt do site não permite; não tirei a foto')
        except cb.ErroRede as e:
            raise ValueError(f'não consegui conferir o site: {e.tipo}')
        nome = f'{a["id"]}_{int(time.time())}_{uuid.uuid4().hex}.png'
        t0 = time.time()
        r = FO.fotografar(url, os.path.join(self.dados, 'fotos_sites', nome))
        if not r['ok']:
            raise ValueError(r['erro'])
        bd.atualizar('achados', a['id'], {'foto_site': '/fotos/' + nome})
        return {'foto': '/fotos/' + nome, 'segundos': round(time.time() - t0, 1), 'bytes': r['bytes']}

    # ---- downloads (quarentena)
    def a_baixar(self, d):
        bd = self._bd(d)
        a = bd.um('SELECT * FROM achados WHERE id=?', (d['id'],))
        if not a:
            raise ValueError('achado não encontrado')
        c = self.cfg(bd)
        t0 = time.time()
        pasta = os.path.join(self.dados, 'aula_quarentena' if d.get('aula') else 'quarentena')
        if d.get('aula'):
            corpo, tipo_decl = AU.arquivo_falso(a['url'])
            reg = {'corpo': corpo, 'content_type': tipo_decl, 'url_final': a['url'], 'decisao': 'lido', 'classe': 'web', 'rota': 'aula'}
        else:
            teto = int(c['teto_download_mb']) * 1024 * 1024
            b = self.buscador(c, {'teto_bytes_web': teto, 'tipos_midia_ok_na_web': True, 'timeout': 60.0})
            reg = b.buscar_pagina(a['url'], aceitar_midia=True)
            if reg['decisao'] not in ('lido', 'lido_truncado'):
                raise ValueError(f'não baixei: {reg["decisao"]} {reg.get("detalhe") or ""}'.strip())
            if reg['decisao'] == 'lido_truncado':
                raise ValueError(f'o arquivo passa do teto de {c["teto_download_mb"]} MB (Configurações); não guardei pela metade')
            corpo, tipo_decl = reg['corpo'], reg.get('content_type', '')
        q = cb.Buscador.salvar_quarentena(None, {'corpo': corpo}, pasta)
        lau = QU.laudo(corpo, a['url'], tipo_decl, q['arquivo'], verificar_av=bool(c.get('verificar_antivirus')) and not d.get('aula'))
        lau.update({'url_final': reg.get('url_final'), 'rota': reg.get('rota'), 'classe': reg.get('classe'), 'titulo': a['titulo'], 'pesquisa_id': a['pesquisa_id']})
        did = bd.inserir('downloads', {'achado_id': a['id'], 'url': a['url'], 'arquivo': q['arquivo'], 'sha256': q['sha256'], 'bytes': len(corpo),
                                       'tipo_declarado': tipo_decl, 'tipo_real': lau['tipo_real'], 'extensao': lau['extensao'], 'estado': 'quarentena',
                                       'risco': lau['risco'], 'analise': lau, 'quando': agora(), 'origem': a['dominio'], 'licenca': a['licenca'],
                                       'segundos': round(time.time() - t0, 2)})
        return {'id': did, 'laudo': lau}

    def a_downloads(self, d):
        return self._bd(d).q('SELECT d.*, a.titulo FROM downloads d LEFT JOIN achados a ON a.id=d.achado_id ORDER BY d.id DESC LIMIT 300')

    def a_download_liberar(self, d):
        bd = self._bd(d)
        x = bd.um('SELECT d.*, a.titulo FROM downloads d LEFT JOIN achados a ON a.id=d.achado_id WHERE d.id=?', (d['id'],))
        if not x:
            raise ValueError('download não encontrado')
        if x['risco'] == 'alto' and not d.get('mesmo_assim'):
            raise ValueError('risco ALTO: este arquivo não é liberado sem confirmar "liberar mesmo assim"')
        from pq.liberacao import copiar_verificado
        origem = os.path.join(self.dados, 'aula_quarentena' if d.get('aula') else 'quarentena')
        destino = copiar_verificado(x['arquivo'], origem,
                                    os.path.join(self.dados, 'downloads_liberados' if not d.get('aula') else 'aula_quarentena'),
                                    x.get('titulo') or x['sha256'][:12], x['extensao'] or '.bin', x['sha256'])
        bd.atualizar('downloads', x['id'], {'estado': 'liberado', 'liberado_em': agora()})
        return {'arquivo': destino}

    def a_download_apagar(self, d):
        bd = self._bd(d)
        x = bd.um('SELECT * FROM downloads WHERE id=?', (d['id'],))
        if x and x['arquivo'] and os.path.isfile(x['arquivo']):
            os.remove(x['arquivo'])
        bd.x('DELETE FROM downloads WHERE id=?', (d['id'],))
        return {'ok': True}

    def a_abrir_pasta_downloads(self, d):
        p = os.path.join(self.dados, 'downloads_liberados')
        if os.name == 'nt' and not os.environ.get('NUCLEO_SEM_EXPLORER'):
            os.startfile(p)
        return {'pasta': p}

    # ---- documentação (dossiê)
    def a_dossie(self, d):
        from pq import dossie as DO
        bd = self._bd(d)
        p = self.a_pesquisa(d)
        dl = bd.q('SELECT * FROM downloads WHERE achado_id IN (SELECT id FROM achados WHERE pesquisa_id=?)', (d['id'],))
        from pq.dossie_publicacao import publicar
        html = DO.montar(p, dl, self.dados, aula=bool(d.get('aula')))
        return publicar(self.saida, p['id'], html)

    # ---- configuração, proxy e VPN
    def a_config(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        rotas = dict(CF3.CONFIG_DOUG.get('rotas') or {})
        rotas.update(c['rotas'])
        return {'config': {**c, 'rotas': {k: {**v, 'senha': '•••' if v.get('senha') else ''} for k, v in rotas.items()}},
                'tor_instalado': os.path.exists(CF3.TOR_EXE), 'robots_dispensado_doug': CF3.CONFIG_DOUG.get('robots_dispensado', [])}

    def a_config_salvar(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        novo = d.get('config') or {}
        for k in ('rodadas', 'max_paginas', 'max_segundos', 'teto_download_mb'):
            if k in novo:
                v = int(novo[k])
                lim = {'rodadas': (1, 6), 'max_paginas': (3, 200), 'max_segundos': (20, 1800), 'teto_download_mb': (1, 2000)}[k]
                c[k] = max(lim[0], min(lim[1], v))
        if 'intervalo_web' in novo:
            c['intervalo_web'] = max(1.0, min(30.0, float(novo['intervalo_web'])))      # nunca menos de 1 s por site
        for k in ('miniaturas_web', 'web_pelo_tor', 'onion_ligado', 'verificar_antivirus', 'foto_auto'):
            if k in novo:
                c[k] = bool(novo[k])
        if 'regiao_tor' in novo:
            c['regiao_tor'] = ''.join(ch for ch in str(novo['regiao_tor']).lower() if ch.isalpha())[:2]
        if 'rota_padrao' in novo:
            c['rota_padrao'] = str(novo['rota_padrao'])
        if 'rotas_alternativas' in novo:
            c['rotas_alternativas'] = [str(x) for x in novo['rotas_alternativas']][:5]
        bd.cfg_gravar('config', c)
        return {'ok': True}

    def a_config_padrao(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        manter = {k: c[k] for k in ('rotas', 'chaves', 'fontes_ligadas', 'dispensas')}
        bd.cfg_gravar('config', {**CFG_PADRAO, **manter})
        return {'ok': True}

    def a_rota_salvar(self, d):
        """proxy do doug (SOCKS5 ou HTTP) para sair por outra rede quando ELE quiser. Nunca é usado para driblar bloqueio de site."""
        bd = self._bd(d)
        c = self.cfg(bd)
        nome = ''.join(ch for ch in str(d.get('nome', '')).lower() if ch.isalnum() or ch == '_')[:24]
        if not nome or nome in ('direta', 'tor'):
            raise ValueError('dê um nome à rota (letras e números; "direta" e "tor" já existem)')
        host = str(d.get('host', '')).strip()
        porta = int(d.get('porta') or 0)
        if not host or not (0 < porta < 65536):
            raise ValueError('informe o endereço e a porta do proxy')
        tipo = 'http' if d.get('tipo') == 'http' else 'socks5'
        rotas = dict(c['rotas'])
        antiga = rotas.get(nome, {})
        rotas[nome] = {'tipo': tipo, 'host': host, 'porta': porta, 'usuario': str(d.get('usuario', '')), 'regiao': str(d.get('regiao', ''))[:20],
                       'senha': d['senha'] if d.get('senha') and d['senha'] != '•••' else antiga.get('senha', '')}
        self._gravar_cfg(bd, rotas=rotas)
        return {'ok': True}

    def a_rota_apagar(self, d):
        bd = self._bd(d)
        c = self.cfg(bd)
        rotas = {k: v for k, v in c['rotas'].items() if k != d.get('nome')}
        mud = {'rotas': rotas, 'rotas_alternativas': [x for x in c['rotas_alternativas'] if x != d.get('nome')]}
        if c['rota_padrao'] == d.get('nome'):
            mud['rota_padrao'] = 'direta'
        self._gravar_cfg(bd, **mud)
        return {'ok': True}

    def a_rota_testar(self, d):
        bd = self._bd(d)
        if d.get('aula'):
            return {'ok': True, 'decisao': 'lido', 'segundos': 0.8, 'texto': 'rota de exemplo respondeu (aula)'}
        c = self.cfg(bd)
        nome = d.get('nome') or 'direta'
        b = self.buscador({**c, 'rota_padrao': nome, 'web_pelo_tor': c['web_pelo_tor'] or nome == 'tor', 'rotas_alternativas': []})
        r = b.buscar_pagina('https://api.github.com/zen')
        return {'ok': r['decisao'] in ('lido', 'lido_truncado'), 'decisao': r['decisao'], 'detalhe': str(r.get('detalhe') or ''), 'segundos': r['segundos'],
                'texto': f'rota "{nome}": {r["decisao"]} em {r["segundos"]} s'}

    def a_vpn(self, d):
        """lista as conexões de VPN ativas no Windows. O Pesquisador não liga nem desliga VPN: ela é do sistema e vale para tudo."""
        if os.name != 'nt':
            return {'vpns': [], 'texto': 'só no Windows'}
        try:
            p = subprocess.run(['powershell', '-NoProfile', '-Command',
                                "Get-NetAdapter | Where-Object { $_.Status -eq 'Up' -and ($_.InterfaceDescription -match 'VPN|TAP|WireGuard|Tunnel|OpenVPN|Wintun|Proton|Nord' -or $_.Name -match 'VPN') } | "
                                "Select-Object -ExpandProperty Name"], capture_output=True, text=True, timeout=20, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            vpns = [x.strip() for x in p.stdout.splitlines() if x.strip()]
        except Exception as e:
            return {'vpns': [], 'texto': f'não consegui ler as conexões ({type(e).__name__})'}
        return {'vpns': vpns, 'texto': ('VPN ligada: ' + ', '.join(vpns) + '. Toda pesquisa sai por ela.') if vpns else 'nenhuma VPN ligada agora: a pesquisa sai pela sua internet normal'}

    # ---- para outros programas (VA, Marketing)
    def a_pesquisa_rapida(self, d):
        """pesquisa síncrona curta para outro programa. Grava no histórico como qualquer outra (origem = quem pediu)."""
        alvo = ' '.join(str(d.get('alvo', '')).split())[:200]
        if len(alvo) < 2:
            raise ValueError('faltou o alvo')
        bd = self._bd(d)
        c = self.cfg(bd)
        quero = [t for t in (d.get('quero') or ['texto', 'produto', 'video', 'imagem']) if t in TIPOS]
        fontes = d.get('fontes') or c['fontes_ligadas']
        limite_resposta = inteiro(d.get('limite'), 60, 1, 1000, 'limite')
        conf = {'fontes': fontes, **limites(d, c, rapida=True), 'chaves': c['chaves'], 'catalogo': self.catalogo(bd),
                'dominios_bons': {r['host']: r['nota'] for r in bd.q('SELECT host, nota FROM dominios WHERE nota>0')}}
        aula = bool(d.get('aula'))

        def buscar(andamento):
            if aula:
                return AU.pesquisar(alvo, lambda e: None, lambda: False)
            motor = M4.Motor4(self.buscador(c), conf,
                              lambda ev: andamento(getattr(motor, '_parcial', None)),
                              ao_falhar=lambda parcial: andamento(parcial, forcar=True))
            return motor.pesquisar(alvo, quero=tuple(quero))

        def guardar(res, avisos, sessao):
            return self._guardar(bd, alvo + (f' [{d.get("quem")}]' if d.get('quem') else ''),
                                 quero, fontes, res, aula=aula, avisar=avisos.append, sessao=sessao)

        with self.vagas_pesquisa.ocupar(aula):
            pid, res, avisos = PR.executar(bd, uuid.uuid4().hex, self.instancia_pesquisa, alvo,
                                           agora, buscar, guardar, aula=aula)
            rel = res.get('relatorio') or {}
            return {'pesquisa_id': pid, 'avisos': avisos, 'achados': res.get('achados', [])[:limite_resposta],
                    'resumo': {k: rel.get(k) for k in ('segundos', 'paginas_lidas', 'achados_por_tipo', 'duplicadas_juntadas', 'parou_por', 'por_fonte')}}

    # ---- aula: dados fictícios
    def _semear_aula(self):
        if self.ba.um('SELECT 1 FROM pesquisas LIMIT 1'):
            return
        res = AU.pesquisar(AU.ALVO, lambda e: None, lambda: False)
        pid = self._guardar(self.ba, AU.ALVO, ['texto', 'imagem', 'video', 'produto'], ['wikipedia_pt', 'crossref', 'mercado_livre'], res, aula=True)
        self.ba.atualizar('pesquisas', pid, {'exemplo': 1, 'nota': 'pesquisa de exemplo da aula'})
        self.ba.x("INSERT OR IGNORE INTO fontes_sugeridas(url, pesquisa_id, quando) VALUES('https://blog-exemplo.test/opensearch.xml', ?, ?)", (pid, agora()))

    def a_aula_zerar(self, d):
        with self.vagas_pesquisa.ocupar(True):
            with self.ba.trava:
                self.ba.con.executescript('DELETE FROM pesquisas; DELETE FROM achados; DELETE FROM downloads; DELETE FROM fontes_aprendidas; DELETE FROM fontes_sugeridas; '
                                          'DELETE FROM dominios; DELETE FROM uso_fontes; DELETE FROM cfg; DELETE FROM importacoes_checkpoint; DELETE FROM checkpoints_pesquisa; DELETE FROM sessoes_pesquisa;')
                self.ba.con.commit()
            self._semear_aula()
        return {'ok': True}


def main():
    preparar_saida_sem_console('pesquisador')
    if ja_aberto(PORTA, 'pesquisador') and '--sem-janela' not in sys.argv:
        import webbrowser
        webbrowser.open(f'http://127.0.0.1:{PORTA}/')
        return
    _rodar_com_topo(Pesquisador('pesquisador', 'Pesquisador · pesquisa online', AQUI, PORTA, VERSAO), sem_janela='--sem-janela' in sys.argv)


if __name__ == '__main__':
    main()
