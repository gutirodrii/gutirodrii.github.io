// Genera el favicon, el icono de pantalla de inicio y la imagen para compartir el enlace (Open Graph),
// dibujándolos en HTML con la misma tipografía y colores que la web. Necesita el servidor local en marcha
// (npm run servir) y el Chrome instalado. Uso: npm run iconos
import { chromium } from 'playwright';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { mkdtempSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';

const web = fileURLToPath(new URL('../web/', import.meta.url));
const base = 'http://127.0.0.1:8090/';
const letra = `font-family:'Helvetica Neue',Helvetica,Arial,sans-serif; font-weight:700;`;

const icono = lado => `<body style="margin:0;background:transparent">
  <div style="width:${lado}px;height:${lado}px;border-radius:${lado * 0.22}px;background:#0B0C0D;display:flex;align-items:center;justify-content:center">
    <span style="${letra} color:#F3F2EE; font-size:${lado * 0.5}px; letter-spacing:-.06em; line-height:1; transform:translateX(-.03em)">DG</span>
  </div></body>`;

const og = `<body style="margin:0">
  <div style="width:1200px;height:630px;background:#0B0C0D;color:#F3F2EE;display:grid;grid-template-columns:1fr 630px;${letra}">
    <div style="padding:72px 64px;display:flex;flex-direction:column;justify-content:space-between">
      <div style="font-size:92px;line-height:.95;letter-spacing:-.045em">David<br>Gutiérrez</div>
      <div style="font-size:34px;line-height:1.15;letter-spacing:-.02em;font-weight:500;color:#A2A29C;max-width:13em">Digitalizo procesos reales con software a medida.</div>
    </div>
    <img src="${base}assets/david.jpg" style="width:630px;height:630px;object-fit:cover;display:block">
  </div></body>`;

const b = await chromium.launch({ channel: 'chrome' });
async function foto(html, ancho, alto, ruta, tipo = 'png') {
  const p = await b.newPage({ viewport: { width: ancho, height: alto } });
  await p.goto(base + '404.html');            // una página del sitio, para poder cargar sus imágenes
  await p.setContent(html, { waitUntil: 'networkidle' });
  await p.screenshot({ path: ruta, type: tipo, omitBackground: tipo === 'png', ...(tipo === 'jpeg' ? { quality: 86 } : {}) });
  await p.close();
}
// los de 16 y 48 px solo sirven para montar el .ico: van a una carpeta temporal
const tmp = mkdtempSync(join(tmpdir(), 'iconos-'));
for (const lado of [16, 48]) await foto(icono(lado), lado, lado, join(tmp, `favicon-${lado}.png`));
await foto(icono(32), 32, 32, `${web}assets/favicon-32.png`);
await foto(icono(180), 180, 180, `${web}assets/apple-touch-icon.png`);
await foto(og, 1200, 630, `${web}assets/compartir.jpg`, 'jpeg');
await b.close();

// favicon.ico en la raíz, porque algunos navegadores lo piden ahí aunque la página diga otra cosa
execFileSync('python3', ['-I', '-c', `
import sys
from PIL import Image
d, t = sys.argv[1], sys.argv[2]
im = [Image.open(t + '/favicon-16.png'), Image.open(d + 'assets/favicon-32.png'), Image.open(t + '/favicon-48.png')]
im[2].save(d + 'favicon.ico', sizes=[(16, 16), (32, 32), (48, 48)], append_images=im[:2])
`, web, tmp]);
console.log('hecho');
