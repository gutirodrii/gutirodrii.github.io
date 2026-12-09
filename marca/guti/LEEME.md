# guti · identidad v1

Opción elegida: básica (placa oscura con reborde y motivos blancos en relieve).

## Contenido
- `svg/marca/` — símbolo, logotipo y conjunto, en versión para fondo oscuro y para fondo claro. El logotipo está trazado (Inter Display Bold, licencia OFL): no depende de ninguna fuente instalada.
- `svg/iconos/` — máster de cada icono. Lienzo de 1024 px, cuerpo de 824 px, margen de 100 px.
- `svg/iconos-pequenos/` — redibujo para 16, 32 y 64 px (rejilla de 32 px, cuerpo de 26 px, piezas más gruesas).
- `png/` — cada icono a 16, 32, 64, 128, 256, 512 y 1024 px. Los de 16, 32 y 64 salen del redibujo; el resto, del máster.
- `icns/` — un .icns por app montado con esos mismos PNG. Es un extra generado en Linux con Pillow: no incluye las variantes de 16 y 32 px a 1x y no está probado en un Mac. Para el definitivo, monta un .iconset con los PNG y pásalo por `iconutil`.
- `tema/guti-tema.toml` y `tema/guti-tema.json` — colores de interfaz en oscuro y claro y los 16 colores ANSI de gutishell. El JSON incluye los contrastes calculados.

## Notas
- `gutiAIUSAGE` es el nombre provisional; si cambia, basta con renombrar los archivos.
- Los SVG de icono usan filtros (sombras) y recortes; se ven bien en navegadores y en rsvg. Para Icon Composer conviene importar las capas por separado.
