// Código abierto: el menú de apps. Enseña la ficha de la app elegida y le pone su estado de datos/estado.json
// (la primera frase de 'dice'). Sin JS se ven todas las fichas seguidas. Si una app tiene 'repo' en estado.json,
// su ficha enlaza al repositorio; mientras el código sea privado, no hay enlace.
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

  const estado = await fetch(new URL('../datos/estado.json', import.meta.url), { cache: 'no-cache' }).then(r => r.json()).catch(() => ({}));
  for (const ficha of fichas) {
    const e = estado[ficha.dataset.app];
    if (!e) continue;
    const frase = e.dice?.[0];
    if (frase) ficha.querySelector('[data-estado]').textContent = typeof frase === 'string' ? frase : frase.t;
    if (e.repo) {
      const a = Object.assign(document.createElement('a'), { className: 'repo', href: e.repo, textContent: 'Ver el código →' });
      ficha.insertBefore(a, ficha.querySelector('.captura'));   // el enlace va antes de la captura, si la hay
    }
  }
}
