/* Busca opcional de correspondência parcial em regiões da assinatura 8×8. */
(function(root){
  'use strict';
  const avancado=typeof module!=='undefined'&&module.exports?require('./visual_avancado.js'):root.PQVisualAvancado;
  function recortar(a,x,y,lado){
    if(!Number.isInteger(x)||!Number.isInteger(y)||![4,6,8].includes(lado)||x<0||y<0||x+lado>8||y+lado>8) throw new Error('Região inválida.');
    const lum=[],cor=[];
    for(let j=0;j<8;j++)for(let i=0;i<8;i++){
      const u=x+Math.floor((i+0.5)*lado/8),v=y+Math.floor((j+0.5)*lado/8),k=v*8+u;
      lum.push(a.lum[k]);cor.push(...a.cor.slice(3*k,3*k+3));
    }
    return {lum,cor};
  }
  function variantes(a){
    const r=[];
    for(const lado of [6,4])for(const y of [0,(8-lado)/2,8-lado])for(const x of [0,(8-lado)/2,8-lado]){
      r.push({assinatura:recortar(a,x,y,lado),x,y,lado});
    }
    return r;
  }
  function preparar(alvo,parcial){return {alvo,regioes:parcial?variantes(alvo):[]};}
  function comparar(prep,candidato,rotacoes=false){
    let melhor={...avancado.melhor(prep.alvo,candidato,rotacoes),regiao:null};
    function avaliar(a,b,regiao,lado){
      const r=avancado.melhor(a,b,rotacoes);
      // Penalidade explícita por área descartada; mantém a comparação integral como primeira opção.
      const nota=Math.max(0,r.nota-(lado===6?5:10));
      if(nota>melhor.nota)melhor={nota,rotacao:r.rotacao,regiao};
    }
    if(prep.regioes.length){
      for(const r of variantes(candidato))avaliar(prep.alvo,r.assinatura,{arquivo:'candidato',x:r.x,y:r.y,lado:r.lado},r.lado);
      for(const r of prep.regioes)avaliar(r.assinatura,candidato,{arquivo:'referência',x:r.x,y:r.y,lado:r.lado},r.lado);
    }
    return melhor;
  }
  const api={recortar,variantes,preparar,comparar};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.PQVisualRecortes=api;
})(typeof globalThis!=='undefined'?globalThis:this);
