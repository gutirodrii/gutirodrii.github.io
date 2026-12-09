// Código abierto: el menú de apps. Enseña la ficha de la app elegida; sin JS se ven todas las fichas seguidas.
const raiz = document.querySelector('[data-apps]');
if (raiz) {
  const pestanas = [...raiz.querySelectorAll('[role="tab"]')];
  const fichas = pestanas.map(p => document.getElementById(p.getAttribute('aria-controls')));

  function elegir(i, foco = false) {
    pestanas.forEach((p, k) => {
      const si = k === i;
      p.setAttribute('aria-selected', si);
      p.tabIndex = si ? 0 : -1;
      fichas[k].hidden = !si;
    });
    if (foco) pestanas[i].focus();
  }
  pestanas.forEach((p, i) => p.addEventListener('click', () => elegir(i)));
  // flechas, Inicio y Fin, como en cualquier lista de pestañas
  raiz.querySelector('[role="tablist"]').addEventListener('keydown', e => {
    const i = pestanas.indexOf(document.activeElement), n = pestanas.length;
    const a = { ArrowRight: (i + 1) % n, ArrowLeft: (i - 1 + n) % n, Home: 0, End: n - 1 }[e.key];
    if (a != null) { e.preventDefault(); elegir(a, true); }
  });
  elegir(0);
  raiz.classList.add('listo');
}
