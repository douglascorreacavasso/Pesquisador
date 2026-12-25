// PADRÃO COMUM DOS PROGRAMAS DO DOUG (Claude, 02/12/2026). Documento: E:\Projetos\PADRAO_PROGRAMAS.md
// Uma peça só, sem biblioteca externa, que dá a todo programa web/pywebview:
//   1. splash com ícone e animação curta;
//   2. tela inicial com «Novo», «Recentes» e os modos próprios do programa;
//   3. tutorial obrigatório na primeira abertura (usa tour.js do _COMUM\TOUR_GUIADO; só conta como visto quando termina);
//   4. balão com NOME e DESCRIÇÃO ao passar o mouse (atributo data-dica="Nome|Descrição", igual ao CIS);
//   5. modo aula estilo jogo: pontos, retoma de onde parou, pula para qualquer aula, dados fictícios por cima;
//      ao sair volta ao modo normal com os dados reais (o programa recebe aoEntrarAula/aoSairAula).
//
// Uso mínimo (depois de tour.js):
//   Padrao.iniciar({
//     id: 'rip', nome: 'RIP', subtitulo: 'Réplica de programas', icone: '<svg ...>' ou 'icone.png', versao: '1.0',
//     novo:     { rotulo: 'Clonar programa', descricao: '...', acao: () => ... },
//     recentes: () => [{ nome, detalhe, quando, abrir: () => ... }],          // pode ser async
//     modos:    [{ nome, descricao, icone: '🛰', acao: () => ... }],
//     tour:     'principal',                                                    // nome registrado no Tour
//     aulas:    [{ id, titulo, resumo, pontos: 10, passos: [{ alvo, texto, feito: () => bool, antes?: () => ... }] }],
//     aoEntrarAula: () => carregar dados fictícios,  aoSairAula: () => recarregar dados reais,
//   });
//   Padrao.emAula()  -> true enquanto o modo aula está ligado (o programa NÃO grava nada real nesse tempo).
//   Padrao.mostrarInicio() / Padrao.abrirAulas() / Padrao.refazerTutorial()
'use strict';
(() => {
  if (window.Padrao) return;
  const $ = (s, r = document) => r.querySelector(s);
  const el = (tag, cls, html) => { const e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; };
  const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const guardar = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { /* sem armazenamento: segue */ } };
  const ler = (k, padrao) => { try { const v = localStorage.getItem(k); return v == null ? padrao : JSON.parse(v); } catch (e) { return padrao; } };
  const espera = ms => new Promise(r => setTimeout(r, ms));

  const CSS = `
  :root{--pd-fundo:#05070d;--pd-painel:rgba(14,26,48,.72);--pd-vidro:rgba(120,190,255,.08);--pd-linha:rgba(110,190,255,.28);
        --pd-texto:#dcecff;--pd-fraco:#8fa9c8;--pd-acento:#4cc3ff;--pd-acento2:#1f6fd1;--pd-ok:#5fe0b0;--pd-aviso:#ffcf6b}
  .pd-splash{position:fixed;inset:0;z-index:9500;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:18px;
    background:radial-gradient(circle at 50% 42%,#0b2347 0,#05070d 60%);color:var(--pd-texto);font:15px 'Segoe UI',system-ui,sans-serif;transition:opacity .45s ease}
  .pd-splash.sai{opacity:0;pointer-events:none}
  .pd-splash .pd-ic{width:112px;height:112px;display:flex;align-items:center;justify-content:center;animation:pdSurge .9s ease-out both}
  .pd-splash .pd-ic img,.pd-splash .pd-ic svg{width:100%;height:100%}
  .pd-splash h1{margin:0;font:600 30px 'Segoe UI',system-ui,sans-serif;letter-spacing:.14em;animation:pdSurge .9s .15s ease-out both}
  .pd-splash p{margin:0;color:var(--pd-fraco);animation:pdSurge .9s .3s ease-out both}
  .pd-splash .pd-barra{width:220px;height:3px;border-radius:3px;background:rgba(120,190,255,.15);overflow:hidden}
  .pd-splash .pd-barra i{display:block;height:100%;width:0;background:linear-gradient(90deg,var(--pd-acento2),var(--pd-acento));animation:pdCarrega var(--pd-ms,1500ms) ease-in-out forwards}
  @keyframes pdSurge{from{opacity:0;transform:translateY(10px) scale(.96)}to{opacity:1;transform:none}}
  @keyframes pdCarrega{to{width:100%}}
  .pd-inicio{position:fixed;inset:0;z-index:8000;overflow:auto;background:radial-gradient(circle at 20% 0,#0b2347 0,#05070d 55%);color:var(--pd-texto);
    font:15px/1.45 'Segoe UI',system-ui,sans-serif;display:flex;justify-content:center}
  .pd-inicio[hidden]{display:none}
  .pd-ini-caixa{width:min(1060px,100%);padding:34px 28px 40px;box-sizing:border-box}
  .pd-ini-topo{display:flex;align-items:center;gap:16px;margin-bottom:26px}
  .pd-ini-topo .pd-ic{width:56px;height:56px;flex:none}.pd-ini-topo .pd-ic img,.pd-ini-topo .pd-ic svg{width:100%;height:100%}
  .pd-ini-topo h1{margin:0;font:600 26px 'Segoe UI',system-ui,sans-serif;letter-spacing:.08em}
  .pd-ini-topo p{margin:2px 0 0;color:var(--pd-fraco)}
  .pd-ini-topo .pd-esp{flex:1}
  .pd-bt{font:inherit;font-size:14px;color:var(--pd-texto);background:var(--pd-vidro);border:1px solid var(--pd-linha);border-radius:10px;padding:8px 14px;cursor:pointer}
  .pd-bt:hover{border-color:var(--pd-acento);box-shadow:0 0 12px rgba(76,195,255,.25)}
  .pd-bt.forte{background:linear-gradient(180deg,rgba(76,195,255,.28),rgba(31,111,209,.28));border-color:var(--pd-acento)}
  .pd-grade{display:grid;grid-template-columns:minmax(260px,1fr) minmax(300px,1.3fr);gap:18px}
  @media (max-width:760px){.pd-grade{grid-template-columns:1fr}}
  .pd-cartao{background:var(--pd-painel);border:1px solid var(--pd-linha);border-radius:16px;padding:18px;backdrop-filter:blur(6px)}
  .pd-cartao h2{margin:0 0 12px;font:600 13px 'Segoe UI',system-ui,sans-serif;letter-spacing:.14em;text-transform:uppercase;color:var(--pd-acento)}
  .pd-novo{display:flex;flex-direction:column;gap:6px;width:100%;text-align:left;font:inherit;color:var(--pd-texto);cursor:pointer;
    background:linear-gradient(135deg,rgba(76,195,255,.18),rgba(31,111,209,.10));border:1px solid var(--pd-acento);border-radius:14px;padding:18px}
  .pd-novo b{font-size:19px}.pd-novo span{color:var(--pd-fraco)}
  .pd-novo:hover{box-shadow:0 0 18px rgba(76,195,255,.3)}
  .pd-modos{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:10px;margin-top:14px}
  .pd-modo{display:flex;gap:10px;align-items:flex-start;text-align:left;font:inherit;color:var(--pd-texto);cursor:pointer;background:var(--pd-vidro);
    border:1px solid var(--pd-linha);border-radius:12px;padding:12px}
  .pd-modo:hover{border-color:var(--pd-acento)}
  .pd-modo .pd-mi{font-size:22px;line-height:1}.pd-modo b{display:block}.pd-modo small{color:var(--pd-fraco)}
  .pd-rec{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;max-height:360px;overflow:auto}
  .pd-rec li button{width:100%;display:flex;justify-content:space-between;gap:10px;text-align:left;font:inherit;color:var(--pd-texto);cursor:pointer;
    background:var(--pd-vidro);border:1px solid var(--pd-linha);border-radius:10px;padding:10px 12px}
  .pd-rec li button:hover{border-color:var(--pd-acento)}
  .pd-rec small{color:var(--pd-fraco)}
  .pd-vazio{color:var(--pd-fraco);padding:10px 0}
  .pd-dica{position:fixed;z-index:9800;max-width:300px;padding:8px 11px;border-radius:10px;pointer-events:none;opacity:0;transition:opacity .12s;
    background:rgba(8,18,36,.96);border:1px solid var(--pd-linha);color:var(--pd-texto);font:13px/1.4 'Segoe UI',system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.5)}
  .pd-dica.ver{opacity:1}.pd-dica b{display:block;color:var(--pd-acento);font-size:13.5px;margin-bottom:2px}
  .pd-aulas-fundo{position:fixed;inset:0;z-index:9100;background:rgba(3,6,14,.72);display:flex;align-items:center;justify-content:center}
  .pd-aulas{width:min(720px,94vw);max-height:86vh;overflow:auto;background:#0a1426;border:1px solid var(--pd-linha);border-radius:18px;padding:20px;color:var(--pd-texto);
    font:15px/1.45 'Segoe UI',system-ui,sans-serif}
  .pd-aulas h2{margin:0 0 4px}.pd-aulas .pd-placar{color:var(--pd-aviso);font-weight:600}
  .pd-aula{display:flex;align-items:center;gap:12px;padding:10px 12px;border:1px solid var(--pd-linha);border-radius:12px;margin-top:8px;background:var(--pd-vidro)}
  .pd-aula .pd-n{width:30px;height:30px;border-radius:50%;display:flex;align-items:center;justify-content:center;border:1px solid var(--pd-acento);flex:none}
  .pd-aula.feita .pd-n{background:var(--pd-ok);color:#04121a;border-color:var(--pd-ok)}
  .pd-aula .pd-t{flex:1}.pd-aula small{color:var(--pd-fraco)}
  .pd-hud{position:fixed;z-index:9400;left:50%;top:10px;transform:translateX(-50%);display:flex;gap:10px;align-items:center;padding:7px 12px;border-radius:999px;
    background:rgba(8,18,36,.95);border:1px solid var(--pd-aviso);color:var(--pd-texto);font:13.5px 'Segoe UI',system-ui,sans-serif;box-shadow:0 6px 20px rgba(0,0,0,.5)}
  .pd-hud .pd-tag{color:var(--pd-aviso);font-weight:700;letter-spacing:.06em}
  .pd-hud button{font:inherit;font-size:12.5px;color:var(--pd-texto);background:var(--pd-vidro);border:1px solid var(--pd-linha);border-radius:999px;padding:3px 10px;cursor:pointer}
  .pd-tarefa{position:fixed;z-index:9400;right:16px;bottom:16px;width:330px;max-width:calc(100vw - 32px);padding:14px;border-radius:14px;background:rgba(8,18,36,.96);
    border:1px solid var(--pd-aviso);color:var(--pd-texto);font:14px/1.45 'Segoe UI',system-ui,sans-serif;box-shadow:0 10px 30px rgba(0,0,0,.5)}
  .pd-tarefa h4{margin:0 0 4px;color:var(--pd-aviso)}.pd-tarefa p{margin:0 0 10px}
  .pd-tarefa .pd-lin{display:flex;gap:8px;justify-content:flex-end}
  .pd-alvo-aula{outline:2px solid var(--pd-aviso)!important;outline-offset:3px;border-radius:6px}
  .pd-ganho{position:fixed;z-index:9600;left:50%;top:60px;transform:translateX(-50%);padding:8px 16px;border-radius:999px;background:var(--pd-ok);color:#04121a;
    font:700 15px 'Segoe UI',system-ui,sans-serif;transition:opacity .4s,transform .4s}
  .pd-ganho.sai{opacity:0;transform:translate(-50%,-14px)}
  body.pd-em-aula{box-shadow:inset 0 0 0 3px rgba(255,207,107,.55)}
  @media (prefers-reduced-motion:reduce){.pd-splash *,.pd-splash{animation:none!important;transition:none!important}}`;

  let cfg = null, dicaEl = null, dicaTimer = null, aula = null;
  const chave = s => `padrao:${cfg.id}:${s}`;

  function injetarCss() { if ($('#pd-css')) return; const s = el('style'); s.id = 'pd-css'; s.textContent = CSS; document.head.appendChild(s); }
  function iconeHtml() { const i = cfg.icone || ''; return i.trim().startsWith('<') ? i : (i ? `<img alt="" src="${esc(i)}">` : '◆'); }

  // ---------- 1. splash
  async function splash() {
    const ms = cfg.splashMs || 1500;
    const s = el('div', 'pd-splash', `<div class="pd-ic">${iconeHtml()}</div><h1>${esc(cfg.nome)}</h1><p>${esc(cfg.subtitulo || '')}</p>
      <div class="pd-barra" style="--pd-ms:${ms}ms"><i></i></div><p style="font-size:12px">${esc(cfg.versao ? 'versão ' + cfg.versao : '')}</p>`);
    s.id = 'pd-splash'; document.body.appendChild(s);
    await espera(ms); s.classList.add('sai'); await espera(460); s.remove();
  }

  // ---------- 2. tela inicial
  async function montarInicio() {
    let t = $('#pd-inicio');
    if (!t) { t = el('div', 'pd-inicio'); t.id = 'pd-inicio'; document.body.appendChild(t); }
    const novo = cfg.novo || { rotulo: 'Novo', descricao: '' };
    t.innerHTML = `<div class="pd-ini-caixa">
      <div class="pd-ini-topo"><div class="pd-ic">${iconeHtml()}</div><div><h1>${esc(cfg.nome)}</h1><p>${esc(cfg.subtitulo || '')}</p></div><div class="pd-esp"></div>
        <button class="pd-bt" id="pd-bt-aulas" data-dica="Modo aula|Aulas estilo jogo com pontos, usando dados de exemplo. Você pode pular para qualquer aula e retomar de onde parou.">🎓 Modo aula</button>
        <button class="pd-bt" id="pd-bt-tutorial" data-dica="Tutorial|Mostra de novo o passo a passo com balões que apontam cada controle.">❔ Tutorial</button>
        <button class="pd-bt" id="pd-bt-entrar" data-dica="Ir para o programa|Fecha esta tela e abre o programa direto.">Entrar ▸</button></div>
      <div class="pd-grade">
        <div class="pd-cartao"><h2>Começar</h2>
          <button class="pd-novo" id="pd-novo" data-dica="${esc(novo.rotulo)}|${esc(novo.descricao || 'Começa um trabalho novo.')}"><b>＋ ${esc(novo.rotulo)}</b><span>${esc(novo.descricao || '')}</span></button>
          <div class="pd-modos" id="pd-modos"></div></div>
        <div class="pd-cartao"><h2>Recentes</h2><ul class="pd-rec" id="pd-rec"><li class="pd-vazio">Carregando…</li></ul></div>
      </div></div>`;
    $('#pd-novo').onclick = () => { esconderInicio(); novo.acao && novo.acao(); };
    $('#pd-bt-entrar').onclick = esconderInicio;
    $('#pd-bt-tutorial').onclick = () => { esconderInicio(); refazerTutorial(); };
    $('#pd-bt-aulas').onclick = abrirAulas;
    const mods = $('#pd-modos');
    (cfg.modos || []).forEach(m => {
      const b = el('button', 'pd-modo', `<span class="pd-mi">${esc(m.icone || '◆')}</span><span><b>${esc(m.nome)}</b><small>${esc(m.descricao || '')}</small></span>`);
      b.dataset.dica = `${m.nome}|${m.descricao || ''}`; b.onclick = () => { esconderInicio(); m.acao && m.acao(); }; mods.appendChild(b);
    });
    let lista = [];
    try { lista = (await (cfg.recentes ? cfg.recentes() : [])) || []; } catch (e) { lista = []; }
    const ul = $('#pd-rec'); ul.innerHTML = '';
    if (!lista.length) ul.innerHTML = '<li class="pd-vazio">Nada ainda. Comece pelo botão ao lado.</li>';
    lista.slice(0, 30).forEach(r => {
      const li = el('li'); const b = el('button', '', `<span><b>${esc(r.nome)}</b><br><small>${esc(r.detalhe || '')}</small></span><small>${esc(r.quando || '')}</small>`);
      b.dataset.dica = `${r.nome}|Abrir este trabalho de onde você parou.`; b.onclick = () => { esconderInicio(); r.abrir && r.abrir(); }; li.appendChild(b); ul.appendChild(li);
    });
    t.hidden = false;
  }
  function esconderInicio() { const t = $('#pd-inicio'); if (t) t.hidden = true; }

  // ---------- 3. tutorial obrigatório
  async function tutorial(forcar) {
    if (!cfg.tour || !window.Tour) return;
    if (!forcar && ler(chave('tutorial_visto'), false)) return;
    // tour.js grava tour_visto_<nome> só quando o tour TERMINA; saiu no meio = volta na próxima abertura (obrigatório)
    try { localStorage.removeItem('tour_visto_' + cfg.tour); } catch (e) { }
    try { await window.Tour.iniciar(cfg.tour); } catch (e) { console.warn('tutorial', e); return; }
    while (window.Tour.ativo()) await espera(250);
    if (window.Tour.visto(cfg.tour)) guardar(chave('tutorial_visto'), true);
  }
  function refazerTutorial() { return tutorial(true); }

  // ---------- 4. balão de dica (nome + descrição)
  function ligarDicas() {
    dicaEl = el('div', 'pd-dica'); dicaEl.id = 'pd-dica'; document.body.appendChild(dicaEl);
    const alvoDe = n => { while (n && n !== document.body) { if (n.dataset && (n.dataset.dica || (n.title && n.matches && n.matches('button,a,[role=button],input,select,label')))) return n; n = n.parentNode; } return null; };
    document.addEventListener('mouseover', ev => {
      const a = alvoDe(ev.target); clearTimeout(dicaTimer);
      if (!a) { dicaEl.classList.remove('ver'); return; }
      if (a.title && !a.dataset.dica) { a.dataset.dica = (a.textContent.trim().slice(0, 40) || a.title) + '|' + a.title; a.removeAttribute('title'); }
      dicaTimer = setTimeout(() => {
        const [nome, ...desc] = a.dataset.dica.split('|');
        dicaEl.innerHTML = `<b>${esc(nome)}</b>${esc(desc.join('|'))}`;
        const r = a.getBoundingClientRect(), W = innerWidth, H = innerHeight;
        dicaEl.classList.add('ver');
        const bw = dicaEl.offsetWidth, bh = dicaEl.offsetHeight;
        let x = Math.min(W - bw - 8, Math.max(8, r.left + r.width / 2 - bw / 2)), y = r.bottom + 8;
        if (y + bh > H - 8) y = Math.max(8, r.top - bh - 8);
        dicaEl.style.left = x + 'px'; dicaEl.style.top = y + 'px';
      }, 380);
    });
    document.addEventListener('mousedown', () => { clearTimeout(dicaTimer); dicaEl.classList.remove('ver'); }, true);
  }

  // ---------- 5. modo aula (jogo)
  const progresso = () => ler(chave('aulas'), { feitas: {}, pontos: 0, atual: null, passo: 0 });
  const salvarProg = p => guardar(chave('aulas'), p);
  function abrirAulas() {
    const p = progresso(), aulas = cfg.aulas || [];
    const total = aulas.reduce((s, a) => s + (a.pontos || 10), 0);
    const f = el('div', 'pd-aulas-fundo'); f.id = 'pd-aulas';
    f.innerHTML = `<div class="pd-aulas"><div style="display:flex;justify-content:space-between;align-items:center;gap:10px">
      <div><h2>🎓 Modo aula</h2><div class="pd-placar">⭐ ${p.pontos} de ${total} pontos · ${Object.keys(p.feitas).length}/${aulas.length} aulas</div></div>
      <div style="display:flex;gap:8px">${p.atual ? '<button class="pd-bt forte" id="pd-retomar">▶ Retomar</button>' : ''}<button class="pd-bt" id="pd-fechar-aulas">Fechar</button></div></div>
      <p style="color:var(--pd-fraco);margin:10px 0 0">Nas aulas o programa usa <b>dados de exemplo</b> por cima dos seus. Nada real é gravado. Ao sair, tudo volta como estava.</p>
      <div id="pd-lista-aulas"></div></div>`;
    document.body.appendChild(f);
    const lista = $('#pd-lista-aulas', f);
    aulas.forEach((a, i) => {
      const feita = !!p.feitas[a.id];
      const d = el('div', 'pd-aula' + (feita ? ' feita' : ''), `<div class="pd-n">${feita ? '✓' : i + 1}</div><div class="pd-t"><b>${esc(a.titulo)}</b><br><small>${esc(a.resumo || '')} · ${a.pontos || 10} pts</small></div>`);
      const b = el('button', 'pd-bt', feita ? 'Refazer' : (p.atual === a.id ? 'Continuar' : 'Começar')); b.onclick = () => { f.remove(); comecarAula(a.id, p.atual === a.id ? p.passo : 0); };
      d.appendChild(b); lista.appendChild(d);
    });
    $('#pd-fechar-aulas', f).onclick = () => f.remove();
    const r = $('#pd-retomar', f); if (r) r.onclick = () => { f.remove(); comecarAula(p.atual, p.passo); };
  }

  async function comecarAula(id, passo) {
    const a = (cfg.aulas || []).find(x => x.id === id); if (!a) return;
    esconderInicio();
    if (!aula) { document.body.classList.add('pd-em-aula'); try { await (cfg.aoEntrarAula && cfg.aoEntrarAula()); } catch (e) { console.warn('aoEntrarAula', e); } }
    aula = { a, i: passo || 0, timer: null };
    const p = progresso(); p.atual = id; p.passo = aula.i; salvarProg(p);
    hud(); mostrarPasso();
  }
  function hud() {
    let h = $('#pd-hud'); if (!h) { h = el('div', 'pd-hud'); h.id = 'pd-hud'; document.body.appendChild(h); }
    const p = progresso();
    h.innerHTML = `<span class="pd-tag">MODO AULA</span><span>⭐ ${p.pontos}</span><span>${esc(aula.a.titulo)} · passo ${aula.i + 1}/${aula.a.passos.length}</span>
      <button id="pd-hud-aulas">Aulas</button><button id="pd-hud-sair">Sair da aula</button>`;
    $('#pd-hud-aulas').onclick = () => { pararPasso(); abrirAulas(); };
    $('#pd-hud-sair').onclick = () => sairAula();
  }
  function pararPasso() { if (!aula) return; clearInterval(aula.timer); document.querySelectorAll('.pd-alvo-aula').forEach(e => e.classList.remove('pd-alvo-aula')); const t = $('#pd-tarefa'); if (t) t.remove(); }
  async function mostrarPasso() {
    pararPasso();
    const ps = aula.a.passos[aula.i];
    if (!ps) return concluirAula();
    try { await (ps.antes && ps.antes()); } catch (e) { }
    const alvo = ps.alvo ? (typeof ps.alvo === 'function' ? ps.alvo() : $(ps.alvo)) : null;
    if (alvo) { alvo.classList.add('pd-alvo-aula'); alvo.scrollIntoView && alvo.scrollIntoView({ block: 'nearest' }); }
    const t = el('div', 'pd-tarefa', `<h4>Tarefa ${aula.i + 1} de ${aula.a.passos.length}</h4><p>${ps.texto}</p>
      <div class="pd-lin"><button class="pd-bt" id="pd-pular">Pular passo</button>${ps.feito ? '' : '<button class="pd-bt forte" id="pd-ok">Entendi ▸</button>'}</div>`);
    t.id = 'pd-tarefa'; document.body.appendChild(t);
    $('#pd-pular').onclick = () => avancar(false);
    const ok = $('#pd-ok'); if (ok) ok.onclick = () => avancar(true);
    if (ps.feito) aula.timer = setInterval(() => { let v = false; try { v = !!ps.feito(); } catch (e) { } if (v) avancar(true); }, 300);
    hud();
  }
  function ganho(txt) { const g = el('div', 'pd-ganho', txt); document.body.appendChild(g); setTimeout(() => g.classList.add('sai'), 900); setTimeout(() => g.remove(), 1400); }
  function avancar(feito) {
    if (!aula) return;
    if (feito && aula.a.passos[aula.i].feito) ganho('+1 ✓');
    aula.i++; const p = progresso(); p.passo = aula.i; salvarProg(p);
    mostrarPasso();
  }
  function concluirAula() {
    const p = progresso(); const ja = !!p.feitas[aula.a.id];
    if (!ja) { p.pontos += aula.a.pontos || 10; ganho(`🏆 Aula concluída · +${aula.a.pontos || 10} pontos`); }
    else ganho('🏆 Aula refeita');
    p.feitas[aula.a.id] = new Date().toISOString(); p.atual = null; p.passo = 0; salvarProg(p);
    const aulas = cfg.aulas || []; const prox = aulas.find(x => !p.feitas[x.id]);
    pararPasso();
    const t = el('div', 'pd-tarefa', `<h4>Muito bem!</h4><p>${prox ? 'Próxima aula: <b>' + esc(prox.titulo) + '</b>.' : 'Você fez todas as aulas.'}</p>
      <div class="pd-lin"><button class="pd-bt" id="pd-fim-sair">Sair do modo aula</button>${prox ? '<button class="pd-bt forte" id="pd-fim-prox">Próxima ▸</button>' : ''}</div>`);
    t.id = 'pd-tarefa'; document.body.appendChild(t);
    $('#pd-fim-sair').onclick = () => sairAula();
    const b = $('#pd-fim-prox'); if (b) b.onclick = () => comecarAula(prox.id, 0);
    hud();
  }
  async function sairAula() {
    pararPasso(); const h = $('#pd-hud'); if (h) h.remove();
    aula = null; document.body.classList.remove('pd-em-aula');
    try { await (cfg.aoSairAula && cfg.aoSairAula()); } catch (e) { console.warn('aoSairAula', e); }
  }

  // ---------- início
  async function iniciar(c) {
    cfg = Object.assign({ id: 'programa', nome: 'Programa' }, c);
    injetarCss(); ligarDicas();
    if (!c.semSplash) await splash();
    if (c.semInicio) { if(!c.semTutorial) await tutorial(false); return; }
    await montarInicio();
    if (!ler(chave('tutorial_visto'), false) && cfg.tour && window.Tour) { esconderInicio(); await tutorial(false); await montarInicio(); }
  }

  window.Padrao = {
    iniciar, mostrarInicio: montarInicio, esconderInicio, abrirAulas, comecarAula, sairAula, refazerTutorial,
    emAula: () => !!aula, progressoAulas: progresso,
    _zerar() { ['tutorial_visto', 'aulas'].forEach(k => { try { localStorage.removeItem(chave(k)); } catch (e) { } }); },
  };
})();
