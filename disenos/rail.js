// RAIL: un tramo de vía real, visto entero desde fuera, con su mascota en el frente de obra.
// Geometría a escala (metros), materiales escaneados (Poly Haven, CC0) y la mascota modelada en Blender.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { crearVoz, leerEstado, tamano, matSilueta, silueta } from './vivo.js';

const canvas = document.getElementById('pieza');
const params = new URLSearchParams(location.search);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');
const voz = canvas.closest('.proyecto') ? crearVoz({ id: 'rail', canvas }) : null;   // en inicio.html la mascota cuenta cómo va RAIL
// Progreso (estado.json): RAIL está entera, así que la vía está tendida de punta a punta y la mascota a tamaño completo.
// Por debajo de 1, la vía se queda a medias y la mascota crece dentro de su silueta.
const PROGRESO = params.has('progreso') ? Number(params.get('progreso')) : ((await leerEstado('rail'))?.progreso ?? 1);
const ENTERA = PROGRESO >= 1;

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = Number(params.get('exp') ?? 0.9);
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 80);
const pieza = new THREE.Group();            // todo el tramo gira un poco con el puntero
scene.add(pieza);

/* ── Medidas ─────────────────────────────────────────── */
const ANCHO_VIA = 1.668;                    // ancho ibérico
const PASO = 0.6;                           // separación entre traviesas
const X0 = -1.95, X1 = 1.25;                  // el tramo, a lo largo de la vía
const Z0 = -1.8, Z1 = 1.88;                 // y a lo ancho
const Z_VIA = -0.4;                         // eje de la vía
const FONDO = -0.62;                        // hasta dónde baja el corte del terreno
const Y_SUELO = -0.04;                      // nivel donde pisa la mascota
const MASCOTA = { x: -1.05, z: 1.3, giro: 0.4, escala: 1.3 };

/* ── Texturas ────────────────────────────────────────── */
const gestor = new THREE.LoadingManager();
const cargador = new THREE.TextureLoader(gestor);
const ANISO = renderer.capabilities.getMaxAnisotropy();
function tex(ruta, { srgb = false, rep = [1, 1], giro = 0, flipY = true } = {}) {
  const t = cargador.load('assets/' + ruta);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(rep[0], rep[1]);
  t.rotation = giro;
  t.anisotropy = ANISO;
  t.flipY = flipY;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function material(base, res, opt = {}, extra = {}) {
  const arm = tex(`tex/${base}_arm_${res}.jpg`, opt);
  return new THREE.MeshStandardMaterial({
    map: tex(`tex/${base}_diff_${res}.jpg`, { ...opt, srgb: true }),
    normalMap: tex(`tex/${base}_nor_gl_${res}.jpg`, opt),
    aoMap: arm, roughnessMap: arm, roughness: 1, metalness: 0,
    ...extra
  });
}

/* ── Balasto: relieve real de las piedras, y el terreno cortado a los lados ── */
const NX = 400, NZ = 460;
const balastoGeo = new THREE.PlaneGeometry(X1 - X0, Z1 - Z0, NX, NZ).rotateX(-Math.PI / 2);
balastoGeo.translate((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
const matBalasto = material('gray_rocks', '2k', { rep: [X1 - X0, Z1 - Z0] }, { color: 0xb4b1ab });
const balasto = new THREE.Mesh(balastoGeo, matBalasto);
balasto.receiveShadow = true;
pieza.add(balasto);

// Zonas donde algo pesado asienta las piedras: los pies de la mascota y la base de la palanca.
const asientos = [];
function relieve(img) {
  const N = 1024, lienzo = document.createElement('canvas'); lienzo.width = lienzo.height = N;
  const ctx = lienzo.getContext('2d', { willReadFrequently: true }); ctx.drawImage(img, 0, 0, N, N);
  const px = ctx.getImageData(0, 0, N, N).data;
  const alto = (u, v) => {                                    // muestreo bilineal, con repetición
    const fx = ((u % 1) + 1) % 1 * N, fy = ((v % 1) + 1) % 1 * N;
    const x0 = Math.floor(fx) % N, y0 = Math.floor(fy) % N, x1 = (x0 + 1) % N, y1 = (y0 + 1) % N, tx = fx - Math.floor(fx), ty = fy - Math.floor(fy);
    const p = (x, y) => px[(y * N + x) * 4] / 255;
    return (p(x0, y0) * (1 - tx) + p(x1, y0) * tx) * (1 - ty) + (p(x0, y1) * (1 - tx) + p(x1, y1) * tx) * ty;
  };
  const pos = balastoGeo.attributes.position, uv = balastoGeo.attributes.uv;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i);
    let y = -0.03 + (alto(uv.getX(i) * (X1 - X0), 1 - uv.getY(i) * (Z1 - Z0)) - 0.5) * 0.085;
    for (const a of asientos) {
      const dx = Math.max(0, Math.abs(x - a.x) - a.w / 2), dz = Math.max(0, Math.abs(z - a.z) - a.d / 2);
      const k = 1 - Math.min(1, Math.hypot(dx, dz) / 0.05);
      if (k > 0) y = Math.min(y, y + (a.y - y) * k * k * (3 - 2 * k));
    }
    pos.setY(i, y);
  }
  balastoGeo.computeVertexNormals();
  pos.needsUpdate = true;
  faldon();
}

// El corte del terreno: baja desde el borde del balasto y se pierde en el negro de la página.
function faldon() {
  const pos = balastoGeo.attributes.position, fila = NX + 1;
  const borde = [];
  for (let i = 0; i <= NX; i++) borde.push(NZ * fila + i);                 // frente (z = Z1)
  for (let j = NZ - 1; j >= 0; j--) borde.push(j * fila + NX);             // lado derecho (x = X1)
  for (let i = NX - 1; i >= 0; i--) borde.push(i);                         // fondo
  for (let j = 1; j <= NZ; j++) borde.push(j * fila);                      // lado izquierdo
  const CAPAS = [[0, 1], [-0.14, 0.8], [-0.3, 0.36], [-0.46, 0.09], [FONDO, 0]];   // [profundidad bajo el borde, luz]
  const P = [], U = [], C = [], I = [];
  let s = 0;
  borde.forEach((idx, k) => {
    const x = pos.getX(idx), y = pos.getY(idx), z = pos.getZ(idx);
    if (k) { const a = borde[k - 1]; s += Math.hypot(x - pos.getX(a), z - pos.getZ(a)); }
    CAPAS.forEach(([d, luz], c) => {
      const yy = c === 0 ? y : d;
      P.push(x, yy, z); U.push(s, yy); C.push(luz, luz, luz);
    });
  });
  const n = CAPAS.length;
  for (let k = 0; k < borde.length - 1; k++) for (let c = 0; c < n - 1; c++) {
    const a = k * n + c, b = (k + 1) * n + c;
    I.push(a, a + 1, b, b, a + 1, b + 1);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3));
  g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  g.setAttribute('color', new THREE.Float32BufferAttribute(C, 3));
  g.setIndex(I); g.computeVertexNormals();
  const corte = new THREE.Mesh(g, matCorteTerreno);
  pieza.add(corte);
}
const matCorteTerreno = material('gray_rocks', '2k', { rep: [1, 1] }, { color: 0x9a938a, vertexColors: true, side: THREE.DoubleSide });
const imgRelieve = new Image();
gestor.itemStart('relieve');
imgRelieve.onload = () => gestor.itemEnd('relieve');      // el relieve se aplica al final, cuando ya se sabe dónde pisa la mascota
imgRelieve.src = 'assets/tex/gray_rocks_disp_2k.jpg';

/* ── Traviesas ───────────────────────────────────────── */
const azar = (() => { let s = 7; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
const xTraviesas = []; for (let x = -1.5; x <= 0.91; x += PASO) xTraviesas.push(x);
const matTraviesa = material('rough_wood', '1k', { rep: [0.24, 1.3] }, { color: 0x8d7d70, normalScale: new THREE.Vector2(1.7, 1.7) });
const traviesas = new THREE.InstancedMesh(new RoundedBoxGeometry(0.24, 0.16, 2.6, 2, 0.012), matTraviesa, xTraviesas.length);
traviesas.castShadow = traviesas.receiveShadow = true;
const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P3 = new THREE.Vector3(), S1 = new THREE.Vector3(1, 1, 1), C = new THREE.Color();
xTraviesas.forEach((x, i) => {
  const suelta = !ENTERA && x < -1.2;                                   // en obra, la última aún sin alinear
  E.set(0, (azar() - .5) * 0.014 + (suelta ? 0.05 : 0) + (azar() > .5 ? Math.PI : 0), 0);
  M.compose(P3.set(x + (azar() - .5) * 0.02, -0.08 + (azar() - .5) * 0.006, Z_VIA + (azar() - .5) * 0.03 + (suelta ? 0.07 : 0)), Q.setFromEuler(E), S1);
  traviesas.setMatrixAt(i, M);
  const v = 0.78 + azar() * 0.32;
  traviesas.setColorAt(i, C.setRGB(v, v * (0.94 + azar() * 0.08), v * (0.88 + azar() * 0.1)));
});
pieza.add(traviesas);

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
const matRodadura = new THREE.MeshStandardMaterial({ color: 0xb4b9be, metalness: 1, roughness: 0.3 });
const matSeccion = new THREE.MeshStandardMaterial({ color: 0x9aa0a6, metalness: 1, roughness: 0.42 });      // el acero limpio donde se cortó
function carril(largo) {
  const g = new THREE.Group();
  const cuerpo = new THREE.Mesh(new THREE.ExtrudeGeometry(perfilCarril(), { depth: largo, bevelEnabled: false, curveSegments: 1 }), [matSeccion, matOxido]);
  cuerpo.castShadow = cuerpo.receiveShadow = true;
  const banda = new THREE.Mesh(new THREE.BoxGeometry(0.046, 0.0016, largo), matRodadura);
  banda.position.set(0, 0.1594, largo / 2);
  g.add(cuerpo, banda);
  g.rotation.y = Math.PI / 2;                 // el carril corre a lo largo de X
  return g;
}
const Y_CARRIL = 0.012;
// [z, desde dónde llega]: en obra, los carriles se cortan donde va el tendido; entera, corren todo el tramo
const tendido = x => ENTERA ? X0 : Math.max(X0, X1 - (X1 - x) * PROGRESO / 0.62);
const carriles = [[Z_VIA - (ANCHO_VIA / 2 + 0.036), tendido(-0.62)], [Z_VIA + (ANCHO_VIA / 2 + 0.036), tendido(-0.03)]];
carriles.forEach(([z, xFin]) => {
  const c = carril(X1 - xFin);
  c.position.set(xFin, Y_CARRIL, z);
  pieza.add(c);
});

/* ── Placas de asiento y tirafondos ──────────────────── */
const matHerraje = material('rust_coarse_01', '1k', { rep: [1, 1] }, { color: 0x6d625a, roughness: 0.85 });
const placas = new THREE.InstancedMesh(new THREE.BoxGeometry(0.16, 0.012, 0.2), matHerraje, xTraviesas.length * 2);
const tirafondos = new THREE.InstancedMesh(new THREE.CylinderGeometry(0.016, 0.019, 0.03, 6), matHerraje, xTraviesas.length * 8);
placas.castShadow = placas.receiveShadow = tirafondos.castShadow = true;
let ip = 0, ib = 0;
xTraviesas.forEach(x => carriles.forEach(([z, xFin]) => {
  if (x < xFin) return;
  M.makeTranslation(x, 0.006, z); placas.setMatrixAt(ip++, M);
  for (const dx of [-0.05, 0.05]) for (const dz of [-0.083, 0.083]) {
    E.set(0, azar() * 3, 0);
    M.compose(P3.set(x + dx, 0.026, z + dz), Q.setFromEuler(E), S1); tirafondos.setMatrixAt(ib++, M);
  }
}));
placas.count = ip; tirafondos.count = ib;
pieza.add(placas, tirafondos);

/* ── Luz ─────────────────────────────────────────────── */
const clave = new THREE.DirectionalLight(0xffeedd, 3.6);
clave.position.set(-3.2, 4.6, 6.2);
clave.castShadow = true;
clave.shadow.mapSize.set(2048, 2048);
clave.shadow.bias = -0.0005; clave.shadow.normalBias = 0.012;
Object.assign(clave.shadow.camera, { left: -3.6, right: 3.6, top: 3.6, bottom: -3.6, near: 1, far: 20 });
const contra = new THREE.DirectionalLight(0x9db8ff, 1.5);
contra.position.set(4, 3.2, -5);
const relleno = new THREE.DirectionalLight(0xdfe8ff, 0.9);
relleno.position.set(5, 2.5, 6);
scene.add(clave, contra, relleno);

new HDRLoader(gestor).load('assets/tex/belfast_sunset_puresky_2k.hdr', hdr => {
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr;
  scene.environmentRotation.y = 2.2;
  scene.environmentIntensity = Number(params.get('amb') ?? 0.8);
});

/* ── La mascota ──────────────────────────────────────── */
const mascota = { raiz: null, cabeza: null, casco: null, cejas: [], lamparas: null, mixer: null, tiron: null, giro: 0, cabeceo: 0 };
function matMascota(grupo, extra = {}) {
  const o = { flipY: false };
  const orm = tex(`mascota-rail/${grupo}_orm.jpg`, o);
  return new THREE.MeshStandardMaterial({
    map: tex(`mascota-rail/${grupo}_color.jpg`, { ...o, srgb: true }),
    normalMap: tex(`mascota-rail/${grupo}_normal.jpg`, o),
    aoMap: orm, aoMapIntensity: 0.75, roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1, ...extra
  });
}
const matsMascota = {
  cuerpo: matMascota('cuerpo'), herrajes: matMascota('herrajes'), madera: matMascota('madera'), pintura: matMascota('pintura'),
  lente: new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.07, metalness: 0, transmission: 1, thickness: 0.03, ior: 1.5,
    attenuationColor: new THREE.Color(0x9bd47a), attenuationDistance: 0.07, envMapIntensity: 1.8 })
};
// Ojos: dentro de cada lente hay un fondo iluminado y, por delante, un punto de luz que se mueve con la mirada.
function degradado(paradas) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  paradas.forEach(([p, col]) => g.addColorStop(p, col));
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const matFondoOjo = new THREE.MeshBasicMaterial({ map: degradado([[0, '#a9dc86'], [0.45, '#6aa94b'], [0.8, '#2c5a20'], [1, '#0b1f08']]) });
const matPupila = new THREE.MeshBasicMaterial({ map: degradado([[0, 'rgba(248,255,236,1)'], [0.3, 'rgba(205,240,170,.8)'], [0.7, 'rgba(147,197,114,.25)'], [1, 'rgba(147,197,114,0)']]),
  transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
const pupilas = [];
new GLTFLoader(gestor).load('assets/mascota-rail/mascota-rail.glb', gltf => {
  const raiz = gltf.scene;
  raiz.traverse(o => {
    if (!o.isMesh) return;
    o.material = matsMascota[o.material.name.split('.')[0]] ?? o.material;
    o.castShadow = o.receiveShadow = !o.name.startsWith('lente');
  });
  raiz.position.set(MASCOTA.x, Y_SUELO, MASCOTA.z);
  raiz.rotation.y = MASCOTA.giro;
  if (!ENTERA) {                                                // la silueta de cómo será terminada
    const s = silueta(raiz, matSilueta(0x93C572, 0.38));
    s.scale.setScalar(MASCOTA.escala);
    pieza.add(s);
    mascota.silueta = s.getObjectByName('casco');
  }
  mascota.escala = MASCOTA.escala * tamano(PROGRESO);
  raiz.scale.setScalar(mascota.escala);
  pieza.add(raiz);
  mascota.raiz = raiz;
  mascota.cabeza = raiz.getObjectByName('cabeza');
  mascota.casco = raiz.getObjectByName('casco');
  mascota.cejas = [raiz.getObjectByName('ceja_L'), raiz.getObjectByName('ceja_R')];
  for (const lado of ['L', 'R']) {
    const lampara = raiz.getObjectByName('lampara_' + lado);
    lampara.material = new THREE.MeshBasicMaterial({ visible: false });
    const fondo = new THREE.Mesh(new THREE.CircleGeometry(0.044, 40).rotateX(-Math.PI / 2), matFondoOjo);
    fondo.position.y = -0.003;
    const pupila = new THREE.Mesh(new THREE.CircleGeometry(0.03, 32).rotateX(-Math.PI / 2), matPupila);
    pupila.position.y = 0.012;
    lampara.add(fondo, pupila); pupilas.push(pupila);
  }
  mascota.cascoBase = mascota.casco.quaternion.clone();
  mascota.cejasBase = mascota.cejas.map(c => c.quaternion.clone());
  // la luz verde de los ojos tiñe un poco lo que tiene cerca
  const brillo = new THREE.PointLight(0x93C572, 0.25, 0.9, 2);
  brillo.position.set(0, 0.13, 0.24);
  mascota.cabeza.add(brillo);
  mascota.brillo = brillo;
  if (gltf.animations.length) {
    // Blender exporta un clip por pieza (palanca, brazo, antebrazo y mano): se juntan en uno
    const clip = new THREE.AnimationClip('tiron', -1, gltf.animations.flatMap(a => a.tracks));
    mascota.mixer = new THREE.AnimationMixer(raiz);
    mascota.tiron = mascota.mixer.clipAction(clip);
    mascota.tiron.setLoop(THREE.LoopOnce, 1);
  }
  // las piedras se asientan bajo los pies y bajo la base de la palanca
  raiz.updateMatrixWorld(true);
  for (const [nombre, w, d] of [['pie_L', 0.34, 0.42], ['pie_R', 0.34, 0.42], ['palanca_base', 0.46, 0.34]]) {
    const p = raiz.getObjectByName(nombre).getWorldPosition(new THREE.Vector3());
    asientos.push({ x: p.x, z: p.z, w, d, y: Y_SUELO + 0.004 });
  }
});

function tirar() {
  if (!mascota.tiron || mascota.tiron.isRunning()) return;
  mascota.tiron.reset().play();
}

/* ── Cámara: la pieza entera, siempre dentro del encuadre ── */
const MIRA = new THREE.Vector3(-0.3, 0.45, 0.1);
const DIR = new THREE.Vector3(4.0, 2.35, 6.6).normalize();
const esquinas = [];
for (const x of [X0, X1]) for (const z of [Z0, Z1]) for (const y of [-0.4, 0.2]) esquinas.push(new THREE.Vector3(x, y, z));
esquinas.push(new THREE.Vector3(MASCOTA.x, 1.72, MASCOTA.z), new THREE.Vector3(MASCOTA.x - 0.62, 1.55, MASCOTA.z));
const v = new THREE.Vector3();
function encuadrar() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  let lo = 4, hi = 40;
  for (let i = 0; i < 22; i++) {                                // la distancia mínima a la que cabe todo
    const d = (lo + hi) / 2;
    camera.position.copy(MIRA).addScaledVector(DIR, d);
    camera.lookAt(MIRA); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    const cabe = esquinas.every(e => { v.copy(e).project(camera); return Math.abs(v.x) < 0.93 && v.y < 0.9 && v.y > -0.97; });
    if (cabe) hi = d; else lo = d;
  }
  camera.position.copy(MIRA).addScaledVector(DIR, hi);
  if (params.has('mira')) {                                     // ?mira=x,y,z,distancia: para revisar un detalle de cerca
    const [x, y, z, d] = params.get('mira').split(',').map(Number);
    camera.position.set(x, y, z).addScaledVector(DIR, d); camera.lookAt(x, y, z);
  } else camera.lookAt(MIRA);
  camera.updateProjectionMatrix();
}
new ResizeObserver(encuadrar).observe(canvas);

/* ── Vida: mira al puntero, parpadea, y tira de la palanca si se le toca ── */
const puntero = { x: 0, y: 0, dentro: false, px: 0, py: 0 };
addEventListener('pointermove', e => {
  const r = canvas.getBoundingClientRect();
  puntero.px = e.clientX; puntero.py = e.clientY;
  puntero.x = ((e.clientX - r.left) / r.width) * 2 - 1;
  puntero.y = -((e.clientY - r.top) / r.height) * 2 + 1;
  puntero.dentro = true;
});
const rayo = new THREE.Raycaster();
function sobreMascota(e) {
  if (!mascota.raiz) return false;
  const r = canvas.getBoundingClientRect();
  rayo.setFromCamera(new THREE.Vector2(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1), camera);
  return rayo.intersectObject(mascota.raiz, true).length > 0;
}
canvas.addEventListener('pointermove', e => { canvas.style.cursor = sobreMascota(e) ? 'pointer' : ''; });
canvas.addEventListener('click', e => { if (sobreMascota(e)) { tirar(); voz?.decir(); } });

if (params.has('depura')) window.__rail = { mascota, scene, camera, renderer };
let antesT = 0, tiempo = 0;
const cab = new THREE.Vector3();
let parpadeo = 2.5, giroPieza = 0, habla = 0, obra = 14;
function vida(dt, t) {
  if (!mascota.raiz) return;
  // respira: el pecho sube y baja muy poco
  mascota.raiz.scale.y = mascota.escala * (1 + Math.sin(t * 1.5) * 0.004);
  // cada cierto tiempo vuelve a la palanca, sin que nadie se lo pida
  if (voz && !reducido) { obra -= dt; if (obra < 0) { tirar(); obra = 16 + Math.random() * 8; } }
  mascota.mixer?.update(dt);
  // hacia dónde mirar: la posición del puntero respecto a su cabeza, en pantalla
  let yaw = 0, pitch = 0, mx = 0, my = 0;
  if (puntero.dentro && !reducido) {
    mascota.cabeza.getWorldPosition(cab).project(camera);
    yaw = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.55, -0.6, 0.6);
    pitch = THREE.MathUtils.clamp((cab.y - puntero.y) * 0.22, -0.14, 0.2);
    mx = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.03, -0.013, 0.013);      // los ojos llegan antes que la cabeza
    my = THREE.MathUtils.clamp((puntero.y - cab.y) * 0.03, -0.009, 0.009);
  }
  const ko = 1 - Math.exp(-dt * 12);
  for (const p of pupilas) { p.position.x += (mx - p.position.x) * ko; p.position.z += (-my - p.position.z) * ko; }
  const k = 1 - Math.exp(-dt * 5);
  const antes = mascota.giro;
  mascota.giro += (yaw - mascota.giro) * k; mascota.cabeceo += (pitch - mascota.cabeceo) * k;
  // al hablar asiente un poco con cada golpe de voz
  const asiente = reducido ? 0 : habla * Math.max(0, Math.sin(t * 8.5)) * 0.045;
  mascota.cabeza.rotation.set(mascota.cabeceo + asiente, mascota.giro, 0, 'YXZ');
  // el casco llega un instante después que la cabeza
  const inercia = THREE.MathUtils.clamp((mascota.giro - antes) / Math.max(dt, 1e-3) * 0.02, -0.08, 0.08);
  E.set(0, -inercia, inercia * 0.6);
  mascota.casco.quaternion.copy(mascota.cascoBase).multiply(Q.setFromEuler(E));
  // cejas: se levantan mientras tira de la palanca
  const esfuerzo = mascota.tiron?.isRunning() ? Math.sin(Math.PI * mascota.tiron.time / mascota.tiron.getClip().duration) : 0;
  const cejas = Math.max(esfuerzo, habla * 0.45);           // también las levanta un poco al hablar
  mascota.cejas.forEach((c, i) => { E.set(0, 0, (i ? 1 : -1) * cejas * 0.16); c.quaternion.copy(mascota.cejasBase[i]).multiply(Q.setFromEuler(E)); });
  // parpadeo de las lámparas
  parpadeo -= dt;
  let luz = 2 + Math.sin(t * 1.7) * 0.15 + esfuerzo * 1.5 + habla * (0.35 + 0.35 * Math.sin(t * 17));   // los ojos laten mientras habla
  if (parpadeo < 0.13) luz *= 0.08;
  if (parpadeo < 0) parpadeo = 2.8 + Math.random() * 3.5;
  matFondoOjo.color.setScalar(luz * 0.55); matPupila.color.setScalar(luz * 0.6);
  mascota.brillo.intensity = luz * 0.1;
}

let visible = false, listo = false, saludo = false, cuanto = 0;
function saludar() { if (cuanto > 0.6 && !saludo && listo && !reducido) { saludo = true; setTimeout(tirar, 900); } }
function cuadro() {
  if (!visible || document.hidden) return;
  const ahora = performance.now(), dt = Math.min((ahora - antesT) / 1000, 0.05);
  antesT = ahora; tiempo += dt;
  vida(dt, tiempo);
  const objetivo = puntero.dentro && !reducido ? puntero.x * 0.07 : 0;
  giroPieza += (objetivo - giroPieza) * (1 - Math.exp(-dt * 2.5));
  pieza.rotation.y = giroPieza;
  renderer.render(scene, camera);
  if (voz && mascota.casco) {                                   // el bocadillo sale de encima del casco
    (mascota.silueta ?? mascota.casco).getWorldPosition(cab); cab.y += 0.2 * MASCOTA.escala; cab.project(camera);
    habla = voz.cuadro(dt, (cab.x + 1) / 2 * canvas.clientWidth, (1 - cab.y) / 2 * canvas.clientHeight);
  }
  requestAnimationFrame(cuadro);
}
function arrancar() { if (listo && visible && !document.hidden) { antesT = performance.now(); requestAnimationFrame(cuadro); } }
new IntersectionObserver(([e]) => {
  const antes = visible; visible = e.isIntersecting;
  if (visible && !antes) arrancar();
  cuanto = e.intersectionRatio; saludar();
}, { threshold: [0, 0.6] }).observe(canvas);
document.addEventListener('visibilitychange', arrancar);

gestor.onLoad = () => {
  if (listo) return;
  listo = true;
  relieve(imgRelieve);
  encuadrar();
  renderer.compile(scene, camera);
  canvas.classList.add('listo');
  if (params.has('tiron')) { mascota.tiron.reset().play(); mascota.tiron.paused = true; mascota.tiron.time = Number(params.get('tiron')) * mascota.tiron.getClip().duration; }
  arrancar(); saludar();
};
