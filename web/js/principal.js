// Arranque de la página. Cada escena empieza como imagen fija (assets/escenas/) y solo pasa a 3D en vivo si el
// dispositivo lo aguanta. El 3D de cada sección se descarga cuando la sección se acerca a la pantalla.
//
//   <div class="escena" data-mundo="rail"> <img …> <canvas …> </div>   →   js/mundos/rail.js
//
// ?3d=0 fuerza las imágenes fijas; ?3d=1 fuerza el 3D (para probar y para renderizar las imágenes fijas).

function admite3D() {
  const forzado = new URLSearchParams(location.search).get('3d');
  if (forzado != null) return forzado !== '0';
  if (matchMedia('(prefers-reduced-data: reduce)').matches) return false;
  const red = navigator.connection;
  if (red?.saveData || /2g|3g/.test(red?.effectiveType ?? '')) return false;    // ahorro de datos o conexión lenta
  if ((navigator.deviceMemory ?? 8) < 4) return false;                          // poca memoria (solo lo dicen Chrome y Android)
  if ((navigator.hardwareConcurrency ?? 8) < 4) return false;
  try { return !!document.createElement('canvas').getContext('webgl2'); } catch { return false; }
}

const modo = admite3D() ? '3d' : 'fija';
document.documentElement.dataset.escenas = modo;

if (modo === '3d') {
  const arrancar = el => import(`./mundos/${el.dataset.mundo}.js`)
    .then(m => m.default(el.querySelector('canvas')))
    .catch(err => { console.error(`Escena ${el.dataset.mundo}:`, err); el.classList.add('sin-3d'); });
  // empieza a cargar cuando la escena está a menos de una pantalla de distancia
  const cerca = new IntersectionObserver(entradas => {
    for (const e of entradas) if (e.isIntersecting) { cerca.unobserve(e.target); arrancar(e.target); }
  }, { rootMargin: '100% 0px' });
  document.querySelectorAll('.escena[data-mundo]').forEach(el => cerca.observe(el));
}
