// Demo de gutishell en Código abierto: su interfaz en HTML con datos inventados.
// Pulsar una sesión de la barra lateral enseña su terminal. La sesión que trabaja escribe su salida línea a línea
// la primera vez que la demo entra en pantalla, y su indicador gira mientras se ve. Sin JS se ve la primera sesión entera.
const demo = document.querySelector('[data-demo="gutishell"]');
if (demo) {
  const sesiones = [...demo.querySelectorAll('.gs-sesion')];
  const salidas = [...demo.querySelectorAll('.gs-salida')];
  const pestanas = [...demo.querySelectorAll('.gs-pestana')];
  const estado = demo.querySelector('.gs-estado');
  const proyectoDe = b => b.previousElementSibling?.matches('.gs-proy') ? b.previousElementSibling : proyectoDe(b.previousElementSibling);

  function elegir(s) {
    for (const b of sesiones) b.setAttribute('aria-pressed', b.dataset.s === s);
    for (const o of salidas) o.hidden = o.dataset.s !== s;
    for (const p of pestanas) p.classList.toggle('si', p.dataset.s === s);
    const b = sesiones.find(b => b.dataset.s === s);
    estado.textContent = `${proyectoDe(b).firstElementChild.textContent} · ${b.querySelector('.gs-rama').textContent}`;
  }
  for (const b of sesiones) b.addEventListener('click', () => elegir(b.dataset.s));

  const quieto = matchMedia('(prefers-reduced-motion: reduce)').matches;
  const lineas = [...salidas[0].querySelectorAll('.l')].slice(1);
  const gira = demo.querySelector('.gs-gira'), seg = demo.querySelector('.gs-seg');
  const marcos = '⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏';
  let visible = false, escrita = quieto, reloj = null;

  if (!quieto) lineas.forEach(l => l.classList.add('oculta'));
  function escribir() {
    escrita = true;
    lineas.forEach((l, i) => setTimeout(() => l.classList.remove('oculta'), 450 + i * 650));
  }
  function girar(si) {
    if (quieto) return;
    clearInterval(reloj);
    if (!si) return;
    let n = 0;
    reloj = setInterval(() => {
      gira.textContent = marcos[n++ % marcos.length];
      if (n % 12 === 0) seg.textContent = +seg.textContent + 1;
    }, 80);
  }
  new IntersectionObserver(([e]) => {
    visible = e.isIntersecting;
    if (visible && !escrita) escribir();
    girar(visible);
  }, { threshold: 0.35 }).observe(demo);
}
