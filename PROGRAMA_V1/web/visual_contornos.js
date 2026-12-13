/* Comparação por gradientes: modo opcional, sem dependência de cor absoluta. */
(function(root){
  'use strict';
  const recortes=typeof module!=='undefined'&&module.exports?require('./visual_recortes.js'):root.PQVisualRecortes;
  const avancado=typeof module!=='undefined'&&module.exports?require('./visual_avancado.js'):root.PQVisualAvancado;
  function gradientes(a){
    const v=[];
    for(let y=0;y<8;y++)for(let x=0;x<8;x++){
      const i=y*8+x;
      if(x<7)v.push(a.lum[i+1]-a.lum[i]);
      if(y<7)v.push(a.lum[i+8]-a.lum[i]);
    }
    return v;
  }
  function indice(a,b){
    const u=gradientes(a),v=gradientes(b);
    let aa=0,bb=0,ab=0;
    for(let i=0;i<u.length;i++){aa+=u[i]*u[i];bb+=v[i]*v[i];ab+=u[i]*v[i];}
    // Sem contraste suficiente, não há evidência de correspondência de contornos.
    if(Math.sqrt(aa/u.length)<4||Math.sqrt(bb/v.length)<4)return 0;
    return 100*Math.min(1,Math.abs(ab)/Math.sqrt(aa*bb));
  }
  function preparar(alvo,parcial,modo){return {...recortes.preparar(alvo,parcial),modo};}
  function comparar(prep,candidato,rotacoes=false){
    if(prep.modo!=='contornos')return recortes.comparar(prep,candidato,rotacoes);
    let resultado={nota:0,rotacao:0,regiao:null};
    function avaliar(a,b,regiao,penalidade){
      for(let i=0;i<(rotacoes?4:1);i++){
        const nota=Math.max(0,indice(a,i?avancado.girar(b,i):b)-penalidade);
        if(nota>resultado.nota)resultado={nota,rotacao:i*90,regiao};
      }
    }
    avaliar(prep.alvo,candidato,null,0);
    if(prep.regioes.length){
      for(const r of recortes.variantes(candidato))avaliar(prep.alvo,r.assinatura,{arquivo:'candidato',x:r.x,y:r.y,lado:r.lado},r.lado===6?5:10);
      for(const r of prep.regioes)avaliar(r.assinatura,candidato,{arquivo:'referência',x:r.x,y:r.y,lado:r.lado},r.lado===6?5:10);
    }
    return resultado;
  }
  const api={gradientes,indice,preparar,comparar};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.PQVisualContornos=api;
})(typeof globalThis!=='undefined'?globalThis:this);
