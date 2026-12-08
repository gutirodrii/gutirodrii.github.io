// Las apps en Rust: un trozo de mesa de fresadora, de aluminio con sus ranuras en T. Cada app tiene su mascota y,
// detrás, una mordaza con un bloque a medio planear: la parte ya fresada, brillante y con las marcas de la fresa, es
// cuánto lleva hecha la app; el resto sigue en bruto, un escalón más alto. Las mascotas hablan por turnos.
// Medidas en metros, a la escala de las mascotas (todas comparten base: modelos/rust_base.py).
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { crearVoz, crearTurno, leerEstado, tamano, matSilueta, silueta } from './vivo.js';

const canvas = document.getElementById('aluminio');
const params = new URLSearchParams(location.search);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');
const FONDO_PAGINA = getComputedStyle(document.body).backgroundColor;
const BLANCO = 0xE6EEF5;

// Las apps, de izquierda a derecha. 'mira': adónde baja la vista cada cierto tiempo (giro y cabeceo de la cabeza).
const APPS = [
  { id: 'gutishell', mira: [0, 0.42] },        // el cursor de su pecho, como quien espera a que acabe un comando
  { id: 'gutifinder', mira: [0.6, 0.3] }       // la maqueta del árbol de carpetas que lleva en la mano izquierda
];
const forzado = params.has('progreso') ? Number(params.get('progreso')) : null;
const enSeccion = !!canvas.closest('.proyecto');
const turno = crearTurno();
for (const a of APPS) {
  a.voz = enSeccion ? crearVoz({ id: a.id, canvas, turno }) : null;
  a.progreso = THREE.MathUtils.clamp(forzado ?? (await leerEstado(a.id))?.progreso ?? 1, 0, 1);
}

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
const PASO = 0.82;                                       // de una mascota a la siguiente
APPS.forEach((a, k) => { a.x = (k - (APPS.length - 1) / 2) * PASO - 0.12; });
const X0 = APPS[0].x - 0.6, X1 = APPS.at(-1).x + 0.82, Z0 = -0.62, Z1 = 0.8;   // el trozo de mesa
const FONDO = -0.26;
const ALTO_MESA = 0.06;                                  // de la cara de la mesa al fondo de las ranuras
const RANURAS = [-0.32, 0.06, 0.44], ANCHO_RANURA = 0.05;
const BLOQUE = { dx: 0.44, z: -0.12, largo: 0.3, ancho: 0.15, alto: 0.12, escalon: 0.02 };   // a la derecha de su mascota, en el hueco hasta la siguiente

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
const azar = (() => { let s = 3; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
function lienzo(w, h, pintar, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  pintar(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = ANISO; t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}
// marcas de fresa: arcos concéntricos que se solapan pasada a pasada
function marcasFresa(w, h, { radio, paso, base, contraste }) {
  return lienzo(w, h, (x) => {
    x.fillStyle = `rgb(${base},${base},${base})`; x.fillRect(0, 0, w, h);
    x.lineWidth = 1;
    for (let cx = -radio; cx < w + radio; cx += paso) for (let r = 4; r < radio; r += 3) {
      const v = base + (azar() - 0.5) * contraste;
      x.strokeStyle = `rgba(${v | 0},${v | 0},${v | 0},.55)`;
      x.beginPath(); x.arc(cx, h / 2 + radio * 0.6, r, Math.PI * 1.08, Math.PI * 1.92); x.stroke();
    }
  }, false);
}

/* ── La mesa de la fresadora: aluminio planeado, con ranuras en T ── */
const rugMesa = marcasFresa(1024, 512, { radio: 300, paso: 90, base: 120, contraste: 70 });
rugMesa.repeat.set(2, 2);
const matMesa = new THREE.MeshPhysicalMaterial({ color: 0x80868d, metalness: 0.9, roughness: 1, roughnessMap: rugMesa, bumpMap: rugMesa, bumpScale: 0.25,
  envMapIntensity: 0.45 });
const matRanura = new THREE.MeshStandardMaterial({ color: 0x2a2c2f, metalness: 0.7, roughness: 0.6 });
{
  // tiras de mesa entre ranuras
  const cortes = [Z0, ...RANURAS.flatMap(z => [z - ANCHO_RANURA / 2, z + ANCHO_RANURA / 2]), Z1];
  for (let i = 0; i < cortes.length; i += 2) {
    const z0 = cortes[i], z1 = cortes[i + 1];
    const m = new THREE.Mesh(new THREE.BoxGeometry(X1 - X0, ALTO_MESA, z1 - z0), matMesa);
    m.position.set((X0 + X1) / 2, -ALTO_MESA / 2, (z0 + z1) / 2);
    m.receiveShadow = m.castShadow = true;
    pieza.add(m);
  }
  for (const z of RANURAS) {
    const f = new THREE.Mesh(new THREE.BoxGeometry(X1 - X0, 0.004, ANCHO_RANURA), matRanura);
    f.position.set((X0 + X1) / 2, -ALTO_MESA + 0.002, z); f.receiveShadow = true;
    pieza.add(f);
  }
  // debajo, la fundición de la máquina, que se pierde en el negro de la página
  const matFundicion = new THREE.MeshStandardMaterial({ color: 0x3c4148, metalness: 0.5, roughness: 0.75, vertexColors: true, side: THREE.DoubleSide });
  matFundicion.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', 'gl_FragColor.rgb *= vColor.r;\n#include <dithering_fragment>'); };
  const CAPAS = [[-ALTO_MESA, 1], [-0.09, 0.7], [-0.14, 0.35], [-0.2, 0.1], [FONDO, 0]];
  const borde = [[X0, Z1], [X1, Z1], [X1, Z0], [X0, Z0], [X0, Z1]];
  const P = [], C = [], I = [];
  borde.forEach(([x, z]) => CAPAS.forEach(([y, luz]) => { P.push(x, y, z); C.push(luz, luz, luz); }));
  const n = CAPAS.length;
  for (let k = 0; k < borde.length - 1; k++) for (let c = 0; c < n - 1; c++) {
    const a = k * n + c, b = (k + 1) * n + c;
    I.push(a, b, a + 1, b, b + 1, a + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  g.setIndex(I); g.computeVertexNormals();
  pieza.add(new THREE.Mesh(g, matFundicion));
}

/* ── Las mordazas, una por app, con su bloque a medio planear ── */
const matCuerpoMordaza = new THREE.MeshPhysicalMaterial({ color: 0x4a5866, metalness: 0.35, roughness: 0.55, clearcoat: 0.4, clearcoatRoughness: 0.5 });
const matAcero = new THREE.MeshStandardMaterial({ color: 0xaeb3b8, metalness: 1, roughness: 0.32 });
const brutoMapa = lienzo(256, 256, (x, w, h) => {
  x.fillStyle = '#8d9196'; x.fillRect(0, 0, w, h);
  for (let k = 0; k < 2200; k++) { const v = 120 + azar() * 60; x.fillStyle = `rgba(${v | 0},${v | 0},${(v + 4) | 0},.5)`; x.fillRect(azar() * w, azar() * h, 2, 2); }
  x.strokeStyle = 'rgba(70,72,76,.35)';
  for (let i = 0; i < h; i += 5) { x.beginPath(); x.moveTo(0, i + azar() * 2); x.lineTo(w, i + azar() * 2); x.stroke(); }   // marcas de sierra
});
const matBruto = new THREE.MeshStandardMaterial({ map: brutoMapa, color: 0xb4b8bd, metalness: 0.25, roughness: 0.85, envMapIntensity: 0.6 });
const rugPlaneado = marcasFresa(512, 256, { radio: 120, paso: 26, base: 40, contraste: 50 });
const matPlaneado = new THREE.MeshPhysicalMaterial({ color: 0xf2f5f8, metalness: 1, roughness: 0.6, roughnessMap: rugPlaneado, bumpMap: rugPlaneado, bumpScale: 0.12, envMapIntensity: 1.8 });
const matViruta = new THREE.MeshStandardMaterial({ color: 0xdfe4e9, metalness: 1, roughness: 0.25, side: THREE.DoubleSide });
function mordaza(x, progreso) {
  const m = new THREE.Group();
  m.position.set(x, 0, BLOQUE.z);
  m.rotation.y = 0.04;
  pieza.add(m);
  const { largo: BL, ancho: BW, alto: BH, escalon: E } = BLOQUE;
  const L = BL + 0.16, W = BW + 0.12, MOR = 0.055;
  const caja = (w, h, d, x, y, z, mat, r = 0.005) => {
    const b = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 2, r), mat);
    b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; m.add(b); return b;
  };
  caja(L, 0.04, W, 0, 0.02, 0, matCuerpoMordaza);                                       // bancada
  for (const s of [-1, 1]) {
    caja(MOR, 0.1, W, s * (BL / 2 + MOR / 2), 0.09, 0, matCuerpoMordaza);              // mordazas
    caja(0.01, 0.05, W - 0.02, s * (BL / 2 + 0.005), 0.1, 0, matAcero, 0.002);          // sus placas
  }
  const husillo = new THREE.Mesh(new THREE.CylinderGeometry(0.011, 0.011, 0.12, 20).rotateZ(Math.PI / 2), matAcero);
  husillo.position.set(BL / 2 + MOR + 0.06, 0.08, 0); husillo.castShadow = true; m.add(husillo);
  const manivela = new THREE.Mesh(new THREE.BoxGeometry(0.014, 0.014, 0.13), matAcero);
  manivela.position.set(BL / 2 + MOR + 0.12, 0.08, 0); manivela.castShadow = true; m.add(manivela);
  // el bloque: la parte planeada, brillante y un escalón más baja; lo que falta, en bruto
  const y0 = 0.04, hecho = BL * Math.max(progreso, 0.02), xCorte = -BL / 2 + hecho;
  const base = new THREE.Mesh(new THREE.BoxGeometry(BL, BH - E, BW), [matBruto, matBruto, matPlaneado, matBruto, matBruto, matBruto]);
  base.position.set(0, y0 + (BH - E) / 2, 0); base.castShadow = base.receiveShadow = true; m.add(base);
  if (progreso < 1) {
    const resto = new THREE.Mesh(new THREE.BoxGeometry(BL - hecho, E, BW), matBruto);
    resto.position.set((xCorte + BL / 2) / 2, y0 + BH - E / 2, 0); resto.castShadow = resto.receiveShadow = true; m.add(resto);
  }
  for (let k = 0; k < 16; k++) {                                                        // virutas
    const v = new THREE.Mesh(new THREE.TorusGeometry(0.007 + azar() * 0.007, 0.0014, 4, 14, Math.PI * (1 + azar())), matViruta);
    v.position.set((azar() - 0.5) * 0.5, 0.004 + azar() * 0.004, 0.16 + azar() * 0.12);
    v.rotation.set(azar() * 3, azar() * 3, azar() * 3);
    v.castShadow = true; m.add(v);
  }
}
for (const a of APPS) mordaza(a.x + BLOQUE.dx, a.progreso);

/* ── Luz ─────────────────────────────────────────────── */
const clave = new THREE.DirectionalLight(0xfff0e0, 3.0);
clave.position.set(-3.4, 5.2, 5.6);
clave.castShadow = true;
clave.shadow.mapSize.set(2048, 2048);
clave.shadow.bias = -0.0004; clave.shadow.normalBias = 0.01;
Object.assign(clave.shadow.camera, { left: -2.6, right: 2.6, top: 2.6, bottom: -2.6, near: 1, far: 20 });
const contra = new THREE.DirectionalLight(0xc8d8f0, 1.4);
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

/* ── Las mascotas: modeladas en Blender (modelos/<app>-mascota.py sobre rust_base.py), texturas horneadas ── */
const Z_MASCOTA = 0.32, GIRO = -0.3, ESCALA = 1.0;      // de cara a la cámara, algo vueltas hacia el texto
const matLente = new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.05, metalness: 0, transmission: 1, thickness: 0.02, ior: 1.5,
  attenuationColor: new THREE.Color(0xc8d2dc), attenuationDistance: 0.08, envMapIntensity: 1.6 });
function degradado(paradas) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  paradas.forEach(([p, col]) => g.addColorStop(p, col));
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const texFondoOjo = degradado([[0, '#ffffff'], [0.4, '#e6eef5'], [0.78, '#8a97a6'], [1, '#1a1f26']]);
const texPupila = degradado([[0, 'rgba(255,255,255,1)'], [0.3, 'rgba(240,246,252,.8)'], [0.7, 'rgba(230,238,245,.25)'], [1, 'rgba(230,238,245,0)']]);
const matMascota = (carpeta, grupo) => {
  const o = { flipY: false };
  const orm = tex(`${carpeta}/${grupo}_orm.jpg`, o);
  return new THREE.MeshStandardMaterial({
    map: tex(`${carpeta}/${grupo}_color.jpg`, { ...o, srgb: true }), normalMap: tex(`${carpeta}/${grupo}_normal.jpg`, o),
    aoMap: orm, aoMapIntensity: 0.8, roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1
  });
};
const cargadorGLTF = new GLTFLoader(gestor);
for (const a of APPS) {
  const carpeta = 'mascota-' + a.id;
  const mats = { cabeza: matMascota(carpeta, 'cabeza'), cuerpo: matMascota(carpeta, 'cuerpo'), piernas: matMascota(carpeta, 'piernas'), lente: matLente };
  a.mascota = { raiz: null, cabeza: null, cejas: [], cejasBase: [], giro: 0, cabeceo: 0, pupilas: [],
    fondoOjo: new THREE.MeshBasicMaterial({ map: texFondoOjo }),
    pupila: new THREE.MeshBasicMaterial({ map: texPupila, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false }),
    consulta: { t: -1, dur: 3.2 }, proxima: 6 + APPS.indexOf(a) * 7, parpadeo: 2 + Math.random() * 2, habla: 0 };
  cargadorGLTF.load(`assets/${carpeta}/${carpeta}.glb`, gltf => {
    const raiz = gltf.scene, ma = a.mascota;
    raiz.traverse(o => {
      if (!o.isMesh) return;
      const nombre = o.material.name.split('.')[0];
      o.material = mats[nombre] ?? o.material;
      o.castShadow = !['lente', 'lampara', 'cursor'].includes(nombre);
      o.receiveShadow = true;
    });
    raiz.position.set(a.x, 0, Z_MASCOTA);
    raiz.rotation.y = GIRO;
    if (a.progreso < 1) {
      const s = silueta(raiz, matSilueta(BLANCO, 0.22, { capas: true }));
      s.scale.setScalar(ESCALA);
      pieza.add(s);
      ma.silueta = s.getObjectByName('cabeza');
    }
    ma.escala = ESCALA * tamano(a.progreso);
    raiz.scale.setScalar(ma.escala);
    pieza.add(raiz);
    ma.raiz = raiz;
    ma.cabeza = raiz.getObjectByName('cabeza');
    ma.cejas = [raiz.getObjectByName('ceja_L'), raiz.getObjectByName('ceja_R')];
    ma.cejasBase = ma.cejas.map(c => c.quaternion.clone());
    ma.cursor = raiz.getObjectByName('cursor')?.material;
    for (const lado of ['L', 'R']) {
      const lampara = raiz.getObjectByName('lampara_' + lado);
      lampara.material = new THREE.MeshBasicMaterial({ visible: false });
      const fondo = new THREE.Mesh(new THREE.CircleGeometry(0.0125, 40).rotateX(-Math.PI / 2), ma.fondoOjo);
      fondo.position.y = 0.0014;
      const pupila = new THREE.Mesh(new THREE.CircleGeometry(0.008, 32).rotateX(-Math.PI / 2), ma.pupila);
      pupila.position.y = 0.002;
      lampara.add(fondo, pupila); ma.pupilas.push(pupila);
    }
    ma.brillo = new THREE.PointLight(BLANCO, 0.25, 0.9, 2);       // la luz de los ojos aclara un poco el aluminio
    ma.brillo.position.set(0, 0.1, 0.25);
    ma.cabeza.add(ma.brillo);
  });
}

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
  matLente.envMap = env;
  scene.traverse(o => { if (o.isMesh) [].concat(o.material).forEach(m => { if (m.userData?.estudio) m.envMap = env; }); });
  matMesa.envMap = env;
}

/* ── Cámara: todo el trozo de mesa dentro del encuadre ── */
const MIRA = new THREE.Vector3((X0 + X1) / 2, 0.4, 0.1);
const DIR = new THREE.Vector3(-3.6, 2.6, 6.0).normalize();
const esquinas = [];
for (const x of [X0, X1]) for (const z of [Z0, Z1]) for (const y of [FONDO, 0.05]) esquinas.push(new THREE.Vector3(x, y, z));
for (const a of APPS) esquinas.push(new THREE.Vector3(a.x, 1.1 * ESCALA, Z_MASCOTA));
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
    const cabe = esquinas.every(e => { v.copy(e).project(camera); return Math.abs(v.x) < 0.95 && v.y < 0.8 && v.y > -0.97; });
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
function mascotaBajo(e) {
  const r = canvas.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2);
  rayo.setFromCamera(ndc, camera);
  return APPS.find(a => a.mascota.raiz && rayo.intersectObject(a.mascota.raiz, true).length > 0);
}
canvas.addEventListener('pointermove', e => { canvas.style.cursor = mascotaBajo(e) ? 'pointer' : ''; });
canvas.addEventListener('click', e => { const a = mascotaBajo(e); if (a) { a.voz?.decir(); mirar(a.mascota); } });

const Q = new THREE.Quaternion(), E = new THREE.Euler();
function mirar(ma) { if (!reducido && ma.consulta.t < 0) ma.consulta.t = 0; }
const suave = x => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const cab = new THREE.Vector3();
function vida(a, dt, t) {
  const ma = a.mascota;
  if (!ma.raiz) return;
  ma.raiz.scale.y = ma.escala * (1 + Math.sin(t * 1.4 + a.x) * 0.003);
  if (!reducido) { ma.proxima -= dt; if (ma.proxima < 0) { mirar(ma); ma.proxima = 14 + Math.random() * 8; } }
  let m = 0;
  if (ma.consulta.t >= 0) {
    ma.consulta.t += dt;
    const u = ma.consulta.t / ma.consulta.dur;
    m = suave(u / 0.2) * (1 - suave((u - 0.72) / 0.28));
    if (u >= 1) ma.consulta.t = -1;
  }
  let yaw = 0, pitch = 0, mx = 0, my = 0;
  if (puntero.dentro && !reducido) {
    ma.cabeza.getWorldPosition(cab).project(camera);
    yaw = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.55, -0.6, 0.6);
    pitch = THREE.MathUtils.clamp((cab.y - puntero.y) * 0.22, -0.14, 0.2);
    mx = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.03, -0.007, 0.007);
    my = THREE.MathUtils.clamp((puntero.y - cab.y) * 0.03, -0.005, 0.005);
  }
  const [yawM, pitchM] = a.mira;
  yaw += (yawM - yaw) * m; pitch += (pitchM - pitch) * m; mx += (0.007 * Math.sign(yawM) - mx) * m; my += (-0.006 - my) * m;
  const ko = 1 - Math.exp(-dt * 12);
  for (const p of ma.pupilas) { p.position.x += (mx - p.position.x) * ko; p.position.z += (-my - p.position.z) * ko; }
  const k = 1 - Math.exp(-dt * 5);
  ma.giro += (yaw - ma.giro) * k; ma.cabeceo += (pitch - ma.cabeceo) * k;
  const asiente = reducido ? 0 : ma.habla * Math.max(0, Math.sin(t * 8.5)) * 0.045;
  ma.cabeza.rotation.set(ma.cabeceo + asiente, ma.giro, 0, 'YXZ');
  const cejas = ma.habla * 0.45 - m * 0.3;
  ma.cejas.forEach((c, i) => { E.set(0, 0, (i ? 1 : -1) * cejas * 0.16); c.quaternion.copy(ma.cejasBase[i]).multiply(Q.setFromEuler(E)); });
  ma.parpadeo -= dt;
  let luz = 2 + Math.sin(t * 1.7 + a.x) * 0.15 + ma.habla * (0.35 + 0.35 * Math.sin(t * 17));
  if (ma.parpadeo < 0.13) luz *= 0.08;
  if (ma.parpadeo < 0) ma.parpadeo = 2.8 + Math.random() * 3.5;
  ma.fondoOjo.color.setScalar(luz * 0.5); ma.pupila.color.setScalar(luz * 0.55);
  if (ma.cursor) ma.cursor.emissiveIntensity = ma.habla > 0.05 || reducido || (t % 1.06) < 0.53 ? 5.5 : 0;   // parpadea como el de una terminal; fijo mientras habla
  ma.brillo.intensity = luz * 0.1;
}

let antesT = 0, giro = 0, tiempo = 0, visible = false, listo = false;
function cuadro() {
  if (!visible || document.hidden) return;
  const ahora = performance.now(), dt = Math.min((ahora - antesT) / 1000, 0.05); antesT = ahora; tiempo += dt;
  const objetivo = puntero.dentro && !reducido ? THREE.MathUtils.clamp(puntero.x, -1.4, 1.4) * 0.08 : 0;
  giro += (objetivo - giro) * (1 - Math.exp(-dt * 2.5));
  pieza.rotation.y = giro;
  for (const a of APPS) vida(a, dt, tiempo);
  renderer.render(scene, camera);
  for (const a of APPS) {
    const ma = a.mascota;
    if (!a.voz || !ma.cabeza) continue;
    (ma.silueta ?? ma.cabeza).getWorldPosition(cab); cab.y += 0.3 * ESCALA; cab.project(camera);
    ma.habla = a.voz.cuadro(dt, (cab.x + 1) / 2 * canvas.clientWidth, (1 - cab.y) / 2 * canvas.clientHeight);
  }
  requestAnimationFrame(cuadro);
}
function arrancar() { if (listo && visible && !document.hidden) { antesT = performance.now(); requestAnimationFrame(cuadro); } }
new IntersectionObserver(([e]) => { const a = visible; visible = e.isIntersecting; if (visible && !a) arrancar(); }).observe(canvas);
document.addEventListener('visibilitychange', arrancar);
if (params.has('depura')) window.__aluminio = { scene, camera, renderer, APPS, turno };

gestor.onLoad = () => {
  if (listo) return;
  listo = true;
  encuadrar();
  renderer.compile(scene, camera);
  canvas.classList.add('listo');
  arrancar();
};
