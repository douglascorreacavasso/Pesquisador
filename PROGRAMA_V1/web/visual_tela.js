/* Bancada visual: arquivos escolhidos pelo usuário, só no navegador local. */
(function () {
  'use strict';
  const el = id => document.getElementById(id);
  const ref = el('pv-ref'), candidatos = el('pv-candidatos'), bt = el('pv-comparar'), status = el('pv-status'), lista = el('pv-lista');
  if (!ref || !candidatos || !bt || !status || !lista) return;
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 32;
  const ctx = canvas.getContext('2d', {willReadFrequently: true});
  const imagem = f => /^image\/(png|jpeg|webp|bmp)$/.test(f.type);
  const video = f => /^video\/(mp4|webm|ogg|quicktime|x-matroska)$/.test(f.type);
  function quadro(m) {
    ctx.fillStyle = '#fff'; ctx.fillRect(0,0,32,32);
    const w=m.videoWidth||m.naturalWidth, h=m.videoHeight||m.naturalHeight;
    if (!w || !h || w*h>40000000) throw new Error('Dimensões inválidas ou superiores a 40 megapixels.');
    const k=Math.min(32/w,32/h); ctx.drawImage(m,(32-w*k)/2,(32-h*k)/2,w*k,h*k);
    return PQVisual.assinatura(ctx.getImageData(0,0,32,32).data);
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
  async function lerVideo(f, alvo) {
    if (!video(f) || f.size>200*1024*1024) throw new Error('Vídeo incompatível ou acima de 200 MiB.');
    const u=URL.createObjectURL(f), m=document.createElement('video');
    m.preload='auto';m.muted=true;m.playsInline=true;
    try {
      await evento(m,'loadeddata',()=>m.src=u);
      if (!Number.isFinite(m.duration)||m.duration<=0) throw new Error('Duração indisponível.');
      let melhor={nota:-1,tempo:0};
      for(let i=0;i<8;i++){
        const t=m.duration*(i+0.5)/8;
        if(Math.abs(m.currentTime-t)>0.001) await evento(m,'seeked',()=>m.currentTime=t);
        const nota=PQVisual.comparar(alvo,quadro(m));
        if(nota>melhor.nota) melhor={nota,tempo:m.currentTime};
      }
      return melhor;
    } finally { m.pause();m.removeAttribute('src');m.load();URL.revokeObjectURL(u); }
  }
  bt.onclick=async()=>{
    lista.replaceChildren();
    const f=ref.files[0], arquivos=Array.from(candidatos.files);
    if(!f||!arquivos.length||arquivos.length>12){status.textContent='Selecione uma foto e de 1 a 12 arquivos de comparação.';return;}
    bt.disabled=ref.disabled=candidatos.disabled=true;
    try {
      const alvo=await lerImagem(f), resultados=[];
      for(let i=0;i<arquivos.length;i++){
        const a=arquivos[i];status.textContent='Comparando '+(i+1)+' de '+arquivos.length+'…';
        try {
          const r=video(a)?await lerVideo(a,alvo):{nota:PQVisual.comparar(alvo,await lerImagem(a))};
          resultados.push({nome:a.name,...r});
        }catch(e){resultados.push({nome:a.name,erro:e.message});}
      }
      resultados.sort((a,b)=>(b.nota??-1)-(a.nota??-1));
      for(const r of resultados){const li=document.createElement('li');li.textContent=r.erro?r.nome+' — '+r.erro:r.nome+' — índice '+r.nota.toFixed(1)+'/100'+(r.tempo==null?'':' · quadro em '+r.tempo.toFixed(2)+' s');lista.append(li);}
      status.textContent='Concluído. Índice heurístico, não probabilidade de identidade.';
    }catch(e){status.textContent=e.message;}
    finally{bt.disabled=ref.disabled=candidatos.disabled=false;}
  };
})();
