/* Registro local de resultados e recuperação de falhas na amostragem. */
(function(root){
  'use strict';
  function melhor(a,b){
    return !b||Number(!!a.figura)>Number(!!b.figura)||((!!a.figura===!!b.figura)&&a.nota>b.nota);
  }
  async function amostrar(pontos,medir,parou,estado){
    for(const tempo of pontos){
      if(parou())break;
      estado.tentativas++;
      try{
        const r=await medir(tempo);
        if(!r||!Number.isFinite(r.nota)||r.nota<0||r.nota>100||!Number.isFinite(r.tempo))throw new Error('Quadro inválido');
        estado.medidas.push(r);
        if(melhor(r,estado.melhor))estado.melhor=r;
      }catch(e){estado.falhas.push({tempo,erro:String(e.message||e).slice(0,240)});}
    }
    return estado;
  }
  function novo(){return {tentativas:0,medidas:[],falhas:[],melhor:null};}
  function relatorio(referencia,opcoes,resultados,total,interrompido,quando){
    return {versao:1,tipo:'comparacao_visual_local',quando,referencia,opcoes:{...opcoes},
      total_selecionado:total,total_processado:resultados.length,interrompido:!!interrompido,
      aviso:'Índices heurísticos; não comprovam identidade. Vídeos são amostrados, não analisados integralmente.',
      resultados:resultados.map(r=>({...r}))};
  }
  const api={novo,amostrar,melhor,relatorio};
  if(typeof module!=='undefined'&&module.exports)module.exports=api;
  else root.PQVisualSessao=api;
})(typeof globalThis!=='undefined'?globalThis:this);
