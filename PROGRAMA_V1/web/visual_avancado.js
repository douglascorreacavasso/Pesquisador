/* Orientação e amostragem adaptativa para o comparador visual local. */
(function(root){
  'use strict';
  const motor = typeof module !== 'undefined' && module.exports ? require('./visual.js') : root.PQVisual;
  function girar(a, quartos){
    const lum=[], cor=[];
    const n=((quartos%4)+4)%4;
    for(let y=0;y<8;y++) for(let x=0;x<8;x++){
      let u=x,v=y;
      for(let i=0;i<n;i++) [u,v]=[v,7-u];
      const j=v*8+u;
      lum.push(a.lum[j]);cor.push(...a.cor.slice(3*j,3*j+3));
    }
    return {lum,cor};
  }
  function melhor(alvo,candidato,rotacoes=false){
    let resultado={nota:motor.comparar(alvo,candidato),rotacao:0};
    if(rotacoes) for(let i=1;i<4;i++){
      const nota=motor.comparar(alvo,girar(candidato,i));
      if(nota>resultado.nota) resultado={nota,rotacao:i*90};
    }
    return resultado;
  }
  function amostras(duracao,n){
    if(!Number.isFinite(duracao)||duracao<=0||![8,24,48].includes(n)) throw new Error('Amostragem inválida.');
    return Array.from({length:n},(_,i)=>duracao*(i+0.5)/n);
  }
  function refinar(duracao,n,medidas){
    const iniciais=amostras(duracao,n), passo=duracao/n;
    const vistos=new Set(iniciais.map(t=>t.toFixed(6))), saida=[];
    const melhores=medidas.filter(m=>Number.isFinite(m.nota)&&Number.isFinite(m.tempo)&&m.tempo>=0&&m.tempo<duracao).slice().sort((a,b)=>b.nota-a.nota).slice(0,2);
    for(const m of melhores) for(const d of [-passo/3,passo/3]){
      const t=m.tempo+d;
      if(t<=0||t>=duracao||vistos.has(t.toFixed(6))) continue;
      vistos.add(t.toFixed(6));saida.push(t);
    }
    return saida.sort((a,b)=>a-b);
  }
  const api={girar,melhor,amostras,refinar};
  if(typeof module !== 'undefined' && module.exports) module.exports=api;
  else root.PQVisualAvancado=api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
