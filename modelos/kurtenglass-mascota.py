# Mascota de Kurtenglass, modelada por código en Blender a partir de la hoja de vistas y la imagen en tres cuartos.
# Cabeza y cuerpo: dos bloques de vidrio con sus tapas de aluminio lacado antracita. Brazos y piernas: perfil de
# aluminio lacado con escuadras y tornillería inox. Pies: carros de una cortina de cristal sobre su carril.
# Guantes de cristalero, ventosa doble en la mano derecha y una tablet con un plano en la izquierda.
#
#   Blender -b -P kurtenglass-mascota.py -- --preview salida.png      vista previa (Cycles)
#   Blender -b -P kurtenglass-mascota.py -- --export                  hornea texturas y exporta el .glb
#
# Medidas en metros. La mascota mira hacia -Y (en glTF, hacia +Z). Su derecha es -X.
import bpy, bmesh, math, random, sys, os
from math import radians, sin, cos, pi, sqrt
from mathutils import Vector, Matrix, Quaternion, noise

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, '..', 'disenos', 'assets', 'tex')
SALIDA = os.path.join(AQUI, '..', 'disenos', 'assets', 'mascota-kurtenglass')
os.makedirs(SALIDA, exist_ok=True)
random.seed(7)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ───────────────────────── utilidades de malla ─────────────────────────
def bevel(bm, w, seg=2, angle=30):
    bm.normal_update()
    edges = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle() > radians(angle)]
    if edges:
        bmesh.ops.bevel(bm, geom=edges, offset=w, segments=seg, profile=0.5, affect='EDGES', clamp_overlap=True)

def merge(target, tmp, M=None):
    if M is not None:
        bmesh.ops.transform(tmp, matrix=M, verts=tmp.verts)
    me = bpy.data.meshes.new('tmp'); tmp.to_mesh(me); tmp.free()
    target.from_mesh(me); bpy.data.meshes.remove(me)

def T(x, y, z): return Matrix.Translation((x, y, z))
def R(deg, axis): return Matrix.Rotation(radians(deg), 4, axis)

def frame(z, xref, o=(0, 0, 0)):
    """Matriz con el eje Z local en la dirección z y el X local lo más cerca posible de xref."""
    z = Vector(z).normalized(); xref = Vector(xref)
    x = (xref - xref.dot(z) * z).normalized(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4()
    M.translation = Vector(o)
    return M

def ejes(x, y, z, o):
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = Vector(o)
    return M

def bm_box(sx, sy, sz, bev=0.003, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bev: bevel(bm, bev, seg)
    return bm

def bm_cyl(r, h, n=24, bev=0.0015, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if bev: bevel(bm, bev, 2, angle=40)
    return bm

def bm_lathe(perfil, steps=40, bev=0.0008, angle=30):
    """Sólido de revolución alrededor de Z a partir de puntos (radio, z)."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in perfil]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * pi, steps=steps)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bevel(bm, bev, 2, angle)
    return bm

def bm_prisma(pts, z0, z1, bev=0.0, angle=30):
    """Extruye un polígono (x, y) a lo largo de Z."""
    bm = bmesh.new()
    f = bm.faces.new([bm.verts.new((x, y, z0)) for x, y in pts])
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, 0, z1 - z0), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bevel(bm, bev, 2, angle)
    return bm

def bm_boton(r=0.0062, h=0.0034):
    """Tornillo de cabeza de botón con su hueco allen. Eje +Z, apoyado en z=0."""
    p = [(0.0, h * 0.42), (r * 0.36, h * 0.42), (r * 0.36, h * 0.93), (r * 0.62, h * 0.86), (r * 0.88, h * 0.62), (r, h * 0.28), (r, 0.0), (0.0, 0.0)]
    return bm_lathe(p, 20, 0)

def boton_at(bm, p, d, r=0.0062, h=0.0034):
    merge(bm, bm_boton(r, h), frame(d, (0.3, 0.5, 0.81), p))

def bm_tubo(pts, radios, segs=14, punta=True):
    """Tubo a lo largo de una polilínea 3D, con marcos de transporte paralelo. punta: remata el final en media esfera."""
    pts = [Vector(p) for p in pts]; radios = list(radios)
    if punta:
        t = (pts[-1] - pts[-2]).normalized(); r = radios[-1]; base = pts[-1]
        for k in (1, 2, 3, 4):
            a = radians(22 * k)
            pts.append(base + t * r * sin(a)); radios.append(max(r * cos(a), r * 0.12))
    n = len(pts)
    tans = [(pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
    a = Vector((1, 0, 0)) if abs(tans[0].x) < 0.9 else Vector((0, 1, 0))
    nr = (a - a.dot(tans[0]) * tans[0]).normalized()
    bm = bmesh.new(); rings = []
    for i in range(n):
        if i:
            nr = tans[i - 1].rotation_difference(tans[i]) @ nr
            nr = (nr - nr.dot(tans[i]) * tans[i]).normalized()
        b = tans[i].cross(nr)
        rings.append([bm.verts.new(pts[i] + radios[i] * (cos(2 * pi * k / segs) * nr + sin(2 * pi * k / segs) * b)) for k in range(segs)])
    for A, B in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((A[k], A[(k + 1) % segs], B[(k + 1) % segs], B[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def chaikin(pts, it=3):
    pts = [Vector(p) for p in pts]
    for _ in range(it):
        nuevo = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            nuevo += [a * 0.75 + b * 0.25, a * 0.25 + b * 0.75]
        nuevo.append(pts[-1]); pts = nuevo
    return pts

def bm_superelipsoide(rx, ry, rz, e=0.6, u=36, v=20):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=1)
    f = lambda c: math.copysign(abs(c) ** e, c)
    for vt in bm.verts:
        x, y, z = vt.co; vt.co = (rx * f(x), ry * f(y), rz * f(z))
    return bm

# ───────────────────────── objetos y jerarquía ─────────────────────────
WM = {}
def objeto(name, bm, mat, M=None, parent=None, sharp=35, mundo=False):
    """Crea el objeto. Con mundo=True la geometría viene en coordenadas de mundo y se pasa a las locales de M."""
    M = M or Matrix.Identity(4)
    if mundo: bmesh.ops.transform(bm, matrix=M.inverted(), verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=radians(sharp))
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    me.materials.append(mat)
    ob.rotation_mode = 'QUATERNION'
    colocar(ob, M, parent)
    return ob

def vacio(name, M=None, parent=None):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    ob.rotation_mode = 'QUATERNION'
    colocar(ob, M or Matrix.Identity(4), parent)
    return ob

def colocar(ob, M, parent=None):
    WM[ob.name] = M.copy()
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = WM[parent.name].inverted() @ M
    else:
        ob.matrix_basis = M

def aplicar(ob):
    """Aplica los modificadores del objeto a su malla."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    nueva = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    vieja = ob.data; ob.modifiers.clear(); ob.data = nueva; bpy.data.meshes.remove(vieja)

# ───────────────────────── materiales ─────────────────────────
def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def rgb(h):
    h = h.lstrip('#')
    return (lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)
def ident(socks, key): return next(s for s in socks if s.identifier == key)

class G:
    """Pequeña ayuda para montar nodos de material."""
    def __init__(s, mat):
        s.mat = mat; s.t = mat.node_tree; s.t.nodes.clear()
        s.P = s.n('ShaderNodeTexCoord').outputs['Object']
        s.geo = s.n('ShaderNodeNewGeometry')
    def n(s, typ, **kw):
        nd = s.t.nodes.new(typ)
        for k, v in kw.items(): setattr(nd, k, v)
        return nd
    def set(s, inp, v):
        if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, inp)
        elif isinstance(v, (int, float)) and inp.type == 'RGBA': inp.default_value = (v, v, v, 1)
        else: inp.default_value = v
    def math(s, op, a, b=0.0, c=0.0, clamp=False):
        nd = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        s.set(nd.inputs[0], a); s.set(nd.inputs[1], b)
        if len(nd.inputs) > 2: s.set(nd.inputs[2], c)
        return nd.outputs[0]
    def mix(s, fac, a, b, blend='MIX'):
        nd = s.n('ShaderNodeMix', data_type='RGBA', blend_type=blend)
        s.set(ident(nd.inputs, 'Factor_Float'), fac); s.set(ident(nd.inputs, 'A_Color'), a); s.set(ident(nd.inputs, 'B_Color'), b)
        return ident(nd.outputs, 'Result_Color')
    def mapa(s, vec, escala=(1, 1, 1), rot=(0, 0, 0), loc=(0, 0, 0)):
        nd = s.n('ShaderNodeMapping')
        s.t.links.new(vec, nd.inputs['Vector'])
        nd.inputs['Scale'].default_value = escala; nd.inputs['Rotation'].default_value = rot; nd.inputs['Location'].default_value = loc
        return nd.outputs[0]
    def noise(s, vec, scale, detail=4.0, rough=0.55):
        nd = s.n('ShaderNodeTexNoise')
        s.t.links.new(vec, nd.inputs['Vector'])
        nd.inputs['Scale'].default_value = scale; nd.inputs['Detail'].default_value = detail; nd.inputs['Roughness'].default_value = rough
        return nd.outputs[0]
    def voronoi(s, vec, scale, feature='F1', out='Distance'):
        nd = s.n('ShaderNodeTexVoronoi', feature=feature)
        s.t.links.new(vec, nd.inputs['Vector']); nd.inputs['Scale'].default_value = scale
        return nd.outputs[out]
    def ramp(s, val, stops, interp='LINEAR'):
        nd = s.n('ShaderNodeValToRGB'); cr = nd.color_ramp; cr.interpolation = interp
        while len(cr.elements) < len(stops): cr.elements.new(0.5)
        for e, (p, c) in zip(cr.elements, stops):
            e.position = p; e.color = c if isinstance(c, tuple) else (c, c, c, 1)
        s.t.links.new(val, nd.inputs[0])
        return nd.outputs[0]
    def xyz(s, vec):
        nd = s.n('ShaderNodeSeparateXYZ'); s.t.links.new(vec, nd.inputs[0])
        return nd.outputs
    def attr(s, nombre):
        nd = s.n('ShaderNodeAttribute'); nd.attribute_name = nombre
        return nd.outputs['Fac']
    def borde(s, radio=0.004, samples=6):
        """Máscara de aristas (0 en caras planas, >0 cerca de un canto) y la normal redondeada."""
        bev = s.n('ShaderNodeBevel', samples=samples); bev.inputs['Radius'].default_value = radio
        dot = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        s.t.links.new(bev.outputs[0], dot.inputs[0]); s.t.links.new(s.geo.outputs['Normal'], dot.inputs[1])
        return s.math('SUBTRACT', 1.0, dot.outputs['Value'], clamp=True), bev.outputs[0]
    def hueco(s, dist=0.03, samples=8):
        """1 en rincones y juntas, 0 en superficie abierta."""
        ao = s.n('ShaderNodeAmbientOcclusion', samples=samples); ao.inputs['Distance'].default_value = dist
        return s.math('SUBTRACT', 1.0, ao.outputs['AO'], clamp=True)
    def cerrar(s, color, rough, metal, altura, normal_base=None, fuerza=0.5, dist=0.001):
        bsdf = s.n('ShaderNodeBsdfPrincipled'); out = s.n('ShaderNodeOutputMaterial')
        s.set(bsdf.inputs['Base Color'], color); s.set(bsdf.inputs['Roughness'], rough); s.set(bsdf.inputs['Metallic'], metal)
        if altura is not None:
            bump = s.n('ShaderNodeBump'); bump.inputs['Strength'].default_value = fuerza; bump.inputs['Distance'].default_value = dist
            s.set(bump.inputs['Height'], altura)
            if normal_base is not None: s.t.links.new(normal_base, bump.inputs['Normal'])
            s.t.links.new(bump.outputs[0], bsdf.inputs['Normal'])
        elif normal_base is not None:
            s.t.links.new(normal_base, bsdf.inputs['Normal'])
        s.t.links.new(bsdf.outputs[0], out.inputs['Surface'])
        CANALES[s.mat.name] = dict(color=color, rough=rough, metal=metal, bsdf=bsdf, out=out, tree=s.t)
        return bsdf

CANALES = {}
def nuevo_mat(nombre):
    m = bpy.data.materials.new(nombre)
    try: m.use_nodes = True
    except Exception: pass
    return m

def rayas(g, escala, dens=0.9):
    """Arañazos finos: ruido muy estirado en dos direcciones, umbralizado a líneas."""
    tot = None
    for rot in ((0.3, 0.2, 0.4), (1.1, -0.5, 2.2)):
        q = g.mapa(g.P, (escala, escala * 0.012, escala * 0.012), rot)
        n = g.noise(q, 1.0, 3.0, 0.5)
        l = g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', n, 0.5)), [(0.0, 1.0), (0.012, 0.0)])
        tot = l if tot is None else g.math('MAXIMUM', tot, l)
    zona = g.ramp(g.noise(g.P, 7.0, 3.0, 0.5), [(0.5, 0.0), (0.7, dens)])
    return g.math('MULTIPLY', tot, zona)

def mat_lacado(nombre):
    """Aluminio lacado antracita: piel de naranja, arañazos, cantos pelados y polvo en las juntas."""
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 6.0, 4.0, 0.6)
    base = g.mix(g.ramp(n1, [(0.35, 0.0), (0.7, 1.0)]), rgb('#2b2e31'), rgb('#34383b'))
    edge, nbev = g.borde(0.0035)
    roce = g.noise(P, 22.0, 6.0, 0.7)
    w = g.math('ADD', g.math('MULTIPLY', edge, 6.0), g.math('MULTIPLY', roce, 0.9))
    pelado = g.ramp(w, [(1.28, 0.0), (1.34, 1.0)])
    alu = g.mix(g.noise(g.mapa(P, (300, 4, 4)), 1.0), rgb('#9fa1a2'), rgb('#c4c6c6'))
    ray = rayas(g, 90.0)
    color = g.mix(g.math('MULTIPLY', ray, 0.55), base, rgb('#5d6164'))
    color = g.mix(pelado, color, alu)
    polvo = g.math('MULTIPLY', g.hueco(0.025), g.ramp(g.noise(P, 30.0, 3.0), [(0.3, 0.2), (0.7, 0.9)]))
    color = g.mix(g.math('MULTIPLY', polvo, 0.55), color, rgb('#6e685f'))
    piel = g.noise(P, 520.0, 2.0, 0.5)
    rough = g.math('ADD', 0.46, g.math('MULTIPLY', n1, 0.12))
    rough = g.mix(pelado, rough, 0.3); rough = g.math('ADD', rough, g.math('MULTIPLY', polvo, 0.3))
    altura = g.math('ADD', g.math('MULTIPLY', piel, 0.25), g.math('MULTIPLY', ray, -0.5))
    altura = g.math('SUBTRACT', altura, g.math('MULTIPLY', pelado, 0.4))
    g.cerrar(color, rough, pelado, altura, nbev, fuerza=0.25, dist=0.0006)
    return g.mat

def mat_aluminio(nombre, tono=('#a9abad', '#cfd1d2'), rough0=0.3):
    """Aluminio en bruto, cepillado: vetas a lo largo de X, rayas y grasa en los rincones."""
    g = G(nuevo_mat(nombre)); P = g.P
    veta = g.noise(g.mapa(P, (6, 700, 700)), 1.0, 2.0, 0.5)
    mancha = g.noise(P, 9.0, 4.0, 0.6)
    color = g.mix(veta, rgb(tono[0]), rgb(tono[1]))
    color = g.mix(g.math('MULTIPLY', g.ramp(mancha, [(0.45, 0.0), (0.75, 1.0)]), 0.35), color, rgb('#7d7a74'))
    ray = rayas(g, 120.0, 1.0)
    color = g.mix(g.math('MULTIPLY', ray, 0.5), color, rgb('#e6e7e7'))
    rincon = g.hueco(0.02)
    color = g.mix(g.math('MULTIPLY', rincon, 0.7, clamp=True), color, rgb('#2c2a27'))
    edge, nbev = g.borde(0.002)
    rough = g.math('ADD', rough0, g.math('MULTIPLY', veta, 0.12))
    rough = g.math('ADD', rough, g.math('MULTIPLY', rincon, 0.4))
    altura = g.math('ADD', g.math('MULTIPLY', veta, 0.3), g.math('MULTIPLY', ray, -0.4))
    g.cerrar(color, rough, g.math('SUBTRACT', 1.0, g.math('MULTIPLY', rincon, 0.6)), altura, nbev, fuerza=0.2, dist=0.0005)
    return g.mat

def mat_plastico(nombre, c0, c1, rough0, gasto='#3a3b3d', bump=0.3):
    """Goma o plástico: grano fino, roce más claro en los cantos y suciedad en los poros."""
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 14.0, 4.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.35, 0.0), (0.7, 1.0)]), rgb(c0), rgb(c1))
    edge, nbev = g.borde(0.003)
    roce = g.math('MULTIPLY', g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 40.0, 3.0)), [(0.9, 0.0), (1.4, 1.0)]), 0.6)
    color = g.mix(roce, color, rgb(gasto))
    rincon = g.hueco(0.015)
    color = g.mix(g.math('MULTIPLY', rincon, 0.6, clamp=True), color, rgb('#0a0a0a'))
    grano = g.noise(P, 900.0, 2.0, 0.5)
    rough = g.math('ADD', rough0, g.math('MULTIPLY', n1, 0.1))
    rough = g.math('ADD', rough, g.math('MULTIPLY', roce, 0.15))
    g.cerrar(color, rough, 0.0, grano, nbev, fuerza=bump, dist=0.0003)
    return g.mat

def mat_guante(nombre):
    """Guante de punto gris con las yemas bañadas en nitrilo. El atributo 'bano' marca la parte bañada."""
    g = G(nuevo_mat(nombre)); P = g.P
    c = g.xyz(P)
    u = g.math('MULTIPLY', g.math('ADD', c[0], g.math('MULTIPLY', c[1], 0.6)), 950.0)    # columnas de punto
    v = g.math('MULTIPLY', c[2], 820.0)                                                # pasadas
    s_ = g.math('SUBTRACT', g.math('FRACT', u), 0.5)
    t = g.math('FRACT', g.math('ADD', v, g.math('MULTIPLY', g.math('ABSOLUTE', s_), 0.9)))
    punto = g.math('MULTIPLY', g.math('SUBTRACT', 1.0, g.math('ABSOLUTE', g.math('SUBTRACT', g.math('MULTIPLY', t, 2.0), 1.0))),
                   g.math('POWER', g.math('SUBTRACT', 1.0, g.math('ABSOLUTE', g.math('MULTIPLY', s_, 2.0))), 0.5))
    # elástico del puño: canalé a lo largo, solo por debajo de la muñeca
    ang = g.math('ARCTAN2', c[1], c[0])
    canale = g.math('MULTIPLY', g.math('ADD', g.math('SINE', g.math('MULTIPLY', ang, 44.0)), 1.0), 0.5)
    en_puno = g.ramp(c[2], [(0.018, 1.0), (0.03, 0.0)])
    pelusa = g.noise(P, 300.0, 4.0, 0.7)
    tono = g.noise(P, 9.0, 3.0, 0.6)
    tejido = g.mix(en_puno, punto, canale)
    lana = g.mix(g.ramp(tejido, [(0.0, 0.0), (0.8, 1.0)]), rgb('#65666a'), rgb('#909295'))
    lana = g.mix(g.math('MULTIPLY', pelusa, 0.3), lana, rgb('#a6a7a8'))
    lana = g.mix(g.math('MULTIPLY', g.ramp(tono, [(0.45, 0.0), (0.75, 1.0)]), 0.35), lana, rgb('#6f6a62'))   # mugre de obra
    bano = g.ramp(g.math('ADD', g.attr('bano'), g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 60.0, 3.0), 0.5), 0.5)), [(0.48, 0.0), (0.52, 1.0)])
    nitrilo = g.mix(g.math('MULTIPLY', g.ramp(punto, [(0.2, 0.0), (0.9, 1.0)]), 0.3), rgb('#3b3d42'), rgb('#4c4f55'))
    rincon = g.hueco(0.012)
    color = g.mix(bano, lana, nitrilo)
    color = g.mix(g.math('MULTIPLY', rincon, 0.65, clamp=True), color, rgb('#1d1d1e'))
    rough = g.mix(bano, g.math('ADD', 0.86, g.math('MULTIPLY', pelusa, 0.1)), 0.52)
    altura = g.mix(bano, g.math('ADD', tejido, g.math('MULTIPLY', pelusa, 0.35)), g.math('MULTIPLY', punto, 0.2))
    g.cerrar(color, rough, 0.0, altura, None, fuerza=0.45, dist=0.0006)
    return g.mat

def mat_vidrio(nombre='vidrio'):
    """Vidrio float: casi incoloro de cara, verde por el canto (absorción a lo largo del recorrido)."""
    m = nuevo_mat(nombre); t = m.node_tree; t.nodes.clear()
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); out = t.nodes.new('ShaderNodeOutputMaterial')
    b.inputs['Base Color'].default_value = (0.93, 0.98, 0.96, 1); b.inputs['Roughness'].default_value = 0.012
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.52
    ab = t.nodes.new('ShaderNodeVolumeAbsorption'); ab.inputs['Color'].default_value = (0.42, 0.8, 0.68, 1); ab.inputs['Density'].default_value = 3.6
    t.links.new(b.outputs[0], out.inputs['Surface']); t.links.new(ab.outputs[0], out.inputs['Volume'])
    return m

def mat_lente():
    m = nuevo_mat('lente'); t = m.node_tree; t.nodes.clear()
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); out = t.nodes.new('ShaderNodeOutputMaterial')
    b.inputs['Base Color'].default_value = rgb('#9ee8c4'); b.inputs['Roughness'].default_value = 0.04
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.5
    t.links.new(b.outputs[0], out.inputs['Surface'])
    return m

def mat_lampara():
    m = nuevo_mat('lampara'); t = m.node_tree; t.nodes.clear()
    em = t.nodes.new('ShaderNodeEmission'); out = t.nodes.new('ShaderNodeOutputMaterial')
    em.inputs['Color'].default_value = rgb('#3fd08c'); em.inputs['Strength'].default_value = 3.2
    t.links.new(em.outputs[0], out.inputs['Surface'])
    return m

def mat_imagen(nombre, ruta, emision=0.0, rough=0.5):
    m = nuevo_mat(nombre); t = m.node_tree; t.nodes.clear()
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); out = t.nodes.new('ShaderNodeOutputMaterial')
    im = t.nodes.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(ruta)
    t.links.new(im.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if emision:
        t.links.new(im.outputs['Color'], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = emision
    t.links.new(b.outputs[0], out.inputs['Surface'])
    return m

# ── imágenes: la pantalla de la tablet (un plano de cerramiento) y la etiqueta del paquete ──
def imagenes():
    import numpy as np
    W, H = 1024, 640
    a = np.zeros((H, W, 3), np.float32); a[:] = (0.05, 0.11, 0.095)        # valores en sRGB
    def lin_h(y, x0, x1, c, g=2):
        a[max(0, y - g // 2):y + (g + 1) // 2, min(x0, x1):max(x0, x1)] = c
    def lin_v(x, y0, y1, c, g=2):
        a[min(y0, y1):max(y0, y1), max(0, x - g // 2):x + (g + 1) // 2] = c
    def caja(x0, y0, x1, y1, c, g=2):
        lin_h(y0, x0, x1, c, g); lin_h(y1, x0, x1 + 1, c, g); lin_v(x0, y0, y1, c, g); lin_v(x1, y0, y1, c, g)
    tinta = (0.8, 0.94, 0.88); suave = (0.4, 0.6, 0.52)
    for x in range(0, W, 32): lin_v(x, 0, H, (0.075, 0.15, 0.13), 1)        # cuadrícula
    for y in range(0, H, 32): lin_h(y, 0, W, (0.075, 0.15, 0.13), 1)
    # alzado de la cortina: marco, cinco hojas y la que abre
    X0, Y0, X1, Y1 = 90, 90, 760, 470
    caja(X0, Y0, X1, Y1, tinta, 3); caja(X0 + 14, Y0 + 14, X1 - 14, Y1 - 14, tinta, 2)
    paso = (X1 - X0 - 28) // 5
    for i in range(1, 5): lin_v(X0 + 14 + i * paso, Y0 + 14, Y1 - 14, tinta, 2)
    lin_h(Y0 + 120, X0 + 14 + 2 * paso, X0 + 14 + 3 * paso, tinta, 2)
    for i in range(5):                                                           # flecha de apertura en cada hoja
        cx = X0 + 14 + i * paso + paso // 2
        for k in range(40): a[Y1 - 60 - k // 3: Y1 - 58 - k // 3, cx - 20 + k] = suave
    # cotas
    lin_h(Y1 + 40, X0, X1, suave, 2); lin_v(X0, Y1 + 28, Y1 + 52, suave, 2); lin_v(X1, Y1 + 28, Y1 + 52, suave, 2)
    lin_v(X1 + 40, Y0, Y1, suave, 2); lin_h(Y0, X1 + 28, X1 + 52, suave, 2); lin_h(Y1, X1 + 28, X1 + 52, suave, 2)
    for k, x in enumerate(range(X0 + 280, X0 + 380, 14)): a[Y1 + 24:Y1 + 34, x:x + 9] = suave
    # cajetín
    caja(820, 380, 990, 590, tinta, 2); lin_h(430, 820, 990, tinta, 2); lin_h(480, 820, 990, tinta, 2)
    rng = np.random.default_rng(3)
    for y in (400, 452, 500, 520, 540, 560):
        x = 832
        while x < 970:
            w = int(rng.integers(6, 22)); a[y:y + 8, x:x + w] = tinta if y < 470 else suave; x += w + int(rng.integers(4, 9))
    # barra superior
    a[18:52, 24:1000] = (0.08, 0.17, 0.145); a[30:40, 40:120] = tinta; a[30:40, 140:180] = suave; a[28:42, 930:980] = (0.53, 0.8, 0.69)
    img = bpy.data.images.new('pantalla', W, H, alpha=False)
    px = np.ones((H, W, 4), np.float32); px[..., :3] = np.flipud(a)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(SALIDA, 'pantalla.png'); img.file_format = 'PNG'; img.save()
    # etiqueta
    W, H = 512, 256
    e = np.ones((H, W, 3), np.float32) * np.array((0.86, 0.85, 0.81), np.float32)
    x = 48
    while x < 464:
        w = int(rng.integers(2, 9))
        if rng.random() < 0.55: e[56:196, x:x + w] = 0.03
        x += w
    for x in range(56, 456, 16): e[212:226, x:x + 10] = 0.12
    e[20:34, 48:220] = 0.12
    e *= (0.96 + 0.04 * rng.random((H, W, 1))).astype(np.float32)
    img = bpy.data.images.new('etiqueta', W, H, alpha=False)
    px = np.ones((H, W, 4), np.float32); px[..., :3] = np.flipud(e)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(SALIDA, 'etiqueta.png'); img.file_format = 'PNG'; img.save()
imagenes()

LACADO = mat_lacado('lacado')
ALU = mat_aluminio('aluminio')
INOX = mat_aluminio('inox', ('#b9bbbe', '#e2e3e4'), 0.18)
GOMA = mat_plastico('goma', '#151617', '#1d1e20', 0.72)
TABLETA = mat_plastico('tableta', '#18191b', '#222326', 0.55, '#3c3e42')
ROJO = mat_plastico('rojo', '#8f1714', '#a81f19', 0.38, '#c55a50', 0.15)
NYLON = mat_plastico('nylon', '#dcd8cc', '#ebe8df', 0.42, '#f4f2ec', 0.1)
GUANTE = mat_guante('guante')
VIDRIO = mat_vidrio(); LENTE = mat_lente(); LAMPARA = mat_lampara()
PANTALLA = mat_imagen('pantalla', os.path.join(SALIDA, 'pantalla.png'), emision=1.6, rough=0.12)
ETIQUETA = mat_imagen('etiqueta', os.path.join(SALIDA, 'etiqueta.png'), rough=0.55)

# ───────────────────────── medidas ─────────────────────────
VW, VD = 0.454, 0.25                # vidrio: ancho (X) y fondo (Y)
CW, CD = 0.482, 0.274               # tapas de aluminio
YF = -VD / 2                        # cara frontal del vidrio
HOJAS = 12                          # hojas en el paquete, de delante a atrás
Z_CAD = 0.458                       # cara de abajo de la tapa inferior del cuerpo
Z_V0, Z_V1 = 0.498, 0.838           # vidrio del cuerpo
Z_CUELLO = 0.869                    # giro de la cabeza
H_V0, H_V1 = 0.031, 0.233           # vidrio de la cabeza (local a la cabeza)

def bloque_vidrio(w, d, h):
    """Paquete de hojas como un solo bloque, con una ranura finísima en cada junta de los costados."""
    bm = bm_box(w, d, h, 0.0016, 2)
    bmesh.ops.translate(bm, vec=(0, 0, h / 2), verts=bm.verts)
    paso = d / HOJAS; juntas = [-d / 2 + k * paso for k in range(1, HOJAS)]
    for y in juntas:
        for dy in (-0.0008, 0.0, 0.0008):
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, y + dy, 0), plane_no=(0, 1, 0))
    for v in bm.verts:
        if abs(abs(v.co.x) - w / 2) < 1e-5 and any(abs(v.co.y - y) < 1e-5 for y in juntas):
            v.co.x -= math.copysign(0.0006, v.co.x)
    return bm

def tapa(h, escalon=0.006):
    bm = bm_box(CW, CD, h - escalon, 0.004, 3)
    bmesh.ops.translate(bm, vec=(0, 0, (h - escalon) / 2), verts=bm.verts)
    merge(bm, bm_box(CW - 0.01, CD - 0.01, escalon + 0.002, 0.0025, 2), T(0, 0, h - escalon / 2 - 0.001))
    return bm

raiz = vacio('mascota')

# ───────────────────────── cuerpo ─────────────────────────
cuerpo = vacio('cuerpo', T(0, 0, Z_CAD), raiz)
objeto('cuerpo_vidrio', bloque_vidrio(VW, VD, Z_V1 - Z_V0), VIDRIO, T(0, 0, Z_V0), cuerpo, sharp=30)
tp = bmesh.new()
merge(tp, tapa(Z_V0 - Z_CAD), T(0, 0, Z_CAD) @ R(180, 'X') @ T(0, 0, -(Z_V0 - Z_CAD)))   # la de abajo, con el escalón hacia abajo
merge(tp, tapa(0.03), T(0, 0, Z_V1))
objeto('cuerpo_tapas', tp, LACADO, parent=cuerpo, sharp=40)

# escuadras en las esquinas del vidrio: delante (dos tornillos) y detrás (cuatro, se ven a través)
hr = bmesh.new()
for cara in (-1, 1):
    y = cara * (VD / 2 + 0.002)
    for sx in (-1, 1):
        for sz, z in ((1, Z_V1), (-1, Z_V0)):
            cx = sx * (VW / 2 - 0.036); cz = z - sz * 0.022
            merge(hr, bm_box(0.05, 0.004, 0.036, 0.0012), T(cx, y, cz))
            merge(hr, bm_box(0.05, 0.018, 0.004, 0.0012), T(cx, y + cara * 0.007, z - sz * 0.002))
            n = ((-0.012, 0), (0.012, 0)) if cara < 0 else ((-0.012, -0.008), (0.012, -0.008), (-0.012, 0.008), (0.012, 0.008))
            for dx, dz in n:
                boton_at(hr, (cx + dx, y + cara * 0.002, cz + dz * sz), (0, cara, 0), 0.0045, 0.0026)
# hombros: placa en el costado y horquilla donde gira el brazo
S_Z = 0.79; S_X = 0.272
for sx in (-1, 1):
    merge(hr, bm_box(0.008, 0.11, 0.085, 0.002), T(sx * (VW / 2 + 0.004), 0, 0.794))
    for dy in (-0.032, 0.032):
        for dz in (-0.022, 0.022): boton_at(hr, (sx * (VW / 2 + 0.008), dy, 0.794 + dz), (sx, 0, 0), 0.005, 0.003)
    for sy in (-1, 1):
        pl = bm_prisma([(0.0, -0.03), (0.06, -0.022), (0.075, 0.0), (0.06, 0.022), (0.0, 0.03)], -0.0035, 0.0035, 0.0012)
        merge(hr, pl, ejes(Vector((sx, 0, 0)), Vector((0, 0, 1)), Vector((0, -sx, 0)), (sx * (VW / 2 + 0.008), sy * 0.0385, S_Z)))
    for sy in (-1, 1): boton_at(hr, (sx * S_X, sy * 0.042, S_Z), (0, sy, 0), 0.0075, 0.004)
# caderas: zócalo bajo la tapa y horquilla
H_X, H_Z = 0.142, 0.41
for sx in (-1, 1):
    merge(hr, bm_box(0.11, 0.11, 0.02, 0.003), T(sx * H_X, 0, Z_CAD - 0.01))
    for sp in (-1, 1):
        merge(hr, bm_box(0.007, 0.07, 0.05, 0.0025), T(sx * H_X + sp * 0.0475, 0, Z_CAD - 0.035))
        boton_at(hr, (sx * H_X + sp * 0.051, 0, H_Z), (sp, 0, 0), 0.0075, 0.004)
objeto('cuerpo_herrajes', hr, ALU, parent=cuerpo, sharp=40)

# etiqueta con código de barras, pegada al vidrio de delante
def bm_lamina(w, h):
    bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap')
    vs = [bm.verts.new((x * w / 2, 0, z * h / 2)) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = bm.faces.new(vs)
    for l, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = (u, v)
    f.normal_update()
    if f.normal.y > 0: f.normal_flip()
    return bm
objeto('etiqueta', bm_lamina(0.124, 0.062), ETIQUETA, T(-0.1, YF - 0.0004, 0.718) @ R(-1.2, 'Y'), cuerpo)

# ───────────────────────── cabeza ─────────────────────────
cabeza = vacio('cabeza', T(0, 0, Z_CUELLO), cuerpo)
def CL(M): return T(0, 0, Z_CUELLO) @ M          # local de la cabeza → mundo (en reposo)
objeto('cabeza_vidrio', bloque_vidrio(VW, VD, H_V1 - H_V0), VIDRIO, CL(T(0, 0, H_V0)), cabeza, sharp=30)
tp = bmesh.new()
merge(tp, tapa(H_V0 - 0.001), T(0, 0, H_V0) @ R(180, 'X'))                         # la de abajo, con el escalón hacia abajo
merge(tp, tapa(0.046), T(0, 0, H_V1))
objeto('cabeza_tapas', tp, LACADO, CL(Matrix.Identity(4)), cabeza, sharp=40)
# calzos de goma en las esquinas de detrás, con su tornillo
cz = bmesh.new(); tz = bmesh.new()
for sx in (-1, 1):
    for z, sz in ((H_V1, 1), (H_V0, -1)):
        merge(cz, bm_box(0.04, 0.012, 0.03, 0.003), T(sx * (VW / 2 - 0.03), VD / 2 + 0.006, z - sz * 0.017))
        boton_at(tz, (sx * (VW / 2 - 0.03), VD / 2 + 0.012, Z_CUELLO + z - sz * 0.017), (0, 1, 0), 0.005, 0.003)
objeto('cabeza_calzos', cz, GOMA, CL(Matrix.Identity(4)), cabeza)

# ojos: aro de inox atornillado al vidrio, lente verde y la luz dentro
X_OJO, Z_OJO = 0.108, 0.147
aro_p = [(0.0, 0.004), (0.034, 0.004), (0.034, 0.024), (0.036, 0.03), (0.041, 0.034), (0.047, 0.033), (0.051, 0.027), (0.052, 0.008),
         (0.056, 0.005), (0.057, 0.0), (0.0, 0.0)]
for lado, nom in ((-1, 'R'), (1, 'L')):
    Mo = CL(T(lado * X_OJO, YF, Z_OJO) @ R(90, 'X'))      # Z local hacia delante
    merge(tz, bm_lathe(aro_p, 56, 0.0008), Mo)
    for k in range(6):
        a = radians(30 + 60 * k)
        boton_at(tz, Mo @ Vector((0.0545 * cos(a), 0.0545 * sin(a), 0.0048)), Mo.to_3x3() @ Vector((0, 0, 1)), 0.0032, 0.002)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.035)
    bmesh.ops.scale(bm, vec=(1, 1, 0.42), verts=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.002], context='VERTS')
    objeto('lente_' + nom, bm, LENTE, Mo @ T(0, 0, 0.018), cabeza, sharp=80)
    bm = bm_lathe([(0.0, 0.0), (0.03, 0.0), (0.03, 0.004), (0.022, 0.012), (0.0, 0.013)], 40, 0)
    objeto('lampara_' + nom, bm, LAMPARA, Mo @ T(0, 0, 0.005), cabeza, sharp=80)
objeto('cabeza_inox', tz, INOX, CL(Matrix.Identity(4)), cabeza, mundo=True)

# cejas: junta de EPDM en arco, delante del vidrio
for lado, nom in ((-1, 'R'), (1, 'L')):
    c = Vector((lado * X_OJO, YF - 0.009, 0.155))
    angs = [radians(a) for a in range(42, 140, 6)] if lado > 0 else [radians(a) for a in range(138, 40, -6)]
    pts = [c + Vector((0.064 * cos(a), 0, 0.058 * sin(a))) for a in angs]
    rad = [0.0072 * (0.75 + 0.25 * sin(pi * i / (len(pts) - 1))) for i in range(len(pts))]
    bm = bm_tubo(pts, rad, 16)
    for v in bm.verts: v.co.y = c.y + (v.co.y - c.y) * 1.25                   # sección algo aplastada, como una junta
    bmesh.ops.transform(bm, matrix=CL(Matrix.Identity(4)), verts=bm.verts)
    objeto('ceja_' + nom, bm, GOMA, CL(T(*c)), cabeza, mundo=True, sharp=60)
# sonrisa: un trazo oscuro grabado en la cara
RB = 0.11
arc = [radians(a) for a in range(244, 297, 3)]
pts = [Vector((0.004 + RB * cos(a), YF - 0.0006, 0.07 + RB + RB * sin(a))) for a in arc]
rad = [0.0026 * (0.45 + 0.55 * sin(pi * i / (len(arc) - 1)) ** 0.5) for i in range(len(arc))]
bm = bm_tubo(pts, rad, 10)
bmesh.ops.transform(bm, matrix=CL(Matrix.Identity(4)), verts=bm.verts)
objeto('sonrisa', bm, GOMA, CL(Matrix.Identity(4)), cabeza, mundo=True)

# ───────────────────────── perfiles de brazos y piernas ─────────────────────────
def seccion(s, c):
    h = s / 2
    return [(-h + c, -h), (h - c, -h), (h, -h + c), (h, h - c), (h - c, h), (-h + c, h), (-h, h - c), (-h, -h + c)]

def tramo(P0, P1, xref, s, c, antes=None, despues=None):
    """Perfil de aluminio de P0 a P1 (mundo). En las uniones, corte a inglete con el tramo vecino."""
    P0, P1 = Vector(P0), Vector(P1); d = (P1 - P0).normalized(); L = (P1 - P0).length
    bm = bm_prisma(seccion(s, c), -s, L + s)
    bmesh.ops.transform(bm, matrix=frame(d, xref, P0), verts=bm.verts)
    n0 = d if antes is None else (Vector(antes).normalized() + d).normalized()
    n1 = d if despues is None else (d + Vector(despues).normalized()).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=P0, plane_no=n0, clear_inner=True)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=P1, plane_no=n1, clear_outer=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bevel(bm, 0.0018, 2, 25)
    return bm

def ik2(S, Tg, l1, l2, polo):
    d = Tg - S; dist = min(d.length, l1 + l2 - 1e-4); dn = d.normalized()
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = sqrt(max(0.0, l1 * l1 - a * a))
    p = Vector(polo) - Vector(polo).dot(dn) * dn; p.normalize()
    return S + dn * a + p * h

# ───────────────────────── guantes ─────────────────────────
# Coordenadas de la mano: muñeca en el origen, dedos hacia +Z, palma hacia +Y. lado: hacia dónde queda el pulgar en X.
DEDOS = [  # x del nudillo, z del nudillo, largos de falanges, radio (el guante abulta)
    (0.031, 0.122, (0.040, 0.026, 0.022), 0.0106),
    (0.0105, 0.126, (0.044, 0.028, 0.023), 0.0109),
    (-0.0105, 0.123, (0.041, 0.026, 0.022), 0.0105),
    (-0.031, 0.114, (0.033, 0.021, 0.019), 0.0095),
]
X_ROT = Vector((1, 0, 0))

def juntas_flex(mcp, largos, angs):
    """Nudillo, articulaciones y punta de un dedo doblado hacia la palma con los ángulos dados."""
    d = Vector((0, 0, 1)); p = mcp.copy(); js = [p.copy()]
    for L, a in zip(largos, angs):
        d = Quaternion(X_ROT, -radians(a)) @ d
        p = p + d * L; js.append(p.copy())
    return js

def juntas_barra(mcp, largos, C):
    """Dedo cerrado alrededor de una barra a lo largo de X con centro C=(y, z): cada falange es una cuerda del círculo."""
    v = Vector((0, mcp.y - C[0], mcp.z - C[1])); R_ = v.length; js = [mcp.copy()]
    for L in largos:
        v = Quaternion(X_ROT, -2 * math.asin(min(0.999, L / (2 * R_)))) @ v
        js.append(Vector((mcp.x, C[0] + v.y, C[1] + v.z)))
    return js

def guante(lado, juntas_de, pulgar):
    """juntas_de(i, nudillo, largos) da las articulaciones de cada dedo. pulgar: (control, punta) en coordenadas de la mano."""
    bm = bmesh.new(); puntas = []; todas = []
    # puño de punto, con el borde algo vuelto
    merge(bm, bm_lathe([(0.0, -0.036), (0.047, -0.036), (0.0505, -0.033), (0.052, -0.027), (0.0505, 0.0), (0.047, 0.028), (0.04, 0.044), (0.0, 0.046)], 40, 0),
          Matrix.Diagonal((1, 0.85, 1, 1)))
    merge(bm, bm_superelipsoide(0.047, 0.021, 0.05, 0.62), T(0, -0.002, 0.076))                 # palma
    merge(bm, bm_superelipsoide(0.019, 0.017, 0.03, 0.8), T(lado * 0.029, 0.006, 0.056))        # base del pulgar
    for i, (x, z, largos, r) in enumerate(DEDOS):
        mcp = Vector((lado * x, 0.0, z))
        js = juntas_de(i, mcp, largos)
        base = [mcp - Vector((0, 0, 0.016))]
        fino = []
        for a, b in zip(js, js[1:]):
            fino += [a.lerp(b, t) for t in (0.0, 0.34, 0.67)]
        pts = chaikin(base + fino + [js[-1]], 2)
        rad = [r * (1.0 - 0.12 * k / (len(pts) - 1)) for k in range(len(pts))]
        merge(bm, bm_tubo(pts, rad, 14))
        puntas.append((pts, r)); todas.append((js, r))
    T0 = Vector((lado * 0.034, 0.012, 0.045)); C, P = Vector(pulgar[0]), Vector(pulgar[1])
    C.x *= lado; P.x *= lado
    pts = [(1 - t) ** 2 * T0 + 2 * (1 - t) * t * C + t * t * P for t in [k / 14 for k in range(15)]]
    merge(bm, bm_tubo(pts, [0.0128 - 0.0016 * k / 14 for k in range(15)], 14))
    puntas.append((pts, 0.0125))
    return bm, puntas, todas

def bano_yemas(ob, puntas, largo=0.026):
    """Atributo 'bano': 1 en la punta de cada dedo (la parte bañada en nitrilo)."""
    me = ob.data
    at = me.attributes.new('bano', 'FLOAT', 'POINT')
    segs = []
    for pts, r in puntas:
        acum = 0.0; tramo_p = []
        for a, b in zip(reversed(pts[1:]), reversed(pts[:-1])):
            tramo_p.append(a); acum += (a - b).length
            if acum > largo: break
        segs.append((tramo_p, r * 1.6))
    vals = []
    for v in me.vertices:
        co = v.co; b = 0.0
        for tp, rr in segs:
            if min((co - q).length for q in tp) < rr: b = 1.0; break
        vals.append(b)
    at.data.foreach_set('value', vals)

def mano(nom, M, lado, juntas_de, pulgar, parent):
    bm, puntas, _ = guante(lado, juntas_de, pulgar)
    ob = objeto('mano_' + nom, bm, GUANTE, M, parent, sharp=80)
    rm = ob.modifiers.new('rehacer', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.0019; rm.adaptivity = 0.0
    sm = ob.modifiers.new('suavizar', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 5
    dc = ob.modifiers.new('aligerar', 'DECIMATE'); dc.ratio = 0.2                 # para la web: ~11k triángulos por guante
    aplicar(ob)
    for p in ob.data.polygons: p.use_smooth = True
    bano_yemas(ob, puntas)
    return ob

# ───────────────────────── brazos ─────────────────────────
SEC_B, CH_B = 0.066, 0.0105
L1, L2 = 0.168, 0.158

def brazo(nom, lado, W, polo, M_mano, juntas_de, pulgar, lado_pulgar):
    S = Vector((lado * S_X, 0, S_Z))
    E = ik2(S, W, L1, L2, polo)
    nrm = (E - S).cross(W - E).normalized()
    d1, d2 = (E - S).normalized(), (W - E).normalized()
    b = objeto('brazo_' + nom, tramo(S - d1 * 0.022, E, nrm, SEC_B, CH_B, None, d2), LACADO, frame(d1, nrm, S), cuerpo, mundo=True)
    a = objeto('antebrazo_' + nom, tramo(E, W - d2 * 0.01, nrm, SEC_B, CH_B, d1, None), LACADO, frame(d2, nrm, E), b, mundo=True)
    # escuadra en el codo, por la cara de fuera, y collarín de la muñeca
    h = bmesh.new()
    for sgn in (-1, 1):
        cara = nrm * sgn * (SEC_B / 2 + 0.002)
        for P_, dd in ((E - d1 * 0.03, d1), (E + d2 * 0.03, d2)):
            merge(h, bm_box(0.045, 0.032, 0.0035, 0.001), frame(nrm * sgn, dd, P_ + cara))
            for k in (-0.011, 0.011):
                boton_at(h, P_ + cara + dd * k + nrm * sgn * 0.0017, nrm * sgn, 0.0045, 0.0026)
    objeto('codo_' + nom, h, ALU, frame(d2, nrm, E), a, mundo=True)
    return b, a, mano(nom, M_mano, lado_pulgar, juntas_de, pulgar, a)

# — mano derecha (-X): cuelga y lleva la ventosa doble, con el puño cerrado alrededor del asa —
R_ASA = 0.017
C_ASA = (0.028, 0.11)                                                   # centro del asa en coordenadas de la mano (y, z)
PULGAR_R = ((0.052, 0.062, 0.07), (0.012, 0.079, 0.116))               # el pulgar cruza por encima de los dedos cerrados
EJE_ASA = Vector((0.06, 1, -0.08)).normalized()
Z_R = Vector((-0.2, -0.18, -1)).normalized()
GR = Vector((-0.45, -0.05, 0.44))                                      # centro del asa en el mundo
M_R = frame(Z_R, EJE_ASA)
M_R.translation = GR - M_R.to_3x3() @ Vector((0, C_ASA[0], C_ASA[1]))
brazo_R = brazo('R', -1, M_R.translation.copy(), Vector((-1, 0.2, 0.3)), M_R,
                lambda i, mcp, largos: juntas_barra(mcp, largos, C_ASA), PULGAR_R, -1)

# — mano izquierda (+X): la tablet apoya en los nudillos y los dedos suben por delante del marco —
TAB = dict(w=0.25, h=0.168, e=0.022)
Z_FRENTE = 0.150                                                        # plano donde los dedos se doblan hacia arriba
def juntas_tablet(i, mcp, largos):
    a = math.degrees(math.acos(max(-1.0, min(1.0, (Z_FRENTE - mcp.z) / largos[0]))))
    return juntas_flex(mcp, largos, (a, 90 - a, 14))
_js = [juntas_tablet(i, Vector((x, 0, z)), L) for i, (x, z, L, r) in enumerate(DEDOS)]
G_TAB = Vector((0, max(j[1].y + r for j, (_, _, _, r) in zip(_js, DEDOS)), Z_FRENTE - DEDOS[1][3]))   # canto inferior delantero
PULGAR_L = ((0.05, 0.045, 0.07), (0.022, 0.078, 0.1))                  # el pulgar sube por detrás de la tablet
U_T = Vector((1, -0.32, 0.16)).normalized()                            # largo de la tablet
N_T = Vector((-0.32, -1, 0.22)).normalized()                           # hacia aquí mira la pantalla (y los dedos)
N_T = (N_T - N_T.dot(U_T) * U_T).normalized(); V_T = N_T.cross(U_T)
GL = Vector((0.25, -0.25, 0.575))                                      # canto de la tablet bajo los dedos
M_L = frame(N_T, U_T)
M_L.translation = GL - M_L.to_3x3() @ G_TAB
TC = GL - N_T * (TAB['e'] / 2) + V_T * (TAB['h'] / 2) - U_T * 0.05
brazo_L = brazo('L', 1, M_L.translation.copy(), Vector((1, 0.9, -0.2)), M_L, juntas_tablet, PULGAR_L, 1)

# ───────────────────────── la ventosa doble ─────────────────────────
def ventosa():
    """Ventosa de cristalero: dos copas de goma con su palanca roja y el asa de aluminio. Asa a lo largo de Y, en el origen."""
    goma, alu, rojo = bmesh.new(), bmesh.new(), bmesh.new()
    copa_p = [(0.0, 0.0), (0.07, 0.0), (0.075, 0.0018), (0.075, 0.005), (0.068, 0.01), (0.05, 0.019), (0.036, 0.024), (0.0, 0.025)]
    casco_p = [(0.0, 0.022), (0.054, 0.022), (0.056, 0.027), (0.056, 0.036), (0.049, 0.045), (0.024, 0.051), (0.0, 0.052)]
    for sy in (-1, 1):
        Mc = T(-0.06, sy * 0.095, -0.14) @ R(90, 'Y')           # cara de la copa hacia -X
        merge(goma, bm_lathe(copa_p, 56, 0.0006), Mc)
        merge(goma, bm_lathe(casco_p, 48, 0.0008), Mc)
        pal = bm_box(0.09, 0.024, 0.009, 0.004, 3)
        bmesh.ops.translate(pal, vec=(0.034, 0, 0), verts=pal.verts)
        merge(rojo, pal, Mc @ T(0, 0, 0.058) @ R(sy * 95, 'Z'))
        merge(alu, bm_cyl(0.008, 0.034, 16, 0.001), Mc @ T(0, 0, 0.056) @ R(90, 'X'))
    pts = [(0.05, -0.095, -0.14), (0.06, -0.095, -0.07), (0.06, -0.07, -0.006), (0.06, -0.04, 0.0), (0.06, 0.04, 0.0),
           (0.06, 0.07, -0.006), (0.06, 0.095, -0.07), (0.05, 0.095, -0.14)]
    pts = chaikin(pts, 3)
    rad = [0.009 + (R_ASA - 0.009) * max(0.0, 1 - abs(p.y) / 0.05) ** 0.35 * (1 if p.z > -0.02 else 0) for p in pts]
    tb = bm_tubo([p - Vector((0.06, 0, 0)) for p in pts], rad, 16, False)
    merge(alu, tb)
    return goma, alu, rojo
v_goma, v_alu, v_rojo = ventosa()
Zup = Vector((0, 0, 1)) - Vector((0, 0, 1)).dot(EJE_ASA) * EJE_ASA
M_V = ejes(EJE_ASA.cross(Zup.normalized()), EJE_ASA, Zup.normalized(), GR) @ R(-12, 'Y')
ven = objeto('ventosa', v_alu, ALU, M_V, brazo_R[2])
objeto('ventosa_copas', v_goma, GOMA, M_V, ven)
objeto('ventosa_palancas', v_rojo, ROJO, M_V, ven)

# ───────────────────────── la tablet ─────────────────────────
M_T = ejes(U_T, V_T, N_T, TC)
tb = bm_box(TAB['w'], TAB['h'], TAB['e'], 0.006, 3)
for sx in (-1, 1):
    for sy in (-1, 1):
        merge(tb, bm_box(0.05, 0.05, TAB['e'] + 0.008, 0.009, 3), T(sx * (TAB['w'] / 2 - 0.02), sy * (TAB['h'] / 2 - 0.02), 0))
for k in range(3):
    merge(tb, bm_box(0.004, 0.014, 0.006, 0.0015), T(TAB['w'] / 2 + 0.002, 0.03 - k * 0.02, 0))
merge(tb, bm_box(0.17, 0.11, 0.006, 0.002), T(0, 0, -TAB['e'] / 2 - 0.002))           # tapa trasera
tab = objeto('tablet', tb, TABLETA, M_T, brazo_L[2], sharp=40)
sc = bm_lamina(0.196, 0.122)
bmesh.ops.transform(sc, matrix=R(-90, 'X'), verts=sc.verts)                           # la lámina mira hacia +Z (la pantalla)
for f in sc.faces:
    f.normal_update()
    if f.normal.z < 0: f.normal_flip()
objeto('pantalla', sc, PANTALLA, M_T @ T(0, 0.004, TAB['e'] / 2 + 0.0006), tab)

# ───────────────────────── piernas y pies ─────────────────────────
SEC_P, CH_P = 0.082, 0.01
def pie():
    """Carro de cortina sobre un tramo de carril inferior. Largo a lo largo de Y, apoyado en z=0."""
    alu, goma, inox = bmesh.new(), bmesh.new(), bmesh.new()
    perfil = [(-0.08, 0.0), (0.08, 0.0), (0.08, 0.011), (0.073, 0.011), (0.073, 0.02), (0.08, 0.02), (0.08, 0.034), (0.066, 0.034),
              (0.066, 0.008), (-0.066, 0.008), (-0.066, 0.034), (-0.08, 0.034), (-0.08, 0.02), (-0.073, 0.02), (-0.073, 0.011), (-0.08, 0.011)]
    c = bm_prisma(perfil, -0.13, 0.13, 0.0006)
    bmesh.ops.transform(c, matrix=R(90, 'X'), verts=c.verts)                           # prisma a lo largo de Y
    merge(alu, c)
    # carro: laterales con ventana, testeros y placa de arriba
    for sx in (-1, 1):
        x = sx * 0.07
        merge(alu, bm_box(0.008, 0.224, 0.01, 0.0015), T(x, 0, 0.039))
        merge(alu, bm_box(0.008, 0.224, 0.012, 0.0015), T(x, 0, 0.089))
        for sy in (-1, 0, 1):
            merge(alu, bm_box(0.008, 0.02 if sy else 0.016, 0.04, 0.0015), T(x, sy * 0.102, 0.064))
        for sy in (-1, 1):
            boton_at(inox, (x + sx * 0.004, sy * 0.055, 0.039), (sx, 0, 0), 0.006, 0.0035)
    for sy in (-1, 1):
        merge(alu, bm_box(0.148, 0.008, 0.062, 0.002), T(0, sy * 0.116, 0.065))
        for sx in (-1, 1): boton_at(inox, (sx * 0.05, sy * 0.12, 0.08), (0, sy, 0), 0.005, 0.003)
    merge(alu, bm_box(0.164, 0.246, 0.01, 0.003, 2), T(0, 0, 0.1))
    for sx in (-1, 1):
        for sy in (-1, 1): boton_at(inox, (sx * 0.068, sy * 0.105, 0.105), (0, 0, 1), 0.005, 0.003)
    # ruedas de nylon, dos por lado
    rueda = [(0.009, -0.009), (0.024, -0.009), (0.027, -0.0065), (0.028, -0.002), (0.028, 0.002), (0.027, 0.0065), (0.024, 0.009), (0.009, 0.009)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            Mr = T(sx * 0.04, sy * 0.055, 0.036) @ R(90, 'Y')
            merge(goma, bm_lathe(rueda, 40, 0.0006), Mr)
            merge(inox, bm_lathe([(0.0, -0.0095), (0.009, -0.0095), (0.009, 0.0095), (0.0, 0.0095)], 24, 0.0006), Mr)
        merge(inox, bm_cyl(0.004, 0.142, 12, 0.0006), T(0, sx * 0.055, 0.036) @ R(90, 'Y'))
    # horquilla del tobillo
    for sx in (-1, 1):
        pl = bm_prisma([(-0.035, 0.0), (0.035, 0.0), (0.035, 0.04), (0.02, 0.058), (0.0, 0.062), (-0.02, 0.058), (-0.035, 0.04)], -0.0035, 0.0035, 0.0012)
        merge(alu, pl, T(sx * 0.052, 0, 0.105) @ R(90, 'Z') @ R(90, 'X'))
        boton_at(inox, (sx * 0.0555, 0, 0.14), (sx, 0, 0), 0.0075, 0.004)
    return alu, goma, inox

Z_TOB = 0.14
PIES = {'R': (Vector((-0.152, -0.065, 0)), 5), 'L': (Vector((0.15, 0.055, 0)), -4)}
for nom, sx in (('R', -1), ('L', 1)):
    base, giro = PIES[nom]
    H = Vector((sx * H_X, 0, H_Z)); A = base + Vector((0, 0, Z_TOB))
    d = (A - H).normalized()
    xref = Matrix.Rotation(radians(giro), 3, 'Z') @ Vector((1, 0, 0))
    p = objeto('pierna_' + nom, tramo(H - d * 0.022, A + d * 0.022, xref, SEC_P, CH_P), LACADO, frame(d, xref, H), cuerpo, mundo=True)
    # placa de la cadera (delante) y funda del tobillo
    Mp = frame(d, xref, H); xp = Mp.to_3x3() @ Vector((1, 0, 0)); y_ = Mp.to_3x3() @ Vector((0, 1, 0))
    h = bmesh.new()
    delante = -y_ if y_.y > 0 else y_
    P_ = H + d * 0.04                                                  # placa de la cadera, por delante
    merge(h, bm_box(0.088, 0.0045, 0.066, 0.0012), ejes(xp, delante, xp.cross(delante), P_ + delante * (SEC_P / 2 + 0.002)))
    for dx in (-0.026, 0.026):
        for dz in (-0.018, 0.018):
            boton_at(h, P_ + delante * (SEC_P / 2 + 0.0042) + xp * dx - d * dz, delante, 0.0052, 0.003)
    merge(h, bm_box(SEC_P + 0.01, SEC_P + 0.01, 0.06, 0.003, 2), frame(d, xp, A - d * 0.008))   # funda del tobillo
    for dx in (-0.024, 0.024):
        for dz in (-0.03, -0.006):
            boton_at(h, A + d * dz + delante * (SEC_P / 2 + 0.005) + xp * dx, delante, 0.005, 0.003)
    objeto('pierna_' + nom + '_h', h, ALU, Mp, p, mundo=True)
    alu, goma, inox = pie()
    Mf = T(*base) @ R(giro, 'Z')
    pf = objeto('pie_' + nom, alu, ALU, Mf, raiz)
    objeto('pie_' + nom + '_ruedas', goma, NYLON, Mf, pf)
    objeto('pie_' + nom + '_inox', inox, INOX, Mf, pf)

bpy.context.view_layer.update()

# ───────────────────────── vista previa ─────────────────────────
def usar_gpu():
    scene.render.engine = 'CYCLES'
    try:
        pr = bpy.context.preferences.addons['cycles'].preferences
        pr.compute_device_type = 'METAL'; pr.get_devices()
        for d in pr.devices: d.use = True
        scene.cycles.device = 'GPU'
    except Exception as e:
        print('GPU no disponible:', e)

def preview(path, cam_pos=(-1.55, -3.3, 1.02), mira=(-0.04, 0, 0.6), lente=72, res=(900, 1000), samples=160):
    usar_gpu()
    scene.cycles.samples = samples; scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 16; scene.cycles.transmission_bounces = 16; scene.cycles.volume_bounces = 2
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.view_settings.view_transform = 'AgX'
    # estudio gris, como la referencia: suelo continuo que sube en curva al fondo
    me = bpy.data.meshes.new('ciclorama'); bm = bmesh.new()
    prof = [(-6, 0)] + [(1.5 + 1.2 * sin(radians(a)), 1.2 - 1.2 * cos(radians(a))) for a in range(0, 91, 10)] + [(2.7, 6)]
    vs = [[bm.verts.new((x, y, z)) for (y, z) in prof] for x in (-8, 8)]
    for i in range(len(prof) - 1): bm.faces.new((vs[0][i], vs[1][i], vs[1][i + 1], vs[0][i + 1]))
    bm.to_mesh(me); bm.free()
    so = bpy.data.objects.new('ciclorama', me); scene.collection.objects.link(so)
    for p in me.polygons: p.use_smooth = True
    ms = nuevo_mat('fondo'); nb = ms.node_tree.nodes['Principled BSDF']
    nb.inputs['Base Color'].default_value = (0.16, 0.16, 0.16, 1); nb.inputs['Roughness'].default_value = 0.8; me.materials.append(ms)
    w = bpy.data.worlds.new('w'); scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(TEX, 'belfast_sunset_puresky_2k.hdr'))
    nt.links.new(env.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.12
    def luz(nombre, pos, energia, tam, color, mira_l=(0, 0, 0.6), forma='SQUARE', tam_y=None):
        l = bpy.data.lights.new(nombre, 'AREA'); l.energy = energia; l.size = tam; l.color = color
        if tam_y: l.shape = 'RECTANGLE'; l.size_y = tam_y
        o = bpy.data.objects.new(nombre, l); scene.collection.objects.link(o)
        o.location = pos; o.rotation_euler = (Vector(mira_l) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    luz('clave', (-2.2, -2.2, 2.6), 260, 1.0, (1, 0.96, 0.9), tam_y=2.6)          # ventana alargada: el reflejo del vidrio
    luz('relleno', (2.4, -2.0, 1.3), 60, 2.5, (0.85, 0.9, 1))
    luz('contra', (0.6, 2.4, 2.4), 160, 1.4, (1, 0.95, 0.9))
    luz('techo', (0, -0.6, 3.2), 50, 2.0, (1, 1, 1))
    cam = bpy.data.cameras.new('cam'); cam.lens = lente
    co = bpy.data.objects.new('cam', cam); scene.collection.objects.link(co); scene.camera = co
    co.location = cam_pos; co.rotation_euler = (Vector(mira) - Vector(cam_pos)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)

if '--preview' in ARGS:
    out = ARGS[ARGS.index('--preview') + 1]
    extra = {}
    if '--cam' in ARGS:
        v = [float(x) for x in ARGS[ARGS.index('--cam') + 1].split(',')]
        extra = dict(cam_pos=tuple(v[0:3]), mira=tuple(v[3:6]), lente=v[6])
    if '--samples' in ARGS: extra['samples'] = int(ARGS[ARGS.index('--samples') + 1])
    preview(out, **extra)

# ───────────────────────── horneado y exportación ─────────────────────────
GRUPOS = {
    'lacado':  (2048, ['cuerpo_tapas', 'cabeza_tapas', 'brazo_R', 'antebrazo_R', 'brazo_L', 'antebrazo_L', 'pierna_R', 'pierna_L']),
    'metal':   (2048, ['cuerpo_herrajes', 'cabeza_inox', 'codo_R', 'codo_L', 'pierna_R_h', 'pierna_L_h', 'ventosa',
                       'pie_R', 'pie_L', 'pie_R_inox', 'pie_L_inox']),
    'guantes': (2048, ['mano_R', 'mano_L']),
    'piezas':  (1024, ['cabeza_calzos', 'ceja_R', 'ceja_L', 'sonrisa', 'ventosa_copas', 'ventosa_palancas', 'tablet',
                       'pie_R_ruedas', 'pie_L_ruedas']),
}
SIN_HORNEAR = ('vidrio', 'lente', 'lampara', 'pantalla', 'etiqueta')
RELLENO = dict(color=(0.1, 0.1, 0.1, 1), rough=(0.6, 0.6, 0.6, 1), metal=(0, 0, 0, 1), normal=(0.5, 0.5, 1, 1), ao=(1, 1, 1, 1))

def aplicar_modificadores():
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in scene.objects:
        if ob.type == 'MESH' and ob.modifiers:
            nueva = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            vieja = ob.data; ob.modifiers.clear(); ob.data = nueva; bpy.data.meshes.remove(vieja)
    for ob in scene.objects:
        if ob.type == 'MESH':
            bm = bmesh.new(); bm.from_mesh(ob.data)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bm.to_mesh(ob.data); bm.free()

def seleccionar(obs):
    for o in scene.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]

def exportar():
    import numpy as np
    usar_gpu()
    aplicar_modificadores()
    me = bpy.data.meshes.new('suelo_ao'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6); bm.to_mesh(me); bm.free()
    suelo = bpy.data.objects.new('suelo_ao', me); scene.collection.objects.link(suelo)
    transparentes = [o for o in scene.objects if o.type == 'MESH' and o.data.materials and o.data.materials[0].name in SIN_HORNEAR]
    for o in transparentes: o.hide_render = True                    # el vidrio no tapa la oclusión de lo que se ve a través
    for grupo, (res, nombres) in GRUPOS.items():
        obs = [bpy.data.objects[n] for n in nombres]
        seleccionar(obs)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=radians(66), island_margin=0.004)
        bpy.ops.object.mode_set(mode='OBJECT')
        mats = list({o.data.materials[0].name: o.data.materials[0] for o in obs}.values())
        nodos = {}
        for m in mats:
            nd = m.node_tree.nodes.new('ShaderNodeTexImage')
            for n in m.node_tree.nodes: n.select = False
            nd.select = True; m.node_tree.nodes.active = nd; nodos[m.name] = nd
        px = {}
        for canal in ('color', 'rough', 'metal', 'normal', 'ao'):
            im = bpy.data.images.new(f'{grupo}_{canal}', res, res, alpha=False)
            im.generated_color = RELLENO[canal]
            if canal != 'color': im.colorspace_settings.name = 'Non-Color'
            for m in mats: nodos[m.name].image = im
            if canal in ('color', 'rough', 'metal'):
                tmp = []
                for m in mats:
                    ch = CANALES[m.name]; t = ch['tree']
                    em = t.nodes.new('ShaderNodeEmission'); v = ch[canal]
                    if isinstance(v, bpy.types.NodeSocket): t.links.new(v, em.inputs['Color'])
                    else: em.inputs['Color'].default_value = (v, v, v, 1)
                    t.links.new(em.outputs[0], ch['out'].inputs['Surface']); tmp.append((ch, em))
                scene.cycles.samples = 32
                bpy.ops.object.bake(type='EMIT', margin=6, use_clear=False)
                for ch, em in tmp:
                    ch['tree'].links.new(ch['bsdf'].outputs[0], ch['out'].inputs['Surface']); ch['tree'].nodes.remove(em)
            elif canal == 'normal':
                scene.cycles.samples = 48
                bpy.ops.object.bake(type='NORMAL', margin=6, use_clear=False)
            else:
                scene.cycles.samples = 128
                bpy.ops.object.bake(type='AO', margin=6, use_clear=False)
            a = np.empty(res * res * 4, dtype=np.float32); im.pixels.foreach_get(a); px[canal] = a.reshape(-1, 4)
            if canal in ('color', 'normal'):
                im.filepath_raw = os.path.join(SALIDA, f'{grupo}_{canal}.jpg'); im.file_format = 'JPEG'; im.save(quality=90)
            print('horneado', grupo, canal, flush=True)
        orm = np.ones((res * res, 4), dtype=np.float32)
        orm[:, 0] = px['ao'][:, 0]; orm[:, 1] = px['rough'][:, 0]; orm[:, 2] = px['metal'][:, 0]
        im = bpy.data.images.new(f'{grupo}_orm', res, res, alpha=False); im.colorspace_settings.name = 'Non-Color'
        im.pixels.foreach_set(orm.ravel())
        im.filepath_raw = os.path.join(SALIDA, f'{grupo}_orm.jpg'); im.file_format = 'JPEG'; im.save(quality=90)
    bpy.data.objects.remove(suelo)
    for o in transparentes: o.hide_render = False
    # materiales simples con nombre: las texturas horneadas se asignan en la página. Vidrio, lentes, luz, pantalla
    # y etiqueta conservan su material, que el exportador traduce tal cual (transmisión, emisión, imagen).
    simples = {}
    def simple(n):
        if n not in simples:
            viejo = bpy.data.materials.get(n)
            if viejo: viejo.name = n + '_proc'
            simples[n] = bpy.data.materials.new(n)
        return simples[n]
    de_grupo = {n: g for g, (_, ns) in GRUPOS.items() for n in ns}
    for ob in scene.objects:
        if ob.type != 'MESH' or ob.name not in de_grupo: continue
        ob.data.materials.clear(); ob.data.materials.append(simple(de_grupo[ob.name]))
    bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, 'mascota-kurtenglass.glb'), export_format='GLB', export_apply=True,
                              export_tangents=True, export_yup=True, export_animations=False,
                              export_cameras=False, export_lights=False)

if '--export' in ARGS:
    exportar()
