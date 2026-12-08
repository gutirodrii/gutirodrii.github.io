"""Retrato en relieve: de una foto plana saca tres capas para la portada.

  figura.png   la persona recortada (color + alfa), con los bordes de abajo y los lados prolongados
  fondo.jpg    el fondo sin la persona (el cielo liso de la foto, reconstruido)
  relieve.png  profundidad de la figura en gris (blanco = más cerca)

Uso:  python3 modelos/retrato-relieve.py [foto] [carpeta de salida] [--muestra]
Las formas (cabeza, nariz, cuello, hombros) están colocadas a mano sobre la foto de LinkedIn de 800 px;
si cambia la foto, hay que volver a situarlas (ver FORMAS).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

RAIZ = Path(__file__).resolve().parent.parent
args = [a for a in sys.argv[1:] if not a.startswith('--')]
FOTO = Path(args[0]) if args else RAIZ / 'disenos/assets/david.jpg'
SALIDA = Path(args[1]) if len(args) > 1 else RAIZ / 'disenos/assets/retrato'
SALIDA.mkdir(parents=True, exist_ok=True)
MARGEN = 112                                    # px que se añaden por cada lado

foto = Image.open(FOTO).convert('RGB')
W, H = foto.size
rgb = np.asarray(foto).astype(np.float32)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)


def gauss(a, s):
    """Desenfoque gaussiano separable (sin scipy)."""
    r = int(s * 3)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / s) ** 2)
    k /= k.sum()
    p = np.pad(a, ((r, r), (r, r)), mode='edge')
    p = np.apply_along_axis(lambda f: np.convolve(f, k, 'valid'), 1, p)
    return np.apply_along_axis(lambda f: np.convolve(f, k, 'valid'), 0, p)


# ── 1. Máscara: el fondo es un cielo claro y liso; se inunda desde arriba y los lados ──
gris = foto.convert('L').filter(ImageFilter.GaussianBlur(1.2))
marca = gris.copy()
semillas = [(x, 2) for x in range(0, W, 40)] + [(2, y) for y in range(0, 560, 40)] + [(W - 3, y) for y in range(0, 520, 40)]
for s in semillas:
    if marca.getpixel(s) != 0:
        ImageDraw.floodfill(marca, s, 0, thresh=16)
fondo_mask = (np.asarray(marca) == 0)
# limpiar: la persona es la región conexa grande; se cierran huecos pequeños
persona = ~fondo_mask
persona = gauss(persona.astype(np.float32), 2.0) > 0.5
alfa = np.clip(gauss(persona.astype(np.float32), 1.6) * 1.1 - 0.05, 0, 1)

# ── 2. Fondo limpio: se ajusta un polinomio de grado 2 al color del cielo y se rellena ──
m = fondo_mask & (gauss(persona.astype(np.float32), 6) < 0.02)
X, Y = xx[m] / W, yy[m] / H
A = np.stack([np.ones_like(X), X, Y, X * X, X * Y, Y * Y], 1)
cielo = np.zeros_like(rgb)
Xa, Ya = xx / W, yy / H
Aa = np.stack([np.ones_like(Xa), Xa, Ya, Xa * Xa, Xa * Ya, Ya * Ya], -1)
for c in range(3):
    coef, *_ = np.linalg.lstsq(A, rgb[..., c][m], rcond=None)
    cielo[..., c] = Aa @ coef
# un grano muy fino, para que el fondo no parezca un degradado de ordenador
rng = np.random.default_rng(3)
cielo += gauss(rng.normal(0, 1.6, (H, W)).astype(np.float32), 0.7)[..., None]

# ── 3. Profundidad: volúmenes simples colocados sobre la foto (unidades: ancho de la foto = 1) ──
u = 1.0 / W


def elipsoide(cx, cy, rx, ry, rz):
    d = 1 - ((xx - cx) / rx) ** 2 - ((yy - cy) / ry) ** 2
    return np.where(d > 0, np.sqrt(np.clip(d, 0, 1)) * rz, -1e3)


def bulto(cx, cy, s, h):
    return h * np.exp(-0.5 * (((xx - cx) / s[0]) ** 2 + ((yy - cy) / s[1]) ** 2))


# FORMAS (px sobre la foto de 800 x 800)
cabeza = elipsoide(408, 318, 196, 272, 0.165) + 0.105
cara = (bulto(396, 372, (26, 40), 0.03)            # nariz
        + bulto(398, 428, (60, 22), 0.008)          # boca
        - bulto(326, 292, (40, 20), 0.012)          # cuencas de los ojos
        - bulto(470, 292, (40, 20), 0.012)
        + bulto(400, 535, (70, 30), 0.01))          # barbilla
cabeza = np.where(cabeza > 0, cabeza + cara, cabeza)
orejas = np.maximum(elipsoide(250, 350, 30, 62, 0.04) + 0.09, elipsoide(560, 345, 30, 62, 0.04) + 0.09)
cuello = np.where(np.abs(xx - 420) < 112, np.sqrt(np.clip(1 - ((xx - 420) / 112) ** 2, 0, 1)) * 0.06 + 0.07, -1e3)
cuello = np.where(yy > 430, cuello, -1e3)
torso = np.sqrt(np.clip(1 - ((xx - 420) / 470) ** 2, 0, 1)) * 0.13 + 0.0 + np.clip((yy - 560) / 240, 0, 1) * 0.03
torso = np.where(yy > 520, torso, -1e3)
# cuello de la camisa y corbata, un poco por delante
camisa = bulto(420, 650, (120, 60), 0.025) + bulto(395, 740, (45, 80), 0.02)
torso = np.where(torso > -1, torso + camisa, torso)
prof = np.maximum.reduce([cabeza, orejas, cuello, torso])
prof = np.where(persona, np.clip(prof, 0, None), 0)
# relleno de huecos (pelo fuera de la cabeza): lo que queda sin volumen toma el de su vecindad
base = gauss(np.where(persona, prof, 0), 18) / np.clip(gauss(persona.astype(np.float32), 18), 1e-3, None)
prof = np.where(persona & (prof <= 0.001), base * 0.9, prof)
prof = gauss(prof, 5.0)
# fuera de la silueta la profundidad se prolonga unos píxeles y luego cae: así el escalón queda
# en zona transparente y el borde de la figura no se estira al girar
pm = persona.astype(np.float32)
ext = gauss(prof * pm, 7) / np.clip(gauss(pm, 7), 1e-4, None)
cerca = gauss(pm, 5) > 0.004
prof = np.where(persona, prof, np.where(cerca, ext, 0))
print('profundidad máx (anchos de foto):', round(float(prof.max()), 3))

# ── 4. Margen: se prolongan bordes para que la cámara pueda moverse sin descubrir el corte ──
def margen(a, modo):
    pads = ((MARGEN, MARGEN), (MARGEN, MARGEN)) + (((0, 0),) if a.ndim == 3 else ())
    return np.pad(a, pads, mode=modo)

fig_rgb = margen(rgb, 'edge')
fig_a = margen(alfa, 'edge')
fig_a[:MARGEN] = 0                                 # por arriba no hay nada que prolongar
prof_m = margen(prof, 'edge')
prof_m[:MARGEN] = 0
# el cielo de alrededor se extrapola con el mismo polinomio
Hm, Wm = H + 2 * MARGEN, W + 2 * MARGEN
ym, xm = np.mgrid[0:Hm, 0:Wm].astype(np.float32)
Xm, Ym = (xm - MARGEN) / W, (ym - MARGEN) / H
Am = np.stack([np.ones_like(Xm), Xm, Ym, Xm * Xm, Xm * Ym, Ym * Ym], -1)
cielo_m = np.zeros((Hm, Wm, 3), np.float32)
for c in range(3):
    coef, *_ = np.linalg.lstsq(A, rgb[..., c][m], rcond=None)
    cielo_m[..., c] = Am @ coef
cielo_m += gauss(rng.normal(0, 1.6, (Hm, Wm)).astype(np.float32), 0.7)[..., None]

# un poco de nitidez a la foto (viene reescalada)
fig = Image.fromarray(np.clip(fig_rgb, 0, 255).astype(np.uint8)).filter(ImageFilter.UnsharpMask(1.6, 45, 2))
fig.putalpha(Image.fromarray((fig_a * 255).astype(np.uint8)))
fig.save(SALIDA / 'figura.png', optimize=True)
Image.fromarray(np.clip(cielo_m, 0, 255).astype(np.uint8)).save(SALIDA / 'fondo.jpg', quality=90)
pmax = 0.32
Image.fromarray(np.clip(prof_m / pmax * 255, 0, 255).astype(np.uint8)).save(SALIDA / 'relieve.png')
(SALIDA / 'relieve.json').write_text(f'{{"max": {pmax}, "margen": {MARGEN}, "lado": {W}}}\n')

if '--muestra' in sys.argv:
    vista = np.concatenate([fig_a * 255, np.clip(prof_m / pmax * 255, 0, 255)], 1).astype(np.uint8)
    Image.fromarray(vista).save(SALIDA / '_muestra.png')
print('ok', SALIDA)
