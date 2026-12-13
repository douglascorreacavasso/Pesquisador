const assert=require('node:assert/strict');
const test=require('node:test');
const {girar}=require('./visual_avancado.js');
const recortes=require('./visual_recortes.js');
const {gradientes,indice,preparar,comparar}=require('./visual_contornos.js');
function matriz(fn){const lum=[],cor=[];for(let y=0;y<8;y++)for(let x=0;x<8;x++){const v=fn(x,y);lum.push(v);cor.push(v,v,v);}return {lum,cor};}
const a=matriz((x,y)=>30+12*x+9*y+(x>4&&y<3?60:0));
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-9,`${x} != ${y}`);
test('112 gradientes internos, sem emendar linhas',()=>assert.equal(gradientes(a).length,112));
test('contraste e iluminação proporcionais',()=>{near(indice(a,matriz((x,y)=>a.lum[y*8+x]*0.6+45)),100);near(indice(a,matriz((x,y)=>255-a.lum[y*8+x])),100);});
test('sem contorno não produz correspondência',()=>{const b=matriz(()=>120);assert.equal(indice(b,b),0);assert.equal(indice(a,b),0);assert.equal(indice(matriz(x=>x),matriz(x=>x)),0);});
test('linhas horizontais e verticais são diferentes',()=>near(indice(matriz(x=>x*30),matriz((x,y)=>y*30)),0));
test('modo original intacto',()=>{const b=girar(a,1);assert.deepEqual(comparar(preparar(a,true,'cor'),b,true),recortes.comparar(recortes.preparar(a,true),b,true));});
test('rotação opcional',()=>{const b=girar(a,1);const r=comparar(preparar(a,false,'contornos'),b,true);near(r.nota,100);assert.equal(r.rotacao,270);assert.ok(comparar(preparar(a,false,'contornos'),b,false).nota<100);});
test('recorte reconhecido com penalidade',()=>{const b=recortes.recortar(a,4,0,4);const r=comparar(preparar(a,true,'contornos'),b);assert.ok(r.regiao);assert.ok(r.nota>=90-1e-9&&r.nota<=95);});
test('1000 pares determinísticos: simetria e faixa',()=>{for(let i=1;i<=1000;i++){const b=matriz((x,y)=>(i*x+17*y+x*y)%256);const s=indice(a,b);assert.ok(Number.isFinite(s)&&s>=0&&s<=100);near(s,indice(b,a));}});
