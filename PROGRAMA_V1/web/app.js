// PESQUISADOR V4 · tela (Claude, 02/12/2026). Fala com o servidor por POST /api/pq. No modo aula manda {aula:true} e o servidor usa o banco fictício.
'use strict';
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const emAula = () => !!(window.Padrao && Padrao.emAula());
const NOMES_TIPO = { texto: '📄 Texto', referencia: '📚 Referência', produto: '🛒 Produto', video: '🎬 Vídeo', imagem: '🖼 Foto', programa: '💾 Programa' };
const E = { aba: 'painel', pesquisa: null, filtro: 'todos', fontes: [], cfg: null, tarefa: null, escolhaFontes: null };

async function api(acao, dados = {}) {
  const r = await fetch('/api/pq', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ acao, aula: emAula(), ...dados }) });
  const j = await r.json().catch(() => ({ erro: 'resposta inválida do servidor' }));
  if (!r.ok) throw new Error(j.erro || ('erro ' + r.status));
  return j;
}
function aviso(txt, tipo = '') {
  const d = document.createElement('div'); d.className = 'aviso ' + tipo; d.textContent = txt; $('#avisos').appendChild(d);
  setTimeout(() => d.remove(), tipo === 'erro' ? 7000 : 4000);
}
async function tentar(f) { try { return await f(); } catch (e) { aviso(e.message, 'erro'); } }
function modal(html) { $('#modal-corpo').innerHTML = html; $('#modal').hidden = false; }
$('#modal-fechar').onclick = () => { $('#modal').hidden = true; };
$('#modal').onclick = ev => { if (ev.target.id === 'modal') $('#modal').hidden = true; };

// ---------------------------------------------------------------- abas
function abrirAba(nome) {
  E.aba = nome;
  $$('#abas button').forEach(b => b.classList.toggle('ativa', b.dataset.aba === nome));
  $$('.aba').forEach(s => s.classList.toggle('ativa', s.id === 'aba-' + nome));
  const f = { painel: carregarPainel, pesquisar: prepararPesquisa, resultados: carregarResultados, videos: carregarVideos, downloads: carregarDownloads,
    fontes: carregarFontes, duplicados: carregarDuplicados, exemplos: carregarExemplos, config: carregarConfig, design: atualizarDesign }[nome];
  if (f) tentar(f);
}
$$('#abas button').forEach(b => b.onclick = () => abrirAba(b.dataset.aba));

// ---------------------------------------------------------------- painel
async function carregarPainel() {
  const p = await api('painel');
  const c = [['Pesquisas feitas', p.pesquisas], ['Achados guardados', p.achados], ['Fontes ligadas', `${p.fontes_ligadas} de ${p.fontes_total}`],
    ['Fontes aprendidas', p.aprendidas], ['Sugestões de fonte', p.sugeridas], ['Duplicados juntados', p.duplicados], ['Downloads', p.downloads],
    ['Na quarentena', p.quarentena], ['Sites que acertam', p.dominios_bons], ['Exemplos', p.exemplos]];
  $('#cards-painel').innerHTML = c.map(([k, v]) => `<div class="vidro card"><span>${esc(k)}</span><b>${esc(v)}</b></div>`).join('');
  $('#painel-ultimas').innerHTML = p.ultimas.length ? p.ultimas.map(u => `<div class="item"><div class="t"><b>${esc(u.alvo)}</b><br><small class="fraco">${esc(u.quando)} · ${u.total} achados · ${u.novos || 0} novos · ${u.segundos} s</small></div>
    <button class="bt" data-abrir="${u.id}" data-dica="Abrir|Mostra os resultados desta pesquisa.">Abrir</button></div>`).join('') : '<div class="vazio">Nenhuma pesquisa ainda. Vá em 🔎 Pesquisar.</div>';
  $$('[data-abrir]', $('#painel-ultimas')).forEach(b => b.onclick = () => abrirPesquisa(+b.dataset.abrir));
  $('#painel-aprendeu').innerHTML = `<ul class="texto-longo">
    <li><b>${p.aprendidas}</b> fonte(s) aprendida(s) por você ou pelo próprio programa.</li>
    <li><b>${p.dominios_bons}</b> site(s) com nota ≥ 0,5 sobem na fila das próximas pesquisas.</li>
    <li><b>${p.sugeridas}</b> buscador(es) achado(s) em páginas, esperando teste (aba Fontes).</li>
    <li>Grafo de aprendizado (GEP): <b>${p.aprende ? 'ligado' : 'desligado (sem o disco E:)'}</b>.</li>
    <li>Rota: <b>${esc(p.rota)}</b> · .onion: <b>${p.onion ? 'ligado' : 'desligado'}</b> · versão ${esc(p.versao)}</li></ul>`;
}

// ---------------------------------------------------------------- pesquisar
async function prepararPesquisa() {
  const f = await api('fontes'); E.fontes = f.fontes;
  const lig = E.fontes.filter(x => x.ligada);
  $('#p-nfontes').textContent = E.escolhaFontes ? E.escolhaFontes.length + ' escolhidas' : lig.length;
  $('#p-fontes-lista').innerHTML = E.fontes.map(x => `<label class="chk" data-dica="${esc(x.nome)}|${esc(x.tipo)} · ${esc(x.origem)}${x.robots && !x.dispensa ? ' · bloqueada pelo robots (ligue a dispensa na aba Fontes)' : ''}">
    <input type="checkbox" value="${esc(x.id)}" ${(E.escolhaFontes ? E.escolhaFontes.includes(x.id) : x.ligada) ? 'checked' : ''}> ${esc(x.nome)}</label>`).join('');
  $$('#p-fontes-lista input').forEach(i => i.onchange = () => { E.escolhaFontes = $$('#p-fontes-lista input:checked').map(x => x.value); $('#p-nfontes').textContent = E.escolhaFontes.length + ' escolhidas'; });
  const c = (await api('config')).config; $('#p-rodadas').value = c.rodadas; $('#p-paginas').value = c.max_paginas;
}
$('#p-fontes-bt').onclick = () => { const l = $('#p-fontes-lista'); l.hidden = !l.hidden; };
const lista = s => s.split(',').map(x => x.trim()).filter(Boolean);
async function pesquisar(alvo) {
  if (E.tarefa) { aviso('Já existe uma pesquisa sendo acompanhada. Aguarde ou volte ao modo de origem.', 'erro'); return; }
  alvo = (alvo || $('#p-alvo').value).trim();
  if (alvo.length < 2) { aviso('Escreva o que quer pesquisar.', 'erro'); $('#p-alvo').focus(); return; }
  $('#p-alvo').value = alvo;
  if (E.aba !== 'pesquisar') abrirAba('pesquisar');
  const quero = $$('#p-tipos input:checked').map(i => i.value);
  const t = { id: null, n: 0, aula: emAula() };
  E.tarefa = t;
  $('#p-ir').disabled = true;
  try {
    const r = await api('pesquisar', { alvo, quero, aula: t.aula, rodadas: +$('#p-rodadas').value, max_paginas: +$('#p-paginas').value, fontes: E.escolhaFontes,
      obrigatorios: lista($('#p-obrig').value), excluidos: lista($('#p-excl').value), sementes: lista($('#p-sementes').value) });
    t.id = r.tarefa;
  } catch (e) {
    E.tarefa = null; $('#p-ir').disabled = false; throw e;
  }
  $('#and-fontes').innerHTML = ''; $('#and-log').innerHTML = ''; $('#and-barra').style.width = '2%';
  $('#andamento').hidden = t.aula !== emAula();
  acompanhar();
}
async function recuperarAcompanhamento() {
  if (E.tarefa) { aviso('Já existe uma pesquisa sendo acompanhada.'); return; }
  const aula = emAula(), botao = $('#p-recuperar');
  if (botao.disabled) return;
  botao.disabled = true;
  try {
    const ativas = await api('tarefas_ativas', { aula });
    if (E.tarefa || emAula() !== aula) return;
    if (!ativas.length) { aviso('Nenhuma pesquisa ativa neste modo. Confira o histórico de resultados.'); return; }
    if (ativas.length !== 1) { aviso('Há mais de uma pesquisa ativa. Não foi possível escolher com segurança.', 'erro'); return; }
    E.tarefa = { id: ativas[0].id, n: 0, aula };
    $('#and-fontes').innerHTML = ''; $('#and-log').innerHTML = ''; $('#and-barra').style.width = '2%';
    $('#andamento').hidden = false;
    $('#p-ir').disabled = true;
    aviso('Acompanhamento recuperado: ' + ativas[0].alvo, 'ok');
    acompanhar();
  } finally {
    botao.disabled = false;
  }
}
$('#p-recuperar').onclick = () => tentar(recuperarAcompanhamento);
$('#p-pendentes').onclick = () => tentar(async () => {
  const aula = emAula(), lista = await api('sessoes_pendentes', { aula });
  if (aula !== emAula()) return;
  modal('<h2>Sessões sem conclusão</h2><p>Até 50 registros recentes de falhas ou pesquisas sem confirmação de salvamento. Outra instância pode ainda estar ativa. Quando disponível, exporte o último checkpoint parcial em JSON ou importe uma cópia para o histórico. Importar não retoma a pesquisa nem atualiza o aprendizado. O arquivo pode conter URLs e informações privadas; mantenha-o local.</p>' +
    (lista.length ? '<ul class="texto-longo">' + lista.map((x,i) => {
      const checkpoint = x.tem_checkpoint ? 'Checkpoint registrado em '+esc(x.checkpoint_quando) : 'Sem checkpoint registrado';
      const exportar = x.tem_checkpoint ? '<button class="bt" data-cp="'+i+'">Exportar checkpoint JSON</button> ' : '';
      const importar = x.importacao === 'importado' ? '<button class="bt" data-importar-cp="'+i+'">Abrir parcial no histórico</button>' :
        x.importacao === 'excluido' ? 'Registro importado anteriormente excluído' :
        x.tem_checkpoint ? '<button class="bt" data-importar-cp="'+i+'">Importar parcial no histórico</button>' : '';
      return '<li><b>'+esc(x.alvo)+'</b><br>'+esc(x.iniciada)+' · '+(x.estado === 'falha' ? 'Falha registrada' : 'Sem confirmação de salvamento')+'<br>'+checkpoint+'<br>'+exportar+importar+'</li>';
    }).join('')+'</ul>' : '<p>Nenhuma sessão sem conclusão registrada neste modo.</p>'));
  $('#modal-corpo [data-importar-cp]').forEach(b => b.onclick = () => tentar(async () => {
    if (aula !== emAula()) throw new Error('Modo alterado. Reabra as sessões.');
    const x = lista[Number(b.dataset.importarCp)];
    if (x.importacao !== 'importado' && !confirm('Importar uma cópia parcial no histórico? A pesquisa original e o checkpoint serão preservados.')) return;
    b.disabled = true;
    try {
      const r = await api('checkpoint_importar', {id: x.id, aula});
      if (aula !== emAula()) return;
      $('#modal').hidden = true;
      aviso(r.ja_importada ? 'Checkpoint já importado; abrindo o registro existente.' : 'Checkpoint importado como pesquisa parcial.', 'ok');
      abrirPesquisa(r.pesquisa_id);
    } finally { b.disabled = false; }
  }));
  $('#modal-corpo [data-cp]').forEach(b => b.onclick = () => tentar(async () => {
    if (aula !== emAula()) throw new Error('Modo alterado. Reabra as sessões.');
    b.disabled = true;
    try {
      const x = lista[Number(b.dataset.cp)];
      const r = await api('checkpoint_recuperar', {id: x.id, aula});
      if (aula !== emAula()) return;
      const url = URL.createObjectURL(new Blob([JSON.stringify(r, null, 2)], {type:'application/json'}));
      const a = document.createElement('a');
      a.href = url; a.download = 'pesquisa-parcial-'+x.id+'.json';
      document.body.appendChild(a); a.click(); a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      aviso('Checkpoint exportado: '+r.achados.length+' achados parciais.', 'ok');
    } finally { b.disabled = false; }
  }));
});
async function acompanhar() {
  const t = E.tarefa; if (!t || !t.id) return;
  if (t.aula !== emAula()) return setTimeout(acompanhar, 700);
  let r;
  try { r = await api('tarefa', { id: t.id, desde: t.n, aula: t.aula }); } catch (e) {
    if (E.tarefa !== t) return;
    if (t.aula !== emAula()) return setTimeout(acompanhar, 700);
    E.tarefa = null; $('#p-ir').disabled = false;
    aviso('Acompanhamento interrompido; a pesquisa pode continuar no servidor. Consulte o histórico. ' + e.message, 'erro'); return;
  }
  if (E.tarefa !== t) return;
  if (t.aula !== emAula()) return setTimeout(acompanhar, 700);
  $('#andamento').hidden = false;
  t.n = r.n; $('#and-tempo').textContent = r.segundos + ' s';
  for (const ev of r.eventos) {
    if (ev.fase === 'fonte') { $('#and-fontes').insertAdjacentHTML('beforeend', `<li id="af-${esc(ev.fonte)}">⏳ ${esc(ev.nome)}</li>`); $('#and-barra').style.width = Math.round(ev.i / ev.de * 45) + '%'; }
    else if (ev.fase === 'fonte_fim') { const li = $('#af-' + CSS.escape(ev.fonte)); if (li) li.innerHTML = (ev.decisao === 'lido' ? '✅ ' : '⚠️ ') + li.textContent.slice(2) + ` · ${esc(ev.decisao)} · ${ev.candidatos} candidatos`; }
    else if (ev.fase === 'lendo') { log(`📖 lendo ${ev.url}`); $('#and-barra').style.width = (45 + Math.round(ev.lidas / Math.max(1, ev.teto) * 53)) + '%'; }
    else if (ev.fase === 'achado') log(`＋ ${NOMES_TIPO[ev.tipo] || ev.tipo}: ${ev.titulo} (total ${ev.total})`);
    else if (ev.fase === 'rodada') log(`— rodada ${ev.rodada} (${ev.fila} links na fila) —`);
    else if (ev.fase === 'aviso') log('ℹ ' + ev.texto);
    else if (ev.fase === 'fim') log(`✔ fim: ${ev.total} achados em ${ev.segundos} s`);
  }
  if (!r.fim) return setTimeout(acompanhar, 700);
  $('#p-ir').disabled = false; $('#and-barra').style.width = '100%'; E.tarefa = null;
  if (r.erro) { aviso('A pesquisa falhou: ' + r.erro, 'erro'); return; }
  const mensagem = r.decisao === 'parado' ? 'Pesquisa interrompida; resultados parciais salvos.' : r.decisao === 'termo_recusado' ? 'Termo recusado; nenhum resultado de pesquisa.' : 'Pesquisa pronta.';
  aviso([mensagem, ...(r.avisos || [])].join(' · '), 'ok');
  abrirPesquisa(r.pesquisa_id);
}
function log(t) { const ul = $('#and-log'); ul.insertAdjacentHTML('afterbegin', `<li>${esc(t)}</li>`); while (ul.children.length > 200) ul.lastChild.remove(); }
$('#p-ir').onclick = () => tentar(() => pesquisar());
$('#p-alvo').onkeydown = ev => { if (ev.key === 'Enter') tentar(() => pesquisar()); };
$('#and-parar').onclick = () => {
  const t = E.tarefa;
  if (t && t.id && t.aula === emAula()) tentar(() => api('parar', { id: t.id, aula: t.aula }).then(() => {
    if (E.tarefa === t && t.aula === emAula()) aviso('Parando… o que já achou fica guardado.');
  }));
};
$('#bt-rapida').onclick = () => tentar(() => pesquisar($('#q-rapida').value));
$('#q-rapida').onkeydown = ev => { if (ev.key === 'Enter') tentar(() => pesquisar($('#q-rapida').value)); };

// ---------------------------------------------------------------- resultados
async function abrirPesquisa(id) { E.pesquisa = id; abrirAba('resultados'); }
async function carregarResultados() {
  const rec = await api('recentes');
  $('#r-escolher').innerHTML = rec.length ? rec.map(r => `<option value="${r.id}">${r.estado === 'recuperada_parcial' ? '[PARCIAL] ' : ''}${esc(r.alvo)} · ${esc(r.quando)}</option>`).join('') : '<option value="">(nenhuma pesquisa)</option>';
  if (!E.pesquisa && rec.length) E.pesquisa = rec[0].id;
  if (!E.pesquisa) { $('#r-lista').innerHTML = '<div class="vazio">Nenhuma pesquisa ainda. Vá em 🔎 Pesquisar.</div>'; $('#r-resumo').innerHTML = ''; $('#r-titulo').textContent = 'Resultados'; return; }
  $('#r-escolher').value = E.pesquisa;
  const p = await api('pesquisa', { id: E.pesquisa }); E.p = p;
  const rel = p.relatorio || {}, d = rel.duplicados || {};
  $('#r-titulo').textContent = (p.estado === 'recuperada_parcial' ? 'Resultados PARCIAIS recuperados: ' : 'Resultados: ') + p.alvo;
  $('#r-exemplo').textContent = p.exemplo ? '★ É exemplo' : '⭐ Exemplo';
  const tipos = rel.achados_por_tipo || {};
  $('#r-resumo').innerHTML = [`⏱ ${rel.segundos ?? p.segundos} s`, `📖 ${rel.paginas_lidas || 0} páginas`, `📦 ${p.total} achados`, `🆕 ${p.novos || 0} novos`,
    `♊ ${rel.duplicadas_juntadas || 0} juntados (texto ${d.texto || 0} · endereço ${d.endereco || 0} · obra ${d.obra || 0})`,
    `🚫 ${(rel.fora_do_alvo || 0) + (rel.midia_fora_do_alvo || 0)} fora do alvo`, `💾 ${Math.round((rel.bytes_lidos || 0) / 1024)} KB lidos`, `⏹ ${esc(rel.parou_por || '')}`,
    ...Object.entries(tipos).map(([k, v]) => `${NOMES_TIPO[k] || k}: ${v}`)].map(x => `<span>${x}</span>`).join('');
  if (p.estado === 'recuperada_parcial') {
    $('#r-resumo').innerHTML = ['⚠ Checkpoint parcial; escopo, tempo e cobertura originais não registrados', '📦 '+p.total+' achados recuperados',
      '🆕 '+(p.novos || 0)+' novos no histórico no momento da importação', ...Object.entries(tipos).map(([k,v]) => (NOMES_TIPO[k] || esc(k))+': '+v)].map(x=>'<span>'+x+'</span>').join('');
  }
  const cobertura = p.cobertura_documental || {};
  $('#r-resumo').insertAdjacentHTML('beforeend', Object.entries(cobertura).map(([k,v])=>'<span>'+esc(ROTULOS_COBERTURA[k] || k)+': '+Number(v)+'</span>').join(''));
  desenharAchados();
}
const ROTULOS_COBERTURA = {completa:'Leitura integral com hash registrado', truncada:'Leitura truncada com hash registrado', sem_hash:'Registro direto sem corpo verificável', sem_leitura:'Sem leitura direta registrada'};
function desenharAchados() {
  const p = E.p; if (!p) return;
  const so = $('#r-sonovos').checked, txt = $('#r-filtro-txt').value.toLowerCase();
  const mini = E.cfg ? E.cfg.miniaturas_web : true;
  const cobertura = $('#r-cobertura').value;
  const l = p.achados.filter(a => (cobertura === 'todos' || (a.cobertura && a.cobertura.estado === cobertura)) && (E.filtro === 'todos' || a.tipo === E.filtro) && (!so || !a.ja_visto) && (!txt || (a.titulo + ' ' + a.trecho).toLowerCase().includes(txt)));
  $('#r-lista').innerHTML = l.length ? l.map(a => {
    const fontes = Array.isArray(a.fontes) ? a.fontes : [], ex = a.extra || {};
    const rotulo = ROTULOS_COBERTURA[a.cobertura?.estado];
    const im = a.miniatura && (mini || a.miniatura.startsWith('/')) ? `<img class="mini" loading="lazy" alt="" src="${esc(a.miniatura)}" onerror="this.remove()">` : '';
    return `<div class="achado" data-id="${a.id}"><div class="cab">${im}<div><h4>${esc(a.titulo || a.url)}</h4><div class="url">${esc(a.url)}</div></div></div>
      <div class="meta"><span class="tag">${NOMES_TIPO[a.tipo] || a.tipo}</span>${a.ja_visto ? `<span class="tag visto" data-dica="Já visto|Apareceu antes em ${esc(a.visto_em)}.">já visto</span>` : '<span class="tag novo">novo</span>'}
        ${fontes.length > 1 ? `<span class="tag dup" data-dica="Fontes juntadas|${esc(fontes.slice(0, 5).join(' · '))}">${fontes.length} fontes</span>` : ''}
        ${rotulo ? '<span class="tag" data-dica="Cobertura documental|Não comprova veracidade ou independência das fontes.">'+esc(rotulo)+'</span>' : ''}
        licença: ${esc(a.licenca || '?')} · ${esc(a.dominio || '')}${a.relevancia != null ? ' · relevância ' + a.relevancia : ''}${ex.foco ? ' · ' + (ex.foco === 'titulo' ? 'no título' : 'citado') : ''}</div>
      ${a.trecho ? `<p>${esc(a.trecho.slice(0, 300))}</p>` : ''}
      ${a.foto_site ? `<img class="foto-site" alt="foto do site" src="${esc(a.foto_site)}">` : ''}
      <div class="bts"><a class="bt" href="${esc(a.url)}" target="_blank" rel="noopener" data-dica="Abrir site|Abre o endereço no seu navegador.">↗ Abrir</a>
        <button class="bt" data-acao="foto" data-dica="Foto do site|Tira um print da página (Edge sem janela, sem login).">📸 Foto</button>
        <button class="bt" data-acao="baixar" data-dica="Baixar pela quarentena|Baixa este arquivo para a quarentena e mostra o laudo.">⬇ Baixar</button>
        <button class="bt" data-acao="detalhe" data-dica="Detalhes|Todas as fontes, endereços juntados, data de acesso e sha256.">ⓘ</button>
        <button class="bt" data-acao="copiar" data-dica="Copiar referência|Copia título, endereço e licença.">⧉</button></div></div>`;
  }).join('') : '<div class="vazio">Nada com esse filtro.</div>';
}
$('#r-lista').onclick = ev => {
  const b = ev.target.closest('[data-acao]'); if (!b) return;
  const id = +b.closest('.achado').dataset.id, a = E.p.achados.find(x => x.id === id);
  if (b.dataset.acao === 'foto') tentar(async () => { b.disabled = true; b.textContent = '⏳'; const r = await api('foto_site', { id }); a.foto_site = r.foto; desenharAchados(); aviso(`Foto tirada em ${r.segundos} s.`, 'ok'); });
  if (b.dataset.acao === 'baixar') tentar(async () => { b.disabled = true; b.textContent = '⏳'; const r = await api('baixar', { id }); b.disabled = false; b.textContent = '⬇ Baixar'; mostrarLaudo(r.laudo, r.id); });
  if (b.dataset.acao === 'detalhe') { const ex = a.extra || {}; modal(`<h2>${esc(a.titulo)}</h2><p><a href="${esc(a.url)}" target="_blank">${esc(a.url)}</a></p>
    <p><b>Fontes:</b><br>${(a.fontes || []).map(esc).join('<br>')}</p>${ex.outros_enderecos ? `<p><b>Mesmo conteúdo em:</b><br>${ex.outros_enderecos.map(esc).join('<br>')}</p>` : ''}
    <p class="fraco">acesso ${esc(ex.acesso || '')} · rota ${esc(ex.rota || '')} · rodada ${esc(ex.rodada || '')} · sha256 ${esc(ex.sha256 || '—')}</p>${ex.descricao_site ? `<p>${esc(ex.descricao_site)}</p>` : ''}${a.trecho ? `<blockquote>${esc(a.trecho)}</blockquote>` : ''}`); }
  if (b.dataset.acao === 'copiar') { navigator.clipboard.writeText(`${a.titulo}\n${a.url}\nlicença: ${a.licenca}`).then(() => aviso('Copiado.', 'ok'), () => aviso('Não consegui copiar.', 'erro')); }
};
$$('#r-filtros [data-f]').forEach(b => b.onclick = () => { E.filtro = b.dataset.f; $$('#r-filtros [data-f]').forEach(x => x.classList.toggle('ativo', x === b)); desenharAchados(); });
$('#r-sonovos').onchange = desenharAchados; $('#r-filtro-txt').oninput = desenharAchados; $('#r-cobertura').onchange = desenharAchados;
$('#r-escolher').onchange = () => { E.pesquisa = +$('#r-escolher').value; tentar(carregarResultados); };
$('#r-comparar').onclick = () => tentar(async () => {
  const atual = Number(E.pesquisa);
  if (!Number.isInteger(atual) || atual < 1) { aviso('Abra uma pesquisa primeiro.', 'erro'); return; }
  const aula = emAula();
  const rec = (await api('recentes', { aula })).filter(r => r.id < atual);
  if (emAula() !== aula || Number(E.pesquisa) !== atual) return;
  if (!rec.length) { aviso('Não há pesquisa anterior entre as 20 recentes.', 'erro'); return; }
  modal('<h2>Comparar pesquisas</h2><p>Escolha uma pesquisa anterior entre as recentes. Compare preferencialmente pesquisas com o mesmo alvo e configurações.</p><label class="campo">Pesquisa anterior<select id="hist-anterior">'+rec.map(r=>'<option value="'+Number(r.id)+'">'+esc(r.alvo)+' · '+esc(r.quando)+'</option>').join('')+'</select></label><button class="bt forte" id="hist-executar">Comparar</button><div id="hist-saida" role="status"></div>');
  $('#hist-executar').onclick = () => tentar(async () => {
    const saida = $('#hist-saida'), b = $('#hist-executar');
    b.disabled = true;
    try {
      if (emAula() !== aula) throw new Error('Modo alterado. Reabra a comparação.');
      saida.textContent = 'Comparando registros salvos…';
      const r = await api('comparar_historico', {anterior: Number($('#hist-anterior').value), atual, aula});
      if (emAula() !== aula || $('#hist-saida') !== saida || $('#modal').hidden) return;
      const c = r.contagens, nomes = {apareceu:'Apareceu', nao_reencontrado:'Não reencontrado', presente:'Presente nos dois'};
      const corpos = {hashes_iguais:'Hashes iguais nos destinos comparáveis', hashes_diferentes:'Hashes diferentes nos destinos comparáveis', nao_comparavel:'Corpo não comparável'};
      const escopo = r.escopo, cobertura = r.cobertura_corpo;
      const campos = {alvo:'alvo', quero:'tipos de achado', fontes:'fontes selecionadas'};
      const rotulosDiag = {colecao_achados_invalida:'lista de achados inválida', achados_invalidos:'achados inválidos ignorados', extras_invalidos:'metadados extras inválidos', colecoes_leituras_invalidas:'listas de leituras inválidas', leituras_invalidas:'leituras não estruturadas', campos_nao_registrados:'campos de título/trecho não registrados'};
      const diagnostico = Object.entries(r.diagnostico || {}).map(([lado, d]) => {
        const partes = Object.entries(d).filter(([,n])=>n>0).map(([k,n])=>esc(rotulosDiag[k] || k)+': '+Number(n));
        return partes.length ? '<p><b>'+esc(lado==='anterior'?'Pesquisa anterior':'Pesquisa atual')+':</b> '+partes.join(' · ')+'</p>' : '';
      }).join('');
      const alerta = '<p class="fraco">'+esc(escopo.aviso)+'</p>'+diagnostico+
        (escopo.diferencas.length?'<p><b>Escopo diferente:</b> '+esc(escopo.diferencas.map(k=>campos[k]).join(', '))+'</p>':'')+
        (escopo.desconhecidos.length?'<p><b>Escopo não registrado:</b> '+esc(escopo.desconhecidos.map(k=>campos[k]).join(', '))+'</p>':'')+
        '<p>Entre grupos presentes nas duas pesquisas: '+cobertura.hashes_iguais+' com hashes iguais nos destinos comparáveis · '+cobertura.hashes_diferentes+' com hashes diferentes · '+cobertura.nao_comparavel+' sem corpo comparável.</p>';
      const detalhes = x => x.destinos.length ? '<details><summary>Destinos e hashes ('+x.destinos.length+')</summary><ul>'+x.destinos.map(d=>'<li>'+esc(d.url_final)+' · '+esc(corpos[d.estado])+'<br>Antes: '+esc(d.hashes_antes.join(' · ')||'indisponível')+'<br>Agora: '+esc(d.hashes_agora.join(' · ')||'indisponível')+'</li>').join('')+'</ul></details>' : '';
      saida.innerHTML = '<p><b>'+esc(r.anterior.alvo)+'</b> ('+esc(r.anterior.quando)+') → <b>'+esc(r.atual.alvo)+'</b> ('+esc(r.atual.quando)+')</p><p>'+esc(r.aviso)+'</p>'+alerta+'<p>'+c.apareceu+' apareceu(ram) · '+c.nao_reencontrado+' não reencontrado(s) · '+c.presente+' presente(s)</p><p class="fraco">Mostrando até 200 de '+r.itens.length+' grupos por endereço e tipo; a contagem acima inclui todos.</p><ol class="texto-longo">'+r.itens.slice(0,200).map(x=>'<li><b>'+esc(nomes[x.estado])+'</b> · '+esc(x.tipo)+' · '+esc(x.url)+'<br>'+esc(x.titulos_agora.join(' · ')||x.titulos_antes.join(' · '))+'<br>'+esc(corpos[x.corpo])+(x.metadados_diferentes===true?' · título ou trecho registrado diferente':x.estado==='presente'&&x.metadados_diferentes===null?' · título ou trecho não comparável':'')+detalhes(x)+'</li>').join('')+'</ol>';
    } catch(e) { saida.textContent = e.message; }
    finally { b.disabled = false; }
  });
});
$('#r-dossie').onclick = () => E.pesquisa && tentar(async () => { const r = await api('dossie', { id: E.pesquisa }); window.open(r.url, '_blank'); aviso('Dossiê salvo em ' + r.arquivo, 'ok'); });
$('#r-exemplo').onclick = () => E.p && tentar(async () => {
  const nota = E.p.exemplo ? '' : (prompt('Uma nota para este exemplo (opcional):', E.p.alvo) ?? null); if (nota === null) return;
  await api('pesquisa_exemplo', { id: E.pesquisa, exemplo: !E.p.exemplo, nota }); aviso(E.p.exemplo ? 'Tirado dos exemplos.' : 'Guardado nos exemplos.', 'ok'); carregarResultados(); });
$('#r-apagar').onclick = () => E.pesquisa && confirm('Apagar esta pesquisa e os achados dela?') && tentar(async () => { await api('pesquisa_apagar', { id: E.pesquisa }); E.pesquisa = null; aviso('Apagada.', 'ok'); carregarResultados(); });

function mostrarLaudo(l, id) {
  const sn = (l.sinais || []).map(([n, t]) => `<li><span class="risco ${n === 'info' ? 'baixo' : n}">${esc(n)}</span> ${esc(t)}</li>`).join('') || '<li>nenhum sinal de risco</li>';
  modal(`<h2>Laudo do download</h2><p><span class="risco ${l.risco}">risco ${esc(l.risco)}</span> ${esc(l.titulo || '')}</p>
    <div class="laudo"><div><span>tipo real (pelos bytes)</span>${esc(l.tipo_real)}</div><div><span>extensão real / no nome</span>${esc(l.extensao || '—')} / ${esc(l.extensao_no_nome || '—')}</div>
    <div><span>tamanho</span>${(l.bytes / 1024).toFixed(1)} KB</div><div><span>dimensões</span>${esc(l.dimensoes || '—')}</div><div><span>antivírus</span>${esc((l.antivirus || {}).texto || '')}</div>
    <div><span>rota</span>${esc(l.rota || '')}</div><div><span>sha256</span><small>${esc(l.sha256)}</small></div><div><span>md5</span><small>${esc(l.md5)}</small></div></div>
    <h3>Sinais</h3><ul>${sn}</ul><div class="linha"><button class="bt forte" id="lau-ir">Ver em Downloads</button></div>`);
  $('#lau-ir').onclick = () => { $('#modal').hidden = true; abrirAba('downloads'); };
}

// ---------------------------------------------------------------- vídeos
async function carregarVideos() {
  const v = await api('videos');
  $('#v-grade').innerHTML = v.length ? v.map(x => {
    let capa = x.miniatura || '';
    const yt = (x.url.match(/(?:v=|youtu\.be\/)([\w-]{11})/) || [])[1]; if (!capa && yt) capa = `https://i.ytimg.com/vi/${yt}/hqdefault.jpg`;
    const ia = (x.url.match(/archive\.org\/details\/([^/?#]+)/) || [])[1]; if (!capa && ia) capa = `https://archive.org/services/img/${ia}`;
    if (capa && !capa.startsWith('/') && E.cfg && !E.cfg.miniaturas_web) capa = '';
    return `<div class="video"><div class="capa" style="${capa ? `background-image:url('${esc(capa)}')` : ''}">${capa ? '' : '🎬'}</div>
      <div class="info"><b>${esc(x.titulo || x.url)}</b><br><small class="fraco">pesquisa: ${esc(x.alvo)} · ${esc(x.dominio)} · ${esc(x.trecho || '')}</small>
      <div class="linha" style="margin-top:6px"><a class="bt" href="${esc(x.url)}" target="_blank" rel="noopener" data-dica="Assistir|Abre o vídeo no navegador.">▶ Assistir</a>
      <button class="bt" data-pesq="${x.pesquisa_id}" data-dica="Ver pesquisa|Abre a pesquisa de onde este vídeo veio.">📑</button></div></div></div>`;
  }).join('') : '<div class="vazio">Nenhum vídeo ainda. Faça uma pesquisa com 🎬 Vídeos marcado.</div>';
  $$('[data-pesq]', $('#v-grade')).forEach(b => b.onclick = () => abrirPesquisa(+b.dataset.pesq));
}

// ---------------------------------------------------------------- downloads
async function carregarDownloads() {
  const l = await api('downloads');
  $('#d-lista').innerHTML = l.length ? l.map(x => {
    const an = x.analise || {};
    return `<div class="download" data-id="${x.id}"><div class="cab"><span class="risco ${esc(x.risco)}">risco ${esc(x.risco)}</span><b style="flex:1">${esc(x.titulo || x.url)}</b>
      <span class="tag">${esc(x.estado)}</span>
      <button class="bt" data-d="ver" data-dica="Laudo|Mostra o laudo completo.">🔬 Laudo</button>
      <button class="bt" data-d="liberar" ${x.estado === 'liberado' ? 'disabled' : ''} data-dica="Liberar|Copia da quarentena para a pasta de liberados com o nome e a extensão certos.">✅ Liberar</button>
      <button class="bt perigo" data-d="apagar" data-dica="Apagar|Apaga o arquivo da quarentena.">🗑</button></div>
      <div class="laudo"><div><span>de onde</span>${esc(x.origem || '')}</div><div><span>quando</span>${esc(x.quando)}</div><div><span>tipo declarado → real</span>${esc(x.tipo_declarado || '?')} → ${esc(x.tipo_real)}</div>
      <div><span>tamanho</span>${(x.bytes / 1024).toFixed(1)} KB</div><div><span>tempo</span>${x.segundos} s</div><div><span>licença</span>${esc(x.licenca || '?')}</div>
      <div><span>dimensões</span>${esc(an.dimensoes || '—')}</div><div><span>antivírus</span>${esc((an.antivirus || {}).texto || '')}</div><div><span>sha256</span><small>${esc((x.sha256 || '').slice(0, 24))}…</small></div>
      ${x.liberado_em ? `<div><span>liberado em</span>${esc(x.liberado_em)}</div>` : ''}</div></div>`;
  }).join('') : '<div class="vazio">Nenhum download. Em Resultados, use ⬇ Baixar num achado.</div>';
  E.downloads = l;
}
$('#d-lista').onclick = ev => {
  const b = ev.target.closest('[data-d]'); if (!b) return;
  const id = +b.closest('.download').dataset.id, x = E.downloads.find(y => y.id === id);
  if (b.dataset.d === 'ver') mostrarLaudo({ ...(x.analise || {}), titulo: x.titulo }, id);
  if (b.dataset.d === 'liberar') tentar(async () => {
    let mesmo = false; if (x.risco === 'alto') { if (!confirm('Risco ALTO. Liberar mesmo assim? Não abra este arquivo neste PC.')) return; mesmo = true; }
    const r = await api('download_liberar', { id, mesmo_assim: mesmo }); aviso('Liberado em ' + r.arquivo, 'ok'); carregarDownloads(); });
  if (b.dataset.d === 'apagar') confirm('Apagar este arquivo da quarentena?') && tentar(async () => { await api('download_apagar', { id }); carregarDownloads(); });
};
$('#d-pasta').onclick = () => tentar(async () => { const r = await api('abrir_pasta_downloads'); aviso('Pasta: ' + r.pasta); });

// ---------------------------------------------------------------- fontes
async function carregarFontes() {
  const f = await api('fontes'); E.fontes = f.fontes;
  $('#f-sugeridas').innerHTML = f.sugeridas.length ? f.sugeridas.map(s => `<div class="item"><div class="t">${esc(s.url)}<br><small class="fraco">achada em ${esc(s.quando)} · ${esc(s.estado)}</small></div>
    ${s.estado === 'nova' ? `<button class="bt forte" data-sug="${esc(s.url)}" data-dica="Testar e aprender|Lê o buscador do site e vira fonte nova.">🧠 Aprender</button><button class="bt" data-ign="${esc(s.url)}" data-dica="Ignorar|Não sugere mais.">Ignorar</button>` : ''}</div>`).join('')
    : '<div class="vazio">Nenhuma sugestão ainda. Elas aparecem quando uma página lida anuncia buscador próprio.</div>';
  $$('[data-sug]').forEach(b => b.onclick = () => tentar(async () => { b.disabled = true; const r = await api('sugerida_testar', { url: b.dataset.sug }); aviso(`Aprendi "${r.nome}": ${r.explicacao}`, 'ok'); carregarFontes(); }));
  $$('[data-ign]').forEach(b => b.onclick = () => tentar(async () => { await api('sugerida_ignorar', { url: b.dataset.ign }); carregarFontes(); }));
  desenharFontes();
}
function desenharFontes() {
  const filt = $('#f-filtro').value.toLowerCase();
  $('#f-lista').innerHTML = E.fontes.filter(x => !filt || (x.nome + ' ' + x.tipo + ' ' + x.origem).toLowerCase().includes(filt)).map(x => `<div class="fonte" data-id="${esc(x.id)}">
    <div class="cab"><b>${esc(x.nome)}</b><label class="interruptor" data-dica="Ligar/desligar|Fonte ligada entra em toda pesquisa."><input type="checkbox" data-lig ${x.ligada ? 'checked' : ''}><span></span></label></div>
    <small>${esc(NOMES_TIPO[x.tipo] || x.tipo)} · ${esc(x.origem)} · usada ${x.usos}× · respondeu ${x.ok}× · ${x.candidatos} candidatos${x.decisao ? ' · último: ' + esc(x.decisao) : ''}</small>
    ${x.explicacao ? `<small>🧠 ${esc(x.explicacao)}</small>` : ''}${x.aviso ? `<small>⚠ ${esc(x.aviso)}</small>` : ''}
    ${x.robots ? `<label class="chk" data-dica="Dispensa do robots.txt|API oficial que o robots do site proíbe para programas. Só ligue se você leu os termos de uso da API."><input type="checkbox" data-disp ${x.dispensa ? 'checked' : ''}> dispensar o robots.txt desta API</label>` : ''}
    ${x.chave ? `<div class="linha"><input data-chave type="password" placeholder="${x.tem_chave ? 'chave guardada' : 'sua chave da API'}" style="flex:1"><button class="bt" data-salvachave data-dica="Salvar chave|Guarda a chave só neste PC.">💾</button></div>` : ''}
    ${x.origem === 'aprendida' ? `<button class="bt perigo" data-apagar data-dica="Apagar fonte|Esquece esta fonte aprendida.">🗑 Apagar</button>` : ''}</div>`).join('');
}
$('#f-filtro').oninput = desenharFontes;
$('#f-lista').onchange = ev => {
  const id = ev.target.closest('.fonte').dataset.id;
  if (ev.target.matches('[data-lig]')) tentar(async () => { await api('fonte_ligar', { id, ligada: ev.target.checked }); aviso(ev.target.checked ? 'Fonte ligada.' : 'Fonte desligada.', 'ok'); });
  if (ev.target.matches('[data-disp]')) tentar(async () => { await api('fonte_dispensa', { id, ligada: ev.target.checked }); aviso('Dispensa ' + (ev.target.checked ? 'ligada' : 'desligada') + '.', 'ok'); });
};
$('#f-lista').onclick = ev => {
  const c = ev.target.closest('.fonte'); if (!c) return; const id = c.dataset.id;
  if (ev.target.closest('[data-salvachave]')) tentar(async () => { await api('fonte_chave', { id, chave: $('[data-chave]', c).value }); aviso('Chave guardada.', 'ok'); carregarFontes(); });
  if (ev.target.closest('[data-apagar]') && confirm('Esquecer esta fonte?')) tentar(async () => { await api('fonte_apagar', { id }); carregarFontes(); });
};
$('#f-aprender').onclick = () => tentar(async () => {
  $('#f-resultado').textContent = '⏳ testando…';
  try { const r = await api('fonte_aprender', { url: $('#f-url').value, nome: $('#f-nome').value, tipo: $('#f-tipo').value, termo_teste: $('#f-teste').value });
    $('#f-resultado').innerHTML = `✅ Aprendi <b>${esc(r.nome)}</b> (${esc(r.formato)}): ${esc(r.explicacao)}. Já está ligada.`; carregarFontes();
  } catch (e) { $('#f-resultado').textContent = '❌ ' + e.message; }
});

// ---------------------------------------------------------------- duplicados, exemplos
async function carregarDuplicados() {
  const d = await api('duplicados');
  $('#dup-juntados').innerHTML = d.juntados.length ? d.juntados.map(x => `<div class="item"><div class="t"><b>${esc(x.titulo || x.url)}</b><br><small class="fraco">${(x.fontes || []).length} fontes · pesquisa: ${esc(x.alvo)}</small><br><small>${(x.fontes || []).slice(0, 4).map(esc).join('<br>')}</small></div></div>`).join('') : '<div class="vazio">Nada juntado ainda.</div>';
  $('#dup-repetidos').innerHTML = d.repetidos.length ? d.repetidos.map(x => `<div class="item"><div class="t"><b>${esc(x.titulo || x.url)}</b><br><small class="fraco">agora em: ${esc(x.alvo)} · antes em ${esc(x.visto_em)}</small></div></div>`).join('') : '<div class="vazio">Nenhum repetido entre pesquisas ainda.</div>';
}
async function carregarExemplos() {
  const ex = await api('exemplos'), dom = await api('dominios');
  $('#ex-lista').innerHTML = ex.length ? ex.map(x => `<div class="item"><div class="t"><b>${esc(x.alvo)}</b><br><small class="fraco">${esc(x.quando)} · ${x.total} achados · ${esc(x.nota || '')}</small></div>
    <button class="bt" data-abrir="${x.id}" data-dica="Abrir|Mostra os resultados.">Abrir</button><button class="bt" data-repetir="${esc(x.alvo)}" data-dica="Pesquisar de novo|Refaz a pesquisa com o mesmo alvo para ver o que mudou.">↻</button></div>`).join('') : '<div class="vazio">Nenhum exemplo. Em Resultados, clique em ⭐ Exemplo.</div>';
  $$('[data-abrir]', $('#ex-lista')).forEach(b => b.onclick = () => abrirPesquisa(+b.dataset.abrir));
  $$('[data-repetir]', $('#ex-lista')).forEach(b => b.onclick = () => tentar(() => pesquisar(b.dataset.repetir)));
  $('#ex-dominios').innerHTML = dom.length ? `<table><tr><th>Site</th><th>Lidas</th><th>No alvo</th><th>Nota</th></tr>${dom.map(x => `<tr><td>${esc(x.host)}</td><td>${x.lidas}</td><td>${x.no_alvo}</td><td>${x.nota}</td></tr>`).join('')}</table>` : '<div class="vazio">Ainda sem dados.</div>';
}

// ---------------------------------------------------------------- configurações
async function carregarConfig() {
  const r = await api('config'), c = r.config; E.cfg = c;
  $('#c-rodadas').value = c.rodadas; $('#c-paginas').value = c.max_paginas; $('#c-segundos').value = c.max_segundos; $('#c-intervalo').value = c.intervalo_web;
  $('#c-teto').value = c.teto_download_mb; $('#c-mini').checked = c.miniaturas_web; $('#c-av').checked = c.verificar_antivirus;
  $('#c-onion').checked = c.onion_ligado; $('#c-webtor').checked = c.web_pelo_tor; $('#c-regiao').value = c.regiao_tor || '';
  const nomes = ['direta', 'tor', ...Object.keys(c.rotas)];
  $('#c-rota').innerHTML = nomes.map(n => `<option value="${esc(n)}" ${n === c.rota_padrao ? 'selected' : ''}>${n === 'direta' ? 'direta (sua internet ou a VPN ligada)' : n === 'tor' ? 'Tor embutido' : esc(n)}</option>`).join('');
  $('#c-rotas').innerHTML = Object.entries(c.rotas).map(([n, v]) => `<div class="item"><div class="t"><b>${esc(n)}</b> · ${esc(v.tipo)} ${esc(v.host)}:${v.porta} ${v.regiao ? '· ' + esc(v.regiao) : ''}${v.usuario ? ' · usuário ' + esc(v.usuario) : ''}</div>
    <label class="chk" data-dica="Reserva|Usada só quando a rede falhar (nunca depois de um site dizer não)."><input type="checkbox" data-alt="${esc(n)}" ${c.rotas_alternativas.includes(n) ? 'checked' : ''}> reserva</label>
    <button class="bt" data-testar="${esc(n)}" data-dica="Testar|Faz um pedido de teste por esta rota.">🧪</button><button class="bt perigo" data-tirar="${esc(n)}" data-dica="Apagar proxy|Tira este proxy da lista.">🗑</button></div>`).join('') || '<div class="fraco">Nenhum proxy cadastrado.</div>';
  $$('[data-testar]').forEach(b => b.onclick = () => tentar(async () => { const t = await api('rota_testar', { nome: b.dataset.testar }); aviso(t.texto, t.ok ? 'ok' : 'erro'); }));
  $$('[data-tirar]').forEach(b => b.onclick = () => confirm('Apagar este proxy?') && tentar(async () => { await api('rota_apagar', { nome: b.dataset.tirar }); carregarConfig(); }));
  $$('[data-alt]').forEach(i => i.onchange = () => tentar(async () => { await api('config_salvar', { config: { rotas_alternativas: $$('[data-alt]:checked').map(x => x.dataset.alt) } }); aviso('Reserva atualizada.', 'ok'); }));
  $('#c-tor').textContent = r.tor_instalado ? 'Tor embutido instalado na pasta do programa (V3_AMPLIACAO\\tor_bundle).' : 'Tor embutido NÃO está na pasta.';
}
$('#c-salvar').onclick = () => tentar(async () => {
  await api('config_salvar', { config: { rodadas: +$('#c-rodadas').value, max_paginas: +$('#c-paginas').value, max_segundos: +$('#c-segundos').value, intervalo_web: +$('#c-intervalo').value,
    teto_download_mb: +$('#c-teto').value, miniaturas_web: $('#c-mini').checked, verificar_antivirus: $('#c-av').checked, onion_ligado: $('#c-onion').checked,
    web_pelo_tor: $('#c-webtor').checked, regiao_tor: $('#c-regiao').value, rota_padrao: $('#c-rota').value } });
  aviso('Configurações salvas.', 'ok'); carregarConfig();
});
$('#c-padrao').onclick = () => confirm('Voltar as configurações ao padrão? (proxies, chaves e fontes ficam)') && tentar(async () => { await api('config_padrao'); aviso('Padrão restaurado.', 'ok'); carregarConfig(); });
$('#c-vpn-bt').onclick = () => tentar(async () => { $('#c-vpn').textContent = '⏳ conferindo…'; const r = await api('vpn'); $('#c-vpn').textContent = r.texto; });
$('#r-salvar').onclick = () => tentar(async () => {
  await api('rota_salvar', { nome: $('#r-nome').value, tipo: $('#r-tipo').value, regiao: $('#r-regiao').value, host: $('#r-host').value, porta: +$('#r-porta').value, usuario: $('#r-usuario').value, senha: $('#r-senha').value });
  $('#r-senha').value = ''; aviso('Proxy guardado.', 'ok'); carregarConfig();
});

// ---------------------------------------------------------------- topo
$('#bt-inicio').onclick = () => Padrao.mostrarInicio();
$('#bt-aulas').onclick = () => Padrao.abrirAulas();
$('#bt-tutorial').onclick = () => Padrao.refazerTutorial();
$('#aj-tour').onclick = () => Padrao.refazerTutorial();
$('#aj-aulas').onclick = () => Padrao.abrirAulas();
$('#bt-letra').onclick = () => { document.documentElement.classList.toggle('letra-grande'); try { localStorage.setItem('pq_letra', document.documentElement.classList.contains('letra-grande') ? '1' : ''); } catch (e) { } };
try { if (localStorage.getItem('pq_letra')) document.documentElement.classList.add('letra-grande'); } catch (e) { }
document.addEventListener('keydown', ev => { if (ev.key === 'F1') { ev.preventDefault(); Padrao.refazerTutorial(); } });

// ---------------------------------------------------------------- tutorial (balões)
Tour.registrar({ nome: 'principal', titulo: 'Pesquisador', passos: [
  { alvo: null, titulo: 'Bem-vindo ao Pesquisador', texto: 'Ele procura texto, fotos, vídeos, produtos e programas nas fontes principais e depois vai cada vez mais fundo pelos links. Vou mostrar cada parte.' },
  { alvo: '#q-rapida', titulo: 'Pesquisa rápida', texto: 'Escreva aqui e aperte Enter para pesquisar na hora, com as fontes ligadas.' },
  { alvo: '[data-aba="pesquisar"]', titulo: 'Pesquisa completa', texto: 'Aqui você escolhe os tipos, palavras obrigatórias e proibidas, sementes e a profundidade.', antes: () => abrirAba('pesquisar') },
  { alvo: '#p-tipos', titulo: 'O que trazer', texto: 'Marque texto, fotos, vídeos, produtos ou programas.' },
  { alvo: '#p-ir', titulo: 'Começar', texto: 'Clique aqui. O andamento aparece embaixo, fonte por fonte e página por página, e dá para parar.' },
  { alvo: '[data-aba="resultados"]', titulo: 'Resultados', texto: 'Cada achado mostra fonte, licença, se é novo ou já visto e quantas fontes foram juntadas. Dá para tirar foto do site e baixar pela quarentena.', antes: () => abrirAba('resultados') },
  { alvo: '#r-dossie', titulo: 'Dossiê', texto: 'Gera a documentação completa da pesquisa, com as fotos dos sites, pronta para imprimir em PDF.' },
  { alvo: '[data-aba="downloads"]', titulo: 'Downloads com laudo', texto: 'Tudo baixado fica na quarentena: tipo real, extensão, tamanho, risco e antivírus.', antes: () => abrirAba('downloads') },
  { alvo: '[data-aba="fontes"]', titulo: 'Fontes', texto: 'Ligue e desligue fontes, ensine uma nova colando o endereço com {q}, e aceite as que o programa sugeriu.', antes: () => abrirAba('fontes') },
  { alvo: '#f-aprender', titulo: 'Ensinar uma fonte', texto: 'O programa testa o endereço e descobre sozinho onde ficam link, título e descrição.' },
  { alvo: '[data-aba="config"]', titulo: 'Rede, proxy e VPN', texto: 'Profundidade, tetos, proxy seu, VPN do Windows e Tor para .onion.', antes: () => abrirAba('config') },
  { alvo: '#bt-aulas', titulo: 'Modo aula', texto: 'Aulas estilo jogo, com dados fictícios. Nada real é gravado e você pode pular para qualquer aula.', antes: () => abrirAba('painel') },
] });

// ---------------------------------------------------------------- modo aula (estilo jogo) e início
const AULAS = [
  { id: 'a1', titulo: 'Sua primeira pesquisa', resumo: 'pesquisar e ver o andamento', pontos: 10, passos: [
    { alvo: '[data-aba="pesquisar"]', texto: 'Abra a aba <b>🔎 Pesquisar</b>.', feito: () => E.aba === 'pesquisar' },
    { alvo: '#p-alvo', texto: 'Escreva <b>garrafa térmica</b> no campo do alvo.', feito: () => $('#p-alvo').value.toLowerCase().includes('garrafa') },
    { alvo: '#p-ir', texto: 'Clique em <b>🔎 Pesquisar</b> e acompanhe as fontes respondendo.', feito: () => E.aba === 'resultados' && !!E.p } ] },
  { id: 'a2', titulo: 'Filtrar e achar vídeos', resumo: 'filtros e só novos', pontos: 10, passos: [
    { alvo: '[data-aba="resultados"]', texto: 'Abra <b>📑 Resultados</b>.', feito: () => E.aba === 'resultados' },
    { alvo: '[data-f="video"]', texto: 'Clique no filtro <b>🎬 Vídeos</b>.', feito: () => E.filtro === 'video' },
    { alvo: '[data-aba="videos"]', texto: 'Agora abra a aba <b>🎬 Vídeos</b>, que junta os vídeos de todas as pesquisas.', feito: () => E.aba === 'videos' } ] },
  { id: 'a3', titulo: 'Duplicados juntados', resumo: 'mesma coisa em vários sites', pontos: 10, passos: [
    { alvo: '[data-aba="duplicados"]', texto: 'Abra <b>♊ Duplicados</b>: o primeiro texto da aula apareceu em 2 sites e virou 1 achado com 2 fontes.', feito: () => E.aba === 'duplicados' },
    { alvo: '#dup-juntados', texto: 'Veja as fontes de cada item juntado. Clique em Entendi.' } ] },
  { id: 'a4', titulo: 'Foto do site e dossiê', resumo: 'documentar a pesquisa', pontos: 15, passos: [
    { alvo: '[data-aba="resultados"]', texto: 'Volte para <b>📑 Resultados</b>.', feito: () => E.aba === 'resultados' },
    { alvo: () => $('#r-lista [data-acao="foto"]'), texto: 'Clique em <b>📸 Foto</b> no primeiro achado.', feito: () => !!$('#r-lista .foto-site') },
    { alvo: '#r-dossie', texto: 'Clique em <b>📄 Dossiê</b>. Abre o documento com tudo.', feito: () => window.__dossieAberto } ] },
  { id: 'a5', titulo: 'Quarentena e laudo', resumo: 'baixar com segurança', pontos: 15, passos: [
    { alvo: '[data-f="programa"]', texto: 'Em Resultados, clique no filtro <b>💾 Programas</b>.', antes: () => abrirAba('resultados'), feito: () => E.filtro === 'programa' },
    { alvo: () => $('#r-lista [data-acao="baixar"]'), texto: 'Clique em <b>⬇ Baixar</b>. O laudo vai dizer que é um PROGRAMA (risco alto).', feito: () => !$('#modal').hidden },
    { alvo: '#modal', texto: 'Leia o laudo: tipo real pelos bytes, risco e sinais. Feche e veja em Downloads.' } ] },
  { id: 'a6', titulo: 'Ensinar uma fonte nova', resumo: 'aprendizado de fontes', pontos: 15, passos: [
    { alvo: '[data-aba="fontes"]', texto: 'Abra <b>🌐 Fontes</b>.', feito: () => E.aba === 'fontes' },
    { alvo: '#f-sugeridas', texto: 'Clique em <b>🧠 Aprender</b> na sugestão do blog de exemplo.', feito: () => /Aprendi|aprendida/.test($('#f-sugeridas').textContent + document.body.textContent) && !$('#f-sugeridas [data-sug]') },
    { alvo: '#f-lista', texto: 'A fonte nova aparece na lista, já ligada, com a explicação do que ele aprendeu.' } ] },
  { id: 'a7', titulo: 'Proxy e VPN', resumo: 'sair por outra rede', pontos: 10, passos: [
    { alvo: '[data-aba="config"]', texto: 'Abra <b>⚙ Configurações</b>.', feito: () => E.aba === 'config' },
    { alvo: '#c-vpn-bt', texto: 'Clique em <b>🛡 Conferir VPN</b>.', feito: () => /VPN|nenhuma/.test($('#c-vpn').textContent) && !$('#c-vpn').textContent.includes('⏳') },
    { alvo: '#c-rota', texto: 'Aqui você escolhe por onde sair. Lembre: não é para driblar site que disse não.' } ] },
];
window.addEventListener('click', ev => { if (ev.target.closest('#r-dossie')) window.__dossieAberto = true; }, true);

async function recentes() {
  try { const r = await api('recentes'); return r.map(x => ({ nome: x.alvo, detalhe: `${x.total} achados · ${x.segundos} s${x.exemplo ? ' · ⭐ exemplo' : ''}`, quando: x.quando, abrir: () => abrirPesquisa(x.id) })); } catch (e) { return []; }
}
function recarregarTudo() {
  E.pesquisa = null; E.p = null; E.escolhaFontes = null;
  $('#andamento').hidden = !(E.tarefa && E.tarefa.id && E.tarefa.aula === emAula());
  $('#p-ir').disabled = !!E.tarefa;
  abrirAba(E.aba);
}
Padrao.iniciar({
  semInicio: location.search.includes('design=1'), semTutorial: location.search.includes('design=1'), semSplash: location.search.includes('design=1'),
  id: 'pesquisador', nome: 'PESQUISADOR', subtitulo: 'pesquisa online em profundidade', icone: 'icone.svg', versao: '4.0',
  novo: { rotulo: 'Nova pesquisa', descricao: 'Escolher o alvo, os tipos e as fontes.', acao: () => { abrirAba('pesquisar'); $('#p-alvo').focus(); } },
  recentes,
  modos: [
    { nome: 'Pesquisa de produto', icone: '🛒', descricao: 'Anúncios, preços, vídeos e fotos (para o Vendedor e o Marketing).', acao: () => { abrirAba('pesquisar'); $$('#p-tipos input').forEach(i => i.checked = ['produto', 'video', 'imagem', 'texto'].includes(i.value)); $('#p-alvo').focus(); } },
    { nome: 'Foto → vídeo', icone: '🎞', descricao: 'Procura vídeos e páginas a partir do nome do que aparece na foto.', acao: () => { abrirAba('pesquisar'); $$('#p-tipos input').forEach(i => i.checked = ['video', 'texto'].includes(i.value)); $('#p-alvo').placeholder = 'descreva o que aparece na foto'; $('#p-alvo').focus(); } },
    { nome: 'Comparação visual local', icone: '🖼', descricao: 'Compara uma foto com arquivos de imagem ou vídeo locais.', acao: () => { abrirAba('videos'); $('#pv-ref').focus(); } },
    { nome: 'Programa / código', icone: '💾', descricao: 'GitHub, GitLab, npm e Hugging Face.', acao: () => { abrirAba('pesquisar'); $$('#p-tipos input').forEach(i => i.checked = ['programa', 'texto'].includes(i.value)); $('#p-alvo').focus(); } },
    { nome: 'Ensinar fonte nova', icone: '🧠', descricao: 'Colar um endereço de busca para ele aprender.', acao: () => abrirAba('fontes') },
    { nome: 'Base de exemplos', icone: '⭐', descricao: 'Pesquisas guardadas e os sites que mais acertam.', acao: () => abrirAba('exemplos') },
  ],
  tour: 'principal', aulas: AULAS,
  aoEntrarAula: () => { recarregarTudo(); }, aoSairAula: () => { recarregarTudo(); aviso('De volta aos seus dados reais.', 'ok'); },
});
api('config').then(r => { E.cfg = r.config; }).catch(() => { });
function mostrarDesign(r, plano=false){
 const rows=r.sites||[];$('#design-root').textContent='Destino: '+(r.pasta||r.destino||'E:\\PESQUISADOR - REFERENCIAS DESIGN');
 const state=plano?'Plano interpretado':r.estado==='processando'?'Processando: '+r.atual:r.estado==='pausando'?'Pausando no próximo ponto seguro':r.estado==='pausado'?'Pausado no checkpoint: '+r.checkpoint:r.estado==='aguardando_limite'?'Aguardando limite — retoma em '+Math.max(0,Math.ceil((r.retomar_apos-Date.now()/1000)/60))+' min. Checkpoint: '+r.checkpoint:r.estado==='concluido_com_limites'?'Rodada encerrada com limites de acesso':r.estado==='concluido'?'Meta concluída':r.estado==='erro'?'Erro: '+r.atual:'Aguardando comando';
 const tri=$('#design-triagem');if(tri){let t=r.triagem?.counts;tri.textContent=t?'Triagem visual: '+(t.accepted||0)+' aprovadas · '+(t.rejected||0)+' rejeitadas · '+(t.pending||0)+' pendentes. Só aprovadas alimentam o CROMAVÉU.':'Triagem visual obrigatória antes da mineração.';}
 const st=$('#design-status');st.textContent=state;st.classList.toggle('running',r.estado==='processando');const n=rows.filter(x=>!['fila','processando',undefined].includes(x.estado)).length;$('#design-progress').max=Math.max(1,rows.length);$('#design-progress').value=n;$('#design-pause').disabled=!['processando','aguardando_limite','pausando'].includes(r.estado);$('#design-resume').disabled=r.estado==='processando';$('#design-restart').disabled=['processando','aguardando_limite','pausando','pausado'].includes(r.estado);
 const area=$('#design-sites');area.replaceChildren();for(const row of rows){let card=document.createElement('article');card.className='vidro caixa design-site';let t=document.createElement('h3');t.textContent=row.site+' — '+(row.estado||row.modo);let v=document.createElement('p');v.textContent=row.categoria+' | '+(row.imagens||0)+' / '+r.meta_por_site+' imagens · '+(row.links||0)+' links · '+(row.vidro||0)+' indícios de vidro · '+(row.duplicadas||0)+' duplicadas';let a=document.createElement('a');a.href=row.politica;a.target='_blank';a.rel='noopener noreferrer';a.textContent='Política/origem';let m=document.createElement('p');m.textContent=row.motivo+(row.rede?' | Rede: '+(row.rede.decisao||row.rede.estado||'')+' '+(row.rede.detalhe||''):'')+(row.retomar_apos>Date.now()/1000?' | Retoma em '+Math.max(0,Math.ceil((row.retomar_apos-Date.now()/1000)/60))+' min.':'')+(row.intervalo_segundos?' | Ritmo: '+row.intervalo_segundos+' s por fonte':'')+(row.checkpoint?' | '+row.checkpoint:'');card.append(t,v,m,a);area.append(card)}
}
async function atualizarDesign(){let r=await api('design_status');if(r.comando&&!$('#design-command').value)$('#design-command').value=r.comando;mostrarDesign(r)}
$('#design-plan').onclick=()=>tentar(async()=>{let r=await api('design_plan',{comando:$('#design-command').value,meta_por_site:Number($('#design-goal').value)});mostrarDesign(r,true)});
$('#design-start').onclick=()=>tentar(async()=>{let r=await api('design_start',{comando:$('#design-command').value,meta_por_site:Number($('#design-goal').value),ponto:$('#design-break').value,intervalo:Number($('#design-interval').value)});mostrarDesign(r)});
for(const [id,action] of [['design-resume','design_resume'],['design-pause','design_pause'],['design-restart','design_restart']])$('#'+id).onclick=()=>tentar(async()=>mostrarDesign(await api(action)));$('#design-break-save').onclick=()=>tentar(async()=>mostrarDesign(await api('design_break',{ponto:$('#design-break').value,intervalo:Number($('#design-interval').value)})));
setInterval(()=>{if(E.aba==='design')atualizarDesign().catch(()=>{})},800);
abrirAba(location.search.includes('design=1')?'design':'painel');


/* Controles reais apenas quando a ponte nativa do Pesquisador está presente. */
function pqNativeWindow(){
 const api=window.pywebview?.api;if(!api||!api.minimizar)return;
 document.documentElement.classList.add('pq-native');
 const buttons=document.querySelector('.window-controls');if(!buttons)return;
 buttons.hidden=false;
 document.querySelector('#win-min').onclick=()=>api.minimizar();
 document.querySelector('#win-max').onclick=()=>api.alternar();
 document.querySelector('#win-close').onclick=()=>api.fechar();
 const marca=document.querySelector('.topo .marca');
 marca.addEventListener('mousedown',e=>{if(e.button===0)api.arrastar()});
 marca.addEventListener('dblclick',()=>api.alternar());
 const grip=document.querySelector('#win-resize');grip.hidden=false;
 let start=null;
 grip.addEventListener('pointerdown',e=>{start={x:e.screenX,y:e.screenY,w:innerWidth,h:innerHeight};grip.setPointerCapture(e.pointerId)});
 grip.addEventListener('pointerup',e=>{if(start){api.redimensionar(start.w+e.screenX-start.x,start.h+e.screenY-start.y);start=null}});
 grip.addEventListener('pointercancel',()=>start=null);
}
window.addEventListener('pywebviewready',pqNativeWindow,{once:true});
if(window.pywebview?.api)pqNativeWindow();
