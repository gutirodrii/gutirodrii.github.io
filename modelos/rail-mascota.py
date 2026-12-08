# Mascota de RAIL, modelada por código en Blender a partir de la imagen de referencia.
# Cuerpo: un tramo de carril. Extremidades: traviesas de madera con herrajes. Casco, ojos de lámpara
# de señal y una palanca de cambio de agujas.
#
#   Blender -b -P rail-mascota.py -- --preview salida.png      vista previa (Cycles)
#   Blender -b -P rail-mascota.py -- --export                  hornea texturas y exporta el .glb
#
# Medidas en metros. La mascota mira hacia -Y (en glTF, hacia +Z).
import bpy, bmesh, math, random, sys, os
from math import radians, sin, cos, pi, sqrt
from mathutils import Vector, Matrix, noise

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
AQUI = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(AQUI, '..', 'disenos', 'assets', 'tex')
SALIDA = os.path.join(AQUI, '..', 'disenos', 'assets', 'mascota-rail')
random.seed(11)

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

def bm_box(sx, sy, sz, bev=0.004, seg=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    if bev: bevel(bm, bev, seg)
    return bm

def bm_cyl(r, h, n=24, bev=0.002, r2=None):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if bev: bevel(bm, bev, 2, angle=40)
    return bm

def bm_bolt(r=0.016, h=0.013):
    """Tornillo de cabeza hexagonal con arandela. Eje +Z, apoyado en z=0."""
    bm = bmesh.new()
    merge(bm, bm_cyl(r * 1.5, 0.004, 20, 0.0012), T(0, 0, 0.002))
    merge(bm, bm_cyl(r, h, 6, 0.0022), T(0, 0, 0.004 + h / 2) @ R(random.uniform(0, 60), 'Z'))
    merge(bm, bm_cyl(r * 0.42, 0.004, 12, 0.001), T(0, 0, 0.004 + h + 0.001))
    return bm

def bolt_at(bm, p, d, r=0.016, h=0.013):
    merge(bm, bm_bolt(r, h), frame(d, (0.3, 0.5, 0.81), p))

def bm_lathe(perfil, steps=40, bev=0.0015, angle=30):
    """Sólido de revolución alrededor de Z a partir de puntos (radio, z)."""
    bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in perfil]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    bmesh.ops.spin(bm, geom=vs + es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2 * pi, steps=steps)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bevel(bm, bev, 2, angle)
    return bm

def bm_tube(pts, radios, segs=10):
    """Tubo a lo largo de una polilínea plana (plano XZ). Cerrado en los extremos."""
    bm = bmesh.new(); rings = []
    for i, p in enumerate(pts):
        p = Vector(p)
        t = (Vector(pts[min(i + 1, len(pts) - 1)]) - Vector(pts[max(i - 1, 0)])).normalized()
        n1 = Vector((0, 1, 0)); n2 = t.cross(n1)
        rings.append([bm.verts.new(p + radios[i] * (cos(a) * n1 + sin(a) * n2)) for a in [2 * pi * k / segs for k in range(segs)]])
    for a, b in zip(rings, rings[1:]):
        for k in range(segs):
            bm.faces.new((a[k], a[(k + 1) % segs], b[(k + 1) % segs], b[k]))
    bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

def bm_viga(w, d, L, seed, res=0.0105, surco=0.0065, puntas=0.006, canto=0.013):
    """Viga de madera vieja: sección w×d, de z=0 a z=L. Cantos gastados, grietas a lo largo y testas astilladas."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1)
    bmesh.ops.scale(bm, vec=(w, d, L), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(0, 0, L / 2), verts=bm.verts)
    def cuts(axis, size, lo):
        n = max(2, int(round(size / res)))
        for i in range(1, n):
            co = [0, 0, 0]; co[axis] = lo + size * i / n
            no = [0, 0, 0]; no[axis] = 1
            bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    cuts(0, w, -w / 2); cuts(1, d, -d / 2); cuts(2, L, 0)
    off = Vector((seed * 13.7, seed * 7.3, seed * 3.1))
    a, b = w / 2, d / 2
    for v in bm.verts:
        x, y, z = v.co
        # cantos redondeados de forma irregular
        r = canto * (0.75 + 0.6 * noise.noise(Vector((z * 9, seed, 0)) + off))
        cx, cy = a - r, b - r
        if abs(x) > cx and abs(y) > cy:
            dx, dy = abs(x) - cx, abs(y) - cy
            k = r / max(1e-6, sqrt(dx * dx + dy * dy))
            if k < 1:
                x = math.copysign(cx + dx * k, x); y = math.copysign(cy + dy * k, y)
        # dirección hacia fuera en la sección
        ex, ey = abs(x) / a, abs(y) / b
        nx = math.copysign(1, x) if ex >= ey - 0.02 else 0
        ny = math.copysign(1, y) if ey >= ex - 0.02 else 0
        en_cara = max(ex, ey) > 0.985
        if en_cara:
            # grietas largas: ruido muy estirado a lo largo de la viga
            q = Vector((x * 85, y * 85, z * 2.2)) + off
            g = 1 - abs(noise.noise(q))
            g = g ** 6 * 1.7 + max(0, noise.noise(q * 0.45 + off)) * 0.6
            prof = surco * g
            nl = sqrt(nx * nx + ny * ny) or 1
            x -= nx / nl * prof; y -= ny / nl * prof
        # testas astilladas
        e = puntas * (noise.noise(Vector((x * 55, y * 55, seed * 2)) + off) * 0.9 + 0.35)
        if z < 1e-6: z += max(0, e)
        elif z > L - 1e-6: z -= max(0, e)
        # ligera irregularidad general
        s = 1 + 0.025 * noise.noise(Vector((z * 4, seed * 5, 1.7)) + off)
        v.co = (x * s, y * s, z)
    return bm

# ───────────────────────── objetos y jerarquía ─────────────────────────
WM = {}
def objeto(name, bm, mat, M=None, parent=None, sharp=35):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    me.set_sharp_from_angle(angle=radians(sharp))
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    me.materials.append(mat)
    ob.rotation_mode = 'QUATERNION'
    colocar(ob, M or Matrix.Identity(4), parent)
    return ob

def vacio(name, M=None, parent=None):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    ob.rotation_mode = 'QUATERNION'
    colocar(ob, M or Matrix.Identity(4), parent)
    return ob

def colocar(ob, M, parent=None):
    """Coloca el objeto con la matriz de mundo M, como hijo de parent."""
    WM[ob.name] = M.copy()
    if parent is not None:
        ob.parent = parent
        ob.matrix_parent_inverse = Matrix.Identity(4)
        ob.matrix_basis = WM[parent.name].inverted() @ M
    else:
        ob.matrix_basis = M

def local(parent, M):
    """Convierte una matriz local de parent en matriz de mundo."""
    return WM[parent.name] @ M

# ───────────────────────── materiales ─────────────────────────
def lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def rgb(h):
    h = h.lstrip('#')
    return (lin(int(h[0:2], 16)), lin(int(h[2:4], 16)), lin(int(h[4:6], 16)), 1.0)
def ident(socks, key): return next(s for s in socks if s.identifier == key)

_imgs = {}
def imagen(nombre, color=True):
    if nombre not in _imgs:
        im = bpy.data.images.load(os.path.join(TEX, nombre))
        if not color: im.colorspace_settings.name = 'Non-Color'
        _imgs[nombre] = im
    return _imgs[nombre]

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
    def tex(s, nombre, vec, color=True, blend=0.25):
        nd = s.n('ShaderNodeTexImage', projection='BOX', projection_blend=blend)
        nd.image = imagen(nombre, color)
        s.t.links.new(vec, nd.inputs['Vector'])
        return nd.outputs['Color']
    def xyz(s, vec):
        nd = s.n('ShaderNodeSeparateXYZ'); s.t.links.new(vec, nd.inputs[0])
        return nd.outputs
    def borde(s, radio=0.012, samples=6):
        """Máscara de aristas (0 en caras planas, >0 cerca de un canto) y la normal redondeada."""
        bev = s.n('ShaderNodeBevel', samples=samples); bev.inputs['Radius'].default_value = radio
        dot = s.n('ShaderNodeVectorMath', operation='DOT_PRODUCT')
        s.t.links.new(bev.outputs[0], dot.inputs[0]); s.t.links.new(s.geo.outputs['Normal'], dot.inputs[1])
        return s.math('SUBTRACT', 1.0, dot.outputs['Value'], clamp=True), bev.outputs[0]
    def hueco(s, dist=0.05, samples=8):
        """1 en rincones y juntas, 0 en superficie abierta."""
        ao = s.n('ShaderNodeAmbientOcclusion', samples=samples); ao.inputs['Distance'].default_value = dist
        return s.math('SUBTRACT', 1.0, ao.outputs['AO'], clamp=True)
    def cerrar(s, color, rough, metal, altura, normal_base=None, fuerza=0.5, dist=0.002, emis=None):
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

def oxido_y_acero(g, desgaste, tinte_acero=('#4a4641', '#8f8981'), radio=0.02):
    """Hierro oxidado con el acero asomando en cantos y zonas de roce."""
    P = g.P
    n1 = g.noise(P, 4.5, 6.0, 0.66)
    n2 = g.noise(P, 30.0, 5.0, 0.62)
    n3 = g.noise(P, 240.0, 2.0, 0.5)
    foto = g.tex('rust_coarse_01_diff_1k.jpg', g.mapa(P, (2.6, 2.6, 2.6)))
    bw = g.n('ShaderNodeRGBToBW'); g.t.links.new(foto, bw.inputs[0])
    detalle = g.math('MINIMUM', g.math('MAXIMUM', g.math('MULTIPLY', bw.outputs[0], 7.5), 0.35), 1.9)
    tono = g.math('ADD', g.math('MULTIPLY', n1, 0.72), g.math('MULTIPLY', n2, 0.28))
    base = g.ramp(tono, [(0.32, rgb('#150e0b')), (0.47, rgb('#2f1d15')), (0.6, rgb('#56301a')), (0.74, rgb('#8a5027'))])
    mul = g.n('ShaderNodeVectorMath', operation='SCALE'); g.t.links.new(base, mul.inputs[0]); g.t.links.new(detalle, mul.inputs['Scale'])
    oxido = g.mix(0.3, mul.outputs[0], foto)
    edge, nbev = g.borde(radio)
    roce = g.noise(P, 9.0, 6.0, 0.72)
    w = g.math('ADD', g.math('MULTIPLY', edge, 9.0), g.math('MULTIPLY', roce, 1.1))
    w = g.math('ADD', w, g.math('MULTIPLY', g.math('SUBTRACT', n3, 0.5), 0.35))
    th = 1.0 - desgaste * 0.6
    acero_m = g.ramp(g.math('DIVIDE', w, 2.5), [(th / 2.5, 0.0), ((th + 0.2) / 2.5, 1.0)])
    mota = g.ramp(n3, [(0.6, 0.0), (0.72, 1.0)])                       # motas de óxido sobre el acero
    acero_m = g.math('MULTIPLY', acero_m, g.math('SUBTRACT', 1.0, g.math('MULTIPLY', mota, 0.7)))
    acero = g.mix(n2, rgb(tinte_acero[0]), rgb(tinte_acero[1]))
    color = g.mix(acero_m, oxido, acero)
    rincon = g.hueco(0.06)
    color = g.mix(g.math('MULTIPLY', rincon, 0.85, clamp=True), color, rgb('#0b0807'))
    rough = g.mix(acero_m, g.math('ADD', 0.8, g.math('MULTIPLY', n2, 0.2)), g.math('ADD', 0.3, g.math('MULTIPLY', n2, 0.22)))
    picado = g.ramp(g.voronoi(P, 95.0), [(0.0, 0.0), (0.33, 1.0)])
    altura = g.math('ADD', g.math('MULTIPLY', n3, 0.3), g.math('MULTIPLY', n2, 0.75))
    altura = g.math('ADD', altura, g.math('MULTIPLY', picado, 0.8))
    altura = g.math('SUBTRACT', altura, g.math('MULTIPLY', acero_m, 0.6))
    return color, rough, acero_m, altura, nbev

def mat_hierro(nombre, desgaste=0.45, **kw):
    g = G(nuevo_mat(nombre))
    color, rough, metal, altura, nbev = oxido_y_acero(g, desgaste, **kw)
    g.cerrar(color, rough, metal, altura, nbev, fuerza=0.85, dist=0.004)
    return g.mat

def mat_madera(nombre):
    g = G(nuevo_mat(nombre)); P = g.P
    foto = g.tex('rough_wood_diff_1k.jpg', g.mapa(P, (3.2, 3.2, 3.2)))
    veta = g.noise(g.mapa(P, (70, 70, 2.5)), 1.0, 5.0, 0.65)
    mancha = g.noise(P, 6.0, 4.0, 0.6)
    tinte = g.mix(g.ramp(mancha, [(0.3, 0.0), (0.7, 1.0)]), rgb('#6b4a37'), rgb('#9c7c63'))
    color = g.mix(1.0, foto, tinte, blend='MULTIPLY')
    color = g.mix(g.math('MULTIPLY', g.ramp(veta, [(0.36, 1.0), (0.47, 0.0)]), 0.75), color, rgb('#120b08'))
    edge, nbev = g.borde(0.012)
    gasto = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 6.0), g.math('MULTIPLY', veta, 0.5)), [(0.42, 0.0), (0.8, 1.0)])
    color = g.mix(g.math('MULTIPLY', gasto, 0.6), color, rgb('#8b7663'))
    rincon = g.hueco(0.035)
    color = g.mix(g.math('MULTIPLY', rincon, 1.1, clamp=True), color, rgb('#050403'))
    bw = g.n('ShaderNodeRGBToBW'); g.t.links.new(foto, bw.inputs[0])
    altura = g.math('ADD', g.math('MULTIPLY', bw.outputs[0], 2.2), g.math('MULTIPLY', veta, 1.2))
    rough = g.math('ADD', 0.74, g.math('MULTIPLY', mancha, 0.2))
    g.cerrar(color, rough, 0.0, altura, None, fuerza=0.9, dist=0.004)
    return g.mat

def mat_pintura(nombre, pintura, franjas=None, desgaste=0.5, radio=0.016):
    """Chapa pintada y castigada: desconchones con óxido, arañazos y suciedad."""
    g = G(nuevo_mat(nombre)); P = g.P
    oxido, r_ox, acero_m, altura, nbev = oxido_y_acero(g, 0.3, radio=radio)
    sucio = g.noise(P, 7.0, 5.0, 0.65)
    base = rgb(pintura)
    capa = g.mix(g.ramp(sucio, [(0.3, 0.0), (0.72, 1.0)]), base, g.mix(0.62, base, rgb('#2e251d')))
    if franjas == 'casco':
        c = g.xyz(P)
        u = g.math('ADD', c[0], g.math('MULTIPLY', c[2], -0.75))
        banda = lambda a, b: g.math('MULTIPLY', g.math('GREATER_THAN', u, a), g.math('LESS_THAN', u, b))
        zona = g.math('MULTIPLY', g.math('LESS_THAN', c[1], -0.11), g.math('MULTIPLY', g.math('GREATER_THAN', c[2], 0.05), g.math('LESS_THAN', c[2], 0.14)))
        m = g.math('MULTIPLY', g.math('ADD', banda(-0.045, -0.012), banda(0.01, 0.043)), zona)
        capa = g.mix(m, capa, rgb('#0d0d0e'))
    elif franjas == 'senal':
        c = g.xyz(P)
        u = g.math('MULTIPLY', g.math('ADD', c[0], c[1]), 8.0)
        m = g.math('GREATER_THAN', g.math('FRACT', u), 0.5)
        capa = g.mix(m, capa, rgb('#121211'))
    edge, _ = g.borde(radio)
    desc = g.noise(P, 10.0, 7.0, 0.78)
    w = g.math('ADD', g.math('MULTIPLY', edge, 7.0), g.math('MULTIPLY', desc, 1.1))
    th = 1.0 - desgaste * 0.62
    salto = g.ramp(g.math('DIVIDE', w, 2.5), [(th / 2.5, 0.0), ((th + 0.035) / 2.5, 1.0)])
    color = g.mix(salto, capa, oxido)
    rincon = g.hueco(0.05)
    color = g.mix(g.math('MULTIPLY', rincon, 0.8, clamp=True), color, rgb('#0e0a08'))
    rough = g.mix(salto, g.math('ADD', 0.42, g.math('MULTIPLY', sucio, 0.3)), r_ox)
    metal = g.math('MULTIPLY', salto, acero_m)
    alt = g.math('ADD', g.math('MULTIPLY', altura, salto), g.math('MULTIPLY', g.math('SUBTRACT', 1.0, salto), 1.2))
    g.cerrar(color, rough, metal, alt, nbev, fuerza=0.5, dist=0.0015)
    return g.mat

def mat_lente():
    m = nuevo_mat('lente'); g = G(m)
    bsdf = g.n('ShaderNodeBsdfPrincipled'); out = g.n('ShaderNodeOutputMaterial')
    bsdf.inputs['Base Color'].default_value = rgb('#8fe07a'); bsdf.inputs['Roughness'].default_value = 0.03
    bsdf.inputs['Transmission Weight'].default_value = 1.0; bsdf.inputs['IOR'].default_value = 1.5
    g.t.links.new(bsdf.outputs[0], out.inputs['Surface'])
    return m

def mat_lampara():
    m = nuevo_mat('lampara'); g = G(m)
    em = g.n('ShaderNodeEmission'); out = g.n('ShaderNodeOutputMaterial')
    em.inputs['Color'].default_value = rgb('#93C572'); em.inputs['Strength'].default_value = 9.0
    g.t.links.new(em.outputs[0], out.inputs['Surface'])
    return m

HIERRO = mat_hierro('hierro', 0.56)
HERRAJE = mat_hierro('herraje', 0.66, radio=0.012)
MADERA = mat_madera('madera')
CASCO = mat_pintura('casco', '#4d545b', 'casco', 0.7)
SENAL = mat_pintura('senal', '#d6cba6', 'senal', 0.42, radio=0.0025)
MANGO = mat_pintura('mango', '#121110', None, 0.3)
LENTE = mat_lente(); LAMPARA = mat_lampara()

# ───────────────────────── el cuerpo: un tramo de carril ─────────────────────────
FONDO = 0.25                       # fondo del cuerpo (de delante a atrás)
YF = -FONDO / 2                    # cara frontal

def solido_perfil(media, fondo, bev=0.006):
    """Extruye un perfil simétrico (lista de puntos x≥0, z) a lo largo de Y."""
    pts = media + [(-x, z) for x, z in reversed(media) if x > 1e-6]
    bm = bmesh.new()
    vs = [bm.verts.new((x, -fondo / 2, z)) for x, z in pts]
    f = bm.faces.new(vs)
    ext = bmesh.ops.extrude_face_region(bm, geom=[f])
    bmesh.ops.translate(bm, vec=(0, fondo, 0), verts=[v for v in ext['geom'] if isinstance(v, bmesh.types.BMVert)])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bevel(bm, bev, 3, angle=32)
    return bm

def arco(n, fx, fz):
    return [(fx(i / n), fz(i / n)) for i in range(1, n)]

# Torso: patín abajo, alma en el centro y un ala ancha arriba (los hombros).
torso_p = [(0.0, 0.44), (0.19, 0.44), (0.19, 0.487)]
torso_p += arco(9, lambda t: 0.135 + 0.055 * (1 - sin(t * pi / 2)), lambda t: 0.487 + 0.073 * (1 - cos(t * pi / 2)))
torso_p += [(0.135, 0.56), (0.135, 0.672)]
torso_p += arco(9, lambda t: 0.135 + 0.09 * (1 - cos(t * pi / 2)), lambda t: 0.672 + 0.088 * sin(t * pi / 2))
torso_p += [(0.225, 0.76), (0.225, 0.82), (0.0, 0.82)]
raiz = vacio('mascota')
torso = objeto('torso', solido_perfil(torso_p, FONDO), HIERRO, parent=raiz)

# Cabeza: la cabeza del carril. Gira sobre el ala de los hombros.
Z_CUELLO = 0.82
cab_p = [(0.0, 0.0), (0.172, 0.0), (0.172, 0.008)]
cab_p += arco(6, lambda t: 0.162 + 0.01 * (1 - sin(t * pi / 2)), lambda t: 0.008 + 0.03 * (1 - cos(t * pi / 2)))
cab_p += [(0.162, 0.038), (0.162, 0.112)]
cab_p += arco(8, lambda t: 0.162 + 0.038 * (1 - cos(t * pi / 2)), lambda t: 0.112 + 0.052 * sin(t * pi / 2))
cab_p += [(0.2, 0.164), (0.2, 0.236)]
cab_p += arco(7, lambda t: 0.168 + 0.032 * cos(t * pi / 2), lambda t: 0.236 + 0.034 * sin(t * pi / 2))
cab_p += [(0.168, 0.27), (0.0, 0.274)]
cabeza = objeto('cabeza', solido_perfil(cab_p, FONDO), HIERRO, T(0, 0, Z_CUELLO), torso)

# Boca: una ranura curva, media sonrisa hacia su izquierda.
RB = 0.085
arc = [radians(a) for a in range(248, 304, 4)]
pts_b = [(0.016 + RB * cos(a), YF, 0.02 + RB + RB * sin(a)) for a in arc]
rad_b = [0.0066 * (0.35 + 0.65 * max(0.0, sin(pi * i / (len(arc) - 1))) ** 0.6) for i in range(len(arc))]
corte = objeto('corte_boca', bm_tube(pts_b, rad_b, 10), HIERRO, T(0, 0, Z_CUELLO))
mod = cabeza.modifiers.new('boca', 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = corte; mod.solver = 'EXACT'
bpy.context.view_layer.update()
dg = bpy.context.evaluated_depsgraph_get()
nueva = bpy.data.meshes.new_from_object(cabeza.evaluated_get(dg))
cabeza.modifiers.clear(); vieja = cabeza.data; cabeza.data = nueva; bpy.data.meshes.remove(vieja)
bpy.data.objects.remove(corte)
for p in cabeza.data.polygons: p.use_smooth = True
cabeza.data.set_sharp_from_angle(angle=radians(35))

# Ojos: lámparas de señal. Aro de acero, lente de vidrio verde y la luz dentro.
Z_OJO, X_OJO, ESC_OJO = 0.122, 0.094, 1.1
aro_p = [(0.0, 0.012), (0.046, 0.012), (0.046, 0.036), (0.049, 0.042), (0.055, 0.042), (0.06, 0.037), (0.06, 0.011), (0.068, 0.009), (0.068, 0.0), (0.0, 0.0)]
ojos = bmesh.new()
for lado in (-1, 1):
    Mo = T(lado * X_OJO, YF, Z_OJO) @ R(90, 'X') @ Matrix.Scale(ESC_OJO, 4)   # el eje Z del aro apunta hacia delante (-Y)
    merge(ojos, bm_lathe(aro_p, 48, 0.0016), Mo)
    for k in range(3):                                       # tornillos del aro
        a = radians(90 + 120 * k + 20 * lado)
        merge(ojos, bm_bolt(0.006, 0.004), Mo @ T(0.064 * cos(a), 0.064 * sin(a), 0.009))
    # bisagra en el lado de fuera
    merge(ojos, bm_box(0.022, 0.03, 0.03, 0.003), Mo @ T(lado * 0.068, 0, 0.018))
    bolt_at(ojos, (Mo @ Vector((lado * 0.079, 0, 0.018))), (lado, 0, 0), 0.009, 0.006)
ojos_o = objeto('ojos', ojos, HERRAJE, T(0, 0, Z_CUELLO), cabeza)

for lado, nom in ((-1, 'R'), (1, 'L')):
    Mo = T(lado * X_OJO, YF, Z_CUELLO + Z_OJO) @ R(90, 'X') @ Matrix.Scale(ESC_OJO, 4)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=0.0462)
    bmesh.ops.scale(bm, vec=(1, 1, 0.52), verts=bm.verts)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.004], context='VERTS')
    objeto('lente_' + nom, bm, LENTE, Mo @ T(0, 0, 0.02), cabeza, sharp=80)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=12, radius=0.021)
    bmesh.ops.scale(bm, vec=(1, 1, 0.45), verts=bm.verts)
    objeto('lampara_' + nom, bm, LAMPARA, Mo @ T(0, 0, 0.016), cabeza, sharp=80)

# Cejas: dos pletinas atornilladas, inclinadas hacia el centro.
for lado, nom in ((-1, 'R'), (1, 'L')):
    bm = bm_box(0.128, 0.034, 0.026, 0.005, 3)
    bolt_at(bm, (lado * 0.04, -0.015, 0), (0, -1, 0), 0.0065, 0.004)
    objeto('ceja_' + nom, bm, HERRAJE, T(lado * 0.098, YF - 0.014, Z_CUELLO + 0.203) @ R(-13 * lado, 'Y'), cabeza)

# Casco de obra, de chapa.
def casco():
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=72, v_segments=36, radius=1)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -1e-4], context='VERTS')
    AX, AY, AZ = 0.246, 0.266, 0.218
    borde_v = [v for v in bm.verts if abs(v.co.z) < 1e-4]
    for v in bm.verts:
        x, y, z = v.co
        nerv = max(0.0, 1 - abs(x) / 0.14) ** 2 * (1 if z > 0.25 else z / 0.25)       # nervio central de delante a atrás
        k = 1 + 0.045 * nerv
        v.co = (x * AX * k, y * AY * k, z * AZ * k)
    # ala: más larga por delante, cae un poco y remata con un labio
    anillo = sorted(borde_v, key=lambda v: math.atan2(v.co.y, v.co.x))
    prev = anillo
    for j, (rr, dz) in enumerate([(1.04, -0.005), (1.11, -0.016), (1.18, -0.027), (1.225, -0.031), (1.243, -0.024)]):
        nuevo = []
        for v in anillo:
            a = math.atan2(v.co.y / AY, v.co.x / AX)
            frente = 1 + 0.3 * max(0, -sin(a)) ** 2
            nuevo.append(bm.verts.new((AX * cos(a) * rr * frente if False else AX * cos(a) * (1 + (rr - 1) * frente), AY * sin(a) * (1 + (rr - 1) * frente), dz)))
        n = len(anillo)
        for i in range(n):
            bm.faces.new((prev[i], prev[(i + 1) % n], nuevo[(i + 1) % n], nuevo[i]))
        prev = nuevo
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm
Z_CASCO = Z_CUELLO + 0.274 - 0.036
casco_o = objeto('casco', casco(), CASCO, T(0, 0.004, Z_CASCO) @ R(-5, 'X') @ R(-4, 'Y'), cabeza, sharp=50)
sol = casco_o.modifiers.new('grosor', 'SOLIDIFY'); sol.thickness = 0.006; sol.offset = 1.0

# ───────────────────────── brazos ─────────────────────────
def ik2(S, Tg, l1, l2, polo):
    d = Tg - S; dist = min(d.length, l1 + l2 - 1e-4); dn = d.normalized()
    a = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = sqrt(max(0.0, l1 * l1 - a * a))
    p = polo - polo.dot(dn) * dn; p.normalize()
    return S + dn * a + p * h

SEC = 0.095                         # sección de las vigas del brazo
L1 = L2 = 0.2
G_MANO = Vector((0, -0.0175, 0.084))         # centro del hueco de la mano, en coordenadas de la mano

def mano(seed, agarra):
    bm = bmesh.new()
    merge(bm, bm_viga(0.10, 0.115, 0.04, seed, 0.013, 0.003, 0.003, 0.008), T(0, -0.0175, 0))
    merge(bm, bm_viga(0.116, 0.04, 0.09, seed + 1, 0.013, 0.003, 0.003, 0.008), T(0, 0.02, 0.04))
    for i, x in enumerate((-0.0435, -0.0145, 0.0145, 0.0435)):
        merge(bm, bm_viga(0.0265, 0.04, 0.088 + random.uniform(-0.006, 0.004), seed + 2 + i, 0.009, 0.002, 0.003, 0.006),
              T(x, -0.055, 0.04) @ R(random.uniform(-3, 3), 'X'))
    merge(bm, bm_viga(0.06, 0.112, 0.026, seed + 7, 0.013, 0.002, 0.003, 0.007), T(0.012, -0.0175, 0.127))
    if not agarra:
        merge(bm, bm_box(0.1, 0.03, 0.08, 0), T(0, -0.0175, 0.085))
    return bm

def brazo(nom, lado, S, W, polo, M_mano, seed, agarra):
    E = ik2(S, W, L1, L2, polo)
    normal = (E - S).cross(W - E).normalized()
    b = objeto('brazo_' + nom, bm_viga(SEC, SEC, L1 + 0.02, seed), MADERA, frame(E - S, normal, S), torso)
    a = objeto('antebrazo_' + nom, bm_viga(SEC, SEC, L2, seed + 1), MADERA, frame(W - E, normal, E), b)
    m = objeto('mano_' + nom, mano(seed + 2, agarra), MADERA, M_mano, a)
    # codo: un pasador con cabeza a cada lado
    h = bmesh.new()
    merge(h, bm_cyl(0.019, SEC + 0.024, 20, 0.002), R(90, 'Y'))
    bolt_at(h, (SEC / 2 + 0.011, 0, 0), (1, 0, 0), 0.017, 0.011); bolt_at(h, (-SEC / 2 - 0.011, 0, 0), (-1, 0, 0), 0.017, 0.011)
    # abrazadera de la muñeca
    merge(h, bm_box(SEC + 0.014, SEC + 0.014, 0.042, 0.004), T(0, 0, L2 - 0.04))
    for d in ((0, 1, 0), (0, -1, 0)):
        bolt_at(h, Vector(d) * (SEC / 2 + 0.007) + Vector((0, 0, L2 - 0.04)), d, 0.012, 0.008)
    objeto('antebrazo_' + nom + '_h', h, HERRAJE, WM[a.name], a)
    return b, a, m

# Palanca de cambio: posición del eje y punto de agarre
PAL = Vector((0.60, -0.14, 0.0)); Z_EJE = 0.135
REPOSO, TIRON = radians(3), radians(17)                 # inclinación hacia la mascota: en reposo y al tirar
EJE = PAL + Vector((0, 0, Z_EJE))
S_L = Vector((0.268, 0.0, 0.778)); POLO_L = Vector((0.25, 0.35, -1))

def pose_L(incl):
    """Matrices de mundo de la palanca y del brazo que la agarra, para una inclinación dada."""
    d = Vector((-sin(incl), 0, cos(incl)))
    ag = EJE + d * 0.585
    hz = ag - S_L; hz = (hz - hz.dot(d) * d).normalized()
    Mm = frame(hz, -d); W = ag - Mm.to_3x3() @ G_MANO; Mm.translation = W
    E = ik2(S_L, W, L1, L2, POLO_L)
    n = (E - S_L).cross(W - E).normalized()
    return dict(brazo=frame(E - S_L, n, S_L), ante=frame(W - E, n, E), mano=Mm, palanca=frame(d, (1, 0, 0), EJE), W=W)

INCL = radians(float(ARGS[ARGS.index('--pose') + 1])) if '--pose' in ARGS else REPOSO
P0 = pose_L(INCL)
brazo_L = brazo('L', 1, S_L, P0['W'], POLO_L, P0['mano'], 3, True)

# brazo derecho: puño en la cadera
S_R = Vector((-0.268, 0.0, 0.778)); W_R = Vector((-0.268, -0.035, 0.572))
E_R = ik2(S_R, W_R, L1, L2, Vector((-1, 0.3, 0)))
M_mano_R = frame((W_R - E_R) + Vector((0.12, 0, -0.02)), (0, 0, 1), W_R)
brazo_R = brazo('R', -1, S_R, W_R, Vector((-1, 0.3, 0)), M_mano_R, 21, False)

# herrajes del torso: soportes de los hombros
th = bmesh.new()
for lado in (-1, 1):
    merge(th, bm_box(0.085, 0.118, 0.1, 0.006, 3), T(lado * 0.262, 0, 0.778))
    bolt_at(th, (lado * 0.262, -0.059, 0.778), (0, -1, 0), 0.021, 0.014)
    bolt_at(th, (lado * 0.262, 0.059, 0.778), (0, 1, 0), 0.021, 0.014)
    merge(th, bm_box(0.05, 0.14, 0.02, 0.004), T(lado * 0.232, 0, 0.83))            # pletina sobre el ala
    for y in (-0.045, 0.045): bolt_at(th, (lado * 0.232, y, 0.84), (0, 0, 1), 0.01, 0.007)
objeto('torso_h', th, HERRAJE, parent=torso)

# ───────────────────────── piernas y pies ─────────────────────────
SEC_P = 0.116
for nom, lado, cadera, tobillo, giro in (('R', -1, Vector((-0.098, 0, 0.47)), Vector((-0.175, -0.012, 0.1)), 9),
                                          ('L', 1, Vector((0.098, 0, 0.47)), Vector((0.118, 0.008, 0.1)), -6)):
    Lp = (tobillo - cadera).length
    Mp = frame(tobillo - cadera, (1, 0, 0), cadera)                   # Z local hacia abajo, Y local hacia delante
    p = objeto('pierna_' + nom, bm_viga(SEC_P, SEC_P, Lp, 40 + lado, 0.0105, 0.0075, 0.006), MADERA, Mp, torso)
    h = bmesh.new()
    zr = Lp * 0.52                                                    # placa de la rodilla
    merge(h, bm_box(SEC_P + 0.016, 0.014, 0.085, 0.004), T(0, SEC_P / 2 + 0.004, zr))
    for dx in (-0.03, 0.03): bolt_at(h, (dx, SEC_P / 2 + 0.011, zr), (0, 1, 0), 0.014, 0.009)
    merge(h, bm_box(0.014, SEC_P + 0.02, 0.085, 0.004), T(lado * (SEC_P / 2 + 0.004), 0, zr))
    bolt_at(h, (lado * (SEC_P / 2 + 0.011), 0, zr), (lado, 0, 0), 0.014, 0.009)
    objeto('pierna_' + nom + '_h', h, HERRAJE, Mp, p)
    # pie: un bloque de fundición con la caja donde entra la pierna
    f = bmesh.new()
    blo = bmesh.new(); bmesh.ops.create_cube(blo, size=1)
    for v in blo.verts:
        arriba = v.co.z > 0
        v.co = (v.co.x * (0.168 if arriba else 0.205), v.co.y * (0.215 if arriba else 0.285) + (-0.012 if arriba else -0.03), v.co.z * 0.085 + 0.0425)
    bevel(blo, 0.011, 3); merge(f, blo)
    merge(f, bm_box(0.178, 0.178, 0.02, 0.005), T(0, 0, 0.092))
    merge(f, bm_box(SEC_P + 0.03, SEC_P + 0.03, 0.05, 0.006, 3), T(0, 0, 0.122))
    for d in ((0, -1, 0), (lado, 0, 0)):
        bolt_at(f, Vector(d) * (SEC_P / 2 + 0.015) + Vector((0, 0, 0.124)), d, 0.014, 0.009)
    for sx in (-1, 1):
        bolt_at(f, (sx * 0.062, -0.068, 0.102), (0, 0, 1), 0.011, 0.007)
    objeto('pie_' + nom, f, HIERRO, T(tobillo.x + lado * 0.004, tobillo.y, 0) @ R(giro, 'Z'), raiz)

# ───────────────────────── palanca de cambio de agujas ─────────────────────────
def sector(r, h, bev):
    bm = bm_cyl(r, h, 48, 0)
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, -0.05, 0), plane_no=(0, 1, 0), clear_inner=True)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bev: bevel(bm, bev, 2, angle=40)
    return bm
base = bmesh.new()
merge(base, bm_box(0.31, 0.21, 0.028, 0.006, 3), T(0, 0, 0.014))
for sx in (-1, 1):
    for sy in (-1, 1): bolt_at(base, (sx * 0.125, sy * 0.075, 0.028), (0, 0, 1), 0.016, 0.011)
merge(base, bm_box(0.15, 0.1, 0.05, 0.006, 3), T(0, 0, 0.05))
for sy in (-1, 1):                                                    # dos sectores con el eje entre ellos
    merge(base, sector(0.118, 0.013, 0.003), T(0, sy * 0.03, Z_EJE) @ R(90, 'X'))
merge(base, bm_cyl(0.017, 0.105, 20, 0.002), T(0, 0, Z_EJE) @ R(90, 'X'))
bolt_at(base, (0, -0.0525, Z_EJE), (0, -1, 0), 0.024, 0.014); bolt_at(base, (0, 0.0525, Z_EJE), (0, 1, 0), 0.024, 0.014)
base_o = objeto('palanca_base', base, HERRAJE, T(*PAL), raiz)
objeto('senal', sector(0.106, 0.004, 0.001), SENAL, T(PAL.x, PAL.y - 0.0385, Z_EJE) @ R(90, 'X'), base_o)

barra = bmesh.new()
cuerpo = bmesh.new(); bmesh.ops.create_cube(cuerpo, size=1)
for v in cuerpo.verts:
    arriba = v.co.z > 0
    v.co = (v.co.x * (0.03 if arriba else 0.042), v.co.y * (0.019 if arriba else 0.024), -0.06 if not arriba else 0.76)
bevel(cuerpo, 0.004, 2); merge(barra, cuerpo)
merge(barra, bm_cyl(0.03, 0.03, 24, 0.003), R(90, 'X'))
merge(barra, bm_lathe([(0.0, 0.0), (0.017, 0.0), (0.019, 0.012)], 24, 0), T(0, 0, 0.752))
palanca = objeto('palanca', barra, HERRAJE, P0['palanca'], base_o)
mango_p = [(0.0, 0.0), (0.016, 0.0), (0.022, 0.012), (0.025, 0.05), (0.031, 0.1), (0.034, 0.135), (0.032, 0.16), (0.024, 0.178), (0.012, 0.187), (0.0, 0.189)]
objeto('mango', bm_lathe(mango_p, 32, 0), MANGO, local(palanca, T(0, 0, 0.762)), palanca, sharp=50)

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

def preview(path, cam_pos=(1.75, -3.3, 1.05), mira=(0.14, 0, 0.6), lente=75, res=(900, 1000), samples=96):
    usar_gpu()
    scene.cycles.samples = samples; scene.cycles.use_denoising = True
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.view_settings.view_transform = 'AgX'
    suelo = bpy.data.meshes.new('suelo'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=8); bm.to_mesh(suelo); bm.free()
    so = bpy.data.objects.new('suelo', suelo); scene.collection.objects.link(so)
    ms = nuevo_mat('suelo'); ms.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (0.11, 0.105, 0.1, 1)
    ms.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.7; suelo.materials.append(ms)
    w = bpy.data.worlds.new('w'); scene.world = w
    try: w.use_nodes = True
    except Exception: pass
    nt = w.node_tree; bg = nt.nodes['Background']
    env = nt.nodes.new('ShaderNodeTexEnvironment'); env.image = bpy.data.images.load(os.path.join(TEX, 'belfast_sunset_puresky_2k.hdr'))
    nt.links.new(env.outputs[0], bg.inputs['Color']); bg.inputs['Strength'].default_value = 0.35
    def luz(nombre, pos, energia, tam, color):
        l = bpy.data.lights.new(nombre, 'AREA'); l.energy = energia; l.size = tam; l.color = color
        o = bpy.data.objects.new(nombre, l); scene.collection.objects.link(o)
        o.location = pos; o.rotation_euler = (Vector((0.1, 0, 0.6)) - Vector(pos)).to_track_quat('-Z', 'Y').to_euler()
    luz('clave', (-1.6, -2.4, 2.6), 520, 1.6, (1, 0.95, 0.88))
    luz('relleno', (2.6, -1.6, 1.2), 140, 2.5, (0.8, 0.88, 1))
    luz('contra', (0.8, 2.6, 2.2), 380, 1.2, (1, 0.9, 0.8))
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
    preview(out, **extra)

# ───────────────────────── animación: tira de la palanca ─────────────────────────
def suave(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)

def animar(N=60):
    scene.render.fps = 24; scene.frame_start = 0; scene.frame_end = N
    obs = dict(palanca=palanca, brazo=brazo_L[0], ante=brazo_L[1], mano=brazo_L[2])
    prev = {}
    for f in range(N + 1):
        t = f / N
        k = suave(t / 0.28) if t < 0.5 else 1 - suave((t - 0.5) / 0.5)
        M = pose_L(REPOSO + (TIRON - REPOSO) * k)
        for key in ('palanca', 'brazo', 'ante', 'mano'):
            ob = obs[key]; WM[ob.name] = M[key]
            ob.matrix_basis = WM[ob.parent.name].inverted() @ M[key]
            q = ob.rotation_quaternion.copy()
            if key in prev and q.dot(prev[key]) < 0:
                q.negate(); ob.rotation_quaternion = q
            prev[key] = q
            ob.keyframe_insert('rotation_quaternion', frame=f)
    scene.frame_set(0)

# ───────────────────────── horneado y exportación ─────────────────────────
GRUPOS = {
    'cuerpo':   (2048, ['torso', 'cabeza', 'pie_L', 'pie_R']),
    'herrajes': (2048, ['ojos', 'ceja_L', 'ceja_R', 'torso_h', 'antebrazo_L_h', 'antebrazo_R_h', 'pierna_L_h', 'pierna_R_h', 'palanca_base', 'palanca']),
    'madera':   (2048, ['brazo_L', 'antebrazo_L', 'mano_L', 'brazo_R', 'antebrazo_R', 'mano_R', 'pierna_L', 'pierna_R']),
    'pintura':  (1024, ['casco', 'senal', 'mango']),
}
RELLENO = dict(color=(0.12, 0.07, 0.04, 1), rough=(0.8, 0.8, 0.8, 1), metal=(0, 0, 0, 1), normal=(0.5, 0.5, 1, 1), ao=(1, 1, 1, 1))

def aplicar_modificadores():
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in scene.objects:
        if ob.type == 'MESH' and ob.modifiers:
            nueva = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
            vieja = ob.data; ob.modifiers.clear(); ob.data = nueva; bpy.data.meshes.remove(vieja)
    # triangular antes de desplegar y hornear: así las tangentes del horneado son las del modelo exportado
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
    os.makedirs(SALIDA, exist_ok=True)
    usar_gpu()
    aplicar_modificadores()
    # suelo provisional: para que la oclusión recoja el contacto con el terreno
    me = bpy.data.meshes.new('suelo_ao'); bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=6); bm.to_mesh(me); bm.free()
    suelo = bpy.data.objects.new('suelo_ao', me); scene.collection.objects.link(suelo)
    for grupo, (res, nombres) in GRUPOS.items():
        obs = [bpy.data.objects[n] for n in nombres]
        seleccionar(obs)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.uv.smart_project(angle_limit=radians(66), island_margin=0.006)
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
    # materiales simples con nombre: las texturas horneadas se asignan en la página
    simples = {}
    def simple(n):
        if n not in simples:
            viejo = bpy.data.materials.get(n)
            if viejo: viejo.name = n + '_proc'            # el material de nodos cede su nombre al exportado
            simples[n] = bpy.data.materials.new(n)
        return simples[n]
    de_grupo = {n: g for g, (_, ns) in GRUPOS.items() for n in ns}
    for ob in scene.objects:
        if ob.type != 'MESH': continue
        nombre = de_grupo.get(ob.name) or ob.data.materials[0].name
        ob.data.materials.clear(); ob.data.materials.append(simple(nombre))
    animar()
    bpy.ops.export_scene.gltf(filepath=os.path.join(SALIDA, 'mascota-rail.glb'), export_format='GLB', export_apply=True,
                              export_tangents=True, export_yup=True, export_animations=True, export_animation_mode='SCENE',
                              export_frame_range=True, export_force_sampling=True, export_cameras=False, export_lights=False)

if '--export' in ARGS:
    exportar()
