/* Bancada visual: arquivos escolhidos pelo usuário, só no navegador local. */
(function () {
  'use strict';
  const el = id => document.getElementById(id);
  const ref = el('pv-ref'), candidatos = el('pv-candidatos'), bt = el('pv-comparar'), status = el('pv-status'), lista = el('pv-lista');
  const giros=el('pv-giros'), densidade=el('pv-densidade'), parar=el('pv-parar'), recortes=el('pv-recortes'), modo=el('pv-modo'), figura=el('pv-figura'), fundo=el('pv-fundo');
  if (!ref || !candidatos || !bt || !status || !lista || !giros || !densidade || !parar || !recortes || !modo || !figura || !fundo) return;
  let parou=false;
  parar.onclick=()=>{parou=true;parar.disabled=true;status.textContent='Parando após a leitura atual…';};
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 32;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  const imagem = f => /^image\/(png|jpeg|webp|bmp)$/.test(f.type);
  const video = f => /^video\/(mp4|webm|ogg|quicktime|x-matroska)$/.test(f.type);
  function quadro(m) {
    ctx.fillStyle = '#fff'; ctx.fillRect(0,0,32,32);
    const w=m.videoWidth||m.naturalWidth, h=m.videoHeight||m.naturalHeight;
    if (!w || !h || w*h>40000000) throw new Error('Dimensões inválidas ou superiores a 40 megapixels.');
    const k=Math.min(32/w,32/h); ctx.drawImage(m,(32-w*k)/2,(32-h*k)/2,w*k,h*k);
    const original=PQVisual.assinatura(ctx.getImageData(0,0,32,32).data);
    if(!figura.checked)return {original,figura:null};
    const sw=Math.max(1,Math.round(w*k)),sh=Math.max(1,Math.round(h*k));
    ctx.fillRect(0,0,32,32);ctx.drawImage(m,0,0,sw,sh);
    const isolador=fundo.value==='gradual'?PQVisualFundo:PQVisualFigura;
    const isolada=isolador.isolar(ctx.getImageData(0,0,sw,sh).data,sw,sh);
    return {original,figura:isolada?PQVisual.assinatura(isolada.pixels):null};
  }
  function evento(m, nome, iniciar) {
    return new Promise((resolve,reject)=>{
      let timer;
      function limpar(){clearTimeout(timer);m.removeEventListener(nome,ok);m.removeEventListener('error',falha);}
      function ok(){limpar();resolve();}
      function falha(){limpar();reject(new Error('Formato não suportado ou falha ao ler arquivo.'));}
      m.addEventListener(nome,ok);m.addEventListener('error',falha);
      timer=setTimeout(falha,5000);
      try{iniciar();}catch(e){limpar();reject(e);}
    });
  }
  async function lerImagem(f) {
    if (!imagem(f) || f.size>20*1024*1024) throw new Error('Use PNG, JPEG, WebP ou BMP de até 20 MiB.');
    const u=URL.createObjectURL(f), m=new Image();
    try { await evento(m,'load',()=>m.src=u); return quadro(m); }
    finally { URL.revokeObjectURL(u); }
  }
  async function lerVideo(f, alvo, rotacoes, n) {
    if (!video(f) || f.size>200*1024*1024) throw new Error('Vídeo incompatível ou acima de 200 MiB.');
    const u=URL.createObjectURL(f), m=document.createElement('video');
    m.preload='auto';m.muted=true;m.playsInline=true;
    try {
      await evento(m,'loadeddata',()=>m.src=u);
      if (!Number.isFinite(m.duration)||m.duration<=0) throw new Error('Duração indisponível.');
      let melhor={nota:-1,tempo:0}, medidas=[];
      async function medir(t){
        if(Math.abs(m.currentTime-t)>0.001) await evento(m,'seeked',()=>m.currentTime=t);
        const r={...PQVisualFigura.comparar(alvo,quadro(m),rotacoes,PQVisualContornos),tempo:m.currentTime};
        medidas.push(r);
        if((r.figura&&!melhor.figura)||(!!r.figura===!!melhor.figura&&r.nota>melhor.nota)) melhor=r;
      }
      for(const t of PQVisualAvancado.amostras(m.duration,n)){
        if(parou) break;
        await medir(t);
      }
      if(!parou) for(const t of PQVisualAvancado.refinar(m.duration,n,medidas.filter(r=>!!r.figura===!!melhor.figura))){
        if(parou) break;
        await medir(t);
      }
      if(!medidas.length) throw new Error('Comparação interrompida antes do primeiro quadro.');
      return {...melhor,quadros:medidas.length};
    } finally { m.pause();m.removeAttribute('src');m.load();URL.revokeObjectURL(u); }
  }
  bt.onclick=async()=>{
    lista.replaceChildren();
    const f=ref.files[0], arquivos=Array.from(candidatos.files);
    if(!f||!arquivos.length||arquivos.length>12){status.textContent='Selecione uma foto e de 1 a 12 arquivos de comparação.';return;}
    parou=false;
    const rotacoes=giros.checked, n=Number(densidade.value);
    bt.disabled=ref.disabled=candidatos.disabled=giros.disabled=densidade.disabled=recortes.disabled=modo.disabled=figura.disabled=fundo.disabled=true;
    parar.disabled=false;
    status.textContent='Lendo a foto de referência…';
    try {
      const alvo=PQVisualFigura.preparar(await lerImagem(f),recortes.checked,modo.value,PQVisualContornos), resultados=[];
      for(let i=0;i<arquivos.length&&!parou;i++){
        const a=arquivos[i];status.textContent='Comparando '+(i+1)+' de '+arquivos.length+'…';
        try {
          const r=video(a)?await lerVideo(a,alvo,rotacoes,n):PQVisualFigura.comparar(alvo,await lerImagem(a),rotacoes,PQVisualContornos);
          resultados.push({nome:a.name,...r});
        }catch(e){resultados.push({nome:a.name,erro:e.message});}
      }
      resultados.sort((a,b)=>Number(!!b.figura)-Number(!!a.figura)||(b.nota??-1)-(a.nota??-1));
      for(const r of resultados){const li=document.createElement('li');li.textContent=r.erro?r.nome+' — '+r.erro:r.nome+' — índice '+r.nota.toFixed(1)+'/100'+(r.tempo==null?'':' · quadro em '+r.tempo.toFixed(2)+' s · '+r.quadros+' quadros')+(r.rotacao?' · giro de '+r.rotacao+'°':'')+(r.regiao?' · região '+(r.regiao.arquivo==='candidato'?'no candidato':'na referência')+' ('+r.regiao.x+','+r.regiao.y+'; '+r.regiao.lado+'/8 por lado)':'');if(!r.erro&&figura.checked)li.textContent+=r.figura?' · figura isolada':' · imagem integral (isolamento indisponível)';lista.append(li);}
      status.textContent=(parou?'Interrompido. Resultados parciais.':'Concluído.')+' Modo: '+(modo.value==='contornos'?'contornos':'cor e estrutura')+'. Índice heurístico, não probabilidade de identidade.';
    }catch(e){status.textContent=e.message;}
    finally{bt.disabled=ref.disabled=candidatos.disabled=giros.disabled=densidade.disabled=recortes.disabled=modo.disabled=figura.disabled=fundo.disabled=false;parar.disabled=true;}
  };
})();
