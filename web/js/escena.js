// Lo que comparten todas las escenas 3D: rutas, renderer, texturas, puntero y el bucle de dibujo.
// Cada mundo (js/mundos/*.js) solo describe su escena; el arranque, la pausa fuera de pantalla y la
// carga de materiales viven aquí.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';

// Raíz del sitio (la carpeta web/): las rutas no dependen de la página que cargue el módulo (/, /en/…)
const RAIZ = new URL('../', import.meta.url);
export const ruta = p => new URL(p, RAIZ).href;

export const params = new URLSearchParams(location.search);
export const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');

/* ── Renderer ────────────────────────────────────────── */
// fondo: color CSS opaco detrás de la escena (el vidrio necesita algo detrás); sin fondo, el canvas es transparente
export function crearRenderer(canvas, { fondo = null, exposicion = 0.95, tonos = true, sombras = true } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: !fondo, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  if (fondo) renderer.setClearColor(new THREE.Color(fondo), 1);
  if (tonos) {
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = Number(params.get('exp') ?? exposicion);
  }
  renderer.shadowMap.enabled = sombras;
  return renderer;
}

export const fondoPagina = () => getComputedStyle(document.body).backgroundColor;

/* ── Texturas y materiales ───────────────────────────── */
// tex('texturas/x.jpg', { srgb, rep, giro, flipY }): rutas relativas a assets/
export function cargadorTexturas(gestor, renderer) {
  const cargador = new THREE.TextureLoader(gestor);
  const aniso = renderer.capabilities.getMaxAnisotropy();
  const tex = (r, { srgb = false, rep = [1, 1], giro = 0, flipY = true } = {}) => {
    const t = cargador.load(ruta('assets/' + r));
    t.flipY = flipY;
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.repeat.set(rep[0], rep[1]);
    t.rotation = giro;
    t.anisotropy = aniso;
    if (srgb) t.colorSpace = THREE.SRGBColorSpace;
    return t;
  };
  tex.aniso = aniso;
  return tex;
}

// Material escaneado de Poly Haven (CC0): diff + nor_gl + arm, en assets/texturas/
// fundido: el color de vértice apaga también reflejos y brillos, para cortes que se pierden en el negro de la página
export function materialEscaneado(tex, base, res, opt = {}, extra = {}, { fundido = false } = {}) {
  const arm = tex(`texturas/${base}_arm_${res}.jpg`, opt);
  const m = new THREE.MeshStandardMaterial({
    map: tex(`texturas/${base}_diff_${res}.jpg`, { ...opt, srgb: true }),
    normalMap: tex(`texturas/${base}_nor_gl_${res}.jpg`, opt),
    aoMap: arm, roughnessMap: arm, roughness: 1, metalness: 0,
    ...extra
  });
  if (fundido) m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', 'gl_FragColor.rgb *= vColor.r;\n#include <dithering_fragment>'); };
  return m;
}

// Material horneado en Blender para una mascota: <grupo>_color/_normal/_orm.jpg en assets/mascotas/<id>/
export function materialMascota(tex, id, grupo, extra = {}) {
  const o = { flipY: false };
  const orm = tex(`mascotas/${id}/${grupo}_orm.jpg`, o);
  return new THREE.MeshStandardMaterial({
    map: tex(`mascotas/${id}/${grupo}_color.jpg`, { ...o, srgb: true }),
    normalMap: tex(`mascotas/${id}/${grupo}_normal.jpg`, o),
    aoMap: orm, aoMapIntensity: 0.8, roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1,
    ...extra
  });
}

export const rutaMascota = id => ruta(`assets/mascotas/${id}/mascota.glb`);

// Degradado radial pintado en un canvas: fondos y pupilas de los ojos
export function degradado(paradas) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  paradas.forEach(([p, col]) => g.addColorStop(p, col));
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}

// El cielo que da reflejos a todas las escenas
export function cargarCielo(gestor, scene, { giro = 1.2, intensidad = 0.85 } = {}) {
  new HDRLoader(gestor).load(ruta('assets/texturas/belfast_sunset_puresky_2k.hdr'), hdr => {
    hdr.mapping = THREE.EquirectangularReflectionMapping;
    scene.environment = hdr;
    scene.environmentRotation.y = Number(params.get('env') ?? giro);
    scene.environmentIntensity = Number(params.get('amb') ?? intensidad);
  });
}

/* ── Puntero, en coordenadas del canvas (-1..1) ──────── */
export function seguirPuntero(canvas) {
  const p = { x: 0, y: 0, dentro: false };
  addEventListener('pointermove', e => {
    const r = canvas.getBoundingClientRect();
    p.x = ((e.clientX - r.left) / r.width) * 2 - 1;
    p.y = 1 - ((e.clientY - r.top) / r.height) * 2;
    p.dentro = true;
  });
  return p;
}

// Tocar un objeto de la escena: cursor de mano encima y una función al hacer clic
export function alTocar(canvas, camera, objeto, accion) {
  const rayo = new THREE.Raycaster(), ndc = new THREE.Vector2();
  const encima = e => {
    const o = objeto();
    if (!o) return false;
    const r = canvas.getBoundingClientRect();
    ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2);
    rayo.setFromCamera(ndc, camera);
    return rayo.intersectObject(o, true).length > 0;
  };
  canvas.addEventListener('pointermove', e => { canvas.style.cursor = encima(e) ? 'pointer' : ''; });
  canvas.addEventListener('click', e => { if (encima(e)) accion(); });
}

// Distancia mínima de cámara a la que caben todos los puntos, dentro de los márgenes dados (en NDC)
export function encuadre(canvas, renderer, camera, { mira, dir, puntos, lejos = [2, 40], margen = { x: 0.94, arriba: 0.9, abajo: -0.96 } }) {
  const v = new THREE.Vector3();
  return function encuadrar() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    let [lo, hi] = lejos;
    for (let i = 0; i < 22; i++) {
      const d = (lo + hi) / 2;
      camera.position.copy(mira).addScaledVector(dir, d);
      camera.lookAt(mira); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
      const cabe = puntos.every(e => { v.copy(e).project(camera); return Math.abs(v.x) < margen.x && v.y < margen.arriba && v.y > margen.abajo; });
      if (cabe) hi = d; else lo = d;
    }
    camera.position.copy(mira).addScaledVector(dir, hi);
    camera.lookAt(mira);
    camera.updateProjectionMatrix();
  };
}

/* ── Bucle de dibujo ─────────────────────────────────── */
// Solo dibuja mientras el canvas está en pantalla y la pestaña visible. Cuando el gestor termina de cargar,
// llama a alCargar(), marca el canvas como listo (CSS lo funde sobre la imagen fija) y empieza.
// alVer(ratio): opcional, cada vez que cambia cuánto se ve el canvas (umbrales 0 y 0,6).
export function bucle({ canvas, gestor, alCargar, cuadro, alVer }) {
  let visible = false, listo = false, antes = 0, tiempo = 0;
  function paso() {
    if (!visible || document.hidden) return;
    const ahora = performance.now(), dt = Math.min((ahora - antes) / 1000, 0.05);
    antes = ahora; tiempo += dt;
    cuadro(dt, tiempo);
    requestAnimationFrame(paso);
  }
  function arrancar() { if (listo && visible && !document.hidden) { antes = performance.now(); requestAnimationFrame(paso); } }
  new IntersectionObserver(([e]) => {
    const antesVisible = visible; visible = e.isIntersecting;
    if (visible && !antesVisible) arrancar();
    alVer?.(e.intersectionRatio);
  }, { threshold: [0, 0.6] }).observe(canvas);
  document.addEventListener('visibilitychange', arrancar);
  gestor.onLoad = () => {
    if (listo) return;
    listo = true;
    alCargar?.();
    canvas.classList.add('listo');
    arrancar();
  };
  return { get listo() { return listo; } };
}
