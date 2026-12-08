# Piezas comunes de las mascotas: utilidades de malla, materiales procedurales, guantes, brazos con IK,
# estudio de vista previa y horneado + exportación a glTF. Sacado de kurtenglass-mascota.py.
# Uso desde el script de cada mascota:
#   import sys, os, importlib; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
#   import piezas; importlib.reload(piezas); from piezas import *
# Funciona igual con Blender sin ventana (-b -P) que dentro de un Blender abierto (MCP).
import bpy, bmesh, math, random, sys, os
from math import radians, sin, cos, pi, sqrt
from mathutils import Vector, Matrix, Quaternion, noise

AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, '..', 'disenos', 'assets', 'tex')
scene = bpy.context.scene

def nueva_escena(semilla=7):
    """Vacía la escena y los datos sin reiniciar Blender (sirve también con la ventana abierta)."""
    random.seed(semilla); WM.clear(); CANALES.clear()
    if bpy.context.object and bpy.context.object.mode != 'OBJECT': bpy.ops.object.mode_set(mode='OBJECT')
    for col in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                bpy.data.worlds, bpy.data.node_groups, bpy.data.curves):
        for x in list(col): col.remove(x)
    for im in list(bpy.data.images):
        if im.type == 'IMAGE' or im.source == 'GENERATED':
            try: bpy.data.images.remove(im)
            except Exception: pass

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

def mat_lente(color='#9ee8c4'):
    m = nuevo_mat('lente'); t = m.node_tree; t.nodes.clear()
    b = t.nodes.new('ShaderNodeBsdfPrincipled'); out = t.nodes.new('ShaderNodeOutputMaterial')
    b.inputs['Base Color'].default_value = rgb(color); b.inputs['Roughness'].default_value = 0.04
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.5
    t.links.new(b.outputs[0], out.inputs['Surface'])
    return m

def mat_lampara(color='#3fd08c', fuerza=3.2):
    m = nuevo_mat('lampara'); t = m.node_tree; t.nodes.clear()
    em = t.nodes.new('ShaderNodeEmission'); out = t.nodes.new('ShaderNodeOutputMaterial')
    em.inputs['Color'].default_value = rgb(color); em.inputs['Strength'].default_value = fuerza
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

PUNO_PUNTO = [(0.0, -0.036), (0.047, -0.036), (0.0505, -0.033), (0.052, -0.027), (0.0505, 0.0), (0.047, 0.028), (0.04, 0.044), (0.0, 0.046)]

def guante(lado, juntas_de, pulgar, puno=PUNO_PUNTO, grosor=1.0):
    """juntas_de(i, nudillo, largos) da las articulaciones de cada dedo. pulgar: (control, punta) en coordenadas de la mano."""
    bm = bmesh.new(); puntas = []; todas = []
    # puño de punto, con el borde algo vuelto
    merge(bm, bm_lathe(puno, 40, 0),
          Matrix.Diagonal((1, 0.85, 1, 1)))
    merge(bm, bm_superelipsoide(0.047, 0.021, 0.05, 0.62), T(0, -0.002, 0.076))                 # palma
    merge(bm, bm_superelipsoide(0.019, 0.017, 0.03, 0.8), T(lado * 0.029, 0.006, 0.056))        # base del pulgar
    for i, (x, z, largos, r) in enumerate(DEDOS):
        r *= grosor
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
    merge(bm, bm_tubo(pts, [(0.0128 - 0.0016 * k / 14) * grosor for k in range(15)], 14))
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

def mano(nom, M, lado, juntas_de, pulgar, parent, mat, puno=PUNO_PUNTO, grosor=1.0, voxel=0.0019):
    bm, puntas, _ = guante(lado, juntas_de, pulgar, puno, grosor)
    ob = objeto('mano_' + nom, bm, mat, M, parent, sharp=80)
    rm = ob.modifiers.new('rehacer', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = voxel; rm.adaptivity = 0.0
    sm = ob.modifiers.new('suavizar', 'SMOOTH'); sm.factor = 0.6; sm.iterations = 5
    dc = ob.modifiers.new('aligerar', 'DECIMATE'); dc.ratio = 0.2                 # para la web: ~11k triángulos por guante
    aplicar(ob)
    for p in ob.data.polygons: p.use_smooth = True
    bano_yemas(ob, puntas)
    return ob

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

def estudio(cam_pos=(-1.55, -3.3, 1.02), mira=(-0.04, 0, 0.6), lente=72, res=(900, 1000), samples=160):
    """Ciclorama gris, HDRI tenue, cuatro luces de área y cámara. Lo comparten la vista previa y el MCP."""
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

def preview(path, **kw):
    estudio(**kw)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)
# ───────────────────────── horneado y exportación ─────────────────────────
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

def exportar(GRUPOS, SIN_HORNEAR, SALIDA, nombre):
    """GRUPOS: {grupo: (resolución, [objetos])}. SIN_HORNEAR: materiales que conservan su shader. Escribe SALIDA/nombre.glb."""
    os.makedirs(SALIDA, exist_ok=True)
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
    bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, nombre + '.glb'), export_format='GLB', export_apply=True,
                              export_tangents=True, export_yup=True, export_animations=False,
                              export_cameras=False, export_lights=False)
