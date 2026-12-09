# Portfolio de David Gutiérrez

Web personal. HTML, CSS y módulos JavaScript escritos a mano, sin framework ni paso de compilación: lo que hay en `web/` es exactamente lo que se publica.

## Estructura

```
web/                  la web, tal cual se publica
  index.html          página en español (el inglés irá en en/)
  css/sitio.css
  js/
    principal.js      decide 3D o imagen fija y carga cada escena al acercarse a ella
    escena.js         lo común a todas las escenas: renderer, texturas, puntero, bucle de dibujo
    mundos/           una escena por mundo (retrato, rail, kurtenglass, csic)
    vivo.js           el bocadillo de cada mascota, con sus frases de datos/frases.json
    apps.js           menú de las apps de código abierto
    demo-gutishell.js, contacto.js, trayectoria.js   la demo, el botón de copiar y el título que sigue al scroll
  datos/frases.json   lo que dice cada mascota
  assets/
    escenas/          imagen fija de cada escena, de escritorio y de móvil (la generan las herramientas)
    mascotas/<id>/    mascota.glb y sus texturas horneadas en Blender
    texturas/         materiales escaneados de Poly Haven (CC0)
    retrato/          capas del retrato en relieve
  vendor/three/       three.js r187
disenos/              laboratorio: aquí se prueban las secciones nuevas antes de pasarlas a web/
modelos/              scripts de Blender que generan las mascotas y el retrato
marca/guti/           identidad de las apps: símbolo, logotipo, iconos (SVG, PNG, icns) y tema de colores
herramientas/         servidor local y renderizado de las imágenes fijas
```

## Trabajar en local

```sh
cd herramientas
npm install          # solo la primera vez (Playwright, usa el Chrome instalado)
npm run servir       # http://127.0.0.1:8090
```

Parámetros útiles en la URL:

- `?3d=0` fuerza las imágenes fijas, como las ve un móvil lento; `?3d=1` fuerza el 3D.
- `?quieto` congela el movimiento.

## Zonas de la página

Cada tipo de cosa tiene su formato, y no van todas en el mismo molde:

- **Apertura**: tú, con el retrato en relieve.
- **RAIL Consulting**: tu empresa. Una pieza 3D grande con el texto encima.
- **Clientes**: los mundos de cada cliente, de dos en dos, con el texto debajo. La mascota representa al cliente, siempre completa, y cuenta en un bocadillo qué hace su proyecto (`web/datos/frases.json`).
- **Trayectoria**: cargos y estudios con sus fechas, de lo más reciente a lo más antiguo. Sin escenas ni mascotas, y sin repetir la bio de la apertura.
- **Código abierto**: sin mascotas. Un menú con las apps en Rust; cada una enseña qué es, su demo y el enlace a su repo cuando sea público (un `<a class="repo">` en su ficha). Los iconos salen de `marca/guti/png/` (64, 256 y 512 px, en `web/assets/apps/`). Al lado de cada ficha va una demo de la app hecha en HTML con datos inventados, nunca capturas reales (la de gutishell: `web/js/demo-gutishell.js`).
- **Hackathons**: una línea por entrada.

## Escenas: 3D o imagen fija

Cada escena empieza como imagen fija (`assets/escenas/<mundo>.jpg`). El 3D solo se descarga si el dispositivo lo aguanta: WebGL2, al menos 4 núcleos y 4 GB de memoria, sin ahorro de datos y con una conexión mejor que 3G. Además, cada escena se descarga solo cuando su sección está a menos de una pantalla de distancia.

Cuando cambia una escena, hay que regenerar las imágenes fijas:

```sh
cd herramientas && npm run servir      # en una terminal
cd herramientas && npm run escenas     # en otra
```

El favicon (`web/favicon.ico`, `web/assets/favicon-*.png`, `apple-touch-icon.png`) y la imagen para compartir el enlace (`web/assets/compartir.jpg`) se dibujan en HTML con `npm run iconos`, también con el servidor en marcha. Hay que regenerarlos si cambia el nombre, la frase de presentación o la foto.

## Pasar una sección del laboratorio a la web

1. Copiar la mascota de `disenos/assets/mascota-<id>/` a `web/assets/mascotas/<id>/`, renombrando el `.glb` a `mascota.glb`.
2. Convertir la escena de `disenos/<id>.js` en `web/js/mundos/<id>.js`: una función `export default async function iniciar(canvas)` que usa `escena.js` en vez de crear su propio renderer, cargadores y bucle.
3. Añadir su `<section>` en `index.html` y su posición en `css/sitio.css`.
4. Generar su imagen fija con `npm run escenas`.

## Publicar

Todavía no se publica. El flujo `.github/workflows/publicar.yml` sube `web/` a GitHub Pages y por ahora solo se lanza a mano. Antes de usarlo hay que hacer público el repo y activar Pages.
