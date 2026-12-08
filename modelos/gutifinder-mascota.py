# Mascota de gutifinder (explorador de archivos en Rust), sobre la base común de rust_base.py: el cuerpo es un
# archivador de aluminio con tres cajones finos, el de abajo entreabierto con carpetas dentro. Lleva una lupa grande con
# aro de aluminio en la mano derecha y, en la izquierda, una maqueta de un árbol de carpetas hecha con varillas y
# bloques de distintos tamaños, como un grafo de dónde se va el espacio.
# Uso:
#   Blender -b -P gutifinder-mascota.py -- --preview salida.png [--samples N] [--cam x,y,z,lx,ly,lz,lente]
#   Blender -b -P gutifinder-mascota.py -- --export

import sys, os, importlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import piezas; importlib.reload(piezas)
from piezas import *
nueva_escena(19)
import rust_base; importlib.reload(rust_base)
from rust_base import *

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SALIDA = os.path.join(AQUI, '..', 'disenos', 'assets', 'mascota-gutifinder')

CARPETA = mat_plastico('carpeta', '#dfcd9f', '#ebdcb5', 0.85, '#c2ae82', 0.1)
MOLETEADO = mat_aluminio('moleteado', ('#2a2c2f', '#3a3d40'), 0.4)

# ───────────────────────── cabeza, cuerpo y piernas ─────────────────────────
Z0, Z1 = 0.31, 0.64                                     # las mismas cotas que gutishell: van en fila en la web
W, D = 0.27, 0.22
raiz, cuerpo, cabeza = esqueleto(cab=(0.4, 0.3, 0.345), z_cab=0.655, cuerpo_z=(Z0, Z1))
add('cuerpo_alu', bloque(W, D, Z1 - Z0, 0.02, 0.005), T(0, 0, (Z0 + Z1) / 2))
for sx in (-1, 1):
    for zz in (Z0 + 0.025, Z1 - 0.025):
        allen('cuerpo_negro', (sx * (W / 2 - 0.024), D / 2, zz), (0, 1, 0))
        allen('cuerpo_negro', (sx * W / 2, -D / 2 + 0.03, zz), (sx, 0, 0), 0.007)
        allen('cuerpo_negro', (sx * W / 2, D / 2 - 0.03, zz), (sx, 0, 0), 0.007)

# tres cajones; el de abajo, entreabierto con carpetas
grupo('carpetas', CARPETA, cuerpo)
yf = -D / 2
H_C, GAP = 0.094, 0.009
ABIERTO = 0.068
for k in range(3):
    zc = Z1 - 0.015 - H_C / 2 - k * (H_C + GAP)
    y = yf - 0.006 - (ABIERTO if k == 2 else 0.0)
    add('cuerpo_alu', bloque(0.232, 0.012, H_C, 0.0, 0.0028), T(0, y, zc))
    for sx in (-1, 1):
        for dz in (-1, 1):
            allen('cuerpo_negro', (sx * 0.1, y - 0.006, zc + dz * 0.033), (0, -1, 0), 0.0052)
    # tirador
    add('cuerpo_acero', bloque(0.068, 0.006, 0.009, 0.0, 0.0015), T(0, y - 0.019, zc + 0.006))
    for sx in (-1, 1):
        add('cuerpo_acero', bloque(0.007, 0.014, 0.009, 0.0, 0.0012), T(sx * 0.0305, y - 0.012, zc + 0.006))
        add('cuerpo_acero', bloque(0.012, 0.002, 0.016, 0.0, 0.0006), T(sx * 0.0305, y - 0.007, zc + 0.006))
    if k == 2:
        # caja del cajón asomando: costados y fondo
        for sx in (-1, 1):
            add('cuerpo_alu', bloque(0.004, ABIERTO + 0.02, 0.07, 0.0, 0.001), T(sx * 0.106, yf - ABIERTO / 2 + 0.01, zc - 0.008))
        add('cuerpo_alu', bloque(0.216, ABIERTO + 0.02, 0.004, 0.0, 0.001), T(0, yf - ABIERTO / 2 + 0.01, zc - 0.041))
        import random; rnd = random.Random(5)
        yy = y + 0.01
        while yy < yf + 0.01:
            alto = rnd.uniform(0.07, 0.08)
            c = bm_box(0.2, 0.0012, alto, 0)
            tx = rnd.choice((-0.065, -0.01, 0.045)) + rnd.uniform(-0.01, 0.01)
            merge(c, bm_box(0.05, 0.0012, 0.012, 0), T(tx, 0, alto / 2 + 0.006))
            add('carpetas', c, T(0, yy, zc - 0.039 + alto / 2) @ R(rnd.uniform(-5, 3), 'X'))
            yy += rnd.uniform(0.0045, 0.007)

piernas(x=0.085, z_cadera=Z0)

# ───────────────────────── brazos ─────────────────────────
def mano_marco(Z, Y0, W_):
    Z = Vector(Z).normalized(); Y = Vector(Y0); Y = (Y - Y.dot(Z) * Z).normalized(); X = Y.cross(Z)
    return ejes(X, Y, Z, W_)

# derecha: el puño sujeta el mango de la lupa, con la lente arriba, junto a la cabeza
W_R = Vector((-0.275, -0.1, 0.535))
M_R = mano_marco((-0.22, -1, 0.12), (1, 0, 0), W_R)
ANG_R = [(40, 60, 44), (58, 70, 50), (66, 76, 54), (70, 78, 56)]
PULGAR_R = ((0.058, 0.04, 0.09), (0.03, 0.052, 0.13))
brazo('R', -1, (-W / 2, 0, 0.575), (-0.235, -0.01, 0.44), W_R, M_R, -1,
      lambda i, mcp, largos: juntas_flex(mcp, largos, ANG_R[i]), PULGAR_R)

# izquierda: palma arriba con la maqueta del árbol de carpetas
W_L = Vector((0.255, -0.13, 0.47))
d = Vector((0.25, -1, 0)).normalized()
Yh = Vector((0, 0, 1)); Xh = Yh.cross(d)
M_L = ejes(Xh, Yh, d, W_L)
brazo('L', 1, (W / 2, 0, 0.575), (0.205, 0.0, 0.45), W_L, M_L, 1 if Xh.x > 0 else -1,
      lambda i, mcp, largos: juntas_flex(mcp, largos, (14, 22, 14)), ((0.06, 0.03, 0.08), (0.058, 0.05, 0.122)))

obs = volcar()

# ── la lupa ──
arriba = -(M_R.to_3x3() @ Vector((1, 0, 0))).normalized()
centro = M_R @ Vector((-0.012, 0.03, 0.136))
n = Vector((-0.45, -1, 0)); n = (n - n.dot(arriba) * arriba).normalized()
Ml = frame(arriba, n, centro)                                   # Z del mango hacia la lente; X hacia la cámara
mango = bmesh.new(); grip = bmesh.new()
merge(grip, bm_cyl(0.0105, 0.05, 24, 0.0015), T(0, 0, -0.045))                       # empuñadura moleteada
merge(mango, bm_lathe([(0, -0.072), (0.0085, -0.072), (0.0105, -0.07), (0.0105, -0.067), (0, -0.067)], 24, 0))
merge(mango, bm_lathe([(0.0098, -0.02), (0.0098, 0.03), (0.0078, 0.036), (0.006, 0.06), (0.0075, 0.068), (0.0075, 0.074), (0, 0.074)], 24, 0))
R_L, C_L = 0.076, 0.074 + 0.076 + 0.004
aro = [(R_L - 0.003, -0.007), (R_L + 0.009, -0.007), (R_L + 0.011, -0.004), (R_L + 0.011, 0.004), (R_L + 0.009, 0.007), (R_L - 0.003, 0.007),
       (R_L - 0.003, -0.007)]
merge(mango, bm_lathe(aro, 72, 0.0006), T(0, 0, C_L) @ R(90, 'Y'))
lupa = objeto('lupa', mango, PULIDO, Ml, obs['mano_R'], sharp=40)
moleteado = objeto('lupa_mango', grip, MOLETEADO, Ml, lupa, sharp=40)
cristal = bm_lathe([(0, 0.0045), (R_L * 0.6, 0.0035), (R_L - 0.001, 0.0012), (R_L - 0.001, -0.0012), (R_L * 0.6, -0.0035), (0, -0.0045)], 64, 0)
objeto('lupa_cristal', cristal, LENTE, Ml @ T(0, 0, C_L) @ R(90, 'Y'), lupa)

# ── maqueta del árbol de carpetas ──
Zb = Vector((0, 0, 1))                                          # base sobre la palma, con su Z hacia arriba
Mb = ejes(Xh, Zb.cross(Xh), Zb, M_L @ Vector((0, 0.028, 0.095))) @ R(-30, 'Z') @ Matrix.Scale(1.3, 4)   # el árbol mira hacia la cámara
bloques = bmesh.new(); varillas = bmesh.new()
merge(bloques, bm_cyl(0.066, 0.008, 48, 0.0015), T(0, 0, 0.004))
def carpeta(x, z, w, h):
    merge(bloques, bloque(w, 0.012, h, 0.0, 0.0012), T(x, 0, z))
    merge(bloques, bloque(w * 0.42, 0.012, h * 0.16 + 0.003, 0.0, 0.001), T(x - w * 0.29, 0, z + h / 2 + h * 0.08))
def varilla(A, B, r=0.0021):
    A, B = Vector(A), Vector(B)
    merge(varillas, bm_cyl(r, (B - A).length + r, 10, 0.0003), marco(B - A, (A + B) / 2))
varilla((0, 0, 0.008), (0, 0, 0.19))
carpeta(0, 0.205, 0.058, 0.04)
varilla((-0.075, 0, 0.15), (0.075, 0, 0.15))
for x, w, h in ((-0.075, 0.05, 0.034), (0.075, 0.044, 0.03)):
    varilla((x, 0, 0.15), (x, 0, 0.128)); carpeta(x, 0.11, w, h)
varilla((-0.105, 0, 0.078), (-0.045, 0, 0.078)); varilla((-0.075, 0, 0.093), (-0.075, 0, 0.078))
for x, w, h in ((-0.105, 0.026, 0.02), (-0.045, 0.03, 0.024)):
    varilla((x, 0, 0.078), (x, 0, 0.066)); carpeta(x, 0.055, w, h)
varilla((0.045, 0, 0.078), (0.105, 0, 0.078)); varilla((0.075, 0, 0.095), (0.075, 0, 0.078))
for x, w, h in ((0.045, 0.054, 0.042), (0.105, 0.022, 0.017)):                 # la carpeta grande: dónde se va el espacio
    varilla((x, 0, 0.078), (x, 0, 0.062 if w > 0.03 else 0.068)); carpeta(x, 0.04 if w > 0.03 else 0.058, w, h)
arbol = objeto('arbol', bloques, ALU, Mb, obs['mano_L'], sharp=40)
objeto('arbol_varillas', varillas, ACERO, Mb, arbol, sharp=40)

print('gutifinder: modelo listo,', len([o for o in scene.objects if o.type == 'MESH']), 'mallas')

pose_preview(ARGS)

GRUPOS = {
    'cabeza':  (2048, ['cabeza_alu', 'cabeza_acero', 'cabeza_negro', 'ceja_R', 'ceja_L', 'sonrisa']),
    'cuerpo':  (2048, ['cuerpo_alu', 'cuerpo_acero', 'cuerpo_negro', 'carpetas', 'mano_R', 'mano_L',
                       'lupa', 'lupa_mango', 'arbol', 'arbol_varillas']),
    'piernas': (1024, ['piernas_alu', 'piernas_acero', 'piernas_negro', 'suelas']),
}
SIN_HORNEAR = ('lente', 'lampara')
if '--export' in ARGS:
    exportar(GRUPOS, SIN_HORNEAR, SALIDA, 'mascota-gutifinder')
