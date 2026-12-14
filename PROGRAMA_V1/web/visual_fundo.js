/* Segmentação experimental por modelo bilinear de fundo e componentes conexos. */
(function(root){
  'use strict';
  function isolar(p,w,h){
    if(!Number.isInteger(w)||!Number.isInteger(h)||w<5||h<5||w>32||h>32||!p||p.length!==w*h*4)return null;
    const rgb=new Uint8ClampedArray(w*h*3);
    for(let i=0;i<w*h;i++)for(let k=0;k<3;k++)rgb[3*i+k]=p[4*i+k]*p[4*i+3]/255+255*(1-p[4*i+3]/255);
    const cantos=[0,w-1,(h-1)*w,w*h-1];
    function distancia(x,y){
      const u=x/(w-1),v=y/(h-1),pesos=[(1-u)*(1-v),u*(1-v),(1-u)*v,u*v];
      let d=0;
      for(let k=0;k<3;k++){
        const fundo=cantos.reduce((s,i,j)=>s+rgb[3*i+k]*pesos[j],0);
        d+=(rgb[3*(y*w+x)+k]-fundo)**2;
      }
      return Math.sqrt(d);
    }
    const mascara=new Uint8Array(w*h);
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){
      const d=distancia(x,y);
      if((x===0||y===0||x===w-1||y===h-1)&&d>24)return null;
      mascara[y*w+x]=Number(d>38);
    }
    const grupos=[];
    for(let i=0;i<mascara.length;i++)if(mascara[i]===1){
      const fila=[i];mascara[i]=2;
      function entrar(j){if(mascara[j]===1){mascara[j]=2;fila.push(j);}}
      for(let j=0;j<fila.length;j++){
        const n=fila[j],x=n%w,y=Math.floor(n/w);
        if(x>0)entrar(n-1);if(x<w-1)entrar(n+1);
        if(y>0)entrar(n-w);if(y<h-1)entrar(n+w);
      }
      grupos.push(fila);
    }
    grupos.sort((a,b)=>b.length-a.length);
    const g=grupos[0];
    if(!g||g.length<16||g.length>w*h*0.75||grupos.slice(1).reduce((s,a)=>s+a.length,0)>Math.max(2,g.length*0.1))return null;
    const figura=new Uint8Array(w*h);
    let x0=w,y0=h,x1=-1,y1=-1,luz=0;
    for(const i of g){
      figura[i]=1;const x=i%w,y=Math.floor(i/w);
      x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y);y1=Math.max(y1,y);
      luz+=0.299*rgb[3*i]+0.587*rgb[3*i+1]+0.114*rgb[3*i+2];
    }
    const bw=x1-x0+1,bh=y1-y0+1;
    if(bw<3||bh<3)return null;
    const escala=28/Math.max(bw,bh),dw=Math.round(bw*escala),dh=Math.round(bh*escala);
    const ox=Math.floor((32-dw)/2),oy=Math.floor((32-dh)/2);
    const pixels=new Uint8ClampedArray(4096).fill(luz/g.length<128?255:0);
    for(let i=3;i<pixels.length;i+=4)pixels[i]=255;
    for(let y=0;y<dh;y++)for(let x=0;x<dw;x++){
      const i=(y0+Math.floor((y+0.5)*bh/dh))*w+x0+Math.floor((x+0.5)*bw/dw);
      if(figura[i])pixels.set(rgb.subarray(i*3,i*3+3),4*((oy+y)*32+ox+x));
    }
    return {pixels,caixa:{x:x0,y:y0,largura:bw,altura:bh},proporcao:g.length/(w*h)};
  }
  const api={isolar};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.PQVisualFundo=api;
})(typeof globalThis!=='undefined'?globalThis:this);
