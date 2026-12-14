/* Isolamento conservador de figura em fundo uniforme, exclusivamente local. */
(function(root){
  'use strict';
  function isolar(p,w,h){
    if(!Number.isInteger(w)||!Number.isInteger(h)||w<5||h<5||w>32||h>32||!p||p.length!==w*h*4) return null;
    const rgb=new Uint8ClampedArray(w*h*3), borda=[];
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const i=y*w+x, a=p[4*i+3]/255;
      for(let k=0;k<3;k++)rgb[3*i+k]=p[4*i+k]*a+255*(1-a);
      if(x===0||y===0||x===w-1||y===h-1)borda.push(i);
    }
    const bg=[0,1,2].map(k=>borda.map(i=>rgb[3*i+k]).sort((a,b)=>a-b)[Math.floor(borda.length/2)]);
    function parecido(i){return bg.reduce((s,c,k)=>s+(rgb[3*i+k]-c)**2,0)<=32**2;}
    // Se a figura toca a borda ou o fundo varia muito, não tentar recortar.
    if(!borda.every(parecido))return null;
    const fora=new Uint8Array(w*h), fila=[];
    function visitar(i){if(!fora[i]&&parecido(i)){fora[i]=1;fila.push(i);}}
    borda.forEach(visitar);
    for(let j=0;j<fila.length;j++){
      const i=fila[j],x=i%w,y=Math.floor(i/w);
      if(x>0)visitar(i-1);if(x+1<w)visitar(i+1);
      if(y>0)visitar(i-w);if(y+1<h)visitar(i+w);
    }
    let x0=w,y0=h,x1=-1,y1=-1,total=0,luz=0;
    for(let i=0;i<w*h;i++)if(!fora[i]){
      const x=i%w,y=Math.floor(i/w);total++;
      luz+=0.299*rgb[3*i]+0.587*rgb[3*i+1]+0.114*rgb[3*i+2];
      x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
    }
    const bw=x1-x0+1,bh=y1-y0+1;
    if(total<16||total>w*h*0.75||bw<3||bh<3)return null;
    const escala=28/Math.max(bw,bh),dw=Math.max(1,Math.round(bw*escala)),dh=Math.max(1,Math.round(bh*escala));
    const ox=Math.floor((32-dw)/2),oy=Math.floor((32-dh)/2);
    const pixels=new Uint8ClampedArray(32*32*4).fill(luz/total<128?255:0);
    for(let i=3;i<pixels.length;i+=4)pixels[i]=255;
    for(let y=0;y<dh;y++)for(let x=0;x<dw;x++){
      const i=(y0+Math.floor((y+0.5)*bh/dh))*w+x0+Math.floor((x+0.5)*bw/dw);
      if(fora[i])continue;
      const d=4*((oy+y)*32+ox+x);
      pixels.set(rgb.subarray(3*i,3*i+3),d);
    }
    return {pixels,caixa:{x:x0,y:y0,largura:bw,altura:bh},proporcao:total/(w*h)};
  }
  function preparar(m,parcial,modo,motor){
    return {original:motor.preparar(m.original,parcial,modo),figura:m.figura?motor.preparar(m.figura,parcial,modo):null};
  }
  function comparar(prep,m,rotacoes,motor){
    const usar=!!(prep.figura&&m.figura);
    return {...motor.comparar(usar?prep.figura:prep.original,usar?m.figura:m.original,rotacoes),figura:usar};
  }
  const api={isolar,preparar,comparar};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.PQVisualFigura=api;
})(typeof globalThis!=='undefined'?globalThis:this);
