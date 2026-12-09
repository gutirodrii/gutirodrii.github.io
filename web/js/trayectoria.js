// Trayectoria: el título acompaña al scroll mientras dura la lista, chocando con los bordes de la pantalla.
// Bajando, toca el techo y baja con la página; subiendo, toca el suelo y sube con ella, hasta volver a su sitio.
// Entre un choque y otro se queda quieto con el texto. Sin JS, o en pantallas estrechas, se queda arriba (CSS).
const seccion = document.querySelector('.trayectoria');
const titulo = seccion?.querySelector('h2');
const lista = seccion?.querySelector('.hitos');
const estrecha = matchMedia('(max-width:900px)');
const TECHO = 48, SUELO = 48;

if (titulo && lista) {
  seccion.classList.add('sigue');
  let desvio = 0, pedido = false;

  function colocar() {
    pedido = false;
    if (estrecha.matches) { desvio = 0; titulo.style.transform = ''; return; }
    const arriba = lista.getBoundingClientRect().top;          // la columna del título empieza donde la lista
    const alto = titulo.offsetHeight, recorrido = Math.max(0, lista.offsetHeight - alto);
    const pegadoArriba = TECHO - arriba;                         // desvío que lo deja tocando el techo
    const pegadoAbajo = innerHeight - SUELO - alto - arriba;     // desvío que lo deja tocando el suelo
    desvio = Math.min(Math.max(desvio, pegadoArriba), pegadoAbajo);
    desvio = Math.min(Math.max(desvio, 0), recorrido);
    titulo.style.transform = `translateY(${Math.round(desvio)}px)`;
  }
  const pedir = () => { if (!pedido) { pedido = true; requestAnimationFrame(colocar); } };
  addEventListener('scroll', pedir, { passive: true });
  addEventListener('resize', pedir);
  estrecha.addEventListener('change', pedir);
  colocar();
}
