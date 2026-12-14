const assert=require('node:assert/strict');
const test=require('node:test');
const {isolar,preparar,comparar}=require('./visual_figura.js');
function imagem(w,h,fn){const p=new Uint8ClampedArray(w*h*4);for(let y=0;y<h;y++)for(let x=0;x<w;x++)p.set(fn(x,y),4*(y*w+x));return p;}
const branco=[255,255,255,255], azul=[30,70,190,255], preto=[0,0,0,255];
function objeto(x,y,n,bg=branco){return imagem(32,32,(i,j)=>i>=x&&i<x+n&&j>=y&&j<y+n?azul:bg);}
test('objeto isolado com caixa correta',()=>{const a=isolar(objeto(5,8,8),32,32);assert.deepEqual(a.caixa,{x:5,y:8,largura:8,altura:8});assert.equal(a.pixels.length,4096);});
test('deslocamento e escala de objeto uniforme',()=>{const a=isolar(objeto(5,8,8),32,32),b=isolar(objeto(14,4,12),32,32);assert.deepEqual(a.pixels,b.pixels);});
test('fundo uniforme diferente não afeta resultado',()=>{const a=isolar(objeto(5,8,8),32,32),b=isolar(objeto(5,8,8,preto),32,32);assert.deepEqual(a.pixels,b.pixels);});
test('imagem uniforme, objeto cortado e dimensões inválidas',()=>{assert.equal(isolar(imagem(32,32,()=>branco),32,32),null);assert.equal(isolar(objeto(0,8,8),32,32),null);assert.equal(isolar([],32,32),null);assert.equal(isolar([],1000,1000),null);});
test('fundo heterogêneo é recusado',()=>assert.equal(isolar(imagem(32,32,(x)=>x<16?preto:branco),32,32),null));
test('proporção retangular preservada',()=>{const a=isolar(imagem(32,20,(x,y)=>x>=4&&x<16&&y>=7&&y<13?azul:branco),32,20);assert.deepEqual(a.caixa,{x:4,y:7,largura:12,altura:6});let n=0;for(let i=0;i<a.pixels.length;i+=4)if(a.pixels[i]===30)n++;assert.equal(n,28*14);});
test('comparação usa figura somente se as duas foram isoladas',()=>{const motor={preparar:a=>a,comparar:(a,b)=>({nota:a===b?100:0})};const a=preparar({original:'a',figura:'x'},false,'cor',motor);assert.deepEqual(comparar(a,{original:'b',figura:'x'},false,motor),{nota:100,figura:true});assert.deepEqual(comparar(a,{original:'a',figura:null},false,motor),{nota:100,figura:false});});
test('500 objetos deslocados e dimensionados, resultado normalizado estável',()=>{const a=isolar(objeto(5,8,8),32,32);for(let i=0;i<500;i++){const n=4+i%16,x=1+(i*7)%(31-n),y=1+(i*11)%(31-n);const b=isolar(objeto(x,y,n),32,32);assert.deepEqual(a.pixels,b.pixels);}});
test('figura branca mantém contraste com fundo normalizado',()=>{const a=isolar(imagem(32,32,(x,y)=>x>=8&&x<16&&y>=8&&y<16?branco:preto),32,32);assert.equal(a.pixels[0],0);assert.equal(a.pixels[3],255);assert.equal(a.pixels[4*(16*32+16)],255);});
