const assert = require('node:assert/strict');
const test = require('node:test');
const {assinatura, comparar} = require('./visual.js');
function pixels(fn) {
  const p = new Uint8ClampedArray(4096);
  for(let y=0;y<32;y++) for(let x=0;x<32;x++) p.set(fn(x,y),4*(y*32+x));
  return assinatura(p);
}
const preto=[0,0,0,255], branco=[255,255,255,255];
const a=pixels((x)=>x<16?preto:branco), b=pixels((x)=>x<16?branco:preto);
test('identidade',()=>assert.equal(comparar(a,a),100));
test('estrutura invertida',()=>assert.ok(comparar(a,b)<comparar(a,a)));
test('simetria',()=>assert.equal(comparar(a,b),comparar(b,a)));
test('cor sólida distinta',()=>assert.ok(comparar(pixels(()=>preto),pixels(()=>branco))<70));
test('transparência composta em branco',()=>assert.equal(comparar(pixels(()=>[0,0,0,0]),pixels(()=>branco)),100));
test('tamanho inválido',()=>assert.throws(()=>assinatura([])));
test('1000 padrões determinísticos dentro dos limites',()=>{for(let i=0;i<1000;i++){const c=pixels((x,y)=>[(i*x)%256,(i*y)%256,(x+y+i)%256,255]);const n=comparar(a,c);assert.ok(Number.isFinite(n)&&n>=0&&n<=100);}});
