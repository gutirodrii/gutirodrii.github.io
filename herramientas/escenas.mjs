// Renderiza la imagen fija de cada escena 3D en web/assets/escenas/: <mundo>.jpg (escritorio) y <mundo>-movil.jpg.
// Es lo que ven los dispositivos que no cargan el 3D, y lo que se ve mientras el 3D se descarga.
// Hay que volver a ejecutarlo cuando cambie una escena o el progreso de un proyecto en datos/estado.json.
//
//   npm run servir      (en otra terminal)
//   npm run escenas     [-- http://127.0.0.1:8090]
//
// Usa el Chrome instalado en el equipo, así que no descarga navegadores.
import { chromium } from 'playwright';
import { fileURLToPath } from 'node:url';

const URL_BASE = process.argv[2] ?? 'http://127.0.0.1:8090';
const SALIDA = fileURLToPath(new URL('../web/assets/escenas/', import.meta.url));
// el mismo ancho de corte que css/sitio.css (max-width:900px)
const TAMANOS = [
  { sufijo: '', viewport: { width: 1440, height: 900 } },
  { sufijo: '-movil', viewport: { width: 390, height: 844 } }
];

const navegador = await chromium.launch({ channel: 'chrome', args: ['--use-angle=metal', '--ignore-gpu-blocklist'] });
for (const { sufijo, viewport } of TAMANOS) {
  const pagina = await navegador.newPage({ viewport, deviceScaleFactor: 2, reducedMotion: 'reduce' });
  pagina.on('pageerror', e => console.error('Error en la página:', e.message));
  await pagina.goto(`${URL_BASE}/?3d=1&quieto`, { waitUntil: 'load' });
  // solo la escena y su porcentaje; el resto, invisible (RAIL sube por encima de su sección y pisa la apertura)
  await pagina.addStyleTag({ content: `body * { visibility:hidden !important; }
    .escena:not(.retrato), .escena:not(.retrato) canvas, .marca { visibility:visible !important; }
    .escena img { display:none !important; }` });
  const mundos = await pagina.$$eval('.escena[data-mundo]:not(.retrato)', els => els.map(e => e.dataset.mundo));
  for (const mundo of mundos) {
    const escena = pagina.locator(`.escena[data-mundo="${mundo}"]`);
    await escena.scrollIntoViewIfNeeded();
    await pagina.waitForFunction(m => document.querySelector(`.escena[data-mundo="${m}"] canvas`)?.classList.contains('listo'), mundo, { timeout: 60_000 });
    await pagina.waitForTimeout(2500);                 // que termine el fundido y se asienten sombras y reflejos
    await escena.screenshot({ path: `${SALIDA}${mundo}${sufijo}.jpg`, type: 'jpeg', quality: 82 });
    console.log(`${mundo}${sufijo}.jpg`);
  }
  await pagina.close();
}
await navegador.close();
