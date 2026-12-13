/* icones.js — desenha o ícone de cada elemento com data-ico, sem dependência.
   Substitui o icones.js que vinha de ../../_COMUM/_MOLDURA_WINDOWS (pasta ausente).
   Mesmo arquivo nos projetos irmãos. */
(function () {
  var P = {
    compartilhar: '<path d="M12 3v11M12 3l-4 4M12 3l4 4"/><path d="M5 13v6h14v-6"/>',
    tela: '<rect x="3" y="4.5" width="18" height="12" rx="2"/><path d="M9 20h6M12 16.5V20"/>',
    mais: '<path d="M12 5v14M5 12h14"/>',
    olho: '<path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="12" cy="12" r="2.6"/>',
    raio: '<path d="M13 3 5 14h6l-1 7 8-11h-6l1-7z"/>',
    agenda: '<rect x="3.5" y="5" width="17" height="15.5" rx="2"/><path d="M8 3v4M16 3v4M3.5 10h17"/>',
    grafico: '<path d="M4 20V6M4 20h16"/><path d="M8 16v-4M12.5 16V8M17 16v-6"/>',
    globo: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3.4 3 14.2 0 18M12 3c-3 3.4-3 14.2 0 18"/>',
    engrenagem: '<circle cx="12" cy="12" r="3.2"/><path d="M12 2.8v2.4M12 18.8v2.4M4.8 4.8l1.7 1.7M17.5 17.5l1.7 1.7M2.8 12h2.4M18.8 12h2.4M4.8 19.2l1.7-1.7M17.5 6.5l1.7-1.7"/>',
    livro: '<path d="M4 5.5A2.5 2.5 0 0 1 6.5 3H19v18H6.5A2.5 2.5 0 0 1 4 18.5z"/><path d="M4 16.5h15"/>',
    lupa: '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l4.5 4.5"/>',
    pasta: '<path d="M3.5 6.5h6l2 2h9v9.5a2 2 0 0 1-2 2H5.5a2 2 0 0 1-2-2z"/>',
    check: '<path d="M4.5 12.5l5 5 10-11"/>',
    x: '<path d="M6 6l12 12M18 6L6 18"/>',
    seta: '<path d="M5 12h13M13 6l6 6-6 6"/>'
  };
  function svg(nome) {
    var d = P[nome] || '<circle cx="12" cy="12" r="7"/>';
    return '<svg viewBox="0 0 24 24" fill="none" stroke-width="1.7" stroke-linecap="round" ' +
           'stroke-linejoin="round" aria-hidden="true">' + d + '</svg>';
  }
  function pintar(raiz) {
    var alvos = (raiz || document).querySelectorAll('[data-ico]');
    for (var i = 0; i < alvos.length; i++) {
      var el = alvos[i];
      if (el.getAttribute('data-ico-pintado') === '1') continue;
      el.insertAdjacentHTML('afterbegin', svg(el.getAttribute('data-ico')));
      el.setAttribute('data-ico-pintado', '1');
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', function () { pintar(); });
  else pintar();
})();
