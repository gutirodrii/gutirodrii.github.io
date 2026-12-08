# Base común de las cuatro mascotas de las apps en Rust (gutishell, gutifinder, gutimail, gutiAIUSAGE): un robot
# pequeño mecanizado en aluminio anodizado gris claro, con aristas achaflanadas, tornillería Allen negra, rodamientos a
# la vista, ojos de lente con luz blanca fría (#E6EEF5) en aros pulidos, cejas de goma negra y una sonrisa.
# Cada mascota importa esto, construye su cuerpo con `cuerpo_caja(...)` (o el suyo) y añade lo que lleva.
# Medidas en metros. Mira hacia -Y; su derecha es -X.

import sys, os, importlib
AQUI = os.path.dirname(os.path.abspath(__file__))
if AQUI not in sys.path: sys.path.insert(0, AQUI)
import piezas
from piezas import *

BLANCO_FRIO = '#E6EEF5'

# ───────────────────────── materiales ─────────────────────────
def mat_mecanizado(nombre, tono=('#c3c7cb', '#d5d8db'), rough0=0.26):
    """Aluminio anodizado mecanizado: arcos finos de la fresa, rayas, aristas achaflanadas brillantes, huellas."""
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 7.0, 4.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.7, 1.0)]), rgb(tono[0]), rgb(tono[1]))
    arcos = g.ramp(g.math('SINE', g.math('MULTIPLY', g.voronoi(P, 8.0, 'F1'), 700.0)), [(-1.0, 0.0), (1.0, 1.0)])
    color = g.mix(g.math('MULTIPLY', arcos, 0.06), color, rgb('#e2e4e6'))
    ray = rayas(g, 110.0, 0.7)
    color = g.mix(g.math('MULTIPLY', ray, 0.45), color, rgb('#eceef0'))
    edge, nbev = g.borde(0.0025)
    brillo = g.ramp(g.math('MULTIPLY', edge, 6.0), [(0.3, 0.0), (0.9, 1.0)])
    color = g.mix(g.math('MULTIPLY', brillo, 0.5), color, rgb('#f0f2f4'))
    rincon = g.math('MULTIPLY', g.hueco(0.015), 0.7, clamp=True)
    color = g.mix(rincon, color, rgb('#35373a'))
    huella = g.ramp(g.noise(P, 14.0, 5.0, 0.7), [(0.56, 0.0), (0.72, 1.0)])
    rough = g.math('ADD', rough0, g.math('ADD', g.math('MULTIPLY', n1, 0.06), g.math('MULTIPLY', arcos, 0.06)))
    rough = g.math('ADD', g.math('SUBTRACT', rough, g.math('MULTIPLY', brillo, 0.16)), g.math('ADD', g.math('MULTIPLY', huella, 0.12), g.math('MULTIPLY', rincon, 0.3)))
    metal = g.math('SUBTRACT', 1.0, g.math('MULTIPLY', rincon, 0.5))
    altura = g.math('SUBTRACT', g.math('MULTIPLY', arcos, 0.05), g.math('MULTIPLY', ray, 0.4))
    g.cerrar(color, rough, metal, altura, nbev, fuerza=0.15, dist=0.0004)
    return g.mat

def mat_emision(nombre, color, fuerza):
    m = nuevo_mat(nombre); t = m.node_tree; t.nodes.clear()
    em = t.nodes.new('ShaderNodeEmission'); out = t.nodes.new('ShaderNodeOutputMaterial')
    em.inputs['Color'].default_value = rgb(color); em.inputs['Strength'].default_value = fuerza
    t.links.new(em.outputs[0], out.inputs['Surface'])
    return m

ALU = mat_mecanizado('aluminio')
PULIDO = mat_aluminio('pulido', ('#cdd0d3', '#e7e9eb'), 0.1)
ACERO = mat_aluminio('acero', ('#a9acaf', '#cfd2d4'), 0.14)
NEGRO = mat_aluminio('negro', ('#151618', '#202224'), 0.34)          # acero pavonado de los Allen, jaulas, aletas oscuras
GOMA = mat_plastico('goma', '#0e0e0f', '#161618', 0.62, '#2a2b2d', 0.2)
LENTE = mat_lente('#dde6ee'); LAMPARA = mat_lampara(BLANCO_FRIO, 9.0)

# ───────────────────────── piezas por objeto ─────────────────────────
# Las piezas se acumulan por objeto final (un material por objeto, como pide el horneado) y se vuelcan al final.
COL = {}
DEF = {}
def grupo(nombre, mat, padre):
    DEF[nombre] = (mat, padre)
def add(nombre, bm, M=None):
    if nombre not in COL: COL[nombre] = bmesh.new()
    merge(COL[nombre], bm, M)
def volcar():
    obs = {}
    for nombre, bm in COL.items():
        mat, padre = DEF[nombre]
        obs[nombre] = objeto(nombre, bm, mat, WM[padre.name], padre, sharp=35, mundo=True)
    COL.clear()
    return obs

# ───────────────────────── geometría ─────────────────────────
XZ_Y = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # (u, v, w) -> (u, w, v)
YZ_X = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # (u, v, w) -> (w, u, v)

def octogono(a, b, c):
    ha, hb = a / 2, b / 2
    if not c: return [(-ha, -hb), (ha, -hb), (ha, hb), (-ha, hb)]
    return [(-ha + c, -hb), (ha - c, -hb), (ha, -hb + c), (ha, hb - c), (ha - c, hb), (-ha + c, hb), (-ha, hb - c), (-ha, -hb + c)]

def bloque(sx, sy, sz, chaflan=0.0, bisel=0.003, eje='y'):
    """Bloque mecanizado centrado: esquinas achaflanadas vistas desde Y (o desde X con eje='x') y aristas achaflanadas."""
    if eje == 'y':
        bm = bm_prisma(octogono(sx, sz, chaflan), -sy / 2, sy / 2); bmesh.ops.transform(bm, matrix=XZ_Y, verts=bm.verts)
    else:
        bm = bm_prisma(octogono(sy, sz, chaflan), -sx / 2, sx / 2); bmesh.ops.transform(bm, matrix=YZ_X, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bisel: bevel(bm, bisel, 1, 30)
    return bm

def rect_redondo(a, b, r, n=6):
    pts = []
    for cx, cy, a0 in ((a / 2 - r, b / 2 - r, 0), (-a / 2 + r, b / 2 - r, 90), (-a / 2 + r, -b / 2 + r, 180), (a / 2 - r, -b / 2 + r, 270)):
        for k in range(n + 1):
            t = radians(a0 + 90 * k / n); pts.append((cx + r * cos(t), cy + r * sin(t)))
    return pts

def marco(z, o=(0, 0, 0), pref=(1, 0, 0)):
    z = Vector(z).normalized()
    for x in (pref, (0, 0, 1), (1, 0, 0), (0, 1, 0)):
        if Vector(x).normalized().cross(z).length > 0.3: return frame(z, x, o)

def allen(nombre, p, n, r=0.0085):
    add(nombre, bm_boton(r, r * 0.55), marco(n, p))

def rodamiento(r, ancho, M, acero, negro, n=None):
    """Rodamiento de bolas a la vista. Eje Z local; la cara vista en z=+ancho/2."""
    a = ancho / 2
    add(acero, bm_lathe([(r * 0.8, -a), (r, -a), (r, a), (r * 0.8, a), (r * 0.8, -a)], 40, 0.0006), M)
    add(acero, bm_lathe([(r * 0.3, -a), (r * 0.5, -a), (r * 0.5, a), (r * 0.3, a), (r * 0.3, -a)], 32, 0.0005), M)
    rb = r * 0.135; n = n or max(7, int(2 * pi * r * 0.65 / (rb * 2.25)))
    for k in range(n):
        t = 2 * pi * k / n; b = bmesh.new()
        bmesh.ops.create_uvsphere(b, u_segments=12, v_segments=8, radius=rb)
        add(acero, b, M @ T(r * 0.65 * cos(t), r * 0.65 * sin(t), a * 0.15))
    add(negro, bm_lathe([(r * 0.56, -a * 0.8), (r * 0.74, -a * 0.8), (r * 0.74, a * 0.05), (r * 0.56, a * 0.05), (r * 0.56, -a * 0.8)], 40, 0), M)
    add(negro, bm_boton(r * 0.28, r * 0.16), M @ T(0, 0, a - r * 0.02))

def eslabon(nombre, A, B, ancho, grueso, normal):
    """Pletina de extremos redondos de A a B, con la cara mirando a normal."""
    A, B = Vector(A), Vector(B); d = B - A; L = d.length; d.normalize()
    z = Vector(normal); z = (z - z.dot(d) * d).normalized(); y = z.cross(d)
    r = ancho / 2; pts = []
    for k in range(13): t = radians(-90 + 180 * k / 12); pts.append((L + r * cos(t), r * sin(t)))
    for k in range(13): t = radians(90 + 180 * k / 12); pts.append((r * cos(t), r * sin(t)))
    bm = bm_prisma(pts, -grueso / 2, grueso / 2); bevel(bm, 0.0018, 1, 30)
    add(nombre, bm, ejes(d, y, z, A))

# ───────────────────────── mano ─────────────────────────
def mano_robot(nombre, negro, M, lado, juntas_de, pulgar):
    """Mano mecanizada: palma achaflanada, falanges de bloque con ejes oscuros en los nudillos y pulgar de dos piezas.
    Coordenadas de la mano como en piezas.mano: muñeca en el origen, dedos +Z, palma +Y, pulgar en +X·lado."""
    add(nombre, bloque(0.084, 0.034, 0.078, 0.01, 0.0025), M @ T(0, 0.002, 0.07))
    add(nombre, bm_cyl(0.021, 0.04, 32, 0.002), M @ T(0, 0, 0.012))
    add(negro, bm_cyl(0.0225, 0.006, 32, 0.0005), M @ T(0, 0, 0.026))
    for i, (x, z, largos, r) in enumerate(DEDOS):
        mcp = Vector((lado * x, 0.0, z - 0.006))
        js = juntas_de(i, mcp, largos)
        for k, (a, b) in enumerate(zip(js, js[1:])):
            d = b - a; L = d.length
            add(nombre, bloque(0.0175, 0.018, L - 0.0035, 0.0, 0.0018), M @ frame(d, (1, 0, 0), (a + b) / 2))
            add(negro, bm_cyl(0.0058, 0.0195, 16, 0.0005), M @ frame((1, 0, 0), (0, 1, 0), a))
    T0 = Vector((lado * 0.04, 0.012, 0.05)); C, P = Vector(pulgar[0]), Vector(pulgar[1]); C.x *= lado; P.x *= lado
    add(nombre, bloque(0.03, 0.03, 0.04, 0.006, 0.002), M @ T(lado * 0.036, 0.01, 0.045))
    for a, b in ((T0, C), (C, P)):
        d = b - a; L = d.length
        add(nombre, bloque(0.019, 0.019, L - 0.004, 0.0, 0.0018), M @ frame(d, (1, 0, 0), (a + b) / 2))
        add(negro, bm_cyl(0.0062, 0.021, 16, 0.0005), M @ frame((0, 0, 1) if abs(d.normalized().z) < 0.9 else (1, 0, 0), (1, 0, 0), a))

# ───────────────────────── esqueleto: cabeza, brazos, piernas ─────────────────────────
def esqueleto(cab=(0.45, 0.31, 0.355), z_cab=0.655, cuerpo_z=(0.31, 0.64)):
    """Crea la jerarquía y la cabeza. Devuelve (raiz, cuerpo, cabeza)."""
    raiz = vacio('mascota')
    cuerpo = vacio('cuerpo', T(0, 0, cuerpo_z[0]), raiz)
    cabeza = vacio('cabeza', T(0, 0, z_cab), cuerpo)
    for n_, m_, p_ in (('cabeza_alu', ALU, cabeza), ('cabeza_acero', PULIDO, cabeza), ('cabeza_negro', NEGRO, cabeza),
                       ('cuerpo_alu', ALU, cuerpo), ('cuerpo_acero', ACERO, cuerpo), ('cuerpo_negro', NEGRO, cuerpo),
                       ('piernas_alu', ALU, raiz), ('piernas_acero', ACERO, raiz), ('piernas_negro', NEGRO, raiz), ('suelas', GOMA, raiz)):
        grupo(n_, m_, p_)
    W, D, H = cab; Z = z_cab
    MC = WM['cabeza']
    add('cabeza_alu', bloque(W, D, H, 0.052, 0.007), T(0, 0, Z + H / 2))
    yf = -D / 2
    # tornillos del frente, los costados y la espalda
    for x, z in ((-W / 2 + 0.042, H - 0.022), (W / 2 - 0.042, H - 0.022), (-W / 2 + 0.042, 0.022), (W / 2 - 0.042, 0.022),
                 (-W / 2 + 0.024, H * 0.5), (W / 2 - 0.024, H * 0.5)):
        allen('cabeza_negro', (x, yf, Z + z), (0, -1, 0))
        allen('cabeza_negro', (x, -yf, Z + z), (0, 1, 0))
    for sx in (-1, 1):
        for y, z in ((-D / 2 + 0.03, 0.075), (D / 2 - 0.03, 0.075), (-D / 2 + 0.03, H - 0.075), (D / 2 - 0.03, H - 0.075)):
            allen('cabeza_negro', (sx * W / 2, y, Z + z), (sx, 0, 0), 0.007)
        # orejas: alojamiento con un rodamiento a la vista
        eje = Vector((sx, 0, 0)); p = Vector((sx * W / 2, 0.0, Z + H * 0.5))
        add('cabeza_negro', bm_cyl(0.064, 0.006, 48, 0.001), marco(eje, p + eje * 0.003))
        add('cabeza_alu', bm_cyl(0.058, 0.03, 48, 0.003), marco(eje, p + eje * 0.019))
        rodamiento(0.044, 0.014, marco(eje, p + eje * 0.031), 'cabeza_acero', 'cabeza_negro')
    # ojos
    for lado, nom in ((-1, 'R'), (1, 'L')):
        p = (lado * W * 0.275, yf, Z + H * 0.44)
        M = frame((0, -1, 0), (1, 0, 0), p) @ Matrix.Scale(1.3, 4)
        AR = [(0.036, -0.004), (0.036, 0.008), (0.040, 0.0135), (0.048, 0.0145), (0.0525, 0.0105), (0.0538, 0.003), (0.0538, -0.004)]
        LEN = [(0, 0.0105), (0.02, 0.0098), (0.033, 0.0075), (0.0366, 0.004), (0.0366, -0.004), (0, -0.004)]
        add('cabeza_acero', bm_lathe(AR, 56, 0.0005), M)
        add('cabeza_negro', bm_lathe([(0.0535, -0.002), (0.058, -0.002), (0.058, 0.0035), (0.0535, 0.0035), (0.0535, -0.002)], 56, 0), M)
        add('cabeza_negro', bm_cyl(0.0362, 0.0012, 40, 0), M @ T(0, 0, 0.0006))
        objeto('lente_' + nom, bm_lathe(LEN, 40, 0), LENTE, M, cabeza, mundo=False)
        objeto('lampara_' + nom, bm_cyl(0.0125, 0.0012, 32, 0), LAMPARA, M @ T(0, 0, 0.0016), cabeza)
        # ceja de goma negra, arqueada; el origen en su centro para poder moverla
        xc = lado * W * 0.275; zc = Z + H * 0.76
        Mc = T(xc, yf - 0.004, zc) @ R(lado * 4, 'Y')
        pts = [Vector((u, 0, 0.012 * (1 - (u / 0.05) ** 2))) for u in [-0.05 + 0.1 * k / 14 for k in range(15)]]
        b = bm_tubo(pts, [0.0105] * 15, 16); bmesh.ops.scale(b, vec=(1, 0.55, 1), verts=b.verts)
        objeto('ceja_' + nom, b, GOMA, Mc, cabeza, sharp=80)
    pts = [Vector((u, yf + 0.0012, Z + H * 0.2 + 0.016 * (u / 0.055) ** 2)) for u in [-0.055 + 0.11 * k / 16 for k in range(17)]]
    b = bm_tubo(pts, [0.006] * 17, 12)
    objeto('sonrisa', b, GOMA, MC, cabeza, mundo=True, sharp=80)
    # cuello: aletas oscuras entre cabeza y cuerpo
    for k in range(3):
        add('cuerpo_negro', bloque(0.22, 0.15, 0.0035, 0.0, 0.0008), T(0, 0, cuerpo_z[1] + 0.0035 + k * 0.0055))
    return raiz, cuerpo, cabeza

def cuerpo_caja(W, D, z0, z1, chaflan=0.035):
    """Caja del cuerpo, con tornillos en las esquinas del frente y de la espalda."""
    add('cuerpo_alu', bloque(W, D, z1 - z0, chaflan, 0.006), T(0, 0, (z0 + z1) / 2))
    for sy in (-1, 1):
        for sx in (-1, 1):
            for zz in (z0 + 0.025, z1 - 0.025):
                allen('cuerpo_negro', (sx * (W / 2 - 0.028), sy * D / 2, zz), (0, sy, 0))

def brazo(nom, sx, S, E, W, Mh, lado, juntas_de, pulgar):
    """Hombro con rodamiento en el costado, pletina del brazo por fuera, antebrazo achaflanado y mano."""
    S, E, W = Vector(S), Vector(E), Vector(W)
    eje = Vector((sx, 0, 0))
    add('cuerpo_negro', bm_cyl(0.054, 0.005, 48, 0.0008), marco(eje, S + eje * 0.0025))
    add('cuerpo_alu', bm_cyl(0.05, 0.022, 48, 0.003), marco(eje, S + eje * 0.016))
    rodamiento(0.036, 0.012, marco(eje, S + eje * 0.027), 'cuerpo_acero', 'cuerpo_negro')
    d2 = (W - E).normalized()
    fuera = eje * 0.034
    A = S + eje * 0.04; B = E + fuera
    eslabon('cuerpo_alu', A, B, 0.046, 0.012, eje)
    rodamiento(0.019, 0.008, marco(eje, B + eje * 0.009), 'cuerpo_acero', 'cuerpo_negro')
    rodamiento(0.019, 0.008, marco(eje, A + eje * 0.009), 'cuerpo_acero', 'cuerpo_negro')
    L2 = (W - E).length
    add('cuerpo_alu', bloque(0.05, 0.052, L2 - 0.012, 0.009, 0.0028), frame(d2, eje.cross(d2), E + d2 * (L2 / 2 - 0.004)))
    add('cuerpo_alu', bm_cyl(0.028, 0.05, 40, 0.003), marco(eje, E))
    grupo('mano_' + nom, ALU, bpy.data.objects['cuerpo'])
    mano_robot('mano_' + nom, 'cuerpo_negro', Mh, lado, juntas_de, pulgar)

def piernas(x=0.085, z_cadera=0.31):
    for nom, sx in (('R', -1), ('L', 1)):
        X = sx * x
        add('piernas_alu', bloque(0.078, 0.086, 0.05, 0.008, 0.003), T(X, 0, z_cadera - 0.012))
        add('piernas_alu', bloque(0.066, 0.074, 0.095, 0.01, 0.003), T(X, 0, 0.222))
        add('piernas_negro', bm_cyl(0.03, 0.07, 32, 0.002), marco((1, 0, 0), (X, 0, 0.168)))
        add('piernas_alu', bloque(0.062, 0.07, 0.08, 0.01, 0.003), T(X, 0, 0.12))
        add('piernas_alu', bm_cyl(0.03, 0.074, 32, 0.003), marco((1, 0, 0), (X, 0, 0.074)))
        for zz in (0.168, 0.074):
            rodamiento(0.024, 0.01, marco((sx, 0, 0), (X + sx * 0.04, 0, zz)), 'piernas_acero', 'piernas_negro')
        add('piernas_alu', bloque(0.122, 0.19, 0.052, 0.02, 0.0035, eje='x'), T(X, -0.024, 0.012 + 0.026))
        add('suelas', bloque(0.126, 0.194, 0.012, 0.004, 0.0015, eje='x'), T(X, -0.024, 0.006))
        for y in (-0.095, 0.045):
            allen('piernas_negro', (X + sx * 0.061, y, 0.038), (sx, 0, 0), 0.0065)

def pose_preview(ARGS, nombre_por_defecto=None):
    if '--preview' not in ARGS: return
    extra = {}
    if '--cam' in ARGS:
        v = [float(x) for x in ARGS[ARGS.index('--cam') + 1].split(',')]
        extra = dict(cam_pos=tuple(v[0:3]), mira=tuple(v[3:6]), lente=v[6])
    if '--samples' in ARGS: extra['samples'] = int(ARGS[ARGS.index('--samples') + 1])
    extra.setdefault('mira', (0.0, 0, 0.5)); extra.setdefault('lente', 80)
    scene.view_settings.exposure = -0.6
    preview(ARGS[ARGS.index('--preview') + 1], **extra)
