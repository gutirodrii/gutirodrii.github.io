// Universidad Loyola: investigación. Un trozo de mesa de trabajo de madera, con una hoja de papel milimetrado donde
// se dibuja a lápiz una nube de puntos y su recta de regresión, y un taco de papel continuo de impresora.
// Los puntos que hay en la hoja y la altura del taco crecen con el progreso; lo que falta del taco es silueta.
// Medidas en metros, a la escala de la mascota.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { crearVoz, leerEstado, tamano, matSilueta, silueta } from './vivo.js';

const canvas = document.getElementById('datos');
const params = new URLSearchParams(location.search);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');
const FONDO_PAGINA = getComputedStyle(document.body).backgroundColor;
const AZUL = 0x7FA7E0;
const voz = canvas.closest('.proyecto') ? crearVoz({ id: 'loyola', canvas }) : null;
// sin progreso en estado.json (aún no se sabe qué es el 100 % de una investigación) se ve entera y no dice nada
const PROGRESO = THREE.MathUtils.clamp(params.has('progreso') ? Number(params.get('progreso')) : ((await leerEstado('loyola'))?.progreso ?? 1), 0, 1);

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(new THREE.Color(FONDO_PAGINA), 1);
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = Number(params.get('exp') ?? 0.95);
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 80);
const pieza = new THREE.Group();
scene.add(pieza);

/* ── Medidas ─────────────────────────────────────────── */
const X0 = -1.05, X1 = 1.1, Z0 = -0.6, Z1 = 0.85;       // el trozo de mesa
const FONDO = -0.26;
const HOJA = { x: -0.28, z: 0.05, ancho: 0.84, fondo: 0.6, giro: -0.12 };        // papel milimetrado
const TACO = { x: -0.62, z: -0.36, ancho: 0.4, fondo: 0.3, alto: 0.36, giro: 0.18 };   // papel continuo plegado

/* ── Texturas ────────────────────────────────────────── */
const gestor = new THREE.LoadingManager();
const cargador = new THREE.TextureLoader(gestor);
const ANISO = renderer.capabilities.getMaxAnisotropy();
function tex(ruta, { srgb = false, rep = [1, 1], flipY = true } = {}) {
  const t = cargador.load('assets/' + ruta);
  t.flipY = flipY;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(rep[0], rep[1]);
  t.anisotropy = ANISO;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const azar = (() => { let s = 5; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
function lienzo(w, h, pintar, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  pintar(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = ANISO;
  return t;
}

/* ── La mesa: tablero de madera gastada, cortado como una muestra ── */
{
  const rep = [(X1 - X0) / 1.2, (Z1 - Z0) / 1.2];
  const arm = tex('tex/rough_wood_arm_1k.jpg', { rep });
  const matMesa = new THREE.MeshStandardMaterial({ map: tex('tex/rough_wood_diff_1k.jpg', { srgb: true, rep }), normalMap: tex('tex/rough_wood_nor_gl_1k.jpg', { rep }),
    aoMap: arm, roughnessMap: arm, roughness: 1, color: 0xe3a86c });   // roble: la textura es madera gris de intemperie
  const mesa = new THREE.Mesh(new THREE.PlaneGeometry(X1 - X0, Z1 - Z0).rotateX(-Math.PI / 2), matMesa);
  mesa.position.set((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
  mesa.receiveShadow = true;
  pieza.add(mesa);
  // el canto del tablero y, debajo, se pierde en el negro de la página
  const matCanto = new THREE.MeshStandardMaterial({ map: tex('tex/rough_wood_diff_1k.jpg', { srgb: true, rep: [3, 0.2] }), roughness: 0.9, color: 0x9a6a3e,
    vertexColors: true, side: THREE.DoubleSide });
  matCanto.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', 'gl_FragColor.rgb *= vColor.r;\n#include <dithering_fragment>'); };
  const CAPAS = [[0, 1], [-0.035, 0.85], [-0.08, 0.4], [-0.16, 0.1], [FONDO, 0]];
  const borde = [[X0, Z1], [X1, Z1], [X1, Z0], [X0, Z0], [X0, Z1]];
  const P = [], U = [], C = [], I = [];
  let s = 0;
  borde.forEach(([x, z], k) => {
    if (k) s += Math.hypot(x - borde[k - 1][0], z - borde[k - 1][1]);
    CAPAS.forEach(([y, luz]) => { P.push(x, y, z); U.push(s * 0.6, y * 0.6); C.push(luz, luz, luz); });
  });
  const n = CAPAS.length;
  for (let k = 0; k < borde.length - 1; k++) for (let c = 0; c < n - 1; c++) {
    const a = k * n + c, b = (k + 1) * n + c;
    I.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  g.setIndex(I); g.computeVertexNormals();
  pieza.add(new THREE.Mesh(g, matCanto));
}

/* ── La hoja de papel milimetrado, con los puntos que ya hay y su recta ── */
// 48 observaciones; en la hoja están las que corresponden al progreso. La recta se ajusta a las que hay.
const OBS = Array.from({ length: 48 }, () => { const x = 0.08 + azar() * 0.84; return [x, 0.16 + x * 0.62 + (azar() + azar() + azar() - 1.5) * 0.14]; });
const mapaHoja = lienzo(1200, 860, (x, w, h) => {
  x.fillStyle = '#ece7d8'; x.fillRect(0, 0, w, h);
  // la cuadrícula: milímetros, con el centímetro más marcado
  const mm = w / 280;
  for (let i = 0; i * mm <= w; i++) { x.fillStyle = i % 10 ? 'rgba(206,120,70,.3)' : 'rgba(190,96,48,.7)'; x.fillRect(i * mm, 0, i % 10 ? 1 : 2, h); }
  for (let j = 0; j * mm <= h; j++) { x.fillStyle = j % 10 ? 'rgba(206,120,70,.3)' : 'rgba(190,96,48,.7)'; x.fillRect(0, j * mm, w, j % 10 ? 1 : 2); }
  // ejes a lápiz
  const M = 70, X = f => M + f * (w - 2 * M), Y = f => h - M - f * (h - 2 * M);
  x.strokeStyle = 'rgba(40,40,44,.9)'; x.lineWidth = 4; x.lineCap = 'round';
  x.beginPath(); x.moveTo(X(0), Y(1.02)); x.lineTo(X(0), Y(0)); x.lineTo(X(1.02), Y(0)); x.stroke();
  const n = Math.round(OBS.length * PROGRESO), hay = OBS.slice(0, n);
  x.fillStyle = 'rgba(46,46,50,.9)';
  for (const [a, b] of hay) { x.beginPath(); x.arc(X(a), Y(b), 8 + azar() * 1.5, 0, Math.PI * 2); x.fill(); }
  if (hay.length >= 6) {
    const mx = hay.reduce((s, p) => s + p[0], 0) / hay.length, my = hay.reduce((s, p) => s + p[1], 0) / hay.length;
    const b = hay.reduce((s, p) => s + (p[0] - mx) * (p[1] - my), 0) / hay.reduce((s, p) => s + (p[0] - mx) ** 2, 0), a = my - b * mx;
    x.strokeStyle = 'rgba(36,36,40,.85)'; x.lineWidth = 3.6;
    x.beginPath(); x.moveTo(X(0.03), Y(a + b * 0.03)); x.lineTo(X(0.97), Y(a + b * 0.97)); x.stroke();
  }
});
{
  const hoja = new THREE.Mesh(new THREE.PlaneGeometry(HOJA.ancho, HOJA.fondo).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({ map: mapaHoja, roughness: 0.95, color: 0xc8c4b8 }));
  hoja.position.set(HOJA.x, 0.002, HOJA.z); hoja.rotation.y = HOJA.giro;
  hoja.receiveShadow = true;
  pieza.add(hoja);
}

/* ── El taco de papel continuo: lo impreso hasta hoy, y encima la silueta de lo que falta ── */
{
  const PLIEGUE = 0.004;                                   // grueso de cada hoja plegada
  const altoHecho = Math.max(PLIEGUE * 4, TACO.alto * PROGRESO);
  // los cantos: el zigzag de hojas, con las bandas verde pálido del papel pijama y las tiras de agujeros
  const cantoLado = lienzo(256, 512, (x, w, h) => {
    const hojas = Math.round(h / 4);
    for (let i = 0; i < hojas; i++) { const v = 232 + azar() * 16; x.fillStyle = `rgb(${v | 0},${v | 0},${(v - 8) | 0})`; x.fillRect(0, i * 4, w, 3); x.fillStyle = 'rgba(110,112,104,.9)'; x.fillRect(0, i * 4 + 3, w, 1); }
  });
  const cantoFrente = lienzo(512, 512, (x, w, h) => {
    const hojas = Math.round(h / 4);
    for (let i = 0; i < hojas; i++) {
      x.fillStyle = i % 2 ? '#ecece2' : '#d2e6c6'; x.fillRect(0, i * 4, w, 3);
      x.fillStyle = 'rgba(110,118,100,.9)'; x.fillRect(0, i * 4 + 3, w, 1);
    }
    x.fillStyle = 'rgba(160,170,150,.5)'; x.fillRect(18, 0, 3, h); x.fillRect(w - 21, 0, 3, h);   // las tiras de arrastre, vistas de canto
  });
  for (const t of [cantoLado, cantoFrente]) { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.repeat.set(1, altoHecho / (512 * PLIEGUE / 4)); }
  const arriba = lienzo(512, 400, (x, w, h) => {
    for (let j = 0; j < h; j += 24) { x.fillStyle = (j / 24) % 2 ? '#f1f1e8' : '#c9e2bc'; x.fillRect(0, j, w, 24); }
    x.fillStyle = 'rgba(60,62,66,.6)';
    for (let j = 8; j < h - 4; j += 12) for (let i = 70; i < w - 70; i += 9) if (azar() > 0.3) x.fillRect(i, j, 5, 2.4);   // columnas de cifras ilegibles
    x.fillStyle = '#c9cbc2';
    for (let j = 10; j < h; j += 26) for (const cx of [24, w - 24]) { x.beginPath(); x.arc(cx, j, 6, 0, Math.PI * 2); x.fill(); }
  });
  const papel = map => new THREE.MeshStandardMaterial({ map, roughness: 0.95, color: 0xc4c2b8 });
  const matTaco = [papel(cantoLado), papel(cantoLado), papel(arriba), papel(null), papel(cantoFrente), papel(cantoFrente)];
  const taco = new THREE.Group();
  taco.position.set(TACO.x, 0, TACO.z); taco.rotation.y = TACO.giro;
  pieza.add(taco);
  const hecho = new THREE.Mesh(new THREE.BoxGeometry(TACO.ancho, altoHecho, TACO.fondo), matTaco);
  hecho.position.y = altoHecho / 2; hecho.castShadow = hecho.receiveShadow = true;
  taco.add(hecho);
  if (altoHecho < TACO.alto) {
    const falta = TACO.alto - altoHecho;
    const caja = new THREE.BoxGeometry(TACO.ancho, falta, TACO.fondo).translate(0, altoHecho + falta / 2, 0);
    const hueco = new THREE.Mesh(caja, matSilueta(AZUL, 0.3)); hueco.renderOrder = 2;
    const aristas = new THREE.LineSegments(new THREE.EdgesGeometry(caja), new THREE.LineBasicMaterial({ color: AZUL, transparent: true, opacity: 0.45, depthWrite: false }));
    taco.add(hueco, aristas);
  }
}

/* ── Luz ─────────────────────────────────────────────── */
const clave = new THREE.DirectionalLight(0xfff0e0, 3.0);
clave.position.set(3.4, 5.2, 5.6);
clave.castShadow = true;
clave.shadow.mapSize.set(2048, 2048);
clave.shadow.bias = -0.0004; clave.shadow.normalBias = 0.01;
Object.assign(clave.shadow.camera, { left: -1.8, right: 1.8, top: 1.8, bottom: -1.8, near: 1, far: 20 });
const contra = new THREE.DirectionalLight(0xb9cff5, 1.3);
contra.position.set(-4, 3.4, -5);
const relleno = new THREE.DirectionalLight(0xdfe8ff, 0.6);
relleno.position.set(-5, 2.5, 6);
scene.add(clave, contra, relleno);

new HDRLoader(gestor).load('assets/tex/belfast_sunset_puresky_2k.hdr', hdr => {
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr;
  scene.environmentRotation.y = Number(params.get('env') ?? 1.2);
  scene.environmentIntensity = Number(params.get('amb') ?? 0.85);
});

/* ── La mascota: modelada en Blender (modelos/loyola-mascota.py), texturas horneadas ── */
const MASCOTA = { x: 0.58, z: 0.28, giro: 0.32, escala: 1.0 };   // de cara a la cámara, algo vuelta hacia el texto
const mascota = { raiz: null, cabeza: null, cejas: [], cejasBase: [], giro: 0, cabeceo: 0 };
function matMascota(grupo) {
  const o = { flipY: false };
  const orm = tex(`mascota-loyola/${grupo}_orm.jpg`, o);
  return new THREE.MeshStandardMaterial({
    map: tex(`mascota-loyola/${grupo}_color.jpg`, { ...o, srgb: true }),
    normalMap: tex(`mascota-loyola/${grupo}_normal.jpg`, o),
    aoMap: orm, aoMapIntensity: 0.8, roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1
  });
}
const matsMascota = Object.fromEntries(['cabeza', 'cuerpo', 'reglas', 'manos', 'cuaderno', 'pies'].map(g => [g, matMascota(g)]));
matsMascota.lente = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, metalness: 0, transmission: 1, thickness: 0.02, ior: 1.5,
  attenuationColor: new THREE.Color(0x9cbbe8), attenuationDistance: 0.06, envMapIntensity: 1.6 });
function degradado(paradas) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  paradas.forEach(([p, col]) => g.addColorStop(p, col));
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const matFondoOjo = new THREE.MeshBasicMaterial({ map: degradado([[0, '#dbe8ff'], [0.4, '#7fa7e0'], [0.78, '#2c4a7a'], [1, '#0a1424']]) });
const matPupila = new THREE.MeshBasicMaterial({ map: degradado([[0, 'rgba(240,246,255,1)'], [0.3, 'rgba(200,220,250,.8)'], [0.7, 'rgba(127,167,224,.25)'], [1, 'rgba(127,167,224,0)']]),
  transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
const pupilas = [];
new GLTFLoader(gestor).load('assets/mascota-loyola/mascota-loyola.glb', gltf => {
  const raiz = gltf.scene;
  raiz.traverse(o => {
    if (!o.isMesh) return;
    const nombre = o.material.name.split('.')[0];
    o.material = matsMascota[nombre] ?? o.material;
    o.castShadow = !['lente', 'lampara'].includes(nombre);
    o.receiveShadow = true;
  });
  raiz.position.set(MASCOTA.x, 0, MASCOTA.z);
  raiz.rotation.y = MASCOTA.giro;
  if (PROGRESO < 1) {
    const s = silueta(raiz, matSilueta(AZUL, 0.3, { capas: true }), { cajas: true });
    s.scale.setScalar(MASCOTA.escala);
    pieza.add(s);
    mascota.silueta = s.getObjectByName('cabeza');
  }
  mascota.escala = MASCOTA.escala * tamano(PROGRESO);
  raiz.scale.setScalar(mascota.escala);
  pieza.add(raiz);
  mascota.raiz = raiz;
  mascota.cabeza = raiz.getObjectByName('cabeza');
  mascota.cejas = [raiz.getObjectByName('ceja_L'), raiz.getObjectByName('ceja_R')];
  mascota.cejasBase = mascota.cejas.map(c => c.quaternion.clone());
  for (const lado of ['L', 'R']) {
    const lampara = raiz.getObjectByName('lampara_' + lado);
    lampara.material = new THREE.MeshBasicMaterial({ visible: false });
    const fondo = new THREE.Mesh(new THREE.CircleGeometry(0.017, 40).rotateX(-Math.PI / 2), matFondoOjo);
    fondo.position.y = 0.0014;
    const pupila = new THREE.Mesh(new THREE.CircleGeometry(0.011, 32).rotateX(-Math.PI / 2), matPupila);
    pupila.position.y = 0.002;
    lampara.add(fondo, pupila); pupilas.push(pupila);
  }
  const brillo = new THREE.PointLight(AZUL, 0.25, 0.9, 2);       // la luz de los ojos tiñe un poco la madera
  brillo.position.set(0, 0.1, 0.25);
  mascota.cabeza.add(brillo);
  mascota.brillo = brillo;
});

/* ── Reflejos del vidrio: un estudio con paneles de luz ── */
{
  const estudio = new THREE.Scene();
  estudio.add(new THREE.Mesh(new THREE.BoxGeometry(30, 14, 30), new THREE.MeshBasicMaterial({ color: 0x0b0c0d, side: THREE.BackSide })));
  const panel = (w, h, pos, luz) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(luz, luz, luz * 0.97), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(0, 1, 0); estudio.add(m);
  };
  panel(8, 5, [-8, 2.5, 8], 2.0);      // ventana del laboratorio
  panel(2, 9, [9, 3, 4], 2.0);
  panel(12, 1.2, [0, 6.8, -2], 1.3);   // fluorescente del techo
  panel(6, 3, [-3, 2, -10], 0.6);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(estudio, 0.02).texture;
  matsMascota.lente.envMap = env;
}

/* ── Cámara: todo el trozo de poyata dentro del encuadre ── */
const MIRA = new THREE.Vector3(0.05, 0.4, 0.1);
const DIR = new THREE.Vector3(3.6, 2.6, 6.0).normalize();
const esquinas = [];
for (const x of [X0, X1]) for (const z of [Z0, Z1]) for (const y of [FONDO, 0.05]) esquinas.push(new THREE.Vector3(x, y, z));
esquinas.push(new THREE.Vector3(TACO.x, TACO.alto + 0.05, TACO.z), new THREE.Vector3(MASCOTA.x, 1.3 * MASCOTA.escala, MASCOTA.z));
const v = new THREE.Vector3();
function encuadrar() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  let lo = 2, hi = 40;
  for (let i = 0; i < 22; i++) {
    const d = (lo + hi) / 2;
    camera.position.copy(MIRA).addScaledVector(DIR, d);
    camera.lookAt(MIRA); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    const cabe = esquinas.every(e => { v.copy(e).project(camera); return Math.abs(v.x) < 0.95 && v.y < 0.84 && v.y > -0.97; });
    if (cabe) hi = d; else lo = d;
  }
  camera.position.copy(MIRA).addScaledVector(DIR, hi);
  camera.lookAt(MIRA);
  camera.updateProjectionMatrix();
}
new ResizeObserver(encuadrar).observe(canvas);

/* ── Vida ────────────────────────────────────────────── */
const puntero = { x: 0, y: 0, dentro: false };
addEventListener('pointermove', e => {
  const r = canvas.getBoundingClientRect();
  puntero.x = ((e.clientX - r.left) / r.width) * 2 - 1;
  puntero.y = 1 - ((e.clientY - r.top) / r.height) * 2;
  puntero.dentro = true;
});

const rayo = new THREE.Raycaster(), ndc = new THREE.Vector2();
function sobreMascota(e) {
  if (!mascota.raiz) return false;
  const r = canvas.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2);
  rayo.setFromCamera(ndc, camera);
  return rayo.intersectObject(mascota.raiz, true).length > 0;
}
canvas.addEventListener('pointermove', e => { canvas.style.cursor = sobreMascota(e) ? 'pointer' : ''; });
canvas.addEventListener('click', e => { if (sobreMascota(e)) { voz?.decir(); mirarPlaca(); } });

// cada cierto tiempo mira el cuaderno que lleva en la mano, como quien repasa una gráfica
const consulta = { t: -1, dur: 3.2 }, Q = new THREE.Quaternion(), E = new THREE.Euler();
let proxima = 9, parpadeo = 2.5, habla = 0;
function mirarPlaca() { if (!reducido && consulta.t < 0) consulta.t = 0; }
const suave = x => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const cab = new THREE.Vector3();
function vida(dt, t) {
  if (!mascota.raiz) return;
  mascota.raiz.scale.y = mascota.escala * (1 + Math.sin(t * 1.4) * 0.003);
  if (!reducido) { proxima -= dt; if (proxima < 0) { mirarPlaca(); proxima = 14 + Math.random() * 8; } }
  let m = 0;
  if (consulta.t >= 0) {
    consulta.t += dt;
    const u = consulta.t / consulta.dur;
    m = suave(u / 0.2) * (1 - suave((u - 0.72) / 0.28));
    if (u >= 1) consulta.t = -1;
  }
  let yaw = 0, pitch = 0, mx = 0, my = 0;
  if (puntero.dentro && !reducido) {
    mascota.cabeza.getWorldPosition(cab).project(camera);
    yaw = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.55, -0.6, 0.6);
    pitch = THREE.MathUtils.clamp((cab.y - puntero.y) * 0.22, -0.14, 0.2);
    mx = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.03, -0.007, 0.007);
    my = THREE.MathUtils.clamp((puntero.y - cab.y) * 0.03, -0.005, 0.005);
  }
  // el cuaderno va en la mano izquierda (+x de la mascota)
  yaw += (0.62 - yaw) * m; pitch += (0.32 - pitch) * m; mx += (0.007 - mx) * m; my += (-0.006 - my) * m;
  const ko = 1 - Math.exp(-dt * 12);
  for (const p of pupilas) { p.position.x += (mx - p.position.x) * ko; p.position.z += (-my - p.position.z) * ko; }
  const k = 1 - Math.exp(-dt * 5);
  mascota.giro += (yaw - mascota.giro) * k; mascota.cabeceo += (pitch - mascota.cabeceo) * k;
  const asiente = reducido ? 0 : habla * Math.max(0, Math.sin(t * 8.5)) * 0.045;
  mascota.cabeza.rotation.set(mascota.cabeceo + asiente, mascota.giro, 0, 'YXZ');
  const cejas = habla * 0.45 - m * 0.3;
  mascota.cejas.forEach((c, i) => { E.set(0, 0, (i ? 1 : -1) * cejas * 0.16); c.quaternion.copy(mascota.cejasBase[i]).multiply(Q.setFromEuler(E)); });
  parpadeo -= dt;
  let luz = 2 + Math.sin(t * 1.7) * 0.15 + habla * (0.35 + 0.35 * Math.sin(t * 17));
  if (parpadeo < 0.13) luz *= 0.08;
  if (parpadeo < 0) parpadeo = 2.8 + Math.random() * 3.5;
  matFondoOjo.color.setScalar(luz * 0.5); matPupila.color.setScalar(luz * 0.55);
  mascota.brillo.intensity = luz * 0.1;
}

let antesT = 0, giro = 0, tiempo = 0, visible = false, listo = false;
function cuadro() {
  if (!visible || document.hidden) return;
  const ahora = performance.now(), dt = Math.min((ahora - antesT) / 1000, 0.05); antesT = ahora; tiempo += dt;
  const objetivo = puntero.dentro && !reducido ? THREE.MathUtils.clamp(puntero.x, -1.4, 1.4) * 0.08 : 0;
  giro += (objetivo - giro) * (1 - Math.exp(-dt * 2.5));
  pieza.rotation.y = giro;
  vida(dt, tiempo);
  renderer.render(scene, camera);
  if (voz && mascota.cabeza) {
    (mascota.silueta ?? mascota.cabeza).getWorldPosition(cab); cab.y += 0.3 * MASCOTA.escala; cab.project(camera);
    habla = voz.cuadro(dt, (cab.x + 1) / 2 * canvas.clientWidth, (1 - cab.y) / 2 * canvas.clientHeight);
  }
  requestAnimationFrame(cuadro);
}
function arrancar() { if (listo && visible && !document.hidden) { antesT = performance.now(); requestAnimationFrame(cuadro); } }
new IntersectionObserver(([e]) => { const a = visible; visible = e.isIntersecting; if (visible && !a) arrancar(); }).observe(canvas);
document.addEventListener('visibilitychange', arrancar);
if (params.has('depura')) window.__datos = { scene, camera, renderer, mascota, mirarPlaca };

gestor.onLoad = () => {
  if (listo) return;
  listo = true;
  encuadrar();
  renderer.compile(scene, camera);
  canvas.classList.add('listo');
  arrancar();
};
