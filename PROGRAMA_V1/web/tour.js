// TOUR GUIADO · padrão dos programas do doug (Claude, 01/12/2026).
// Pedido do doug: em todos os programas, um passo a passo com balões que apontam certinho para cada controle ("primeiro você faz assim, depois assim"),
// além de um manualzinho em documento. Este arquivo é a peça COMUM: cada programa copia tour.js para a sua pasta web e registra os seus passos.
//
//   Tour.registrar({ nome: 'principal', titulo: 'Passo a passo', passos: [
//       { alvo: '#botao', titulo: 'Primeiro, escolha quem usa', texto: 'Clique aqui e …', antes: () => abrirAba('inicio') },   // antes (opcional) prepara a tela
//       { alvo: '#campo', titulo: '…', texto: '…', semAlvo: 'Esta parte aparece depois que você …' },                              // semAlvo (opcional) se o alvo não existir
//   ]});
//   Tour.iniciar('principal');          // botão «Passo a passo» chama isto
//   Tour.verificar('principal');        // devolve os passos cujo alvo não foi achado (para teste)
//
// Regras visuais (conforto do doug): cores suaves, nada de piscar ou pulsar; só um esmaecer curto. Esc sai, setas e Enter andam.
'use strict';
(() => {
  if (window.Tour) return;
  const registro = {};
  let ativo = null;                       // {nome, i, el:{capa, foco, bal, seta}, sessao}
  const css = [
    '.tour-capa{position:fixed;inset:0;z-index:9000;background:transparent}',
    '.tour-foco{position:fixed;z-index:9001;border-radius:12px;pointer-events:none;box-shadow:0 0 0 9999px rgba(10,8,24,.60),0 0 0 3px var(--tour-acc,#e8c872);transition:all .25s ease}',
    '.tour-foco.sem{box-shadow:0 0 0 9999px rgba(10,8,24,.60);border-radius:0}',
    ".tour-bal{position:fixed;z-index:9002;width:340px;max-width:calc(100vw - 24px);padding:14px 16px 12px;border-radius:14px;background:var(--tour-bg,#f4ead2);color:var(--tour-fg,#2b2135);box-shadow:0 10px 30px rgba(0,0,0,.5);font:15px/1.45 'Segoe UI',system-ui,sans-serif}",
    ".tour-bal h3{margin:0 0 6px;font:600 17px/1.3 'Segoe UI',system-ui,sans-serif;color:var(--tour-fg,#2b2135)}",
    '.tour-bal p{margin:0 0 10px}',
    '.tour-bal .tour-meta{font-size:12.5px;opacity:.75;margin-bottom:6px}',
    '.tour-bal .tour-nota{font-size:13px;opacity:.85;border-left:3px solid var(--tour-acc,#c9a24b);padding-left:8px;margin:0 0 10px}',
    '.tour-bal .tour-dicas{margin:0 0 10px;padding:0;list-style:none}',
    '.tour-bal .tour-dicas li{display:inline-block;margin:0 6px 6px 0;padding:3px 11px;border-radius:999px;background:rgba(43,33,53,.10);font-size:14px}',
    '.tour-bal .tour-rot{font-size:13px;opacity:.75;margin:0 0 4px}',
    '.tour-bal .tour-bts{display:flex;gap:8px;justify-content:space-between;align-items:center}',
    '.tour-bal button{font:inherit;font-size:14px;padding:7px 14px;border-radius:9px;border:1px solid rgba(43,33,53,.35);background:rgba(43,33,53,.06);color:inherit;cursor:pointer}',
    '.tour-bal button.principal{background:var(--tour-fg,#2b2135);color:var(--tour-bg,#f4ead2);border-color:transparent}',
    '.tour-bal button:hover{filter:brightness(1.08)}',
    '.tour-bal button:disabled{opacity:.4;cursor:default}',
    '.tour-seta{position:fixed;z-index:9002;width:20px;height:20px;background:var(--tour-bg,#f4ead2);transform:rotate(45deg)}',
    '@media (prefers-reduced-motion:reduce){.tour-foco{transition:none}}',
  ].join('\n');
  function injetarCss() { if (document.getElementById('tour-css')) return; const s = document.createElement('style'); s.id = 'tour-css'; s.textContent = css; document.head.appendChild(s); }
  const espera = ms => new Promise(r => setTimeout(r, ms));
  function achar(alvo) { try { return typeof alvo === 'function' ? alvo() : document.querySelector(alvo); } catch (e) { return null; } }
  function visivel(el) { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0; }
  async function esperarAlvo(alvo, ms) {
    const fim = Date.now() + (ms || 2500);
    while (Date.now() < fim) { const el = achar(alvo); if (visivel(el)) return el; await espera(120); }
    return null;
  }

  function posicionar(bal, seta, rect) {
    const W = window.innerWidth, H = window.innerHeight, m = 12;
    const bw = bal.offsetWidth, bh = bal.offsetHeight;
    seta.style.display = 'none';
    if (!rect) { bal.style.left = Math.max(m, (W - bw) / 2) + 'px'; bal.style.top = Math.max(m, (H - bh) / 2) + 'px'; return; }
    const esp = { baixo: H - rect.bottom - 18, cima: rect.top - 18, direita: W - rect.right - 18, esquerda: rect.left - 18 };
    const cabe = { baixo: esp.baixo >= bh, cima: esp.cima >= bh, direita: esp.direita >= bw, esquerda: esp.esquerda >= bw };
    const lado = ['baixo', 'cima', 'direita', 'esquerda'].find(l => cabe[l]) || (esp.baixo >= esp.cima ? 'baixo' : 'cima');
    let x, y;
    if (lado === 'baixo') { x = rect.left + rect.width / 2 - bw / 2; y = rect.bottom + 16; }
    else if (lado === 'cima') { x = rect.left + rect.width / 2 - bw / 2; y = rect.top - bh - 16; }
    else if (lado === 'direita') { x = rect.right + 16; y = rect.top + rect.height / 2 - bh / 2; }
    else { x = rect.left - bw - 16; y = rect.top + rect.height / 2 - bh / 2; }
    x = Math.min(Math.max(m, x), W - bw - m); y = Math.min(Math.max(m, y), H - bh - m);
    bal.style.left = x + 'px'; bal.style.top = y + 'px';
    // seta: aponta para o centro do alvo, presa à borda do balão
    const cx = Math.min(Math.max(x + 22, rect.left + rect.width / 2), x + bw - 22), cy = Math.min(Math.max(y + 22, rect.top + rect.height / 2), y + bh - 22);
    seta.style.display = 'block';
    if (lado === 'baixo') { seta.style.left = (cx - 10) + 'px'; seta.style.top = (y - 10) + 'px'; }
    else if (lado === 'cima') { seta.style.left = (cx - 10) + 'px'; seta.style.top = (y + bh - 10) + 'px'; }
    else if (lado === 'direita') { seta.style.left = (x - 10) + 'px'; seta.style.top = (cy - 10) + 'px'; }
    else { seta.style.left = (x + bw - 10) + 'px'; seta.style.top = (cy - 10) + 'px'; }
  }

  async function mostrar(i) {
    const T = ativo; if (!T) return;
    const def = registro[T.nome], p = def.passos[i];
    T.i = i;
    const sessao = T.sessao = (T.sessao || 0) + 1;
    if (p.antes) { try { await p.antes(); } catch (e) { /* segue mesmo assim */ } }
    let el = (p.alvo === null || p.alvo === undefined) ? null : await esperarAlvo(p.alvo, p.antes ? 3000 : 1500);     // 01/12: passo sem alvo (balão no centro) não espera
    if (!ativo || ativo.sessao !== sessao) return;            // o usuário andou ou saiu enquanto esperava
    let r = null;
    if (el) {
      el.scrollIntoView({ block: 'center', inline: 'nearest' });
      // a tela pode se redesenhar depois de trocar de aba: pega o elemento de novo até a posição parar de mudar
      let ant = '';
      for (let k = 0; k < 15; k++) {
        await espera(100);
        const novo = achar(p.alvo);
        if (visivel(novo)) { el = novo; const q = novo.getBoundingClientRect(); const marca = [q.left, q.top, q.width, q.height].map(Math.round).join(','); if (marca === ant) break; ant = marca; }
      }
      if (!ativo || ativo.sessao !== sessao) return;
      r = visivel(el) ? el.getBoundingClientRect() : null;
    }
    const pad = 6;
    const foco = T.el.foco, bal = T.el.bal, seta = T.el.seta;
    if (r) { foco.className = 'tour-foco'; foco.style.cssText = 'left:' + (r.left - pad) + 'px;top:' + (r.top - pad) + 'px;width:' + (r.width + 2 * pad) + 'px;height:' + (r.height + 2 * pad) + 'px'; }
    else { foco.className = 'tour-foco sem'; foco.style.cssText = 'left:0;top:0;width:0;height:0'; }
    bal.innerHTML = '';
    const meta = document.createElement('div'); meta.className = 'tour-meta'; meta.textContent = (def.titulo || 'Passo a passo') + ' · passo ' + (i + 1) + ' de ' + def.passos.length;
    const h = document.createElement('h3'); h.textContent = p.titulo || '';
    const t = document.createElement('p'); t.textContent = p.texto || '';
    bal.append(meta, h, t);
    if (p.dicas && p.dicas.length) {            // 01/12 (BIM): frases que a pessoa pode falar/fazer, como etiquetas (opcional; os outros programas não usam)
      const rot = document.createElement('div'); rot.className = 'tour-rot'; rot.textContent = p.rotuloDicas || 'Você pode falar ou fazer:';
      const ul = document.createElement('ul'); ul.className = 'tour-dicas'; p.dicas.forEach(d => { const li = document.createElement('li'); li.textContent = d; ul.appendChild(li); });
      bal.append(rot, ul);
    }
    if (!el && p.semAlvo) { const n = document.createElement('p'); n.className = 'tour-nota'; n.textContent = p.semAlvo; bal.appendChild(n); }
    const bts = document.createElement('div'); bts.className = 'tour-bts';
    const sair = document.createElement('button'); sair.textContent = 'Sair'; sair.onclick = () => Tour.sair();
    const dir = document.createElement('div'); dir.style.cssText = 'display:flex;gap:8px';
    const volta = document.createElement('button'); volta.textContent = 'Voltar'; volta.disabled = i === 0; volta.onclick = () => mostrar(i - 1);
    const prox = document.createElement('button'); prox.className = 'principal'; prox.textContent = i === def.passos.length - 1 ? 'Terminar' : 'Próximo';
    prox.onclick = () => (i === def.passos.length - 1 ? Tour.sair(true) : mostrar(i + 1));
    dir.append(volta, prox); bts.append(sair, dir); bal.appendChild(bts);
    posicionar(bal, seta, r);
    prox.focus();
    if (typeof def.aoMostrar === 'function') { try { def.aoMostrar(p, i); } catch (e) { /* o gancho nunca derruba o tour */ } }     // 01/12 (BIM): gancho opcional (ex.: ler o balão em voz alta)
  }

  const Tour = {
    registrar(def) { registro[def.nome] = def; },
    lista() { return Object.keys(registro); },
    ativo() { return !!ativo; },
    // 01/12 (BIM, navegação por voz ou por código): andam como os botões; no último passo, proximo() termina o tour
    proximo() { if (!ativo) return; const def = registro[ativo.nome]; if (ativo.i < def.passos.length - 1) mostrar(ativo.i + 1); else Tour.sair(true); },
    voltar() { if (ativo && ativo.i > 0) mostrar(ativo.i - 1); },
    repetir() { if (ativo) mostrar(ativo.i); },
    passo() { return ativo ? ativo.i : -1; },
    total() { return ativo ? registro[ativo.nome].passos.length : 0; },
    balao() { return ativo ? ativo.el.bal : null; },
    async iniciar(nome, desde) {
      if (!registro[nome]) throw new Error('tour desconhecido: ' + nome);
      Tour.sair();
      injetarCss();
      const capa = document.createElement('div'); capa.className = 'tour-capa'; capa.setAttribute('role', 'dialog'); capa.setAttribute('aria-label', 'Passo a passo');
      const foco = document.createElement('div'); foco.className = 'tour-foco';
      const seta = document.createElement('div'); seta.className = 'tour-seta';
      const bal = document.createElement('div'); bal.className = 'tour-bal';
      document.body.append(capa, foco, seta, bal);
      ativo = { nome, i: desde || 0, el: { capa, foco, bal, seta }, sessao: 0 };
      document.addEventListener('keydown', teclas, true); window.addEventListener('resize', reposicionar);
      await mostrar(desde || 0);
    },
    sair(terminou) {
      if (!ativo) return;
      Object.values(ativo.el).forEach(e => e.remove());
      const nome = ativo.nome; const defSair = registro[nome]; ativo = null;
      document.removeEventListener('keydown', teclas, true); window.removeEventListener('resize', reposicionar);
      try { if (terminou) localStorage.setItem('tour_visto_' + nome, '1'); } catch (e) { /* sem armazenamento */ }
      if (defSair && typeof defSair.aoSair === 'function') { try { defSair.aoSair(!!terminou); } catch (e) { /* ignora */ } }      // 01/12 (BIM): gancho opcional
    },
    visto(nome) { try { return localStorage.getItem('tour_visto_' + nome) === '1'; } catch (e) { return false; } },
    // para teste: percorre os passos (sem mostrar) e devolve os que não acharam o alvo
    async verificar(nome) {
      const def = registro[nome]; const faltam = [];
      for (let i = 0; i < def.passos.length; i++) {
        const p = def.passos[i];
        if (p.antes) { try { await p.antes(); } catch (e) { faltam.push({ i: i + 1, titulo: p.titulo, erro: 'antes falhou: ' + e.message }); continue; } }
        const el = await esperarAlvo(p.alvo, 3000);
        if (!el) faltam.push({ i: i + 1, titulo: p.titulo, alvo: String(p.alvo), semAlvo: !!p.semAlvo });
      }
      return faltam;
    },
  };
  function reposicionar() { if (ativo) mostrar(ativo.i); }
  function teclas(ev) {
    if (!ativo) return;
    const def = registro[ativo.nome];
    if (ev.key === 'Escape') { ev.preventDefault(); ev.stopPropagation(); Tour.sair(); }
    else if (ev.key === 'ArrowRight' || ev.key === 'Enter') { ev.preventDefault(); ev.stopPropagation(); if (ativo.i < def.passos.length - 1) mostrar(ativo.i + 1); else Tour.sair(true); }
    else if (ev.key === 'ArrowLeft') { ev.preventDefault(); ev.stopPropagation(); if (ativo.i > 0) mostrar(ativo.i - 1); }
  }
  window.Tour = Tour;
})();
