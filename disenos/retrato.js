// El retrato en relieve: la foto real, en color, separada en fondo y figura con volumen.
// La ventana es el marco; la cámara se asoma un poco según dónde esté el puntero.
// Capas generadas con modelos/retrato-relieve.py.
import * as THREE from 'three';

const canvas = document.getElementById('retrato');
const params = new URLSearchParams(location.search);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: false });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(20, 0.8, 0.1, 20);

const gestor = new THREE.LoadingManager();
const cargar = ruta => {
  const t = new THREE.TextureLoader(gestor).load('assets/retrato/' + ruta);
  t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = renderer.capabilities.getMaxAnisotropy();
  return t;
};
const info = { max: 0.32, margen: 112, lado: 800 };
const LADO = (info.lado + 2 * info.margen) / info.lado;      // la imagen con margen, en anchos de foto

// Fondo: el cielo de la foto, bastante por detrás
const FONDO_Z = -0.55;
const fondo = new THREE.Mesh(new THREE.PlaneGeometry(LADO, LADO), new THREE.MeshBasicMaterial({ map: cargar('fondo.jpg') }));
fondo.position.z = FONDO_Z;
scene.add(fondo);

// Figura: una malla desplazada por el relieve
const N = 260;
const figuraGeo = new THREE.PlaneGeometry(LADO, LADO, N, N);
const figura = new THREE.Mesh(figuraGeo, new THREE.MeshBasicMaterial({ map: cargar('figura.png'), transparent: true, alphaTest: 0.04 }));
scene.add(figura);

const img = new Image();
gestor.itemStart('relieve');
img.onload = () => {
  const c = document.createElement('canvas'); c.width = img.width; c.height = img.height;
  const ctx = c.getContext('2d', { willReadFrequently: true }); ctx.drawImage(img, 0, 0);
  const px = ctx.getImageData(0, 0, c.width, c.height).data, W = c.width, H = c.height;
  const pos = figuraGeo.attributes.position, uv = figuraGeo.attributes.uv;
  for (let i = 0; i < pos.count; i++) {
    const fx = uv.getX(i) * (W - 1), fy = (1 - uv.getY(i)) * (H - 1);
    const x0 = Math.floor(fx), y0 = Math.floor(fy), x1 = Math.min(x0 + 1, W - 1), y1 = Math.min(y0 + 1, H - 1), tx = fx - x0, ty = fy - y0;
    const p = (x, y) => px[(y * W + x) * 4] / 255;
    const h = (p(x0, y0) * (1 - tx) + p(x1, y0) * tx) * (1 - ty) + (p(x0, y1) * (1 - tx) + p(x1, y1) * tx) * ty;
    pos.setZ(i, h * info.max);
  }
  pos.needsUpdate = true;
  gestor.itemEnd('relieve');
};
img.src = 'assets/retrato/relieve.png';

// Cámara: mira a la cara; el encuadre muestra la foto original recortada a 4:5
const MIRA = new THREE.Vector3(0, 0.03, 0.16);
const ALTO = 0.96;                                         // alto visible, en anchos de foto
const DIST = (ALTO / 2) / Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
// el fondo se escala para que, visto desde la cámara, ocupe lo mismo que en la foto
fondo.scale.setScalar((DIST + MIRA.z - FONDO_Z) / (DIST + MIRA.z) * 1.02);

function encuadrar() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
new ResizeObserver(encuadrar).observe(canvas);

const puntero = { x: 0, y: 0, hay: false };
addEventListener('pointermove', e => {
  puntero.x = (e.clientX / innerWidth) * 2 - 1;
  puntero.y = -((e.clientY / innerHeight) * 2 - 1);
  puntero.hay = true;
});
addEventListener('pointerleave', () => { puntero.hay = false; });

let yaw = 0, pitch = 0, t = 0, antes = performance.now(), visible = true, listo = false;
function cuadro() {
  if (!visible || document.hidden) return;
  const ahora = performance.now(), dt = Math.min((ahora - antes) / 1000, 0.05); antes = ahora; t += dt;
  // hacia dónde se asoma la cámara: el puntero, o una deriva muy lenta si no lo hay
  const oy = reducido ? 0 : puntero.hay ? puntero.x * 0.16 : Math.sin(t * 0.35) * 0.06;
  const op = reducido ? 0 : puntero.hay ? puntero.y * 0.08 : Math.sin(t * 0.27 + 1) * 0.025;
  const k = 1 - Math.exp(-dt * 3);
  yaw += (oy - yaw) * k; pitch += (op - pitch) * k;
  camera.position.set(
    MIRA.x + Math.sin(yaw) * Math.cos(pitch) * DIST,
    MIRA.y + Math.sin(pitch) * DIST,
    MIRA.z + Math.cos(yaw) * Math.cos(pitch) * DIST
  );
  camera.lookAt(MIRA);
  renderer.render(scene, camera);
  requestAnimationFrame(cuadro);
}
function arrancar() { if (listo && visible && !document.hidden) { antes = performance.now(); requestAnimationFrame(cuadro); } }
new IntersectionObserver(([e]) => { const a = visible; visible = e.isIntersecting; if (visible && !a) arrancar(); }).observe(canvas);
document.addEventListener('visibilitychange', arrancar);

gestor.onLoad = () => {
  listo = true;
  encuadrar();
  canvas.classList.add('listo');
  arrancar();
};
