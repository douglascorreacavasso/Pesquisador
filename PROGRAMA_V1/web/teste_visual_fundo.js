const assert=require('node:assert/strict');
const test=require('node:test');
const {isolar}=require('./visual_fundo.js');
const azul=[15,35,160,255], branco=[255,255,255,255];
const fundo=(x,y)=>[150+2*x,160+2*y,190+x,255];
function imagem(fn){const p=new Uint8ClampedArray(4096);for(let y=0;y<32;y++)for(let x=0;x<32;x++)p.set(fn(x,y),4*(y*32+x));return p;}
function objeto(a,b,n,bg=fundo){return imagem((x,y)=>x>=a&&x<a+n&&y>=b&&y<b+n?azul:bg(x,y));}
test('fundo gradual e caixa correta',()=>assert.deepEqual(isolar(objeto(6,9,8),32,32).caixa,{x:6,y:9,largura:8,altura:8}));
test('fundo uniforme e gradual produzem figura igual',()=>assert.deepEqual(isolar(objeto(6,9,8),32,32).pixels,isolar(objeto(6,9,8,()=>branco),32,32).pixels));
test('sem figura em fundo gradual',()=>assert.equal(isolar(imagem(fundo),32,32),null));
test('dois objetos relevantes recusados',()=>assert.equal(isolar(imagem((x,y)=>(x>=3&&x<9&&y>=3&&y<9)||(x>=20&&x<26&&y>=20&&y<26)?azul:fundo(x,y)),32,32),null));
test('ruído isolado não amplia a caixa',()=>assert.deepEqual(isolar(imagem((x,y)=>(x===2&&y===2)||(x>=6&&x<14&&y>=9&&y<17)?azul:fundo(x,y)),32,32).caixa,{x:6,y:9,largura:8,altura:8}));
test('borda heterogênea e figura cortada recusadas',()=>{assert.equal(isolar(objeto(0,9,8),32,32),null);assert.equal(isolar(imagem((x,y)=>x<16?azul:branco),32,32),null);});
test('furo interno conserva fundo normalizado',()=>{const a=isolar(imagem((x,y)=>x>=8&&x<24&&y>=8&&y<24&&!(x>=12&&x<20&&y>=12&&y<20)?azul:fundo(x,y)),32,32);assert.equal(a.pixels[4*(16*32+16)],255);assert.equal(a.pixels[4*(5*32+5)],15);});
test('500 posições e tamanhos determinísticos',()=>{const a=isolar(objeto(6,9,8),32,32);for(let i=0;i<500;i++){const n=4+i%14,x=1+(i*7)%(31-n),y=1+(i*11)%(31-n);assert.deepEqual(isolar(objeto(x,y,n),32,32).pixels,a.pixels);}});
test('dimensões inválidas recusadas',()=>{for(const args of [[[],32,32],[[],33,33],[null,32,32],[[],0,0]])assert.equal(isolar(...args),null);});
