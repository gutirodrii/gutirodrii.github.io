# Mascota del CSIC (Grupo de Química y Bioquímica de Pigmentos), modelada por código a partir de la hoja de vistas
# y la imagen en tres cuartos. Cuerpo: mortero de porcelana con polvo de pigmento (clorofila, carotenoides, antocianos).
# Cabeza: crisol boca abajo. Brazos y piernas: varillas de soporte de inox con nueces de aluminio fundido y tornillos
# de mariposa. Pies: bases de soporte de hierro pintado. Guantes de nitrilo azul. Lleva una gradilla con tres viales
# (verde, ámbar, vino) y una placa de cromatografía con esas tres bandas.
# Uso:
#   Blender -b -P csic-mascota.py -- --preview salida.png      vista previa (Cycles)
#   Blender -b -P csic-mascota.py -- --export                  hornea texturas y exporta el .glb
#   o, con el MCP, exec() del archivo en el Blender abierto.
# Medidas en metros. La mascota mira hacia -Y. Su derecha es -X.

import sys, os, importlib
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import piezas; importlib.reload(piezas)
from piezas import *

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SALIDA = os.path.join(AQUI, '..', 'disenos', 'assets', 'mascota-csic')
nueva_escena(11)

# ───────────────────────── materiales ─────────────────────────
VERDE, AMBAR, VINO = rgb('#4f7a1c'), rgb('#e0870f'), rgb('#7a1230')

def pigmento(g, P, c, z_borde, interior=False):
    """Polvo de pigmento: color según el sector del borde y cobertura en el borde, en chorretones y (dentro) en el fondo."""
    th = g.math('ARCTAN2', c[1], c[0])
    u = g.math('MULTIPLY', g.math('ADD', th, pi), 1 / (2 * pi))
    u = g.math('ADD', u, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 6.0, 3.0), 0.5), 0.08))
    col = g.ramp(u, [(0.0, VERDE), (0.12, AMBAR), (0.26, VINO), (0.45, VERDE), (0.65, AMBAR), (0.82, VINO), (0.95, VERDE)], 'CONSTANT')
    col = g.mix(g.math('MULTIPLY', g.ramp(g.noise(P, 180.0, 3.0), [(0.45, 0.0), (0.7, 1.0)]), 0.4), col, rgb('#2a2116'))
    dz = g.math('SUBTRACT', z_borde, c[2])
    banda = g.ramp(g.math('ADD', dz, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 25.0, 4.0), 0.5), 0.04)), [(0.0, 1.0), (0.04, 0.0)])
    s = g.noise(g.mapa(P, (45, 45, 2.0)), 1.0, 3.0, 0.5)
    chorro = g.ramp(g.math('SUBTRACT', s, g.math('MULTIPLY', dz, 1.4)), [(0.5, 0.0), (0.54, 1.0)])
    cob = g.math('MAXIMUM', banda, chorro)
    if interior:
        fondo = g.ramp(g.math('ADD', c[2], g.math('MULTIPLY', g.noise(P, 12.0, 3.0), 0.04)), [(0.56, 0.9), (0.6, 0.0)])
        cob = g.math('MAXIMUM', cob, fondo)
    grano = g.ramp(g.noise(P, 260.0, 3.0, 0.6), [(0.25, 0.45), (0.55, 1.0)])
    return col, g.math('MULTIPLY', cob, grano)

def mat_porcelana(nombre, manchas=False, interior=False, z_borde=0.766):
    """Porcelana de laboratorio: vidriado crema con craquelado, desconchones en los cantos y suciedad; dentro, bizcocho mate."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    n1 = g.noise(P, 5.0, 4.0, 0.6)
    tonos = ('#d3cbbb', '#ded8cb') if interior else ('#e4dfd3', '#efebe2')
    color = g.mix(g.ramp(n1, [(0.35, 0.0), (0.7, 1.0)]), rgb(tonos[0]), rgb(tonos[1]))
    craq = g.ramp(g.voronoi(g.mapa(P, (1, 1, 1.3)), 34.0, 'DISTANCE_TO_EDGE'), [(0.0, 1.0), (0.03, 0.0)])
    craq = g.math('MULTIPLY', craq, g.ramp(g.noise(P, 4.0, 2.0), [(0.42, 0.0), (0.62, 1.0)]))
    color = g.mix(g.math('MULTIPLY', craq, 0.55), color, rgb('#8f826b'))
    rincon = g.hueco(0.03)
    color = g.mix(g.math('MULTIPLY', rincon, 0.55, clamp=True), color, rgb('#857a68'))
    edge, nbev = g.borde(0.003)
    desc = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 35.0, 4.0, 0.7)), [(1.25, 0.0), (1.32, 1.0)])
    color = g.mix(desc, color, rgb('#c9bea9'))
    uso = g.ramp(g.noise(P, 16.0, 5.0, 0.7), [(0.55, 0.0), (0.72, 0.6)])
    color = g.mix(uso, color, rgb('#bfb39e'))
    r0 = 0.74 if interior else 0.13
    rough = g.math('ADD', r0, g.math('MULTIPLY', n1, 0.08))
    rough = g.math('ADD', rough, g.math('MULTIPLY', g.math('ADD', craq, desc), 0.25))
    altura = g.math('SUBTRACT', g.math('MULTIPLY', n1, 0.1), g.math('ADD', g.math('MULTIPLY', craq, 0.4), g.math('MULTIPLY', desc, 0.6)))
    if interior:
        altura = g.math('ADD', altura, g.math('MULTIPLY', g.noise(P, 500.0, 2.0), 0.3))
    if manchas or interior:
        col, cob = pigmento(g, P, c, z_borde, interior)
        color = g.mix(cob, color, col)
        rough = g.mix(cob, rough, 0.93)
        altura = g.math('ADD', altura, g.math('MULTIPLY', cob, 0.5))
    g.cerrar(color, rough, 0.0, altura, nbev, fuerza=0.2, dist=0.0006)
    return g.mat

def mat_nitrilo(nombre):
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 12.0, 3.0, 0.5)
    color = g.mix(g.ramp(n1, [(0.35, 0.0), (0.7, 1.0)]), rgb('#2c5ccc'), rgb('#386ad8'))
    arr = g.noise(g.mapa(P, (90, 90, 25)), 1.0, 3.0, 0.6)
    pliegue = g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', arr, 0.5)), [(0.0, 1.0), (0.05, 0.0)])
    rincon = g.hueco(0.012)
    color = g.mix(g.math('MULTIPLY', rincon, 0.5, clamp=True), color, rgb('#132c66'))
    color = g.mix(g.math('MULTIPLY', pliegue, 0.25), color, rgb('#6f95e6'))
    rough = g.math('ADD', 0.4, g.math('ADD', g.math('MULTIPLY', n1, 0.12), g.math('MULTIPLY', pliegue, 0.1)))
    altura = g.math('ADD', g.math('MULTIPLY', pliegue, 0.6), g.math('MULTIPLY', g.noise(P, 700.0, 2.0), 0.15))
    g.cerrar(color, rough, 0.0, altura, None, fuerza=0.35, dist=0.0005)
    return g.mat

def mat_hierro(nombre):
    """Hierro fundido pintado de azul martelé, con la pintura pelada en los cantos y óxido."""
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 8.0, 4.0, 0.6)
    martillo = g.voronoi(P, 120.0, 'F1')
    color = g.mix(g.ramp(n1, [(0.35, 0.0), (0.7, 1.0)]), rgb('#1a2742'), rgb('#233559'))
    color = g.mix(g.math('MULTIPLY', martillo, 0.35), color, rgb('#1a2944'))
    edge, nbev = g.borde(0.006)
    w = g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.math('MULTIPLY', g.noise(P, 26.0, 6.0, 0.7), 0.9))
    pelado = g.ramp(w, [(1.0, 0.0), (1.1, 1.0)])
    oxido = g.mix(g.ramp(g.noise(P, 60.0, 5.0, 0.7), [(0.4, 0.0), (0.65, 1.0)]), rgb('#2e2925'), rgb('#7b4a26'))
    color = g.mix(pelado, color, oxido)
    puntos = g.ramp(g.noise(P, 45.0, 5.0, 0.7), [(0.6, 0.0), (0.66, 0.85)])
    color = g.mix(puntos, color, rgb('#6a3f22'))
    color = g.mix(g.math('MULTIPLY', g.hueco(0.03), 0.5, clamp=True), color, rgb('#141414'))
    rough = g.mix(pelado, g.math('ADD', 0.5, g.math('MULTIPLY', n1, 0.1)), 0.8)
    altura = g.math('SUBTRACT', g.math('ADD', g.math('MULTIPLY', martillo, 0.3), g.math('MULTIPLY', puntos, 0.3)), g.math('MULTIPLY', pelado, 0.5))
    g.cerrar(color, rough, 0.0, altura, nbev, fuerza=0.3, dist=0.0008)
    return g.mat

def mat_placa(nombre):
    """Placa de cromatografía: sílice blanca mate con tres bandas. Coordenadas del objeto: X ancho, Y alto desde el pie."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    color = g.mix(g.noise(P, 40.0, 3.0), rgb('#ece8de'), rgb('#f6f4ee'))
    for yc, col in ((0.225, '#6f9420'), (0.158, '#e9841a'), (0.091, '#8a1f4c')):
        dx = g.math('DIVIDE', c[0], 0.034); dy = g.math('DIVIDE', g.math('SUBTRACT', c[1], yc), 0.0125)
        d = g.math('SQRT', g.math('ADD', g.math('MULTIPLY', dx, dx), g.math('MULTIPLY', dy, dy)))
        d = g.math('ADD', d, g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 90.0, 3.0), 0.5), 0.35))
        color = g.mix(g.ramp(d, [(0.5, 0.92), (1.0, 0.0)]), color, rgb(col))
    edge, nbev = g.borde(0.0015)
    color = g.mix(g.math('MULTIPLY', edge, 0.6, clamp=True), color, rgb('#cfd3d0'))
    g.cerrar(color, 0.88, 0.0, g.noise(P, 900.0, 2.0), nbev, fuerza=0.15, dist=0.0002)
    return g.mat

def mat_cristal(nombre, base, absor, dens, ior=1.5, rough=0.01):
    m = nuevo_mat(nombre); t = m.node_tree; t.nodes.clear()
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); out = t.nodes.new('ShaderNodeOutputMaterial')
    b.inputs['Base Color'].default_value = base; b.inputs['Roughness'].default_value = rough
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = ior
    ab = t.nodes.new('ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value = absor; ab.inputs['Density'].default_value = dens
    t.links.new(b.outputs[0], out.inputs['Surface']); t.links.new(ab.outputs[0], out.inputs['Volume'])
    return m

PORCELANA = mat_porcelana('porcelana')
MORTERO = mat_porcelana('mortero', manchas=True)
MORTERO_INT = mat_porcelana('mortero_int', interior=True)
INOX = mat_aluminio('inox', ('#b9bbbe', '#e2e3e4'), 0.18)
FUNDICION = mat_aluminio('fundicion', ('#8a8c8e', '#a3a5a7'), 0.42)
HIERRO = mat_hierro('hierro')
NITRILO = mat_nitrilo('nitrilo')
TAPON = mat_plastico('tapon', '#0f0f10', '#18181a', 0.45, '#2c2c2e')
SURCO = mat_plastico('surco', '#3a352f', '#443e37', 0.6, '#4a443c', 0.1)
PLACA = mat_placa('placa')
VIDRIO = mat_cristal('vidrio', (0.97, 0.985, 0.98, 1), (0.85, 0.92, 0.9, 1), 0.6, 1.5)
LIQ = {k: mat_cristal('liquido_' + k, col, col, d, 1.36, 0.02) for k, col, d in
       (('verde', (0.22, 0.6, 0.08, 1), 40.0), ('ambar', (1.0, 0.5, 0.04, 1), 30.0), ('vino', (0.55, 0.02, 0.12, 1), 60.0))}
LENTE = mat_lente('#f4b450'); LAMPARA = mat_lampara('#E0A040', 4.0)

# ───────────────────────── ayudas ─────────────────────────
def marco(z, o=(0, 0, 0), pref=(1, 0, 0)):
    z = Vector(z).normalized()
    for x in (pref, (0, 0, 1), (1, 0, 0), (0, 1, 0)):
        if Vector(x).normalized().cross(z).length > 0.3: return frame(z, x, o)

def varilla(bm, A, B, r, n=20):
    A, B = Vector(A), Vector(B)
    merge(bm, bm_cyl(r, (B - A).length, n, 0.0008), marco(B - A, (A + B) / 2))

def bm_mariposa():
    """Tornillo de mariposa. Eje +Z, apoyado en z=0."""
    bm = bmesh.new()
    merge(bm, bm_cyl(0.0042, 0.03, 16, 0.0005), T(0, 0, 0.003))
    merge(bm, bm_cyl(0.0068, 0.008, 20, 0.001), T(0, 0, 0.022))
    for s in (-1, 1):
        merge(bm, bm_superelipsoide(0.011, 0.0024, 0.009, 0.55, 20, 12), T(s * 0.0135, 0, 0.027) @ R(-s * 18, 'Y'))
    return bm

def nuez(M, cuerpo_bm, tornillos_bm):
    """Nuez doble de aluminio fundido: dos taladros cruzados y dos tornillos de mariposa."""
    merge(cuerpo_bm, bm_box(0.034, 0.058, 0.034, 0.003), M)
    merge(cuerpo_bm, bm_cyl(0.008, 0.008, 18, 0.001), M @ T(0, -0.016, -0.019))
    merge(cuerpo_bm, bm_cyl(0.008, 0.008, 18, 0.001), M @ T(0.019, 0.016, 0) @ R(90, 'Y'))
    merge(tornillos_bm, bm_mariposa(), M @ T(0, -0.016, -0.023) @ R(180, 'X'))
    merge(tornillos_bm, bm_mariposa(), M @ T(0.023, 0.016, 0) @ R(90, 'Y'))

# ───────────────────────── jerarquía ─────────────────────────
raiz = vacio('mascota')
cuerpo = vacio('cuerpo', T(0, 0, 0.43), raiz)
Z_CUELLO = 0.815
cabeza = vacio('cabeza', T(0, 0, Z_CUELLO), cuerpo)

# ───────────────────────── cuerpo: el mortero ─────────────────────────
Z_BORDE = 0.766
EXT = [(0, 0.43), (0.125, 0.43), (0.132, 0.436), (0.132, 0.448), (0.126, 0.456), (0.15, 0.47), (0.19, 0.50), (0.225, 0.545),
       (0.252, 0.60), (0.268, 0.65), (0.276, 0.70), (0.278, 0.735), (0.276, 0.755), (0.27, 0.764), (0.262, Z_BORDE + 0.001), (0.256, Z_BORDE)]
INT = [(0.256, Z_BORDE), (0.252, 0.76), (0.245, 0.72), (0.23, 0.67), (0.2, 0.615), (0.15, 0.565), (0.08, 0.535), (0, 0.528)]
objeto('mortero', bm_lathe(EXT, 72, 0), MORTERO, None, cuerpo, sharp=50)
objeto('mortero_int', bm_lathe(INT, 72, 0), MORTERO_INT, None, cuerpo, sharp=50)
h = bm_cyl(0.04, Z_CUELLO + 0.01 - 0.54, 32, 0.002)
objeto('cuello', h, PORCELANA, T(0, 0, (0.54 + Z_CUELLO + 0.01) / 2), cuerpo)
# la mano del mortero, apoyada dentro y asomando por la izquierda
MANO_M = [(0, 0), (0.03, 0.004), (0.042, 0.02), (0.045, 0.04), (0.04, 0.07), (0.03, 0.11), (0.026, 0.2), (0.027, 0.33), (0.031, 0.36),
          (0.03, 0.375), (0.02, 0.382), (0, 0.384)]
objeto('mano_mortero', bm_lathe(MANO_M, 40, 0), PORCELANA, marco((0.45, 0.12, 0.885), (0.10, 0.03, 0.552)), cuerpo)

# ───────────────────────── cabeza: el crisol ─────────────────────────
PERFIL_CAB = [(0.80, 0.193), (0.81, 0.197), (0.84, 0.19), (0.95, 0.17), (0.995, 0.162), (1.05, 0.15), (1.083, 0.141), (1.101, 0.128), (1.11, 0.105)]
CAB = [(0, Z_CUELLO + 0.02), (0.168, Z_CUELLO + 0.02), (0.176, 0.80)] + [(r, z) for z, r in PERFIL_CAB] + [(0, 1.11)]
objeto('cabeza_porcelana', bm_lathe(CAB, 72, 0), PORCELANA, None, cabeza, sharp=40)

def rH(z):
    for (z0, r0), (z1, r1) in zip(PERFIL_CAB, PERFIL_CAB[1:]):
        if z0 <= z <= z1: return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return PERFIL_CAB[-1][1]

def sup(x, z, off=0.0):
    """Punto de la cara del crisol en (x, z) y su normal hacia fuera."""
    r = rH(z); y = -sqrt(max(r * r - x * x, 1e-8))
    dr = (rH(z + 0.002) - rH(z - 0.002)) / 0.004
    n = Vector((x / r, y / r, -dr)).normalized()
    return Vector((x, y, z)) + n * off, n

aros = bmesh.new()
AR = [(0.036, -0.004), (0.036, 0.008), (0.040, 0.0135), (0.048, 0.0145), (0.0525, 0.0105), (0.0538, 0.003), (0.0538, -0.004)]
LEN = [(0, 0.0105), (0.02, 0.0098), (0.033, 0.0075), (0.0366, 0.004), (0.0366, -0.004), (0, -0.004)]
for lado, nom in ((-1, 'R'), (1, 'L')):
    p, n = sup(lado * 0.082, 0.915)
    M = frame(n, (1, 0, 0), p) @ Matrix.Scale(1.12, 4)
    merge(aros, bm_lathe(AR, 48, 0.0006), M)
    objeto('lente_' + nom, bm_lathe(LEN, 40, 0), LENTE, M, cabeza)
    objeto('lampara_' + nom, bm_cyl(0.031, 0.002, 32, 0), LAMPARA, M @ T(0, 0, -0.006), cabeza)
    # ceja: una espátula de laboratorio, con el extremo de dentro más bajo
    p, n = sup(lado * 0.086, 0.99, 0.009)
    Mc = frame(n, (1, 0, 0), p) @ R(-lado * 12, 'Z')
    c = bm_superelipsoide(0.047, 0.0105, 0.0026, 0.35, 32, 12)
    merge(c, bm_cyl(0.003, 0.012, 10, 0), T(0, 0, -0.006))
    objeto('ceja_' + nom, c, INOX, Mc, cabeza, sharp=60)
objeto('cabeza_aros', aros, INOX, None, cabeza, mundo=True)
pts = [sup(x, 0.862 + 0.012 * (x / 0.035) ** 2, -0.0005)[0] for x in [-0.035 + 0.07 * k / 12 for k in range(13)]]
objeto('sonrisa', bm_tubo(pts, [0.0033] * 13, 12), SURCO, None, cabeza, mundo=True)

# ───────────────────────── brazos ─────────────────────────
PUNO_NITRILO = [(0.0, -0.065), (0.036, -0.065), (0.0395, -0.062), (0.0395, -0.05), (0.037, -0.02), (0.036, 0.01), (0.036, 0.03),
                (0.031, 0.046), (0.0, 0.048)]
nueces = bmesh.new(); tornillos = bmesh.new()

def brazo(nom, sx, E, W, angs, pulgar):
    """Varilla del costado del mortero a la nuez del hombro, brazo, nuez del codo, antebrazo y guante (palma arriba)."""
    S = Vector((sx * 0.31, -0.03, 0.62)); E, W = Vector(E), Vector(W)
    d2 = (W - E).normalized()
    Yh = Vector((0, 0, 1)); Zh = (d2 - d2.dot(Yh) * Yh).normalized(); Xh = Yh.cross(Zh)
    Mh = ejes(Xh, Yh, Zh, W)
    b = bmesh.new()
    varilla(b, (sx * 0.24, -0.03, 0.62), S, 0.012)
    varilla(b, S, E, 0.011); varilla(b, E, W - d2 * 0.02, 0.011)
    ob = objeto('brazo_' + nom, b, INOX, None, cuerpo, mundo=True)
    nuez(marco(E - S, S, (sx, 0, 0)), nueces, tornillos)
    nuez(marco(W - E, E, E - S), nueces, tornillos)
    lado = 1 if Xh.x * sx > 0 else -1                                 # el pulgar, hacia fuera
    m = mano(nom, Mh, lado, lambda i, mcp, largos: juntas_flex(mcp, largos, angs), pulgar, ob, NITRILO, PUNO_NITRILO, 0.86)
    return Mh, m

# derecha: la gradilla con los tres viales, sobre la palma
M_R, mano_R = brazo('R', -1, (-0.44, -0.10, 0.70), (-0.42, -0.25, 0.72), (30, 45, 30), ((0.055, 0.03, 0.08), (0.05, 0.05, 0.125)))
# izquierda: la placa de cromatografía, de pie sobre la palma
M_L, mano_L = brazo('L', 1, (0.40, -0.07, 0.47), (0.35, -0.21, 0.48), (40, 55, 35), ((0.06, 0.03, 0.08), (0.058, 0.05, 0.122)))
objeto('nueces', nueces, FUNDICION, None, cuerpo, mundo=True)
objeto('tornillos', tornillos, INOX, None, cuerpo, mundo=True)

# ── gradilla de alambre inox con tres viales de rosca ──
Xh, Yh, Zh = (M_R.col[i].xyz for i in range(3))
M_G = ejes(Xh, -Zh, Yh, M_R @ Vector((0, 0.022, 0.075))) @ Matrix.Scale(1.35, 4)
g = bmesh.new()
merge(g, bm_box(0.2, 0.048, 0.003, 0.001), T(0, 0, 0.0015))
aro = [(0.098, 0.022), (-0.098, 0.022), (-0.098, -0.022), (0.098, -0.022), (0.098, 0.022)]
merge(g, bm_tubo([(x, y, 0.05) for x, y in aro], [0.0019] * 5, 8, punta=False))
for x in (-0.0315, 0.0315):
    merge(g, bm_tubo([(x, -0.022, 0.05), (x, 0.022, 0.05)], [0.0017] * 2, 8, punta=False))
for x, y in aro[:4]:
    varilla(g, (x, y, 0), (x, y, 0.05), 0.002, 8)
gradilla = objeto('gradilla', g, INOX, M_G, mano_R, sharp=50)
VIAL = [(0, 0), (0.017, 0), (0.0185, 0.002), (0.0185, 0.072), (0.0165, 0.076), (0.0165, 0.084), (0.015, 0.084), (0.015, 0.075),
        (0.0168, 0.071), (0.0168, 0.0025), (0, 0.0025)]
LIQUIDO = [(0, 0.0027), (0.0165, 0.0027), (0.0165, 0.058), (0, 0.058)]
viales = bmesh.new(); tapones = bmesh.new()
for x, k in ((-0.064, 'verde'), (0.0, 'ambar'), (0.064, 'vino')):
    merge(viales, bm_lathe(VIAL, 40, 0), T(x, 0, 0.003))
    objeto('liquido_' + k, bm_lathe(LIQUIDO, 40, 0), LIQ[k], M_G @ T(x, 0, 0.003), gradilla)
    t = bm_cyl(0.0198, 0.026, 48, 0)
    for v in t.verts:
        rr = Vector((v.co.x, v.co.y)).length
        if rr > 0.015:
            k_ = round((math.atan2(v.co.y, v.co.x) % (2 * pi)) / (2 * pi) * 48)
            f = 1.0 if k_ % 2 else 0.955
            v.co.x *= f; v.co.y *= f
    bevel(t, 0.0012, 2, 60)
    merge(tapones, t, T(x, 0, 0.003 + 0.087))
objeto('viales', viales, VIDRIO, M_G, gradilla)
objeto('tapones', tapones, TAPON, M_G, gradilla)

# ── placa de cromatografía en capa fina ──
Xh, Yh, Zh = (M_L.col[i].xyz for i in range(3))
p = bm_box(0.09, 0.30, 0.004, 0.0006); bmesh.ops.translate(p, vec=(0, 0.15, 0), verts=p.verts)
objeto('placa', p, PLACA, ejes(Xh, Yh, Zh, M_L @ Vector((0, 0.022, 0.088))), mano_L, sharp=50)

# ───────────────────────── piernas y pies ─────────────────────────
pr = bmesh.new(); pn = bmesh.new(); pt = bmesh.new()
for nom, sx in (('R', -1), ('L', 1)):
    x = sx * 0.1
    varilla(pr, (x, 0, 0.098), (x, 0, 0.445), 0.013)
    merge(pr, bm_cyl(0.022, 0.012, 24, 0.001), T(x, 0, 0.428))
    nuez(marco((0, 0, 1), (x, 0, 0.27), (sx, -0.4, 0)), pn, pt)
    giro = sx * 8
    Mp = R(giro, 'Z')
    o = Vector((x, 0, 0)) - Mp.to_3x3() @ Vector((0, 0.04, 0))
    pie = bm_box(0.17, 0.23, 0.07, 0.006, 3)
    for v in pie.verts:
        if v.co.z > 0: v.co.x *= 0.9; v.co.y *= 0.93
    bmesh.ops.translate(pie, vec=(0, 0, 0.035), verts=pie.verts)
    merge(pie, bm_cyl(0.03, 0.03, 32, 0.003), T(0, 0.04, 0.083))
    objeto('pie_' + nom, pie, HIERRO, T(*o) @ Mp, raiz, sharp=40)
objeto('piernas', pr, INOX, None, raiz, mundo=True)
objeto('piernas_nueces', pn, FUNDICION, None, raiz, mundo=True)
objeto('piernas_tornillos', pt, INOX, None, raiz, mundo=True)

print('CSIC: modelo listo,', len([o for o in scene.objects if o.type == 'MESH']), 'mallas')

# ───────────────────────── vista previa y exportación ─────────────────────────
if '--preview' in ARGS:
    extra = {}
    if '--cam' in ARGS:
        v = [float(x) for x in ARGS[ARGS.index('--cam') + 1].split(',')]
        extra = dict(cam_pos=tuple(v[0:3]), mira=tuple(v[3:6]), lente=v[6])
    if '--samples' in ARGS: extra['samples'] = int(ARGS[ARGS.index('--samples') + 1])
    extra.setdefault('mira', (0.0, 0, 0.58)); extra.setdefault('lente', 85)
    scene.view_settings.exposure = -0.6
    preview(ARGS[ARGS.index('--preview') + 1], **extra)

GRUPOS = {
    'porcelana': (2048, ['mortero', 'mortero_int', 'cuello', 'mano_mortero', 'cabeza_porcelana']),
    'metal':     (2048, ['brazo_R', 'brazo_L', 'nueces', 'tornillos', 'piernas', 'piernas_nueces', 'piernas_tornillos',
                         'gradilla', 'cabeza_aros', 'ceja_R', 'ceja_L']),
    'guantes':   (2048, ['mano_R', 'mano_L']),
    'piezas':    (1024, ['pie_R', 'pie_L', 'tapones', 'placa', 'sonrisa']),
}
SIN_HORNEAR = ('vidrio', 'liquido_verde', 'liquido_ambar', 'liquido_vino', 'lente', 'lampara')
if '--export' in ARGS:
    exportar(GRUPOS, SIN_HORNEAR, SALIDA, 'mascota-csic')
