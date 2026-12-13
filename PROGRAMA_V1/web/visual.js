/* Comparador visual local: assinatura de luminância e cor, sem rede. */
(function (root) {
  'use strict';
  function assinatura(pixels) {
    if (!pixels || pixels.length !== 32 * 32 * 4) throw new Error('Esperados pixels RGBA 32×32.');
    const lum = [], cor = [];
    for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) {
      let r = 0, g = 0, b = 0;
      for (let dy = 0; dy < 4; dy++) for (let dx = 0; dx < 4; dx++) {
        const i = ((y * 4 + dy) * 32 + x * 4 + dx) * 4;
        const a = pixels[i+3] / 255;
        r += pixels[i] * a + 255 * (1-a);
        g += pixels[i+1] * a + 255 * (1-a);
        b += pixels[i+2] * a + 255 * (1-a);
      }
      r /= 16; g /= 16; b /= 16;
      lum.push(0.299*r + 0.587*g + 0.114*b);
      cor.push(r,g,b);
    }
    return {lum, cor};
  }
  function comparar(a,b) {
    const ma = a.lum.reduce((x,y)=>x+y,0)/64, mb = b.lum.reduce((x,y)=>x+y,0)/64;
    let estrutura=0, cor=0;
    for(let i=0;i<64;i++) estrutura += Math.abs((a.lum[i]-ma)-(b.lum[i]-mb));
    for(let i=0;i<192;i++) cor += Math.abs(a.cor[i]-b.cor[i]);
    return Math.max(0, Math.min(100, 100*(1-0.6*estrutura/(64*510)-0.4*cor/(192*255))));
  }
  const api = {assinatura, comparar};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.PQVisual = api;
})(typeof globalThis !== 'undefined' ? globalThis : this);
