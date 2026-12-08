// CSIC: la web del Grupo de Química y Bioquímica de Pigmentos. Un trozo de poyata de laboratorio alicatada, con una
// cubeta de cromatografía en capa fina: el disolvente sube por la placa y separa los tres pigmentos del grupo
// (antocianos, clorofilas y carotenoides). Hasta dónde ha subido es cuánto lleva hecho el proyecto.
// Medidas en metros, a la escala de la mascota.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { crearVoz, leerEstado, tamano, matSilueta, silueta } from './vivo.js';

const canvas = document.getElementById('pigmento');
const params = new URLSearchParams(location.search);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');
const FONDO_PAGINA = getComputedStyle(document.body).backgroundColor;
const AMBAR = 0xE0A040;
const voz = canvas.closest('.proyecto') ? crearVoz({ id: 'csic', canvas }) : null;
const PROGRESO = THREE.MathUtils.clamp(params.has('progreso') ? Number(params.get('progreso')) : ((await leerEstado('csic'))?.progreso ?? 1), 0, 1);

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
const X0 = -1.1, X1 = 1.05, Z0 = -0.6, Z1 = 0.85;      // el trozo de poyata
const FONDO = -0.26;
const CUBETA = { x: 0.3, z: -0.18, ancho: 0.74, alto: 0.98, fondo: 0.3, vidrio: 0.012 };
const PLACA = { ancho: 0.54, alto: 0.86, origen: 0.1, meta: 0.9 };   // origen y meta: fracción de la altura de la placa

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
const azar = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
function lienzo(w, h, pintar, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  pintar(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = ANISO; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

/* ── La poyata: azulejo blanco de laboratorio, con su junta y algún resto de pigmento ── */
const AZ = 0.15, POR = 4, PX = 256;              // azulejo de 15 cm; cuatro por textura
const juntas = (x, w, h, junta, base) => {
  x.fillStyle = junta; x.fillRect(0, 0, w, h);
  for (let i = 0; i < POR; i++) for (let j = 0; j < POR; j++) {
    const v = base + (azar() - 0.5) * 6;
    x.fillStyle = `rgb(${v | 0},${v | 0},${(v - 3) | 0})`;
    x.fillRect(i * PX + 4, j * PX + 4, PX - 8, PX - 8);
  }
};
const mapaAzulejo = lienzo(PX * POR, PX * POR, (x, w, h) => {
  juntas(x, w, h, '#8d8a82', 228);
  // restos de pigmento en polvo: casi nada, como una poyata que se limpia a diario
  for (const [col, n] of [['rgba(70,120,40,', 5], ['rgba(214,128,30,', 6], ['rgba(120,20,40,', 4]]) for (let k = 0; k < n; k++) {
    const cx = azar() * w, cy = azar() * h, r = 6 + azar() * 22;
    const g = x.createRadialGradient(cx, cy, 0, cx, cy, r);
    g.addColorStop(0, col + '0.22)'); g.addColorStop(1, col + '0)');
    x.fillStyle = g; x.fillRect(cx - r, cy - r, r * 2, r * 2);
  }
});
const rugAzulejo = lienzo(PX * POR, PX * POR, (x, w, h) => juntas(x, w, h, '#f0f0f0', 40), false);
const reliveAzulejo = lienzo(PX * POR, PX * POR, (x, w, h) => juntas(x, w, h, '#000', 250), false);
const rep = [(X1 - X0) / (AZ * POR), (Z1 - Z0) / (AZ * POR)];
for (const t of [mapaAzulejo, rugAzulejo, reliveAzulejo]) t.repeat.set(...rep);
const matAzulejo = new THREE.MeshPhysicalMaterial({ map: mapaAzulejo, roughnessMap: rugAzulejo, roughness: 1, bumpMap: reliveAzulejo, bumpScale: 1.2,
  clearcoat: 0.55, clearcoatRoughness: 0.12, envMapIntensity: 0.9 });
const encimera = new THREE.Mesh(new THREE.PlaneGeometry(X1 - X0, Z1 - Z0).rotateX(-Math.PI / 2), matAzulejo);
encimera.position.set((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
encimera.receiveShadow = true;
pieza.add(encimera);
// el corte: el canto del azulejo y, debajo, la obra de la poyata, que se pierde en el negro de la página
{
  const arm = tex('tex/concrete_floor_worn_001_arm_2k.jpg');
  const matObra = new THREE.MeshStandardMaterial({ map: tex('tex/concrete_floor_worn_001_diff_2k.jpg', { srgb: true }), normalMap: tex('tex/concrete_floor_worn_001_nor_gl_2k.jpg'),
    aoMap: arm, roughnessMap: arm, roughness: 1, color: 0x8a857c, vertexColors: true, side: THREE.DoubleSide });
  matObra.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', 'gl_FragColor.rgb *= vColor.r;\n#include <dithering_fragment>'); };
  const CAPAS = [[-0.012, 1], [-0.025, 0.8], [-0.08, 0.4], [-0.16, 0.1], [FONDO, 0]];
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
  pieza.add(new THREE.Mesh(g, matObra));
  // canto del azulejo: una franja fina de bizcocho claro entre el vidriado y la obra
  const matCanto = new THREE.MeshStandardMaterial({ color: 0xd9d2c4, roughness: 0.9 });
  const ancho = X1 - X0, largo = Z1 - Z0;
  for (const [w, d, x, z] of [[ancho, 0.002, (X0 + X1) / 2, Z1], [ancho, 0.002, (X0 + X1) / 2, Z0], [0.002, largo, X1, (Z0 + Z1) / 2], [0.002, largo, X0, (Z0 + Z1) / 2]]) {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, 0.012, d), matCanto);
    m.position.set(x, -0.006, z);
    pieza.add(m);
  }
}

/* ── La placa: gel de sílice sobre vidrio, con la carrera del disolvente ── */
// Las bandas salen todas de la línea de origen y se separan según suben; cada pigmento recorre su fracción (Rf)
// del camino del disolvente. Antocianos casi no se mueven, clorofilas a media altura, carotenoides con el frente.
const PIGMENTOS = [
  { rf: 0.16, color: [128, 22, 52], fuerza: 0.85 },     // antocianos (vino)
  { rf: 0.5, color: [62, 122, 38], fuerza: 0.8 },       // clorofilas (verde)
  { rf: 0.9, color: [226, 136, 28], fuerza: 0.9 }       // carotenoides (ámbar)
];
const mapaPlaca = lienzo(512, 792, (x, w, h) => {
  const Y = f => h * (1 - f);                                  // fracción de altura desde abajo → píxel
  x.fillStyle = '#f5f4ef'; x.fillRect(0, 0, w, h);
  for (let k = 0; k < 9000; k++) { const v = 228 + azar() * 22; x.fillStyle = `rgba(${v | 0},${v | 0},${(v - 2) | 0},.5)`; x.fillRect(azar() * w, azar() * h, 1.4, 1.4); }
  const frente = PLACA.origen + (PLACA.meta - PLACA.origen) * PROGRESO;
  // la parte mojada: el gel se vuelve algo más gris y translúcido, con el frente un poco irregular
  x.save();
  x.beginPath(); x.moveTo(0, h);
  for (let px = 0; px <= w; px += 16) x.lineTo(px, Y(frente) + Math.sin(px * 0.031) * 2.2 + (azar() - 0.5) * 1.4);
  x.lineTo(w, h); x.closePath();
  x.fillStyle = 'rgba(160,166,170,.16)'; x.fill();
  x.strokeStyle = 'rgba(120,126,130,.35)'; x.lineWidth = 2; x.stroke();
  x.restore();
  // líneas a lápiz: el origen y la meta, como se marcan antes de meter la placa
  x.strokeStyle = 'rgba(70,70,72,.55)'; x.lineWidth = 1.4;
  for (const f of [PLACA.origen, PLACA.meta]) { x.beginPath(); x.moveTo(w * 0.06, Y(f)); x.lineTo(w * 0.94, Y(f)); x.stroke(); }
  // las bandas, en tres carriles; mezclan por multiplicación, como tinta sobre tinta, mientras no se han separado
  x.globalCompositeOperation = 'multiply';
  const carriles = [0.22, 0.5, 0.78];
  for (const c of carriles) for (const p of PIGMENTOS) {
    const f = PLACA.origen + (frente - PLACA.origen) * p.rf;
    const cx = w * c, cy = Y(f), rx = w * 0.085 + (frente - PLACA.origen) * p.rf * 10, ry = 7 + (frente - PLACA.origen) * p.rf * 26;
    const g = x.createRadialGradient(0, 0, 0, 0, 0, 1);
    const [r, gg, b] = p.color;
    g.addColorStop(0, `rgba(${r},${gg},${b},${p.fuerza})`); g.addColorStop(0.6, `rgba(${r},${gg},${b},${p.fuerza * 0.55})`); g.addColorStop(1, `rgba(${r},${gg},${b},0)`);
    x.save(); x.translate(cx, cy); x.scale(rx, ry);
    x.fillStyle = g; x.beginPath(); x.arc(0, 0, 1, 0, Math.PI * 2); x.fill();
    x.restore();
  }
  x.globalCompositeOperation = 'source-over';
});
mapaPlaca.wrapS = mapaPlaca.wrapT = THREE.ClampToEdgeWrapping;

/* ── La cubeta: vidrio grueso, con su tapa y un dedo de disolvente ── */
// transparente con reflejos y no con transmisión: detrás solo está el negro de la página, y la transmisión lo pintaría negro
const matVidrio = new THREE.MeshPhysicalMaterial({ color: 0xeaf4f0, metalness: 0, roughness: 0.02, transparent: true, opacity: 0.1,
  clearcoat: 1, clearcoatRoughness: 0.02, specularIntensity: 1, envMapIntensity: 2.2, depthWrite: false });
const matCantoVidrio = new THREE.MeshPhysicalMaterial({ color: 0x9cc9b6, roughness: 0.12, transparent: true, opacity: 0.55, envMapIntensity: 1.5, depthWrite: false });
const matDisolvente = new THREE.MeshPhysicalMaterial({ color: 0xf3ead0, roughness: 0.04, transparent: true, opacity: 0.35, envMapIntensity: 1.6, depthWrite: false });
const cubeta = new THREE.Group();
cubeta.position.set(CUBETA.x, 0, CUBETA.z);
pieza.add(cubeta);
{
  const { ancho: A, alto: H, fondo: F, vidrio: e } = CUBETA;
  const pared = (w, h, d, x, y, z) => {
    const m = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 1, 0.003), [matCantoVidrio, matCantoVidrio, matCantoVidrio, matCantoVidrio, matVidrio, matVidrio]);
    m.position.set(x, y, z); cubeta.add(m); return m;
  };
  pared(A, H, e, 0, H / 2, F / 2 - e / 2);               // delante
  pared(A, H, e, 0, H / 2, -F / 2 + e / 2);              // detrás
  const lado = new RoundedBoxGeometry(e, H, F - 2 * e, 1, 0.003);
  for (const s of [-1, 1]) { const m = new THREE.Mesh(lado, matVidrio); m.position.set(s * (A / 2 - e / 2), H / 2, 0); cubeta.add(m); }
  const base = new THREE.Mesh(new RoundedBoxGeometry(A, 0.02, F, 1, 0.004), matVidrio);
  base.position.y = 0.01; base.castShadow = true; cubeta.add(base);
  // tapa de vidrio esmerilado por debajo, algo más grande que la boca
  const tapa = new THREE.Mesh(new RoundedBoxGeometry(A + 0.03, 0.014, F + 0.03, 2, 0.004),
    new THREE.MeshPhysicalMaterial({ color: 0xf2f5f4, roughness: 0.35, transparent: true, opacity: 0.38, envMapIntensity: 1.4, depthWrite: false }));
  tapa.position.y = H + 0.007; cubeta.add(tapa);
  const disolvente = new THREE.Mesh(new THREE.BoxGeometry(A - 2 * e - 0.002, 0.045, F - 2 * e - 0.002), matDisolvente);
  disolvente.position.y = 0.02 + 0.0225; cubeta.add(disolvente);
  // la placa, apoyada en el fondo y contra la pared de atrás
  const matDorso = new THREE.MeshStandardMaterial({ color: 0xdfe3e1, roughness: 0.2, metalness: 0 });
  const matGel = new THREE.MeshStandardMaterial({ map: mapaPlaca, roughness: 0.92 });
  const placa = new THREE.Mesh(new THREE.BoxGeometry(PLACA.ancho, PLACA.alto, 0.004), [matDorso, matDorso, matDorso, matDorso, matGel, matDorso]);
  const incl = Math.asin((F - 2 * e - 0.05) / PLACA.alto) * 0.55;
  placa.position.set(0, 0.022 + Math.cos(incl) * PLACA.alto / 2, F / 2 - e - 0.04 - Math.sin(incl) * PLACA.alto / 2);
  placa.rotation.x = -incl;
  placa.castShadow = true;
  cubeta.add(placa);
}

/* ── Un frasco de reactivo de vidrio topacio, con su tapón ── */
{
  const perfil = [[0, 0], [0.068, 0], [0.074, 0.008], [0.074, 0.17], [0.066, 0.2], [0.032, 0.235], [0.028, 0.25], [0.028, 0.27], [0, 0.27]].map(([r, y]) => new THREE.Vector2(r, y));
  const frasco = new THREE.Mesh(new THREE.LatheGeometry(perfil, 48), new THREE.MeshPhysicalMaterial({
    color: 0x7a3a0c, roughness: 0.06, transmission: 0.55, thickness: 0.06, ior: 1.5, attenuationColor: new THREE.Color(0x4a1d04), attenuationDistance: 0.08,
    clearcoat: 1, clearcoatRoughness: 0.03, envMapIntensity: 1.6 }));
  const tapon = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.036, 0.05, 32), new THREE.MeshStandardMaterial({ color: 0x1c1d1f, roughness: 0.55 }));
  tapon.position.y = 0.285;
  const f = new THREE.Group(); f.add(frasco, tapon);
  f.position.set(0.86, 0, -0.3); f.scale.setScalar(1.25);
  f.traverse(o => { if (o.isMesh) o.castShadow = true; });
  pieza.add(f);
}

/* ── Luz ─────────────────────────────────────────────── */
const clave = new THREE.DirectionalLight(0xfff0e0, 3.0);
clave.position.set(-3.4, 5.2, 5.6);
clave.castShadow = true;
clave.shadow.mapSize.set(2048, 2048);
clave.shadow.bias = -0.0004; clave.shadow.normalBias = 0.01;
Object.assign(clave.shadow.camera, { left: -1.8, right: 1.8, top: 1.8, bottom: -1.8, near: 1, far: 20 });
const contra = new THREE.DirectionalLight(0xffd9a8, 1.4);
contra.position.set(4, 3.4, -5);
const relleno = new THREE.DirectionalLight(0xdfe8ff, 0.6);
relleno.position.set(5, 2.5, 6);
scene.add(clave, contra, relleno);

new HDRLoader(gestor).load('assets/tex/belfast_sunset_puresky_2k.hdr', hdr => {
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr;
  scene.environmentRotation.y = Number(params.get('env') ?? 1.2);
  scene.environmentIntensity = Number(params.get('amb') ?? 0.85);
});

/* ── La mascota: modelada en Blender (modelos/csic-mascota.py), texturas horneadas ── */
const MASCOTA = { x: -0.6, z: 0.3, giro: -0.3, escala: 1.0 };   // de cara a la cámara, algo vuelta hacia el texto
const mascota = { raiz: null, cabeza: null, cejas: [], cejasBase: [], giro: 0, cabeceo: 0 };
function matMascota(grupo) {
  const o = { flipY: false };
  const orm = tex(`mascota-csic/${grupo}_orm.jpg`, o);
  return new THREE.MeshStandardMaterial({
    map: tex(`mascota-csic/${grupo}_color.jpg`, { ...o, srgb: true }),
    normalMap: tex(`mascota-csic/${grupo}_normal.jpg`, o),
    aoMap: orm, aoMapIntensity: 0.8, roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1
  });
}
// los extractos: sobre el fondo oscuro de la página la transmisión pura se vería negra; un poco de luz propia los hace
// leerse como líquido atravesado por la luz del laboratorio
const liquido = col => new THREE.MeshPhysicalMaterial({ color: col, emissive: col, emissiveIntensity: 0.22, roughness: 0.04, transmission: 0.35, thickness: 0.03, ior: 1.36, envMapIntensity: 1.4 });
const matsMascota = {
  porcelana: matMascota('porcelana'), metal: matMascota('metal'), guantes: matMascota('guantes'), piezas: matMascota('piezas'),
  vidrio: new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.02, metalness: 0, transparent: true, opacity: 0.22, clearcoat: 1, envMapIntensity: 2, depthWrite: false }),
  liquido_verde: liquido(0x3f8a24), liquido_ambar: liquido(0xe0801a), liquido_vino: liquido(0x7a1030),
  lente: new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.06, metalness: 0, transmission: 1, thickness: 0.02, ior: 1.5,
    attenuationColor: new THREE.Color(0xf4b450), attenuationDistance: 0.05, envMapIntensity: 1.6 })
};
function degradado(paradas) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  paradas.forEach(([p, col]) => g.addColorStop(p, col));
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const matFondoOjo = new THREE.MeshBasicMaterial({ map: degradado([[0, '#ffe2a8'], [0.4, '#e0a040'], [0.78, '#8a5a12'], [1, '#2a1804']]) });
const matPupila = new THREE.MeshBasicMaterial({ map: degradado([[0, 'rgba(255,250,236,1)'], [0.3, 'rgba(255,226,170,.8)'], [0.7, 'rgba(224,160,64,.25)'], [1, 'rgba(224,160,64,0)']]),
  transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
const pupilas = [];
new GLTFLoader(gestor).load('assets/mascota-csic/mascota-csic.glb', gltf => {
  const raiz = gltf.scene;
  raiz.traverse(o => {
    if (!o.isMesh) return;
    const nombre = o.material.name.split('.')[0];
    o.material = matsMascota[nombre] ?? o.material;
    o.castShadow = !['vidrio', 'lente', 'lampara'].includes(nombre);
    o.receiveShadow = nombre !== 'vidrio';
    if (nombre === 'vidrio') o.renderOrder = 1;
  });
  raiz.position.set(MASCOTA.x, 0, MASCOTA.z);
  raiz.rotation.y = MASCOTA.giro;
  if (PROGRESO < 1) {
    const s = silueta(raiz, matSilueta(AMBAR, 0.17));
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
    const fondo = new THREE.Mesh(new THREE.CircleGeometry(0.031, 40).rotateX(-Math.PI / 2), matFondoOjo);
    fondo.position.y = 0.004;
    const pupila = new THREE.Mesh(new THREE.CircleGeometry(0.02, 32).rotateX(-Math.PI / 2), matPupila);
    pupila.position.y = 0.009;
    lampara.add(fondo, pupila); pupilas.push(pupila);
  }
  const brillo = new THREE.PointLight(AMBAR, 0.25, 0.9, 2);       // la luz de los ojos calienta un poco la porcelana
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
  for (const m of [matVidrio, matCantoVidrio, matDisolvente, matAzulejo, matsMascota.vidrio, matsMascota.lente]) m.envMap = env;
}

/* ── Cámara: todo el trozo de poyata dentro del encuadre ── */
const MIRA = new THREE.Vector3(-0.05, 0.4, 0.1);
const DIR = new THREE.Vector3(-3.6, 2.6, 6.0).normalize();
const esquinas = [];
for (const x of [X0, X1]) for (const z of [Z0, Z1]) for (const y of [FONDO, 0.05]) esquinas.push(new THREE.Vector3(x, y, z));
esquinas.push(new THREE.Vector3(CUBETA.x, CUBETA.alto + 0.05, CUBETA.z), new THREE.Vector3(MASCOTA.x, 1.3 * MASCOTA.escala, MASCOTA.z));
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

// cada cierto tiempo mira la placa que lleva en la mano, como quien comprueba cómo ha corrido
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
  // la placa va en la mano izquierda (+x de la mascota)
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
if (params.has('depura')) window.__pigmento = { scene, camera, renderer, mascota, mirarPlaca };

gestor.onLoad = () => {
  if (listo) return;
  listo = true;
  encuadrar();
  renderer.compile(scene, camera);
  canvas.classList.add('listo');
  arrancar();
};
