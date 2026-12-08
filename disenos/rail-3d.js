// Mundo de RAIL: una vía real en obra.
// Geometría a escala (metros), materiales escaneados (Poly Haven, CC0) y luz de un cielo real.
// El scroll mueve la cámara por la vía hasta el frente de obra, donde irá la mascota.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

const canvas = document.getElementById('mundo');
const params = new URLSearchParams(location.search);
const CAPTURA = params.has('p');                       // ?p=0..1 fija el punto del recorrido (para capturas)

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = Number(params.get('exp') ?? 0.6);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const scene = new THREE.Scene();
const NIEBLA = new THREE.Color('#' + (params.get('niebla') ?? '776f80'));
scene.fog = new THREE.FogExp2(NIEBLA, Number(params.get('dens') ?? 0.03));
const camera = new THREE.PerspectiveCamera(36, 1, 0.05, 900);

/* ── Medidas ─────────────────────────────────────────── */
const ANCHO_VIA = 1.668;                 // ancho ibérico
const PASO = 0.6;                        // separación entre traviesas
const Z_INICIO = 16;                     // la vía empieza detrás de la cámara
const Z_FRENTE = -74;                    // hasta aquí hay carril
const TRAVIESAS_SIN_CARRIL = 22;         // traviesas ya puestas por delante del frente
const GIRO_CIELO = Number(params.get('giro') ?? 1.25);       // orientación del cielo; el sol queda a la derecha de la vía
const AZIMUT_SOL = 2.56 - GIRO_CIELO;
const SOL = new THREE.Vector3(Math.sin(AZIMUT_SOL), 0.085, -Math.cos(AZIMUT_SOL)).normalize();

/* ── Texturas ────────────────────────────────────────── */
const gestor = new THREE.LoadingManager();
const cargador = new THREE.TextureLoader(gestor);
const ANISO = renderer.capabilities.getMaxAnisotropy();
function tex(archivo, { srgb = false, rep = [1, 1], giro = 0 } = {}) {
  const t = cargador.load('assets/tex/' + archivo);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(rep[0], rep[1]);
  t.rotation = giro;
  t.anisotropy = ANISO;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function material(base, res, opt = {}, extra = {}) {
  const arm = tex(`${base}_arm_${res}.jpg`, opt);
  return new THREE.MeshStandardMaterial({
    map: tex(`${base}_diff_${res}.jpg`, { ...opt, srgb: true }),
    normalMap: tex(`${base}_nor_gl_${res}.jpg`, opt),
    aoMap: arm, roughnessMap: arm, roughness: 1, metalness: 0,
    ...extra
  });
}

/* ── Suelo y balasto ─────────────────────────────────── */
// Sección de la banqueta: plana bajo la vía, talud a los lados.
const perfilBalasto = x => {
  const a = Math.abs(x);
  if (a < 2.25) return -0.012;
  if (a < 3.5) return -0.012 - (a - 2.25) / 1.25 * 0.533;
  return -0.545;
};
function banqueta(largo, segX, segZ) {
  const g = new THREE.PlaneGeometry(8, largo, segX, segZ);
  g.rotateX(-Math.PI / 2);
  const p = g.attributes.position;
  for (let i = 0; i < p.count; i++) p.setY(i, perfilBalasto(p.getX(i)));
  g.computeVertexNormals();
  return g;
}
const LARGO_TOTAL = 240;
const matBalastoLejos = material('gray_rocks', '2k', { rep: [8, LARGO_TOTAL] }, { color: 0xb9b6b0 });
const balastoLejos = new THREE.Mesh(banqueta(LARGO_TOTAL, 40, 4), matBalastoLejos);
balastoLejos.position.set(0, -0.03, Z_INICIO - LARGO_TOTAL / 2 + 6);
balastoLejos.receiveShadow = true;
scene.add(balastoLejos);

// Cerca de la cámara las piedras tienen relieve de verdad (malla densa desplazada).
const LARGO_CERCA = 26;
const matBalastoCerca = material('gray_rocks', '2k', { rep: [8, LARGO_CERCA] }, {
  color: 0xb9b6b0,
  displacementMap: tex('gray_rocks_disp_2k.jpg', { rep: [8, LARGO_CERCA] }),
  displacementScale: 0.07, displacementBias: -0.038
});
const balastoCerca = new THREE.Mesh(banqueta(LARGO_CERCA, 330, 1040), matBalastoCerca);
balastoCerca.receiveShadow = true;
scene.add(balastoCerca);

const suelo = new THREE.Mesh(
  new THREE.PlaneGeometry(900, 900).rotateX(-Math.PI / 2),
  material('gravel', '1k', { rep: [450, 450] }, { color: 0x8d8478 })
);
suelo.position.y = -0.58;
suelo.receiveShadow = true;
scene.add(suelo);

/* ── Traviesas ───────────────────────────────────────── */
const azar = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
const nTraviesas = Math.round((Z_INICIO - Z_FRENTE) / PASO) + TRAVIESAS_SIN_CARRIL;
const matTraviesa = material('rough_wood', '1k', { rep: [1, 0.22], giro: Math.PI / 2 }, { color: 0xa39180, normalScale: new THREE.Vector2(1.6, 1.6) });
const traviesas = new THREE.InstancedMesh(new RoundedBoxGeometry(2.6, 0.16, 0.24, 2, 0.012), matTraviesa, nTraviesas + 14);
traviesas.castShadow = traviesas.receiveShadow = true;
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3(1, 1, 1), C = new THREE.Color();
let it = 0;
function ponerTraviesa(x, y, z, giroY, inclin = 0) {
  E.set(inclin, giroY + (azar() > .5 ? Math.PI : 0), 0);
  M.compose(P.set(x, y, z), Q.setFromEuler(E), S);
  traviesas.setMatrixAt(it, M);
  const v = 0.72 + azar() * 0.4;
  traviesas.setColorAt(it, C.setRGB(v, v * (0.94 + azar() * 0.08), v * (0.88 + azar() * 0.1)));
  it++;
}
for (let i = 0; i < nTraviesas; i++) {
  const z = Z_INICIO - i * PASO;
  const suelta = i > nTraviesas - 4;                       // las últimas aún sin alinear
  ponerTraviesa((azar() - .5) * 0.04 + (suelta ? (azar() - .5) * 0.3 : 0), -0.08 + (azar() - .5) * 0.008, z,
    (azar() - .5) * 0.014 + (suelta ? (azar() - .5) * 0.22 : 0));
}
// Acopio de traviesas junto al frente
const Z_ACOPIO = Z_FRENTE - 7.5;
for (let capa = 0; capa < 3; capa++) for (let k = 0; k < 4; k++) {
  if (capa === 2 && k > 1) continue;
  const cruz = capa % 2 === 1;
  ponerTraviesa(4.9 + (cruz ? 0 : (k - 1.5) * 0.3), -0.5 + capa * 0.165, Z_ACOPIO + (cruz ? (k - 1.5) * 0.62 : 0),
    cruz ? (azar() - .5) * 0.05 : Math.PI / 2 + (azar() - .5) * 0.05);
}
traviesas.count = it;
traviesas.instanceMatrix.needsUpdate = true;
scene.add(traviesas);

/* ── Carriles ────────────────────────────────────────── */
// Perfil Vignole real: patín, alma y cabeza.
function perfilCarril() {
  const m = [[0.07, 0], [0.07, 0.009], [0.03, 0.02], [0.012, 0.034], [0.0085, 0.05], [0.0085, 0.105],
             [0.014, 0.117], [0.034, 0.124], [0.036, 0.13], [0.036, 0.15], [0.031, 0.157], [0.022, 0.159]];
  const s = new THREE.Shape();
  s.moveTo(-m[0][0], m[0][1]);
  m.forEach(([x, y]) => s.lineTo(x, y));
  [...m].reverse().forEach(([x, y]) => s.lineTo(-x, y));
  s.closePath();
  return s;
}
const matOxido = material('rust_coarse_01', '1k', { rep: [3, 3] }, { color: 0x77675d, roughness: 1 });
const matRodadura = new THREE.MeshStandardMaterial({ color: 0xc8cdd2, metalness: 1, roughness: 0.2, envMapIntensity: 1.25 });
function carril(largo) {
  const g = new THREE.Group();
  const cuerpo = new THREE.Mesh(new THREE.ExtrudeGeometry(perfilCarril(), { depth: largo, bevelEnabled: false, curveSegments: 1 }), matOxido);
  cuerpo.castShadow = cuerpo.receiveShadow = true;
  const banda = new THREE.Mesh(new THREE.BoxGeometry(0.046, 0.0016, largo), matRodadura);
  banda.position.set(0, 0.1594, largo / 2);
  g.add(cuerpo, banda);
  return g;
}
const Y_CARRIL = 0.012;
[[-1, Z_FRENTE], [1, Z_FRENTE + 2.4]].forEach(([lado, zFin]) => {
  const c = carril(Z_INICIO - zFin);
  c.position.set(lado * (ANCHO_VIA / 2 + 0.036), Y_CARRIL, zFin);
  scene.add(c);
});
// Carriles a la espera de colocarse
const enEspera = carril(18);
enEspera.position.set(0.3, 0.004, Z_FRENTE - 19.5); enEspera.rotation.y = 0.012; scene.add(enEspera);
const enTalud = carril(18);
enTalud.position.set(-3.75, -0.57, Z_FRENTE - 14); enTalud.rotation.set(0, -0.02, 0.5); scene.add(enTalud);

/* ── Placas de asiento y tirafondos ──────────────────── */
const nFijadas = Math.round((Z_INICIO - Z_FRENTE) / PASO);
const matHerraje = material('rust_coarse_01', '1k', { rep: [1, 1] }, { color: 0x6d625a, roughness: 0.85 });
const placas = new THREE.InstancedMesh(new THREE.BoxGeometry(0.2, 0.012, 0.16), matHerraje, nFijadas * 2);
const tirafondos = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.016, 0.019, 0.03, 6), matHerraje, nFijadas * 8);
placas.castShadow = placas.receiveShadow = tirafondos.castShadow = true;
let ip = 0, ib = 0;
for (let i = 0; i < nFijadas; i++) {
  const z = Z_INICIO - i * PASO;
  for (const lado of [-1, 1]) {
    if (lado === 1 && z < Z_FRENTE + 2.4) continue;
    const x = lado * (ANCHO_VIA / 2 + 0.036);
    M.makeTranslation(x, 0.006, z); placas.setMatrixAt(ip++, M);
    for (const dx of [-0.083, 0.083]) for (const dz of [-0.05, 0.05]) {
      E.set(0, azar() * 3, 0);
      M.compose(P.set(x + dx, 0.026, z + dz), Q.setFromEuler(E), S); tirafondos.setMatrixAt(ib++, M);
    }
  }
}
placas.count = ip; tirafondos.count = ib;
scene.add(placas, tirafondos);

/* ── Postes: dan escala y profundidad ────────────────── */
const matPoste = material('rough_wood', '1k', { rep: [0.3, 3] }, { color: 0x5d5148 });
const postes = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.11, 0.15, 8.4, 10), matPoste, 12);
const crucetas = new THREE.InstancedMesh(new THREE.BoxGeometry(1.9, 0.1, 0.1), matPoste, 12);
postes.castShadow = crucetas.castShadow = true;
for (let i = 0; i < 12; i++) {
  const z = 6 - i * 42, x = -6.4 + (azar() - .5) * 0.2;
  E.set((azar() - .5) * 0.03, 0, (azar() - .5) * 0.035);
  M.compose(P.set(x, 3.6, z), Q.setFromEuler(E), S); postes.setMatrixAt(i, M);
  M.compose(P.set(x, 7.2, z), Q, S); crucetas.setMatrixAt(i, M);
}
scene.add(postes, crucetas);

/* ── Luz ─────────────────────────────────────────────── */
const sol = new THREE.DirectionalLight(0xffb27d, 3.1);
sol.castShadow = true;
sol.shadow.mapSize.set(4096, 4096);
sol.shadow.bias = -0.0004; sol.shadow.normalBias = 0.02;
Object.assign(sol.shadow.camera, { left: -16, right: 16, top: 16, bottom: -16, near: 1, far: 160 });
scene.add(sol, sol.target);

// El cielo: da la luz ambiente, los reflejos del carril y el fondo.
new HDRLoader(gestor).load('assets/tex/belfast_sunset_puresky_2k.hdr', hdr => {
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr; scene.background = hdr;
  scene.backgroundRotation.y = scene.environmentRotation.y = GIRO_CIELO;
  scene.backgroundIntensity = Number(params.get('fondo') ?? 0.5); scene.environmentIntensity = 0.9;
});

// Calima: funde el horizonte del cielo con la niebla del suelo, como en una foto real.
const lienzo = document.createElement('canvas'); lienzo.width = 4; lienzo.height = 256;
const ctx = lienzo.getContext('2d'), grad = ctx.createLinearGradient(0, 256, 0, 0);
const rgb = NIEBLA.clone().convertLinearToSRGB(), c = a => `rgba(${rgb.r * 255 | 0},${rgb.g * 255 | 0},${rgb.b * 255 | 0},${a})`;
grad.addColorStop(0, c(1)); grad.addColorStop(0.5, c(1)); grad.addColorStop(0.58, c(0.72)); grad.addColorStop(0.75, c(0.25)); grad.addColorStop(1, c(0));
ctx.fillStyle = grad; ctx.fillRect(0, 0, 4, 256);
const texCalima = new THREE.CanvasTexture(lienzo); texCalima.colorSpace = THREE.SRGBColorSpace;
const calima = new THREE.Mesh(
  new THREE.CylinderGeometry(600, 600, 300, 48, 1, true),
  new THREE.MeshBasicMaterial({ map: texCalima, transparent: true, side: THREE.BackSide, fog: false, depthWrite: false, toneMapped: false })
);
calima.renderOrder = -1;
scene.add(calima);

/* ── Cámara: el scroll recorre la vía ────────────────── */
const zonaRail = document.querySelector('.rail');
const suave = t => t * t * (3 - 2 * t);
const mezcla = (a, b, t) => a + (b - a) * t;
const raton = { x: 0, y: 0, sx: 0, sy: 0 };
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches;
if (!reducido) addEventListener('pointermove', e => { raton.x = e.clientX / innerWidth - .5; raton.y = e.clientY / innerHeight - .5; });

const Z_CAMARA_FIN = Z_FRENTE + 9.5;
const mira = new THREE.Vector3();
function colocarCamara() {
  const q = suave(Math.min(1, scrollY / innerHeight));                        // apertura → mundo
  const r = zonaRail.getBoundingClientRect();
  const p = Math.max(0, Math.min(1, -r.top / Math.max(1, r.height - innerHeight)));   // recorrido de la vía
  const fin = suave(Math.max(0, (p - 0.8) / 0.2));                             // llegada al frente
  const z = mezcla(7, 2, q) + (Z_CAMARA_FIN - 2) * suave(p);
  camera.position.set(
    mezcla(1.15, 0.62, q) + fin * 1.5 + raton.sx * 0.5,
    mezcla(3.1, 1.28, q) + fin * 0.75 - raton.sy * 0.18,
    z);
  mira.set(mezcla(0, 0.05, q) - fin * 0.1, mezcla(-0.6, 0.72, q) - fin * 0.55, z - mezcla(12, 46, q) + fin * 34);
  camera.lookAt(mira);

  // Las sombras y el relieve del balasto acompañan a la cámara
  sol.target.position.set(0, 0, z - 10);
  sol.position.copy(sol.target.position).addScaledVector(SOL, 70);
  balastoCerca.position.z = Math.round(z - LARGO_CERCA / 2 + 3.5);
  calima.position.set(camera.position.x, camera.position.y, camera.position.z);
}

function ajustar() {
  const w = innerWidth, h = innerHeight;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  camera.fov = w / h < 0.8 ? 52 : 36;
  camera.updateProjectionMatrix();
}
addEventListener('resize', ajustar); ajustar();

function cuadro() {
  raton.sx += (raton.x - raton.sx) * 0.05; raton.sy += (raton.y - raton.sy) * 0.05;
  colocarCamara();
  renderer.render(scene, camera);
  if (!document.hidden) requestAnimationFrame(cuadro);
}
document.addEventListener('visibilitychange', () => { if (!document.hidden) requestAnimationFrame(cuadro); });

gestor.onLoad = () => {
  if (CAPTURA) {
    document.documentElement.style.scrollBehavior = 'auto';
    scrollTo(0, Number(params.get('p')) * (document.documentElement.scrollHeight - innerHeight));
  }
  renderer.compile(scene, camera);
  canvas.classList.add('listo');
  requestAnimationFrame(cuadro);
};
