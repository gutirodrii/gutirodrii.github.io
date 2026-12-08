# Mascota de gutishell (terminal en Rust), sobre la base común de rust_base.py: caja de aluminio con una ventana de
# cristal negro en el pecho donde solo brilla un cursor de luz blanca; a la espalda, un disipador de aletas. Sujeta
# una pluma muy ligera con dos dedos.
# Uso:
#   Blender -b -P gutishell-mascota.py -- --preview salida.png [--samples N] [--cam x,y,z,lx,ly,lz,lente]
#   Blender -b -P gutishell-mascota.py -- --export

import sys, os, importlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import piezas; importlib.reload(piezas)
from piezas import *
nueva_escena(17)
import rust_base; importlib.reload(rust_base)
from rust_base import *

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SALIDA = os.path.join(AQUI, '..', 'disenos', 'assets', 'mascota-gutishell')

PANTALLA = mat_plastico('pantalla', '#040405', '#09090b', 0.05, '#161618', 0.02)
CURSOR = mat_emision('cursor', BLANCO_FRIO, 6.0)

def mat_pluma(nombre):
    """Pluma por tramos a lo largo de Z: remate de acero, cuerpo gris grafito, sección negra y plumín de acero."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P); z = c[2]
    color = g.ramp(z, [(0.0, rgb('#c9ccce')), (0.007, rgb('#34373b')), (0.102, rgb('#c9ccce')), (0.108, rgb('#111213')), (0.132, rgb('#cfd2d4'))], 'CONSTANT')
    metal = g.ramp(z, [(0.0, 1.0), (0.007, 0.85), (0.102, 1.0), (0.108, 0.0), (0.132, 1.0)], 'CONSTANT')
    rough = g.ramp(z, [(0.0, 0.12), (0.007, 0.3), (0.102, 0.12), (0.108, 0.35), (0.132, 0.12)], 'CONSTANT')
    edge, nbev = g.borde(0.001)
    color = g.mix(g.math('MULTIPLY', g.hueco(0.006), 0.7, clamp=True), color, rgb('#0b0b0c'))
    g.cerrar(color, rough, metal, g.math('MULTIPLY', rayas(g, 300.0, 0.6), -0.3), nbev, fuerza=0.1, dist=0.0002)
    return g.mat
PLUMA = mat_pluma('pluma')

# ───────────────────────── cabeza, cuerpo y piernas ─────────────────────────
Z0, Z1 = 0.31, 0.64
W, D = 0.34, 0.2
raiz, cuerpo, cabeza = esqueleto(cab=(0.45, 0.31, 0.355), z_cab=0.655, cuerpo_z=(Z0, Z1))
cuerpo_caja(W, D, Z0, Z1)

# pecho: placa realzada con la ventana de cristal negro
yf = -D / 2
add('cuerpo_alu', bloque(0.29, 0.012, 0.28, 0.026, 0.003), T(0, yf - 0.005, 0.478))
for sx in (-1, 1):
    for zz in (0.478 - 0.118, 0.478 + 0.118):
        allen('cuerpo_negro', (sx * 0.122, yf - 0.011, zz), (0, -1, 0), 0.0075)
grupo('pantalla', PANTALLA, cuerpo)
add('cuerpo_negro', bm_prisma(rect_redondo(0.226, 0.196, 0.024), -0.002, 0.002), T(0, yf - 0.012, 0.478) @ R(90, 'X'))
add('pantalla', bm_prisma(rect_redondo(0.214, 0.184, 0.02), -0.002, 0.002), T(0, yf - 0.0145, 0.478) @ R(90, 'X'))
c = bm_box(0.013, 0.001, 0.037, 0)
objeto('cursor', c, CURSOR, T(-0.072, yf - 0.0168, 0.478), cuerpo)

# espalda: disipador de aletas sobre una placa oscura
add('cuerpo_negro', bloque(0.28, 0.01, 0.3, 0.012, 0.002), T(0, D / 2 + 0.005, 0.475))
for k in range(11):
    zz = 0.343 + k * 0.0265
    add('cuerpo_alu', bloque(0.4, 0.1, 0.0062, 0.0, 0.0012), T(0, D / 2 + 0.01 + 0.05, zz))

piernas(x=0.085, z_cadera=Z0)

# ───────────────────────── brazos ─────────────────────────
def mano_marco(Z, Y0, W_):
    Z = Vector(Z).normalized(); Y = Vector(Y0); Y = (Y - Y.dot(Z) * Z).normalized(); X = Y.cross(Z)
    return ejes(X, Y, Z, W_)

# derecha: cuelga relajada, palma hacia el cuerpo
M_R = mano_marco((-0.05, -0.15, -1), (1, 0, 0), (-0.226, -0.03, 0.33))
brazo('R', -1, (-W / 2, 0, 0.575), (-0.215, -0.008, 0.447), M_R.translation, M_R, -1,
      lambda i, mcp, largos: juntas_flex(mcp, largos, (12 + 4 * i, 20 + 5 * i, 14)), ((0.058, 0.03, 0.08), (0.052, 0.05, 0.118)))

# izquierda: el antebrazo sube y la mano, con los dedos hacia delante, pinza la pluma entre el índice y el pulgar
W_L = Vector((0.255, -0.07, 0.58))
M_L = mano_marco((0.1, -1, 0.22), (-1, 0, 0), W_L)
ANG_L = [(38, 58, 42), (62, 70, 50), (76, 84, 60), (80, 86, 60)]
PULGAR_L = ((0.058, 0.04, 0.09), (0.03, 0.052, 0.13))
brazo('L', 1, (W / 2, 0, 0.575), (0.245, -0.01, 0.45), W_L, M_L, 1,
      lambda i, mcp, largos: juntas_flex(mcp, largos, ANG_L[i]), PULGAR_L)

obs = volcar()

# la pluma: pasa entre la yema del pulgar y la segunda falange del índice, apuntando hacia arriba
x, z, largos, r = DEDOS[0]
js = juntas_flex(Vector((x, 0.0, z - 0.006)), largos, ANG_L[0])
centro = M_L @ Vector((0.012, 0.03, 0.136))                      # dentro del índice doblado, bajo la yema del pulgar
eje_p = (M_L.to_3x3() @ Vector((1, 0, 0))).normalized()
PERFIL = [(0, 0), (0.0052, 0), (0.0062, 0.003), (0.0062, 0.007), (0.0068, 0.0075), (0.0068, 0.1), (0.0062, 0.102), (0.0058, 0.108),
          (0.0055, 0.128), (0.0047, 0.132), (0.0028, 0.145), (0.0008, 0.152), (0, 0.153)]
Mp = frame(eje_p, (0, 0, 1), centro - eje_p * 0.075) @ Matrix.Diagonal((1.15, 1.15, 1.35, 1))
pluma = objeto('pluma', bm_lathe(PERFIL, 32, 0), PLUMA, Mp, obs['mano_L'], sharp=40)
clip = bm_box(0.0032, 0.0016, 0.055, 0.0005); bmesh.ops.translate(clip, vec=(0, 0.0078, 0.03), verts=clip.verts)
merge(clip, bm_cyl(0.0019, 0.004, 12, 0.0003), T(0, 0.0072, 0.0035) @ R(90, 'X'))
objeto('pluma_clip', clip, ACERO, Mp, pluma, sharp=40)

print('gutishell: modelo listo,', len([o for o in scene.objects if o.type == 'MESH']), 'mallas')

pose_preview(ARGS)

GRUPOS = {
    'cabeza':  (2048, ['cabeza_alu', 'cabeza_acero', 'cabeza_negro', 'ceja_R', 'ceja_L', 'sonrisa']),
    'cuerpo':  (2048, ['cuerpo_alu', 'cuerpo_acero', 'cuerpo_negro', 'pantalla', 'mano_R', 'mano_L', 'pluma', 'pluma_clip']),
    'piernas': (1024, ['piernas_alu', 'piernas_acero', 'piernas_negro', 'suelas']),
}
SIN_HORNEAR = ('lente', 'lampara', 'cursor')
if '--export' in ARGS:
    exportar(GRUPOS, SIN_HORNEAR, SALIDA, 'mascota-gutishell')
