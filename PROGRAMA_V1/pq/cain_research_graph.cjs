"use strict";
const G=require("./cain24/R17/motores/grafo_aprendizado.js");
let s="";process.stdin.setEncoding("utf8");process.stdin.on("data",x=>{s+=x;if(s.length>10000000)process.exit(2)});
const allowed={sem_achados:["rever_termos_locais","inventariar_fontes_locais"],sem_leitura:["solicitar_copia_autorizada","inventariar_fontes_locais"],truncada:["solicitar_copia_autorizada","mapear_trechos_ausentes"],sem_hash:["solicitar_copia_autorizada","rever_metadados_locais"]};
process.stdin.on("end",()=>{const g=new G("pesquisador-cain",{armazenamento:null,tarefa:"estruturar-revisao"});
for(const e of JSON.parse(s)){
if(!/^[0-9a-f]{64}$/.test(e.id)||!allowed[e.cat]||e.path.length!==2||!allowed[e.cat].includes(e.path[0])||e.path[1]!=="revisao_humana")throw Error("invalid");
g.registrar(e.cat,e.path[0],"proposta-local",true,1,null,e.id+"-0");
g.registrar("proposta-local",e.path[1],"plano-verificado",true,1,null,e.id+"-1");
}console.log(JSON.stringify(g.exportarJson()));});
