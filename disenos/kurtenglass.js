// Kurtenglass: un paquete de vidrio en su caballete, en un trozo de suelo de nave, visto entero desde fuera.
// Medidas en metros; texturas escaneadas (Poly Haven, CC0). El hueco de delante a la izquierda es para su mascota.
import * as THREE from 'three';
import { HDRLoader } from 'three/addons/loaders/HDRLoader.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { crearVoz, leerEstado, tamano, matSilueta, silueta } from './vivo.js';

const canvas = document.getElementById('vidrio');
const params = new URLSearchParams(location.search);
const reducido = matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('quieto');
const FONDO_PAGINA = getComputedStyle(document.body).backgroundColor;
const voz = canvas.closest('.proyecto') ? crearVoz({ id: 'kurtenglass', canvas }) : null;   // la mascota cuenta cómo va el ERP
// Cuánto le falta: de 0 (recién empezado) a 1 (versión estable en producción, solo mantenimiento). Sale de estado.json.
// La mascota mide según eso, el paquete tiene las hojas que ya hay, y lo que falta se ve como silueta.
const PROGRESO = params.has('progreso') ? Number(params.get('progreso')) : ((await leerEstado('kurtenglass'))?.progreso ?? 1);
const matFalta = matSilueta(0x86CDB0, 0.32);

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' });
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
renderer.setClearColor(new THREE.Color(FONDO_PAGINA), 1);   // opaco y del color de la página: el vidrio necesita algo detrás
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = Number(params.get('exp') ?? 0.95);
renderer.shadowMap.enabled = true;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(24, 1, 0.1, 80);
const pieza = new THREE.Group();
scene.add(pieza);

/* ── Medidas ─────────────────────────────────────────── */
const X0 = -2.1, X1 = 1.7, Z0 = -1.05, Z1 = 1.35;      // el trozo de suelo
const FONDO = -0.5;                                      // hasta dónde baja el corte
const LARGO = 2.5;                                       // caballete, a lo largo de X
const BASE_Z = 0.4, ALTO = 1.62;                         // pie de cada lado y altura de la cumbrera
const INCL = Math.atan2(BASE_Z - 0.07, ALTO - 0.16);     // inclinación de los apoyos respecto a la vertical
const HOJA = { ancho: 2.24, alto: 1.5, grueso: 0.008, hueco: 0.0011 };
const REPISA = 0.26;                                     // fondo de la repisa donde asienta el paquete

/* ── Texturas ────────────────────────────────────────── */
const gestor = new THREE.LoadingManager();
const cargador = new THREE.TextureLoader(gestor);
const ANISO = renderer.capabilities.getMaxAnisotropy();
function tex(ruta, { srgb = false, rep = [1, 1], giro = 0, flipY = true } = {}) {
  const t = cargador.load('assets/' + ruta);
  t.flipY = flipY;
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(rep[0], rep[1]);
  t.rotation = giro;
  t.anisotropy = ANISO;
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
function material(base, res, opt = {}, extra = {}, fundido = false) {
  const arm = tex(`tex/${base}_arm_${res}.jpg`, opt);
  const m = new THREE.MeshStandardMaterial({
    map: tex(`tex/${base}_diff_${res}.jpg`, { ...opt, srgb: true }),
    normalMap: tex(`tex/${base}_nor_gl_${res}.jpg`, opt),
    aoMap: arm, roughnessMap: arm, roughness: 1, metalness: 0,
    ...extra
  });
  // el color de vértice apaga también reflejos y brillos: el corte se funde de verdad con el negro
  if (fundido) m.onBeforeCompile = sh => { sh.fragmentShader = sh.fragmentShader.replace('#include <dithering_fragment>', 'gl_FragColor.rgb *= vColor.r;\n#include <dithering_fragment>'); };
  return m;
}

/* ── Suelo de nave: hormigón gastado, cortado como una muestra ── */
const matSuelo = material('concrete_floor_worn_001', '2k', { rep: [1.4, 0.9] }, { color: 0xb0a596 });
const suelo = new THREE.Mesh(new THREE.PlaneGeometry(X1 - X0, Z1 - Z0).rotateX(-Math.PI / 2), matSuelo);
suelo.position.set((X0 + X1) / 2, 0, (Z0 + Z1) / 2);
suelo.receiveShadow = true;
pieza.add(suelo);
// el corte: cuatro caras que bajan y se pierden en el negro de la página
{
  const CAPAS = [[0, 1], [-0.02, 0.85], [-0.12, 0.42], [-0.28, 0.1], [FONDO, 0]];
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
  pieza.add(new THREE.Mesh(g, material('concrete_floor_worn_001', '2k', { rep: [1, 1] }, { color: 0x77736c, vertexColors: true, side: THREE.DoubleSide }, true)));
}

/* ── El caballete: acero pintado, con apoyos de goma ──── */
const matAcero = material('blue_metal_plate', '2k', { rep: [0.5, 0.5] }, { color: 0xc4ccd6, metalness: 0.55 });
const matGoma = new THREE.MeshStandardMaterial({ color: 0x151515, roughness: 0.82 });
const XP = [-LARGO / 2 + 0.06, 0, LARGO / 2 - 0.06];       // pórticos
const caballete = new THREE.Group();
pieza.add(caballete);
function tubo(a, b, lado = 0.06, mat = matAcero) {
  const va = new THREE.Vector3(...a), vb = new THREE.Vector3(...b);
  const largo = va.distanceTo(vb);
  const m = new THREE.Mesh(new RoundedBoxGeometry(lado, largo, lado, 2, 0.006), mat);
  m.position.copy(va).add(vb).multiplyScalar(0.5);
  m.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), vb.clone().sub(va).normalize());
  m.castShadow = m.receiveShadow = true;
  caballete.add(m);
  return m;
}
const H = -LARGO / 2, HH = LARGO / 2;
for (const s of [-1, 1]) {
  tubo([H, 0.045, s * BASE_Z], [HH, 0.045, s * BASE_Z], 0.08);                 // largueros del suelo
  tubo([H, 0.13, s * (BASE_Z + REPISA - 0.03)], [HH, 0.13, s * (BASE_Z + REPISA - 0.03)], 0.05); // labio de la repisa
  for (const x of XP) tubo([x, 0.12, s * BASE_Z], [x, 0.12, s * (BASE_Z + REPISA)], 0.05);            // brazos de la repisa
  const goma = new THREE.Mesh(new THREE.BoxGeometry(LARGO, 0.014, REPISA), matGoma);
  goma.position.set(0, 0.162, s * (BASE_Z + REPISA / 2)); goma.receiveShadow = true;
  caballete.add(goma);
  for (const yr of [0.62, 1.3]) {                                              // largueros de respaldo
    const z = s * (BASE_Z - (yr - 0.1) * Math.tan(INCL));
    tubo([H, yr, z], [HH, yr, z], 0.05);
    const g = new THREE.Mesh(new THREE.BoxGeometry(LARGO, 0.05, 0.012), matGoma);
    g.position.set(0, yr, z + s * 0.031); g.rotation.x = -s * INCL; g.castShadow = true;
    caballete.add(g);
  }
}
for (const x of XP) {
  tubo([x, 0.045, -BASE_Z - 0.06], [x, 0.045, BASE_Z + 0.06], 0.08);           // travesaño
  for (const s of [-1, 1]) tubo([x, 0.08, s * BASE_Z], [x, ALTO, s * 0.035], 0.07);
}
tubo([H, ALTO + 0.02, 0], [HH, ALTO + 0.02, 0], 0.07);                         // cumbrera
// cáncamos de elevación en la cumbrera
const matCancamo = new THREE.MeshStandardMaterial({ color: 0x8b8f93, metalness: 1, roughness: 0.38 });
for (const x of [-0.75, 0.75]) {
  const c = new THREE.Mesh(new THREE.TorusGeometry(0.06, 0.013, 12, 32), matCancamo);
  c.position.set(x, ALTO + 0.115, 0); c.castShadow = true;
  caballete.add(c);
}

const azar = (() => { let s = 11; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
/* ── El vidrio: paquetes de hojas iguales, apoyadas a cada lado ── */
// Las caras se ven como un solo bloque con transmisión real; los cantos, hoja a hoja, con su verde.
const matCaraVidrio = new THREE.MeshPhysicalMaterial({
  color: 0xffffff, metalness: 0, roughness: 0.015, transmission: 1, ior: 1.52, thickness: 0.06,
  attenuationColor: new THREE.Color(0x7cc7a2), attenuationDistance: 0.7, specularIntensity: 1, envMapIntensity: 1.6
});
const matCanto = new THREE.MeshPhysicalMaterial({ color: 0x3f8a6b, roughness: 0.2, metalness: 0, clearcoat: 1, clearcoatRoughness: 0.04,
  emissive: 0x0a2218, envMapIntensity: 1.4 });
// textura del canto: franjas a lo largo de la cara, una por hoja
function texturaCanto(hojas) {
  const c = document.createElement('canvas'); c.width = 8; c.height = hojas * 16;
  const x = c.getContext('2d');
  for (let i = 0; i < hojas; i++) {
    const v = 0.85 + azar() * 0.3;
    x.fillStyle = `rgb(${62 * v | 0},${140 * v | 0},${108 * v | 0})`; x.fillRect(0, i * 16, 8, 14);
    x.fillStyle = '#0d2219'; x.fillRect(0, i * 16 + 14, 8, 2);
  }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = ANISO;
  return t;
}
const cantos = {};
function matCantoDe(hojas, eje) {
  const k = hojas + eje;
  if (!cantos[k]) {
    const t = texturaCanto(hojas);
    if (eje === 'x') { t.center.set(0.5, 0.5); t.rotation = Math.PI / 2; }   // en las caras laterales la U va a lo largo del grueso
    cantos[k] = matCanto.clone(); cantos[k].map = t; cantos[k].color.set(0xffffff);
  }
  return cantos[k];
}
const invisible = new THREE.MeshBasicMaterial({ visible: false });

function paquete(lado, total) {
  const g = new THREE.Group();
  const hojas = Math.max(1, Math.round(total * PROGRESO));
  const grueso = hojas * (HOJA.grueso + HOJA.hueco);
  // las hojas que faltan: el volumen que ocupará el paquete entero, solo en contorno
  if (hojas < total) {
    const falta = (total - hojas) * (HOJA.grueso + HOJA.hueco);
    const caja = new THREE.BoxGeometry(HOJA.ancho, HOJA.alto, falta).translate(0, 0, grueso + falta / 2);
    const hueco = new THREE.Mesh(caja, matFalta);
    hueco.renderOrder = 2;
    const aristas = new THREE.LineSegments(new THREE.EdgesGeometry(caja),
      new THREE.LineBasicMaterial({ color: 0x86CDB0, transparent: true, opacity: 0.45, depthWrite: false }));
    g.add(hueco, aristas);
  }
  // el bloque de caras (transmisión): solo delante y detrás
  const caras = new THREE.Mesh(new THREE.BoxGeometry(HOJA.ancho, HOJA.alto, grueso),
    [invisible, invisible, invisible, invisible, matCaraVidrio, matCaraVidrio]);
  caras.position.z = grueso / 2;
  g.add(caras);
  // el canto: una sola pieza con la textura de las hojas apiladas (verde de vidrio, con la junta entre hojas)
  const canto = new THREE.Mesh(new THREE.BoxGeometry(HOJA.ancho + 0.002, HOJA.alto + 0.002, grueso),
    [matCantoDe(hojas, 'x'), matCantoDe(hojas, 'x'), matCantoDe(hojas, 'y'), matCantoDe(hojas, 'y'), invisible, invisible]);
  canto.position.z = grueso / 2;
  canto.castShadow = true;
  g.add(canto);
  // fleje de poliéster que sujeta el paquete al caballete
  const matFleje = new THREE.MeshStandardMaterial({ color: 0x2a2a28, roughness: 0.55 });
  for (const x of [-0.62, 0.62]) {
    const frente = new THREE.Mesh(new THREE.BoxGeometry(0.03, HOJA.alto * 0.62, 0.0015), matFleje);
    frente.position.set(x, HOJA.alto * 0.19, grueso + 0.001);
    const arriba = new THREE.Mesh(new THREE.BoxGeometry(0.03, 0.0015, grueso + 0.004), matFleje);
    arriba.position.set(x, HOJA.alto / 2 + 0.001, grueso / 2);
    g.add(frente, arriba);
  }
  // colocación: apoyado en la repisa y contra el respaldo
  const zPie = lado * (BASE_Z - 0.02 + 0.1 * Math.tan(INCL));
  g.position.set(0, 0.17 + Math.cos(INCL) * HOJA.alto / 2, zPie - lado * Math.sin(INCL) * HOJA.alto / 2);
  g.rotation.y = lado > 0 ? 0 : Math.PI;
  g.rotateX(-INCL);
  g.position.z += lado * 0.012;
  caballete.add(g);
  return { g, grueso, caras };
}
const delante = paquete(1, 24);
paquete(-1, 11);

/* ── Ventosa de cristalero sobre la hoja de delante ──── */
{
  const v = new THREE.Group();
  const matCopa = new THREE.MeshPhysicalMaterial({ color: 0x1b1c1e, roughness: 0.45, clearcoat: 0.6, clearcoatRoughness: 0.4 });
  const matAsa = new THREE.MeshStandardMaterial({ color: 0xb9bec4, metalness: 1, roughness: 0.32 });
  const matPalanca = new THREE.MeshStandardMaterial({ color: 0xc8352b, roughness: 0.5 });
  for (const x of [-0.11, 0.11]) {
    const copa = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.064, 0.012, 48).rotateX(Math.PI / 2), matCopa);
    copa.position.set(x, 0, 0.006);
    const cuerpo = new THREE.Mesh(new THREE.CylinderGeometry(0.03, 0.045, 0.03, 32).rotateX(Math.PI / 2), matCopa);
    cuerpo.position.set(x, 0, 0.027);
    const palanca = new THREE.Mesh(new RoundedBoxGeometry(0.075, 0.018, 0.012, 2, 0.005), matPalanca);
    palanca.position.set(x, 0.02, 0.046); palanca.rotation.z = x > 0 ? 0.25 : -0.25;
    v.add(copa, cuerpo, palanca);
  }
  const asa = new THREE.Mesh(new THREE.TorusGeometry(0.11, 0.011, 12, 40, Math.PI), matAsa);
  asa.position.set(0, 0, 0.045);
  v.add(asa);
  v.traverse(o => { if (o.isMesh) o.castShadow = true; });
  v.position.set(0.42, 0.18, delante.grueso + 0.001);
  v.rotation.z = 0.04;
  delante.g.add(v);
}

/* ── Perfiles de aluminio lacado, recién llegados de lacar ── */
{
  const forma = new THREE.Shape();
  // carril inferior de una cortina de cristal: base con dos guías
  const p = [[-0.045, 0], [0.045, 0], [0.045, 0.028], [0.037, 0.028], [0.037, 0.008], [0.012, 0.008], [0.012, 0.03], [0.004, 0.03],
             [0.004, 0.008], [-0.004, 0.008], [-0.004, 0.03], [-0.012, 0.03], [-0.012, 0.008], [-0.037, 0.008], [-0.037, 0.028], [-0.045, 0.028]];
  forma.moveTo(...p[0]); p.slice(1).forEach(q => forma.lineTo(...q)); forma.closePath();
  const matLacado = new THREE.MeshPhysicalMaterial({ color: 0x2c2e31, roughness: 0.42, metalness: 0.2, clearcoat: 0.5, clearcoatRoughness: 0.35 });
  const matCorte = new THREE.MeshStandardMaterial({ color: 0xc9ccd0, metalness: 1, roughness: 0.28 });
  const geo = new THREE.ExtrudeGeometry(forma, { depth: 1.45, bevelEnabled: false });
  // tres tramos en el suelo, delante del caballete; el de arriba montado sobre los otros dos
  [[-0.02, 0, 1.0, 0.012], [0.03, 0, 1.105, -0.008], [0.0, 0.03, 1.052, 0.03]].forEach(([x, y, z, giro]) => {
    const m = new THREE.Mesh(geo, [matCorte, matLacado]);
    m.position.set(x, y, z);
    m.rotation.y = Math.PI / 2 + giro;
    m.castShadow = m.receiveShadow = true;
    pieza.add(m);
  });
}

/* ── Luz ─────────────────────────────────────────────── */
const clave = new THREE.DirectionalLight(0xfff0e0, 3.2);
clave.position.set(-3.4, 5.2, 5.6);
clave.castShadow = true;
clave.shadow.mapSize.set(2048, 2048);
clave.shadow.bias = -0.0004; clave.shadow.normalBias = 0.01;
Object.assign(clave.shadow.camera, { left: -3.6, right: 3.6, top: 3.6, bottom: -3.6, near: 1, far: 20 });
const contra = new THREE.DirectionalLight(0x9db8ff, 1.6);
contra.position.set(4, 3.4, -5);
const relleno = new THREE.DirectionalLight(0xdfe8ff, 0.7);
relleno.position.set(5, 2.5, 6);
scene.add(clave, contra, relleno);

new HDRLoader(gestor).load('assets/tex/belfast_sunset_puresky_2k.hdr', hdr => {
  hdr.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = hdr;
  scene.environmentRotation.y = Number(params.get('env') ?? 1.2);
  scene.environmentIntensity = Number(params.get('amb') ?? 0.9);
});

/* ── La mascota: modelada en Blender (modelos/kurtenglass-mascota.py), texturas horneadas ── */
const MASCOTA = { x: -0.55, z: 0.98, giro: 0.72, escala: 1.2 };     // delante del caballete: a través de ella se ve el vidrio y el bastidor
const mascota = { raiz: null, cabeza: null, cejas: [], cejasBase: [], giro: 0, cabeceo: 0 };
function matMascota(grupo) {
  const o = { flipY: false };
  const orm = tex(`mascota-kurtenglass/${grupo}_orm.jpg`, o);
  return new THREE.MeshStandardMaterial({
    map: tex(`mascota-kurtenglass/${grupo}_color.jpg`, { ...o, srgb: true }),
    normalMap: tex(`mascota-kurtenglass/${grupo}_normal.jpg`, o),
    aoMap: orm, aoMapIntensity: 0.8, roughnessMap: orm, metalnessMap: orm, roughness: 1, metalness: 1
  });
}
// el paquete de hojas de la cabeza y el cuerpo. Con transmisión total se vería negro (detrás solo está el fondo de la
// página y el otro vidrio, que la transmisión no dibuja): algo de cuerpo verde claro hace que se lea como vidrio grueso
const matVidrioMascota = new THREE.MeshPhysicalMaterial({
  color: 0xd4efe3, metalness: 0, roughness: 0.035, transmission: 0.62, ior: 1.52, thickness: 0.12,
  attenuationColor: new THREE.Color(0x6fc29b), attenuationDistance: 1.2, specularIntensity: 1, envMapIntensity: 2.4
});
const pantalla = tex('mascota-kurtenglass/pantalla.png', { flipY: false, srgb: true });
const matPantalla = new THREE.MeshStandardMaterial({ color: 0x0a0a0a, map: pantalla, emissiveMap: pantalla, emissive: 0xffffff, emissiveIntensity: 0.8, roughness: 0.18, side: THREE.DoubleSide });
const matsMascota = {
  lacado: matMascota('lacado'), metal: matMascota('metal'), guantes: matMascota('guantes'), piezas: matMascota('piezas'),
  vidrio: matVidrioMascota, pantalla: matPantalla,
  lente: new THREE.MeshPhysicalMaterial({ color: 0xffffff, roughness: 0.06, metalness: 0, transmission: 1, thickness: 0.02, ior: 1.5,
    attenuationColor: new THREE.Color(0x86cdb0), attenuationDistance: 0.05, envMapIntensity: 1.6 })
};
// ojos: un fondo verde menta iluminado dentro de cada lente y un punto de luz que sigue la mirada
function degradado(paradas) {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64);
  paradas.forEach(([p, col]) => g.addColorStop(p, col));
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  return t;
}
const matFondoOjo = new THREE.MeshBasicMaterial({ map: degradado([[0, '#c4f0dc'], [0.4, '#86cdb0'], [0.78, '#2f7a5c'], [1, '#0b241a']]) });
const matPupila = new THREE.MeshBasicMaterial({ map: degradado([[0, 'rgba(244,255,250,1)'], [0.3, 'rgba(200,244,224,.8)'], [0.7, 'rgba(134,205,176,.25)'], [1, 'rgba(134,205,176,0)']]),
  transparent: true, blending: THREE.AdditiveBlending, depthWrite: false });
const pupilas = [];
new GLTFLoader(gestor).load('assets/mascota-kurtenglass/mascota-kurtenglass.glb', gltf => {
  const raiz = gltf.scene;
  raiz.traverse(o => {
    if (!o.isMesh) return;
    const nombre = o.material.name.split('.')[0];
    o.material = matsMascota[nombre] ?? o.material;
    o.castShadow = !['vidrio', 'lente', 'lampara', 'pantalla', 'etiqueta'].includes(nombre);
    o.receiveShadow = nombre !== 'vidrio';
  });
  raiz.position.set(MASCOTA.x, 0, MASCOTA.z);
  raiz.rotation.y = MASCOTA.giro;
  // la silueta de cómo será terminada, a tamaño completo; dentro, la mascota de hoy
  if (PROGRESO < 1) {
    const s = silueta(raiz, matSilueta(0x86CDB0, 0.38));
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
  const brillo = new THREE.PointLight(0x86cdb0, 0.25, 0.9, 2);       // la luz de los ojos tiñe un poco el vidrio
  brillo.position.set(0, 0.15, 0.2);
  mascota.cabeza.add(brillo);
  mascota.brillo = brillo;
});

/* ── Reflejos del vidrio: un estudio con paneles de luz, solo para los materiales brillantes ── */
{
  const estudio = new THREE.Scene();
  estudio.add(new THREE.Mesh(new THREE.BoxGeometry(30, 14, 30), new THREE.MeshBasicMaterial({ color: 0x0b0c0d, side: THREE.BackSide })));
  const panel = (w, h, pos, luz) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(luz, luz, luz * 0.97), side: THREE.DoubleSide }));
    m.position.set(...pos); m.lookAt(0, 1, 0); estudio.add(m);
  };
  // ventanal de la nave, delante a la izquierda: es lo que se refleja en la cara, con sus montantes
  {
    const v = new THREE.Group();
    for (let i = 0; i < 4; i++) for (let j = 0; j < 2; j++) {
      const luz = 2.1 - j * 0.5 - i * 0.18;
      const m = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 2.5), new THREE.MeshBasicMaterial({ color: new THREE.Color(luz, luz, luz * 0.96), side: THREE.DoubleSide }));
      m.position.set((i - 1.5) * 2.62, (j - 0.5) * 2.82, 0);
      v.add(m);
    }
    v.position.set(-8.5, 1.2, 8); v.lookAt(0, 0.6, 0);
    estudio.add(v);
  }
  panel(2.2, 9, [9, 3, 4], 2.2);       // tira alta a la derecha: la línea vertical que corre por el vidrio
  panel(12, 1.4, [0, 6.8, -2], 1.2);   // luminaria del techo
  panel(6, 3, [-3, 2, -10], 0.6);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const env = pmrem.fromScene(estudio, 0.02).texture;
  for (const m of [matCaraVidrio, matCanto, ...Object.values(cantos), matVidrioMascota, matsMascota.lente]) m.envMap = env;
}

/* ── Cámara: todo el trozo de nave dentro del encuadre ── */
const MIRA = new THREE.Vector3(0.0, 0.55, 0.15);
const DIR = new THREE.Vector3(4.6, 2.5, 5.4).normalize();
const esquinas = [];
for (const x of [X0, X1]) for (const z of [Z0, Z1]) for (const y of [FONDO, 0.05]) esquinas.push(new THREE.Vector3(x, y, z));
esquinas.push(new THREE.Vector3(-LARGO / 2, ALTO + 0.2, 0), new THREE.Vector3(LARGO / 2, ALTO + 0.2, 0));
const v = new THREE.Vector3();
function encuadrar() {
  const w = canvas.clientWidth, h = canvas.clientHeight;
  if (!w || !h) return;
  renderer.setSize(w, h, false);
  camera.aspect = w / h;
  let lo = 3, hi = 40;
  for (let i = 0; i < 22; i++) {
    const d = (lo + hi) / 2;
    camera.position.copy(MIRA).addScaledVector(DIR, d);
    camera.lookAt(MIRA); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
    const cabe = esquinas.every(e => { v.copy(e).project(camera); return Math.abs(v.x) < 0.94 && v.y < 0.92 && v.y > -0.96; });
    if (cabe) hi = d; else lo = d;
  }
  camera.position.copy(MIRA).addScaledVector(DIR, hi);
  camera.lookAt(MIRA);
  camera.updateProjectionMatrix();
}
new ResizeObserver(encuadrar).observe(canvas);

/* ── Vida: la pieza gira apenas con el puntero; los reflejos corren por el vidrio ── */
const puntero = { x: 0, y: 0, dentro: false };
addEventListener('pointermove', e => {
  const r = canvas.getBoundingClientRect();
  puntero.x = ((e.clientX - r.left) / r.width) * 2 - 1;
  puntero.y = 1 - ((e.clientY - r.top) / r.height) * 2;
  puntero.dentro = true;
});

// tocar la mascota: pasa a la frase siguiente y mira la tablet
const rayo = new THREE.Raycaster(), ndc = new THREE.Vector2();
function sobreMascota(e) {
  if (!mascota.raiz) return false;
  const r = canvas.getBoundingClientRect();
  ndc.set(((e.clientX - r.left) / r.width) * 2 - 1, 1 - ((e.clientY - r.top) / r.height) * 2);
  rayo.setFromCamera(ndc, camera);
  return rayo.intersectObject(mascota.raiz, true).length > 0;
}
canvas.addEventListener('pointermove', e => { canvas.style.cursor = sobreMascota(e) ? 'pointer' : ''; });
canvas.addEventListener('click', e => { if (sobreMascota(e)) { voz?.decir(); mirarTablet(); } });

// "en uso": cada cierto tiempo baja la vista a la tablet, como quien consulta un pedido, y la pantalla se aviva
const consulta = { t: -1, dur: 3.4 }, Q = new THREE.Quaternion(), E = new THREE.Euler();
let proxima = 9, parpadeo = 2.5, habla = 0;
function mirarTablet() { if (!reducido && consulta.t < 0) consulta.t = 0; }
const suave = x => { x = THREE.MathUtils.clamp(x, 0, 1); return x * x * (3 - 2 * x); };
const cab = new THREE.Vector3();
function vida(dt, t) {
  if (!mascota.raiz) return;
  mascota.raiz.scale.y = mascota.escala * (1 + Math.sin(t * 1.4) * 0.003);       // respira, muy poco
  if (voz?.estado === 'en-uso' && !reducido) { proxima -= dt; if (proxima < 0) { mirarTablet(); proxima = 14 + Math.random() * 8; } }
  let m = 0;
  if (consulta.t >= 0) {
    consulta.t += dt;
    const u = consulta.t / consulta.dur;
    m = suave(u / 0.2) * (1 - suave((u - 0.72) / 0.28));
    if (u >= 1) consulta.t = -1;
  }
  // hacia dónde mirar: el puntero respecto a su cabeza en pantalla, o la tablet mientras la consulta
  let yaw = 0, pitch = 0, mx = 0, my = 0;
  if (puntero.dentro && !reducido) {
    mascota.cabeza.getWorldPosition(cab).project(camera);
    yaw = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.55, -0.6, 0.6);
    pitch = THREE.MathUtils.clamp((cab.y - puntero.y) * 0.22, -0.14, 0.2);
    mx = THREE.MathUtils.clamp((puntero.x - cab.x) * 0.03, -0.007, 0.007);       // los ojos llegan antes que la cabeza
    my = THREE.MathUtils.clamp((puntero.y - cab.y) * 0.03, -0.005, 0.005);
  }
  yaw += (0.48 - yaw) * m; pitch += (0.3 - pitch) * m; mx += (0.007 - mx) * m; my += (-0.006 - my) * m;
  const ko = 1 - Math.exp(-dt * 12);
  for (const p of pupilas) { p.position.x += (mx - p.position.x) * ko; p.position.z += (-my - p.position.z) * ko; }
  const k = 1 - Math.exp(-dt * 5);
  mascota.giro += (yaw - mascota.giro) * k; mascota.cabeceo += (pitch - mascota.cabeceo) * k;
  const asiente = reducido ? 0 : habla * Math.max(0, Math.sin(t * 8.5)) * 0.045;     // asiente con cada golpe de voz
  mascota.cabeza.rotation.set(mascota.cabeceo + asiente, mascota.giro, 0, 'YXZ');
  // cejas: arriba al hablar, un poco fruncidas mientras lee
  const cejas = habla * 0.45 - m * 0.35;
  mascota.cejas.forEach((c, i) => { E.set(0, 0, (i ? 1 : -1) * cejas * 0.16); c.quaternion.copy(mascota.cejasBase[i]).multiply(Q.setFromEuler(E)); });
  matPantalla.emissiveIntensity = 0.8 + m * 0.5;
  parpadeo -= dt;
  let luz = 2 + Math.sin(t * 1.7) * 0.15 + habla * (0.35 + 0.35 * Math.sin(t * 17));   // los ojos laten mientras habla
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
  if (voz && mascota.cabeza) {                                     // el bocadillo sale de encima de la cabeza
    (mascota.silueta ?? mascota.cabeza).getWorldPosition(cab); cab.y += 0.3 * MASCOTA.escala; cab.project(camera);   // encima de la silueta, si la hay
    habla = voz.cuadro(dt, (cab.x + 1) / 2 * canvas.clientWidth, (1 - cab.y) / 2 * canvas.clientHeight);
  }
  requestAnimationFrame(cuadro);
}
function arrancar() { if (listo && visible && !document.hidden) { antesT = performance.now(); requestAnimationFrame(cuadro); } }
new IntersectionObserver(([e]) => { const a = visible; visible = e.isIntersecting; if (visible && !a) arrancar(); }).observe(canvas);
document.addEventListener('visibilitychange', arrancar);
if (params.has('depura')) window.__vidrio = { scene, camera, renderer, mascota, mirarTablet };

gestor.onLoad = () => {
  if (listo) return;
  listo = true;
  encuadrar();
  renderer.compile(scene, camera);
  canvas.classList.add('listo');
  arrancar();
};
