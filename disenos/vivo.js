// La voz de cada mascota: un bocadillo que sale de su cabeza y cuenta cómo va su proyecto.
// Las frases y el estado salen de estado.json, que se edita a mano o lo reescribe un asistente.
//
//   const voz = crearVoz({ id: 'rail', canvas });            // la sección es el padre del canvas
//   en cada cuadro:  const habla = voz.cuadro(dt, x, y);      // x, y: la cabeza en píxeles del canvas; habla: 0..1 mientras dice algo
//   al tocar la mascota:  voz.decir();                        // pasa a la frase siguiente sin esperar

import * as THREE from 'three';

const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || new URLSearchParams(location.search).has('quieto');
const estado = fetch('estado.json', { cache: 'no-cache' }).then(r => r.json()).catch(() => ({}));
export const leerEstado = id => estado.then(e => e[id] ?? null);

/* ── Progreso: 0 es el proyecto recién empezado, 1 una versión estable en producción con solo mantenimiento ── */
// La mascota mide según el progreso; alrededor, la silueta de cómo será terminada.
export const TAM_MIN = 0.4;
export const tamano = p => TAM_MIN + (1 - TAM_MIN) * Math.min(1, Math.max(0, p));

// Material de lo que aún no existe: solo el contorno, del color del proyecto. Se pintan las caras de detrás,
// así lo que ya está hecho tapa la silueta en vez de quedar velado por ella.
// capas: true para mascotas hechas de muchas piezas apiladas (hojas, fichas); la silueta escribe profundidad
// y así no se acumula hasta parecer un bloque macizo
export function matSilueta(color, alfa = 0.3, { capas = false } = {}) {
  return new THREE.ShaderMaterial({
    uniforms: { color: { value: new THREE.Color(color) }, alfa: { value: alfa } },
    vertexShader: `varying vec3 vN; varying vec3 vV;
      void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = -mv.xyz; gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `uniform vec3 color; uniform float alfa; varying vec3 vN; varying vec3 vV;
      void main() { float f = pow(1.0 - abs(dot(normalize(vN), normalize(vV))), 2.0); gl_FragColor = vec4(color, alfa * (0.04 + f)); }`,
    transparent: true, depthWrite: capas, side: THREE.BackSide
  });
}
// cajas: true cambia cada pieza por su caja envolvente. Para mascotas cuadradas hechas de capas (papel, fichas),
// cuyas caras horizontales encenderían el contorno entero
export function silueta(raiz, mat, { cajas = false } = {}) {
  const s = raiz.clone(true);
  const caja = new THREE.Box3(), c = new THREE.Vector3(), t = new THREE.Vector3();
  s.traverse(o => {
    if (o.isMesh && cajas) {
      o.geometry.computeBoundingBox(); caja.copy(o.geometry.boundingBox); caja.getCenter(c); caja.getSize(t);
      o.geometry = new THREE.BoxGeometry(t.x, t.y, t.z).translate(c.x, c.y, c.z);
    }
    if (o.isMesh) { o.material = mat; o.castShadow = o.receiveShadow = false; o.renderOrder = 2; }
    if (o.isLight) o.visible = false;
  });
  return s;
}

const ENTRA = 0.24, SALE = 0.2, HUECO = 1.4, DESCANSO = 7;   // segundos
const POR_PALABRA = reducido ? 0 : 0.055;

// Varias mascotas en una misma sección hablan por turnos, una frase cada una: crearTurno() y se pasa a cada crearVoz.
export const crearTurno = () => ({ voces: [], i: 0, ocupado: null, hasta: 0 });

export function crearVoz({ id, canvas, lado = 'derecha', alto = 18, turno = null }) {
  const seccion = canvas.parentElement;
  const el = document.createElement('div');
  el.className = 'bocadillo ' + lado;
  el.setAttribute('aria-hidden', 'true');
  const texto = document.createElement('p');
  el.append(texto);
  seccion.append(el);

  // el porcentaje, fijo encima de la silueta: siempre a la vista, hable o no
  const marca = document.createElement('div');
  marca.className = 'marca'; marca.hidden = true; marca.setAttribute('aria-hidden', 'true');
  seccion.append(marca);

  // para lectores de pantalla: todas las frases a la vez, sin ciclo
  const leido = document.createElement('p');
  leido.className = 'solo-lector';
  seccion.append(leido);

  let frases = [], i = -1, info = null;
  const yo = { tiene: () => frases.length > 0 };
  turno?.voces.push(yo);
  const forzado = new URLSearchParams(location.search).get('progreso');   // ?progreso=0.2: vista previa
  leerEstado(id).then(p => { if (!p) return; info = p;
    if (forzado != null) p = { ...p, progreso: Number(forzado) };
    const pc = Math.round((p.progreso ?? 1) * 100) + ' %';
    frases = (p.dice ?? []).map(f => (typeof f === 'string' ? f : f.t).replaceAll('{p}', pc));
    if ((p.progreso ?? 1) < 1) { marca.textContent = pc; marca.hidden = false; } leido.textContent = frases.join(' '); });

  let activa = false, fase = 'pausa', reloj = 1.1, dura = 0, hablando = 0, siguiente = false;
  new IntersectionObserver(([e]) => {
    activa = e.intersectionRatio >= 0.5;
    if (!activa && fase !== 'pausa') { el.classList.remove('visible', 'habla'); fase = 'pausa'; reloj = 0.6; if (turno?.ocupado === yo) turno.ocupado = null; }
  }, { threshold: [0, 0.5] }).observe(seccion);

  function poner(frase) {
    texto.replaceChildren(...frase.split(' ').flatMap((p, k) => {
      const s = document.createElement('span');
      s.textContent = p;
      s.style.transitionDelay = (k * POR_PALABRA).toFixed(3) + 's';
      return k ? [' ', s] : [s];
    }));
    const palabras = frase.split(' ').length;
    hablando = palabras * POR_PALABRA + 0.25;
    dura = 2.4 + frase.length * 0.05;
  }

  function empezar() {
    if (!frases.length) return;
    i = (i + 1) % frases.length;
    poner(frases[i]);
    el.classList.remove('habla');
    void el.offsetWidth;                    // que las palabras vuelvan a entrar una a una
    el.classList.add('visible', 'habla');
    fase = 'entra'; reloj = ENTRA;
  }

  function cuadro(dt, x, y) {
    if (x != null) {
      marca.style.transform = `translate3d(${(canvas.offsetLeft + x).toFixed(1)}px, ${(canvas.offsetTop + y).toFixed(1)}px, 0) translate(-50%, -100%)`;
      if (!marca.hidden) y -= 30;                          // el bocadillo, por encima del porcentaje
      const w = el.offsetWidth, h = el.offsetHeight, S = seccion.clientWidth;
      let px = canvas.offsetLeft + x, py = canvas.offsetTop + y - alto;
      // el bocadillo sale hacia donde hay sitio; la cola siempre apunta a la cabeza
      const haciaIzq = lado === 'izquierda' ? px - w + 26 > 12 : px + w - 26 > S - 12;
      el.classList.toggle('izquierda', haciaIzq); el.classList.toggle('derecha', !haciaIzq);
      let left = haciaIzq ? px - w + 26 : px - 26;
      left = Math.max(12, Math.min(S - w - 12, left));
      el.style.setProperty('--cola', (px - left) + 'px');
      el.style.transform = `translate3d(${left.toFixed(1)}px, ${(py - h).toFixed(1)}px, 0)`;
    }
    if (!activa) return 0;
    reloj -= dt;
    if (fase === 'pausa' && reloj <= 0) { if (meToca()) { if (turno) turno.ocupado = yo; empezar(); } else reloj = 0.25; }
    else if (fase === 'entra' && reloj <= 0) { fase = 'dice'; reloj = dura; }
    else if (fase === 'dice' && (reloj <= 0 || siguiente)) { el.classList.remove('visible'); fase = 'sale'; reloj = SALE; }
    else if (fase === 'sale' && reloj <= 0) {
      fase = 'pausa';
      if (turno) {
        turno.ocupado = null; turno.i++;
        turno.hasta = performance.now() + (siguiente ? 0 : turno.i % turno.voces.length ? HUECO : DESCANSO) * 1000;
        reloj = 0.25;
      } else reloj = siguiente ? 0 : (i === frases.length - 1 ? DESCANSO : HUECO);
      siguiente = false;
    }
    // cuánto está "hablando": sube al empezar la frase y se apaga cuando han salido todas las palabras
    const t = fase === 'entra' ? ENTRA - reloj : fase === 'dice' ? ENTRA + dura - reloj : 99;
    return t < hablando ? Math.min(1, t / 0.12) : Math.max(0, 1 - (t - hablando) / 0.3);
  }

  // con turno: habla quien toca, saltando a las mascotas que no tienen nada que decir
  function meToca() {
    if (!turno) return true;
    if (turno.ocupado || performance.now() < turno.hasta) return false;
    const n = turno.voces.length;
    for (let k = 0; k < n && !turno.voces[turno.i % n].tiene(); k++) turno.i++;
    return turno.voces[turno.i % n] === yo;
  }

  function decir() {
    if (turno && fase === 'pausa') { turno.i = turno.voces.indexOf(yo); turno.hasta = 0; }
    if (fase === 'pausa') { reloj = 0; }
    else if (fase === 'dice' || fase === 'entra') siguiente = true;
  }

  return { cuadro, decir, get estado() { return info?.estado ?? null; } };
}
