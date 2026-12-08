# Mascota de la Universidad Loyola (investigación con datos), modelada por código a partir de la hoja de vistas y la
# imagen en tres cuartos. Cuerpo: bloque de papel continuo pijama plegado, atado con dos cinchas de lona.
# Cabeza: fichero de roble con fichas, ojos de lente con luz azul en aros de latón, cejas de pinzas negras,
# portaetiquetas y tirador de latón. Brazos y piernas: reglas de madera graduadas con remaches y pletinas de latón.
# Manos de madera torneada. Pies: pisapapeles de hierro fundido. Lleva un lápiz y un cuaderno con un gráfico de
# dispersión y su recta de regresión.
# Uso:
#   Blender -b -P loyola-mascota.py -- --preview salida.png [--samples N] [--cam x,y,z,lx,ly,lz,lente]
#   Blender -b -P loyola-mascota.py -- --export
# Medidas en metros. La mascota mira hacia -Y. Su derecha es -X.

import sys, os, importlib, random
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import piezas; importlib.reload(piezas)
from piezas import *

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
SALIDA = os.path.join(AQUI, '..', 'disenos', 'assets', 'mascota-loyola')
nueva_escena(13)
rnd = random.Random(13)

# ───────────────────────── ayudas de nodos ─────────────────────────
def menor(g, a, b): return g.math('LESS_THAN', a, b)
def mayor(g, a, b): return g.math('GREATER_THAN', a, b)
def por(g, *xs):
    r = xs[0]
    for x in xs[1:]: r = g.math('MULTIPLY', r, x)
    return r
def entre(g, v, a, b): return por(g, mayor(g, v, a), menor(g, v, b))
def linea(g, v, paso, w):
    """1 cerca de los múltiplos de paso (ancho relativo w)."""
    return mayor(g, g.math('ABSOLUTE', g.math('SUBTRACT', g.math('FRACT', g.math('DIVIDE', v, paso)), 0.5)), 0.5 - w)

# ───────────────────────── materiales ─────────────────────────
ANCHO_REGLA = 0.03

def marcas_regla(g, P, c, ancho, paso=0.004):
    """Graduación de una regla: rayas en los dos cantos (más largas cada 5 y cada 10) y cifras ilegibles."""
    x, z = c[0], c[2]
    e = g.math('SUBTRACT', ancho / 2, g.math('ABSOLUTE', x))
    zp = g.math('DIVIDE', z, paso)
    k = g.math('FLOOR', g.math('ADD', zp, 0.5))
    f = g.math('ABSOLUTE', g.math('SUBTRACT', zp, k))
    es5 = menor(g, g.math('FRACT', g.math('ADD', g.math('DIVIDE', k, 5.0), 0.01)), 0.05)
    es10 = menor(g, g.math('FRACT', g.math('ADD', g.math('DIVIDE', k, 10.0), 0.01)), 0.05)
    largo = g.math('ADD', 0.16 * ancho, g.math('ADD', g.math('MULTIPLY', es5, 0.09 * ancho), g.math('MULTIPLY', es10, 0.1 * ancho)))
    raya = por(g, menor(g, f, 0.12), menor(g, e, largo))
    z10 = g.math('DIVIDE', z, paso * 10)
    d10 = g.math('MULTIPLY', g.math('SUBTRACT', z10, g.math('FLOOR', z10)), paso * 10)       # distancia a la marca de 10
    caja = por(g, entre(g, d10, 0.0011, 0.0062), entre(g, e, 0.36 * ancho, 0.58 * ancho))
    glifo = g.ramp(g.noise(g.mapa(P, (2600, 2600, 1500)), 1.0, 2.0, 0.5), [(0.5, 0.0), (0.55, 1.0)])
    return g.math('MAXIMUM', raya, por(g, caja, glifo))

def mat_madera(nombre, tonos, veta_col, escala, rough0, gasto, regla=False, juntas=None, poro_f=0.3):
    """Madera barnizada vieja: anillos, poro, cantos gastados y mugre en los rincones."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    n = g.noise(g.mapa(P, escala), 1.0, 3.0, 0.55)
    anillo = g.math('FRACT', g.math('MULTIPLY', n, 10.0))
    tardio = g.ramp(anillo, [(0.0, 0.0), (0.68, 0.1), (0.9, 1.0), (1.0, 0.25)])
    poro = g.ramp(g.noise(g.mapa(P, tuple(e * 7 for e in escala)), 1.0, 2.0, 0.6), [(0.6, 0.0), (0.68, 1.0)])
    mancha = g.noise(P, 6.0, 4.0, 0.6)
    color = g.mix(g.ramp(mancha, [(0.3, 0.0), (0.7, 1.0)]), rgb(tonos[0]), rgb(tonos[1]))
    color = g.mix(g.math('MULTIPLY', tardio, 0.65), color, rgb(veta_col))
    color = g.mix(g.math('MULTIPLY', poro, poro_f), color, rgb(veta_col))
    if juntas:
        # ensambles de cola de milano en las esquinas: testa más oscura, alternando con la cara lateral
        W, D = juntas
        nx = g.math('ABSOLUTE', g.xyz(g.geo.outputs['Normal'])[0])
        esquina = por(g, mayor(g, g.math('ABSOLUTE', c[0]), W / 2 - 0.013), mayor(g, g.math('ABSOLUTE', c[1]), D / 2 - 0.013))
        banda = menor(g, g.math('FRACT', g.math('DIVIDE', c[2], 0.05)), 0.5)
        lado_ = mayor(g, nx, 0.5)
        testa = g.math('ABSOLUTE', g.math('SUBTRACT', banda, lado_))      # en el lateral una banda, en el frente la otra
        testa = por(g, esquina, testa)
        anillos_t = g.ramp(g.math('FRACT', g.math('MULTIPLY', g.noise(P, 300.0, 2.0), 6.0)), [(0.0, 0.0), (0.85, 0.2), (1.0, 1.0)])
        color = g.mix(g.math('MULTIPLY', testa, 0.5), color, g.mix(g.math('MULTIPLY', anillos_t, 0.6), rgb('#6b3d1d'), rgb('#4a2711')))
        costura = por(g, esquina, linea(g, c[2], 0.025, 0.018))
        color = g.mix(g.math('MULTIPLY', costura, 0.5), color, rgb('#2a160a'))
    edge, nbev = g.borde(0.003)
    roce = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 30.0, 4.0, 0.6)), [(0.95, 0.0), (1.4, 1.0)])
    color = g.mix(g.math('MULTIPLY', roce, 0.55), color, rgb(gasto))
    sucio = g.math('MULTIPLY', g.hueco(0.02), 0.75, clamp=True)
    color = g.mix(sucio, color, rgb('#22150b'))
    rough = g.math('ADD', rough0, g.math('ADD', g.math('MULTIPLY', mancha, 0.12), g.math('MULTIPLY', roce, 0.2)))
    altura = g.math('SUBTRACT', g.math('MULTIPLY', tardio, 0.2), g.math('MULTIPLY', poro, 0.35))
    if regla:
        m = marcas_regla(g, P, c, ANCHO_REGLA)
        color = g.mix(g.math('MULTIPLY', m, 0.88), color, rgb('#1b1814'))
        altura = g.math('SUBTRACT', altura, g.math('MULTIPLY', m, 0.3))
    g.cerrar(color, rough, 0.0, altura, nbev, fuerza=0.25, dist=0.0005)
    return g.mat

def mat_laton(nombre):
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 10.0, 4.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.7, 1.0)]), rgb('#9c7733'), rgb('#bf9748'))
    patina = g.ramp(g.noise(P, 18.0, 5.0, 0.65), [(0.5, 0.0), (0.72, 1.0)])
    color = g.mix(g.math('MULTIPLY', patina, 0.65), color, rgb('#55432a'))
    edge, nbev = g.borde(0.0015)
    brillo = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 40.0, 3.0)), [(0.9, 0.0), (1.3, 1.0)])
    color = g.mix(g.math('MULTIPLY', brillo, 0.7), color, rgb('#e2c27a'))
    ray = rayas(g, 150.0, 0.8)
    color = g.mix(g.math('MULTIPLY', ray, 0.4), color, rgb('#d8b878'))
    rincon = g.math('MULTIPLY', g.hueco(0.012), 0.8, clamp=True)
    color = g.mix(rincon, color, rgb('#2a2010'))
    rough = g.math('ADD', 0.26, g.math('ADD', g.math('MULTIPLY', n1, 0.1), g.math('MULTIPLY', patina, 0.3)))
    rough = g.math('ADD', rough, g.math('MULTIPLY', rincon, 0.3))
    metal = g.math('SUBTRACT', 1.0, g.math('ADD', g.math('MULTIPLY', rincon, 0.5), g.math('MULTIPLY', patina, 0.25)))
    g.cerrar(color, rough, metal, g.math('MULTIPLY', ray, -0.4), nbev, fuerza=0.2, dist=0.0004)
    return g.mat

def mat_fundicion(nombre):
    """Hierro fundido sin pintar: superficie de arena, poros, óxido en los huecos y cantos bruñidos por el uso."""
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 9.0, 5.0, 0.65)
    poros = g.ramp(g.voronoi(P, 260.0, 'F1'), [(0.0, 1.0), (0.18, 0.0)])
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.75, 1.0)]), rgb('#221f1c'), rgb('#36322d'))
    polvo = g.ramp(g.noise(P, 40.0, 4.0, 0.6), [(0.5, 0.0), (0.75, 1.0)])
    color = g.mix(g.math('MULTIPLY', polvo, 0.45), color, rgb('#5d5852'))
    ox = g.ramp(g.noise(P, 22.0, 5.0, 0.7), [(0.58, 0.0), (0.72, 1.0)])
    rincon = g.math('MULTIPLY', g.hueco(0.03), 0.9, clamp=True)
    oxido = g.math('MAXIMUM', g.math('MULTIPLY', ox, 0.8), g.math('MULTIPLY', rincon, 0.6))
    color = g.mix(oxido, color, rgb('#4e3220'))
    edge, nbev = g.borde(0.004)
    pulido = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 25.0, 5.0, 0.65)), [(1.0, 0.0), (1.35, 1.0)])
    color = g.mix(pulido, color, rgb('#7c766d'))
    color = g.mix(g.math('MULTIPLY', poros, 0.6), color, rgb('#110f0d'))
    metal = g.math('ADD', 0.3, g.math('MULTIPLY', pulido, 0.6))
    rough = g.math('SUBTRACT', g.math('ADD', 0.72, g.math('MULTIPLY', oxido, 0.15)), g.math('MULTIPLY', pulido, 0.38))
    altura = g.math('SUBTRACT', g.math('MULTIPLY', n1, 0.35), g.math('MULTIPLY', poros, 0.5))
    g.cerrar(color, rough, metal, altura, nbev, fuerza=0.35, dist=0.0008)
    return g.mat

def mat_hoja(nombre, ancho):
    """Papel continuo pijama: bandas verde pálido, tiras de arrastre con agujeros, columnas de cifras y lápiz.
    Coordenadas del objeto: X a lo ancho (centrado), Z hacia arriba."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P); x, z = c[0], c[2]
    n1 = g.noise(P, 5.0, 4.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.75, 1.0)]), rgb('#f0ebda'), rgb('#e4d9bb'))
    ax = g.math('ABSOLUTE', x)
    dentro = menor(g, ax, ancho / 2 - 0.024)
    banda = menor(g, g.math('FRACT', g.math('DIVIDE', z, 0.05)), 0.5)
    claro = menor(g, g.math('FRACT', g.math('DIVIDE', g.math('ADD', x, 0.4), 0.09)), 0.3)
    verde = por(g, banda, dentro, g.math('SUBTRACT', 1.0, g.math('MULTIPLY', claro, 0.55)))
    color = g.mix(g.math('MULTIPLY', verde, 0.9), color, rgb('#b3cf98'))
    regla_v = por(g, linea(g, g.math('ADD', x, 0.4), 0.045, 0.02), dentro)
    color = g.mix(g.math('MULTIPLY', regla_v, 0.6), color, rgb('#94b585'))
    # tiras de arrastre
    hx = g.math('SUBTRACT', ax, ancho / 2 - 0.011)
    hz = g.math('MULTIPLY', g.math('SUBTRACT', g.math('FRACT', g.math('DIVIDE', z, 0.0127)), 0.5), 0.0127)
    d = g.math('SQRT', g.math('ADD', g.math('MULTIPLY', hx, hx), g.math('MULTIPLY', hz, hz)))
    agujero = menor(g, d, 0.0033)
    anillo = g.math('MULTIPLY', g.ramp(d, [(0.0033, 1.0), (0.0045, 0.0)]), g.math('SUBTRACT', 1.0, agujero))
    perf = por(g, menor(g, g.math('ABSOLUTE', g.math('SUBTRACT', ax, ancho / 2 - 0.022)), 0.0004),
               menor(g, g.math('FRACT', g.math('DIVIDE', z, 0.004)), 0.55))
    # columnas de cifras impresas, demasiado pequeñas para leerse
    fila = menor(g, g.math('ABSOLUTE', g.math('SUBTRACT', g.math('FRACT', g.math('DIVIDE', z, 0.0125)), 0.5)), 0.16)
    bloque = g.ramp(g.noise(g.mapa(P, (16, 0, 70)), 1.0, 2.0, 0.5), [(0.42, 0.0), (0.46, 1.0)])
    glifo = g.ramp(g.noise(g.mapa(P, (1500, 0, 950)), 1.0, 2.0, 0.5), [(0.48, 0.0), (0.55, 1.0)])
    texto = por(g, fila, bloque, glifo, menor(g, ax, ancho / 2 - 0.03))
    color = g.mix(g.math('MULTIPLY', texto, 0.7), color, rgb('#3e3d3b'))
    # anotaciones a lápiz
    trazo = g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', g.noise(g.mapa(P, (22, 0, 130)), 1.0, 3.0, 0.5), 0.5)), [(0.0, 1.0), (0.012, 0.0)])
    zona = g.ramp(g.noise(g.mapa(P, (4, 4, 9)), 1.0, 2.0), [(0.6, 0.0), (0.63, 1.0)])
    lapiz = por(g, trazo, zona, dentro)
    color = g.mix(g.math('MULTIPLY', lapiz, 0.75), color, rgb('#525357'))
    color = g.mix(g.math('MULTIPLY', perf, 0.5), color, rgb('#a59c84'))
    color = g.mix(g.math('MULTIPLY', anillo, 0.25), color, rgb('#b8ad90'))
    color = g.mix(agujero, color, rgb('#8d846c'))
    edge, nbev = g.borde(0.002)
    sucio = g.math('ADD', g.math('MULTIPLY', g.hueco(0.02), 0.6), g.math('MULTIPLY', edge, 0.5))
    color = g.mix(g.math('MULTIPLY', sucio, g.ramp(g.noise(P, 20.0, 3.0), [(0.3, 0.3), (0.7, 1.0)])), color, rgb('#b9a984'))
    rough = g.math('SUBTRACT', 0.84, g.math('MULTIPLY', lapiz, 0.3))
    altura = g.math('SUBTRACT', g.math('MULTIPLY', g.noise(P, 700.0, 2.0), 0.2), g.math('ADD', agujero, g.math('MULTIPLY', perf, 0.4)))
    g.cerrar(color, rough, 0.0, altura, nbev, fuerza=0.25, dist=0.0004)
    return g.mat

def mat_pila(nombre):
    """Cantos de la pila de papel: hojas finas, algunas con la banda verde asomando, y suciedad entre capas."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    n1 = g.noise(P, 6.0, 4.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.75, 1.0)]), rgb('#ece5cf'), rgb('#ddd0ad'))
    hoja = g.noise(g.mapa(P, (3, 3, 1100)), 1.0, 2.0, 0.5)
    color = g.mix(g.ramp(hoja, [(0.58, 0.0), (0.66, 0.8)]), color, rgb('#c6d8b3'))
    capas = linea(g, c[2], 0.0011, 0.12)
    color = g.mix(g.math('MULTIPLY', capas, 0.35), color, rgb('#a99c7c'))
    rincon = g.math('MULTIPLY', g.hueco(0.012), 0.9, clamp=True)
    color = g.mix(rincon, color, rgb('#6c604a'))
    edge, nbev = g.borde(0.002)
    altura = g.math('ADD', g.math('MULTIPLY', capas, -0.5), g.math('MULTIPLY', g.noise(g.mapa(P, (60, 60, 900)), 1.0, 2.0), 0.4))
    g.cerrar(color, 0.86, 0.0, altura, nbev, fuerza=0.35, dist=0.0005)
    return g.mat

def mat_lona(nombre):
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    n1 = g.noise(P, 7.0, 3.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.7, 1.0)]), rgb('#c2b391'), rgb('#d5c8a5'))
    a = g.math('SINE', g.math('MULTIPLY', g.math('ADD', c[0], c[1]), 2300.0))
    b = g.math('SINE', g.math('MULTIPLY', c[2], 2300.0))
    tejido = g.math('MULTIPLY', a, b)
    nervio = g.math('SINE', g.math('MULTIPLY', c[2], 900.0))
    color = g.mix(g.math('MULTIPLY', g.ramp(tejido, [(-1.0, 0.0), (1.0, 1.0)]), 0.25), color, rgb('#a9997a'))
    rincon = g.math('MULTIPLY', g.hueco(0.015), 0.8, clamp=True)
    mugre = g.ramp(g.noise(P, 18.0, 4.0), [(0.45, 0.0), (0.75, 0.6)])
    color = g.mix(g.math('MAXIMUM', rincon, mugre), color, rgb('#7b6e55'))
    edge, nbev = g.borde(0.0015)
    color = g.mix(g.math('MULTIPLY', edge, 0.6, clamp=True), color, rgb('#e3d8bd'))
    altura = g.math('ADD', g.math('MULTIPLY', tejido, 0.3), g.math('MULTIPLY', nervio, 0.2))
    g.cerrar(color, 0.9, 0.0, altura, nbev, fuerza=0.4, dist=0.0004)
    return g.mat

def mat_ficha(nombre):
    """Fichas de cartulina: cada una de un tono algo distinto, polvo en los cantos de arriba."""
    g = G(nuevo_mat(nombre)); P = g.P
    n1 = g.noise(P, 9.0, 3.0, 0.6)
    tono = g.noise(g.mapa(P, (2, 450, 2)), 1.0, 1.0, 0.3)
    color = g.mix(g.ramp(tono, [(0.35, 0.0), (0.65, 1.0)]), rgb('#efe7cf'), rgb('#e3d1a6'))
    color = g.mix(g.math('MULTIPLY', g.ramp(n1, [(0.4, 0.0), (0.8, 1.0)]), 0.4), color, rgb('#d4c193'))
    edge, nbev = g.borde(0.0012)
    color = g.mix(g.math('MULTIPLY', g.math('ADD', edge, g.hueco(0.012)), 0.7, clamp=True), color, rgb('#9d8b66'))
    g.cerrar(color, 0.85, 0.0, g.noise(P, 600.0, 2.0), nbev, fuerza=0.15, dist=0.0003)
    return g.mat

def mat_lapiz(nombre):
    """Lápiz por tramos a lo largo de Z: goma, virola, pintura amarilla, madera afilada y mina."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    z = g.math('ADD', c[2], g.math('MULTIPLY', g.math('SUBTRACT', g.noise(P, 300.0, 2.0), 0.5), 0.006))
    color = g.ramp(z, [(0.0, rgb('#d98f86')), (0.021, rgb('#c2c0b8')), (0.043, rgb('#e2a524')), (0.2, rgb('#d6b183')), (0.238, rgb('#2c2c2e'))], 'CONSTANT')
    metal = g.ramp(z, [(0.0, 0.0), (0.021, 1.0), (0.043, 0.0), (0.238, 0.45)], 'CONSTANT')
    rough = g.ramp(z, [(0.0, 0.85), (0.021, 0.28), (0.043, 0.32), (0.2, 0.75), (0.238, 0.38)], 'CONSTANT')
    edge, nbev = g.borde(0.0012)
    roce = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 60.0, 3.0)), [(1.0, 0.0), (1.5, 1.0)])
    color = g.mix(g.math('MULTIPLY', roce, 0.4), color, rgb('#f2d27c'))
    color = g.mix(g.math('MULTIPLY', g.hueco(0.008), 0.7, clamp=True), color, rgb('#2a2216'))
    g.cerrar(color, rough, metal, g.noise(P, 500.0, 2.0), nbev, fuerza=0.1, dist=0.0002)
    return g.mat

def mat_tapa(nombre):
    """Tapa dura forrada de tela marrón, con las esquinas gastadas hasta el cartón."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P)
    n1 = g.noise(P, 8.0, 4.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.7, 1.0)]), rgb('#43251a'), rgb('#5a3424'))
    tela = g.math('MULTIPLY', g.math('SINE', g.math('MULTIPLY', c[0], 2600.0)), g.math('SINE', g.math('MULTIPLY', c[2], 2600.0)))
    edge, nbev = g.borde(0.003)
    gastado = g.ramp(g.math('ADD', g.math('MULTIPLY', edge, 5.0), g.noise(P, 35.0, 4.0, 0.7)), [(1.0, 0.0), (1.35, 1.0)])
    color = g.mix(gastado, color, rgb('#8c6a4a'))
    color = g.mix(g.math('MULTIPLY', g.hueco(0.01), 0.7, clamp=True), color, rgb('#1c0f09'))
    rough = g.math('ADD', 0.7, g.math('MULTIPLY', gastado, 0.15))
    g.cerrar(color, rough, 0.0, g.math('MULTIPLY', tela, 0.3), nbev, fuerza=0.3, dist=0.0003)
    return g.mat

def mat_cuaderno(nombre):
    """Hojas del cuaderno de laboratorio, cuadriculadas. A la derecha (x>0) un gráfico de dispersión a lápiz con su recta
    de regresión; a la izquierda, renglones de notas ilegibles. Coordenadas del objeto: X a lo ancho desde el lomo, Z arriba."""
    g = G(nuevo_mat(nombre)); P = g.P; c = g.xyz(P); z = c[2]
    x = g.math('MULTIPLY', c[0], -1.0)              # la X local del cuaderno apunta hacia dentro: se invierte para que el gráfico se lea bien
    n1 = g.noise(P, 8.0, 3.0, 0.6)
    color = g.mix(g.ramp(n1, [(0.3, 0.0), (0.75, 1.0)]), rgb('#f1e9d4'), rgb('#e4d6b4'))
    ax = g.math('ABSOLUTE', x)
    pagina = por(g, entre(g, ax, 0.012, 0.124), entre(g, z, 0.014, 0.185))
    cuad = g.math('MAXIMUM', linea(g, x, 0.005, 0.06), linea(g, z, 0.005, 0.06))
    color = g.mix(g.math('MULTIPLY', por(g, cuad, pagina), 0.45), color, rgb('#9fb1bb'))
    der = mayor(g, x, 0.0)
    # puntos: celdas de Voronoi en el plano de la hoja, solo las que caen cerca de la recta
    q = g.mapa(P, (-1, 0, 1))
    vo = g.n('ShaderNodeTexVoronoi', feature='F1'); g.t.links.new(q, vo.inputs['Vector']); vo.inputs['Scale'].default_value = 230.0
    pc = g.xyz(vo.outputs['Position'])
    px, pz = pc[0], pc[2]                         # la posición ya viene en coordenadas de entrada
    recta = lambda u: g.math('ADD', 0.05, g.math('MULTIPLY', g.math('SUBTRACT', u, 0.03), 1.05))
    cerca = menor(g, g.math('ABSOLUTE', g.math('SUBTRACT', pz, recta(px))), 0.02)
    azar = menor(g, g.xyz(vo.outputs['Color'])[0], 0.8)
    punto = por(g, menor(g, vo.outputs['Distance'], 0.24), cerca, azar, entre(g, px, 0.036, 0.116), entre(g, pz, 0.042, 0.17))
    linea_r = por(g, menor(g, g.math('ABSOLUTE', g.math('SUBTRACT', z, recta(x))), 0.0005), entre(g, x, 0.03, 0.118))
    ejes_ = g.math('MAXIMUM', por(g, entre(g, x, 0.0278, 0.0291), entre(g, z, 0.03, 0.176)),
                   por(g, entre(g, z, 0.0297, 0.031), entre(g, x, 0.028, 0.122)))
    grafico = por(g, der, g.math('MAXIMUM', g.math('MAXIMUM', punto, linea_r), ejes_))
    # notas a la izquierda
    fila = menor(g, g.math('ABSOLUTE', g.math('SUBTRACT', g.math('FRACT', g.math('DIVIDE', z, 0.009)), 0.5)), 0.17)
    palabra = g.ramp(g.noise(g.mapa(P, (90, 0, 40)), 1.0, 2.0, 0.5), [(0.4, 0.0), (0.44, 1.0)])
    glifo = g.ramp(g.noise(g.mapa(P, (900, 0, 700)), 1.0, 2.0, 0.5), [(0.45, 0.0), (0.53, 1.0)])
    notas = por(g, menor(g, x, 0.0), entre(g, ax, 0.016, 0.118), entre(g, z, 0.02, 0.18), fila, palabra, glifo)
    lapiz = g.math('MAXIMUM', grafico, g.math('MULTIPLY', notas, 0.8))
    color = g.mix(g.math('MULTIPLY', lapiz, 0.85), color, rgb('#3f4045'))
    edge, nbev = g.borde(0.0015)
    color = g.mix(g.math('MULTIPLY', g.math('ADD', edge, g.hueco(0.01)), 0.6, clamp=True), color, rgb('#b6a47d'))
    rough = g.math('SUBTRACT', 0.85, g.math('MULTIPLY', lapiz, 0.35))
    g.cerrar(color, rough, 0.0, g.noise(P, 700.0, 2.0), nbev, fuerza=0.12, dist=0.0002)
    return g.mat

W_CAB, D_CAB, H_CAB = 0.30, 0.27, 0.20
ROBLE = mat_madera('roble', ('#7f4520', '#97582b'), '#3f200c', (3, 3, 45), 0.4, '#c48d56', juntas=(W_CAB, D_CAB))
REGLA = mat_madera('regla', ('#d3a25c', '#e0b574'), '#a06a33', (110, 110, 3), 0.42, '#8a5a2c', regla=True)
MADERA = mat_madera('madera_clara', ('#a8723f', '#bf8a52'), '#6e4320', (40, 40, 2), 0.45, '#dcae74', poro_f=0.06)
LATON = mat_laton('laton')
FUNDICION = mat_fundicion('fundicion')
ANCHO_C = 0.29
HOJA = mat_hoja('hoja', ANCHO_C + 0.004)
PILA = mat_pila('pila')
LONA = mat_lona('lona')
HEBILLA = mat_aluminio('hebilla', ('#5f5546', '#7d705a'), 0.35)
FICHA = mat_ficha('ficha')
PINZA = mat_plastico('pinza', '#0c0c0d', '#141416', 0.26, '#5d5f62', 0.15)
ACERO = mat_aluminio('acero', ('#9a9c9e', '#c3c5c7'), 0.25)
SURCO = mat_plastico('surco', '#1d140c', '#24190f', 0.7, '#2c1e12', 0.1)
LAPIZ = mat_lapiz('lapiz')
TAPA = mat_tapa('tapa')
CUADERNO = mat_cuaderno('cuaderno')
LENTE = mat_lente('#6f86b0'); LAMPARA = mat_lampara('#7FA7E0', 3.5)

# ───────────────────────── ayudas de geometría ─────────────────────────
def marco(z, o=(0, 0, 0), pref=(1, 0, 0)):
    z = Vector(z).normalized()
    for x in (pref, (0, 0, 1), (1, 0, 0), (0, 1, 0)):
        if Vector(x).normalized().cross(z).length > 0.3: return frame(z, x, o)

def regla(nom, A, B, nrm, parent, ext=0.014, grosor=0.009, mat=None):
    """Listón de regla de A a B, con la cara ancha mirando a nrm. Coordenadas locales: Z a lo largo, X a lo ancho."""
    A, B = Vector(A), Vector(B); d = B - A; L = d.length; d.normalize()
    nrm = Vector(nrm); nrm = (nrm - nrm.dot(d) * d).normalized()
    M = ejes(nrm.cross(d), nrm, d, A)
    bm = bm_box(ANCHO_REGLA, grosor, L + 2 * ext, 0.0012, 2); bmesh.ops.translate(bm, vec=(0, 0, L / 2), verts=bm.verts)
    return objeto(nom, bm, mat or REGLA, M, parent, sharp=40)

def remache(bm, p, n, r=0.0075, h=0.0028):
    merge(bm, bm_cyl(r, h, 24, 0.0008), marco(n, Vector(p) + Vector(n).normalized() * h / 2))
    merge(bm, bm_boton(r * 0.55, h * 0.9), marco(n, Vector(p) + Vector(n).normalized() * h))

def pletina(bm, centro, n, eje_x, ancho, alto, tornillos=2):
    """Pletina de latón sobre una cara de normal n, con tornillos."""
    n = Vector(n).normalized(); M = frame(n, eje_x, Vector(centro) + n * 0.00125)
    merge(bm, bm_box(ancho, alto, 0.0025, 0.0006), M)
    for k in range(tornillos):
        u = (k - (tornillos - 1) / 2) * (ancho - 0.012) / max(tornillos - 1, 1)
        merge(bm, bm_boton(0.0036, 0.0022), M @ T(u, 0, 0.00125))

def bm_cincha(hx, hy, rad, z0, alto, grosor, n=8):
    """Cincha cerrada alrededor de un rectángulo redondeado de semilados hx, hy."""
    pts = []
    for cx, cy, a0 in ((hx - rad, hy - rad, 0), (-hx + rad, hy - rad, 90), (-hx + rad, -hy + rad, 180), (hx - rad, -hy + rad, 270)):
        for k in range(n + 1):
            a = radians(a0 + 90 * k / n)
            pts.append((Vector((cx + rad * cos(a), cy + rad * sin(a))), Vector((cos(a), sin(a)))))
    bm = bmesh.new(); anillos = []
    for p, nr in pts:
        i, o = p, p + nr * grosor
        anillos.append([bm.verts.new((i.x, i.y, z0)), bm.verts.new((o.x, o.y, z0)), bm.verts.new((o.x, o.y, z0 + alto)), bm.verts.new((i.x, i.y, z0 + alto))])
    for A, B in zip(anillos, anillos[1:] + anillos[:1]):
        for k in range(4):
            bm.faces.new((A[k], A[(k + 1) % 4], B[(k + 1) % 4], B[k]))
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm

# ───────────────────────── jerarquía ─────────────────────────
raiz = vacio('mascota')
Z0, Z1 = 0.43, 0.80                      # el bloque de papel
cuerpo = vacio('cuerpo', T(0, 0, Z0), raiz)
Z_C = 0.805
MC = T(0, 0, Z_C)
cabeza = vacio('cabeza', MC, cuerpo)

# ───────────────────────── cuerpo: papel continuo ─────────────────────────
D_C = 0.21
CINCHAS = (0.545, 0.705)
ALTO_CINCHA = 0.034
pila = bmesh.new()
N = 34; h = (Z1 - Z0) / N
for i in range(N):
    z = Z0 + h * (i + 0.5)
    suelto = 0.0016 + 0.0045 * max(0.0, 1 - i / 5) + 0.002 * max(0.0, (i - (N - 4)) / 3)
    apretado = any(abs(z - (zc + ALTO_CINCHA / 2)) < 0.03 for zc in CINCHAS)
    if apretado: suelto *= 0.35
    hinchado = 0.0 if apretado else 0.003
    b = bm_box(ANCHO_C + hinchado + rnd.uniform(-1, 1) * suelto, D_C + hinchado + rnd.uniform(-1, 1) * suelto, h * 0.93, 0.0018, 1)
    merge(pila, b, T(rnd.uniform(-1, 1) * suelto, rnd.uniform(-1, 1) * suelto, z) @ R(rnd.uniform(-0.5, 0.5), 'Z'))
objeto('papel_pila', pila, PILA, WM['cuerpo'], cuerpo, mundo=True)

def bm_hoja(ancho, alto, nx=36, nz=40):
    """Hoja suelta delante del bloque, algo ondulada. Local: X a lo ancho, Z arriba, la cara mira a -Y."""
    bm = bmesh.new(); vs = []
    for j in range(nz + 1):
        z = alto * j / nz; fila = []
        for i in range(nx + 1):
            x = -ancho / 2 + ancho * i / nx
            y = -(0.0012 * sin(z * 55 + x * 9) + 0.0009 * sin(x * 70 + 1.3) + 0.0015 * (1 - z / alto) ** 3)
            fila.append(bm.verts.new((x, y, z)))
        vs.append(fila)
    for j in range(nz):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    return bm

Z_HOJA = 0.468
for nom, giro in (('hoja_frente', 0), ('hoja_espalda', 180)):
    M = R(giro, 'Z') @ T(0, -D_C / 2 - 0.0042, Z_HOJA)
    objeto(nom, bm_hoja(ANCHO_C + 0.004, Z1 + 0.002 - Z_HOJA), HOJA, M, cuerpo, sharp=80)

cinchas = bmesh.new(); hebillas = bmesh.new()
HX, HY = ANCHO_C / 2 + 0.006, D_C / 2 + 0.0075
for zc, xb in zip(CINCHAS, (0.035, 0.03)):
    merge(cinchas, bm_cincha(HX, HY, 0.012, zc, ALTO_CINCHA, 0.0032))
    # hebilla de rodillo por delante y el chicote de la cincha que sale de ella
    yb = -HY - 0.0032 - 0.0022
    for (bx, bz, sx_, sz_) in ((-0.019, 0, 0.0045, 0.046), (0.019, 0, 0.0045, 0.046), (0, 0.0205, 0.042, 0.0045), (0, -0.0205, 0.042, 0.0045)):
        merge(hebillas, bm_box(sx_, 0.0045, sz_, 0.0012), T(xb + bx, yb, zc + ALTO_CINCHA / 2 + bz))
    merge(hebillas, bm_cyl(0.0024, 0.04, 12, 0.0004), T(xb - 0.004, yb - 0.0015, zc + ALTO_CINCHA / 2))
    chic = bm_box(0.06, 0.003, ALTO_CINCHA - 0.002, 0.001)
    merge(cinchas, chic, T(xb - 0.045, -HY - 0.0032 - 0.0015, zc + ALTO_CINCHA / 2) @ R(-3, 'Y'))
objeto('cinchas', cinchas, LONA, WM['cuerpo'], cuerpo, mundo=True)
objeto('hebillas', hebillas, HEBILLA, WM['cuerpo'], cuerpo, mundo=True)

# ───────────────────────── cabeza: el fichero de roble ─────────────────────────
t = 0.012
caja = bmesh.new()
merge(caja, bm_box(W_CAB, D_CAB, t, 0.0015), T(0, 0, t / 2))
for sx in (-1, 1):
    merge(caja, bm_box(t, D_CAB, H_CAB, 0.0015), T(sx * (W_CAB / 2 - t / 2), 0, H_CAB / 2))
merge(caja, bm_box(W_CAB - 2 * t + 0.002, t, H_CAB, 0.0015), T(0, D_CAB / 2 - t / 2, H_CAB / 2))
merge(caja, bm_box(W_CAB - 2 * t + 0.002, t, H_CAB, 0.0015), T(0, -D_CAB / 2 + t / 2, H_CAB / 2))
# frente del cajón, algo mayor que la caja
F_W, F_H, F_T = 0.318, 0.218, 0.016
Y_FR = -D_CAB / 2 - F_T / 2
merge(caja, bm_box(F_W, F_T, F_H, 0.0035, 3), T(0, Y_FR, F_H / 2 - 0.004))
objeto('caja', caja, ROBLE, MC, cabeza, sharp=40)
Y_CARA = Y_FR - F_T / 2                                    # plano de la cara

# fichas dentro, asomando por arriba
fichas = bmesh.new()
y = -D_CAB / 2 + t + 0.004
while y < D_CAB / 2 - t - 0.012:
    alto = rnd.uniform(0.212, 0.238)
    f = bm_box(W_CAB - 2 * t - 0.006, 0.0011, alto - t, 0)
    if rnd.random() < 0.13:
        xt = rnd.uniform(-0.09, 0.09)
        merge(f, bm_box(0.05, 0.0011, 0.016, 0), T(xt, 0, (alto - t) / 2 + 0.008))
    inc = (y + D_CAB / 2) / D_CAB * 6 + rnd.uniform(-1.2, 1.2)
    merge(fichas, f, T(rnd.uniform(-0.002, 0.002), y, t + (alto - t) / 2) @ R(inc, 'X'))
    y += rnd.uniform(0.0032, 0.0048)
objeto('fichas', fichas, FICHA, MC, cabeza, sharp=60)

# ojos: lente con luz azul, en aro de latón
laton_cab = bmesh.new(); fondos = bmesh.new()
AR = [(0.036, -0.004), (0.036, 0.008), (0.040, 0.0135), (0.048, 0.0145), (0.0525, 0.0105), (0.0538, 0.003), (0.0538, -0.004)]
LEN = [(0, 0.0105), (0.02, 0.0098), (0.033, 0.0075), (0.0366, 0.004), (0.0366, -0.004), (0, -0.004)]
Z_OJO, X_OJO = 0.146, 0.074
for lado, nom in ((-1, 'R'), (1, 'L')):
    M = frame((0, -1, 0), (1, 0, 0), (lado * X_OJO, Y_CARA, Z_OJO)) @ Matrix.Scale(0.86, 4)
    merge(laton_cab, bm_lathe(AR, 48, 0.0006), M)
    merge(fondos, bm_cyl(0.0362, 0.0012, 40, 0), M @ T(0, 0, 0.0006))
    objeto('lente_' + nom, bm_lathe(LEN, 40, 0), LENTE, MC @ M, cabeza)
    objeto('lampara_' + nom, bm_cyl(0.017, 0.0012, 32, 0), LAMPARA, MC @ M @ T(0, 0, 0.0016), cabeza)

# portaetiquetas con su tarjeta en blanco, y tirador
Mf = frame((0, -1, 0), (1, 0, 0), (0, Y_CARA, 0.06))
for bx, bz, sx_, sz_ in ((-0.0405, 0, 0.005, 0.034), (0.0405, 0, 0.005, 0.034), (0, 0.0145, 0.086, 0.005), (0, -0.0145, 0.086, 0.005)):
    merge(laton_cab, bm_box(sx_, sz_, 0.0028, 0.0006), Mf @ T(bx, bz, 0.0014))
merge(laton_cab, bm_box(0.086, 0.034, 0.0008, 0), Mf @ T(0, 0, 0.0004))
for sx in (-1, 1):
    merge(laton_cab, bm_cyl(0.0058, 0.0022, 24, 0.0005), Mf @ T(sx * 0.049, 0, 0.0011))
    merge(laton_cab, bm_boton(0.003, 0.0018), Mf @ T(sx * 0.049, 0, 0.0022))
objeto('etiqueta', bm_box(0.076, 0.024, 0.0008, 0), FICHA, MC @ Mf @ T(0, 0, 0.0012), cabeza)
TIRADOR = [(0, 0), (0.017, 0), (0.017, 0.0018), (0.012, 0.0038), (0.0062, 0.0058), (0.0055, 0.011), (0.009, 0.0145), (0.0132, 0.021),
           (0.014, 0.026), (0.0115, 0.0315), (0.0065, 0.0348), (0, 0.0356)]
merge(laton_cab, bm_lathe(TIRADOR, 40, 0), frame((0, -1, 0), (1, 0, 0), (0, Y_CARA, 0.024)))
objeto('cabeza_laton', laton_cab, LATON, MC, cabeza, sharp=50)
pts = [Vector((x, Y_CARA + 0.0006, 0.096 + 0.009 * (x / 0.021) ** 2)) for x in [-0.021 + 0.042 * k / 12 for k in range(13)]]
merge(fondos, bm_tubo(pts, [0.0021] * 13, 10))
objeto('sonrisa', fondos, SURCO, MC, cabeza, sharp=60)

# cejas: dos pinzas negras de papelería mordiendo el canto del frente
PINZA_PERFIL = [(-0.0095, -0.02), (0.0095, -0.02), (0.015, 0.006), (0.012, 0.0092), (-0.012, 0.0092), (-0.015, 0.006)]
GIRA = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))       # (u, v, w) -> (w, u, v)
Z_TOP = F_H - 0.004
for lado, nom in ((-1, 'R'), (1, 'L')):
    Mp = MC @ T(lado * 0.082, Y_FR, Z_TOP) @ R(-lado * 6, 'Y') @ Matrix.Scale(1.3, 4)
    b = bm_prisma(PINZA_PERFIL, -0.017, 0.017)
    bevel(b, 0.0011, 2, 30)
    bmesh.ops.transform(b, matrix=GIRA, verts=b.verts)
    ceja = objeto('ceja_' + nom, b, PINZA, Mp, cabeza, sharp=40)
    asa = bmesh.new()
    for s in (-1, 1):
        p = [(-0.0155, s * 0.0138, 0.006), (-0.0148, s * 0.0085, 0.028), (-0.011, s * 0.006, 0.035), (0.011, s * 0.006, 0.035),
             (0.0148, s * 0.0085, 0.028), (0.0155, s * 0.0138, 0.006)]
        merge(asa, bm_tubo(chaikin(p, 2), [0.00105] * len(chaikin(p, 2)), 8, punta=False))
    objeto('ceja_' + nom + '_asa', asa, ACERO, Mp, ceja, sharp=80)

# ───────────────────────── brazos ─────────────────────────
G_R = 0.009                                                    # grueso de la regla
PUNO_MADERA = [(0.0, -0.042), (0.019, -0.042), (0.0205, -0.034), (0.0205, -0.008), (0.024, 0.008), (0.03, 0.026), (0.035, 0.042), (0.0, 0.05)]
FERRULA = [(0.0215, -0.038), (0.0245, -0.037), (0.0255, -0.033), (0.0255, -0.026), (0.0245, -0.022), (0.0215, -0.021)]
L2 = 0.15

def brazo(nom, sx, S, E, W, Mh, lado, juntas_de, pulgar, escuadra=False):
    S, E, W = Vector(S), Vector(E), Vector(W)
    d1 = (E - S).normalized(); d2 = (W - E).normalized()
    # la cara graduada mira hacia delante, como en la referencia; el antebrazo va por delante del brazo
    fr = Vector((0.12 * sx, -1, 0))
    nrm = ((fr - fr.dot(d1) * d1).normalized() + (fr - fr.dot(d2) * d2).normalized()).normalized()
    b = regla('brazo_' + nom, S, E, nrm, cuerpo)
    o = nrm * G_R                                               # el antebrazo va por fuera, como una regla plegable
    a = regla('antebrazo_' + nom, E + o, W + o - d2 * 0.02, nrm, b)
    lat = bmesh.new()
    remache(lat, S + nrm * G_R / 2, nrm)
    remache(lat, E + o + nrm * G_R / 2, nrm)
    remache(lat, E - nrm * G_R / 2, -nrm)
    for P_, dd, off in ((S, d1, nrm * G_R / 2), (E, d1, nrm * G_R / 2)):
        pass
    # pletinas en la junta del codo, por la cara de fuera
    pletina(lat, E + o + nrm * G_R / 2 + d2 * 0.032, nrm, d2.cross(nrm), 0.03, 0.026, 1)
    pletina(lat, E + nrm * 0 - nrm * G_R / 2 - d1 * 0.032, -nrm, d1.cross(nrm), 0.03, 0.026, 1)
    merge(lat, bm_lathe(FERRULA, 32, 0.0004), Mh)
    if escuadra:
        # escuadra de dibujo atornillada al brazo, hacia delante
        p = nrm.cross(d1).normalized()
        if p.y > 0: p = -p
        A_, B_, C_ = S + d1 * 0.035, S + d1 * 0.175, S + d1 * 0.035 + p * 0.085
        esc = bmesh.new()
        for P0, P1 in ((A_, B_), (B_, C_), (C_, A_)):
            dd = (P1 - P0); L = dd.length; dd.normalize()
            bx = bm_box(0.016, 0.004, L + 0.012, 0.0008); bmesh.ops.translate(bx, vec=(0, 0, L / 2), verts=bx.verts)
            merge(esc, bx, ejes(nrm.cross(dd), nrm, dd, P0 + nrm * (G_R / 2 + 0.002)))
        objeto('escuadra', esc, MADERA, None, b, mundo=True)
        for P_ in (A_, B_):
            remache(lat, P_ + nrm * (G_R / 2 + 0.004), nrm, 0.005, 0.002)
    objeto('laton_brazo_' + nom, lat, LATON, None, a, mundo=True)
    m = mano(nom, Mh, lado, juntas_de, pulgar, a, MADERA, PUNO_MADERA, 1.08)
    return b, a, m

# derecha: el puño cerrado alrededor del lápiz, que apunta hacia arriba
C_LAP = (0.022, 0.112)
PULGAR_R = ((0.052, 0.062, 0.07), (0.012, 0.079, 0.116))
S_R = Vector((-0.157, 0.0, 0.765))
Z_R = Vector((0.3, -0.45, 0.75)).normalized()                 # antebrazo: sube hacia dentro y hacia delante
U_R = Vector((-0.35, 0.0, 1.0)); U_R = (U_R - U_R.dot(Z_R) * Z_R).normalized()   # el lápiz, hacia arriba y afuera
X_R = -U_R
Y_R = Z_R.cross(X_R)
GR = Vector((-0.27, -0.14, 0.73))                               # centro del agarre en el mundo
M_R = ejes(X_R, Y_R, Z_R, (0, 0, 0)); M_R.translation = GR - M_R.to_3x3() @ Vector((0, C_LAP[0], C_LAP[1]))
W_R = M_R.translation.copy(); E_R = W_R - Z_R * L2
brazo_R, ante_R, mano_R = brazo('R', -1, S_R, E_R, W_R, M_R, -1, lambda i, mcp, largos: juntas_barra(mcp, largos, C_LAP), PULGAR_R)

lap = bmesh.new()
merge(lap, bm_cyl(0.0098, 0.021, 24, 0.0025), T(0, 0, 0.0105))                       # goma
FER = [(0, 0.02), (0.0106, 0.02)] + sum([[(0.0106, 0.021 + k * 0.0055), (0.0112, 0.0235 + k * 0.0055), (0.0106, 0.026 + k * 0.0055)] for k in range(4)], []) + [(0.0106, 0.044), (0, 0.044)]
merge(lap, bm_lathe(FER, 32, 0))                                                      # virola
merge(lap, bm_cyl(0.0105, 0.158, 6, 0.0009), T(0, 0, 0.043 + 0.079))                  # cuerpo hexagonal
merge(lap, bm_lathe([(0.0091, 0.2), (0.0062, 0.215), (0.0028, 0.236), (0.0018, 0.24), (0.0006, 0.243), (0, 0.2435)], 30, 0))
z_lap = -X_R
objeto('lapiz', lap, LAPIZ, frame(z_lap, Y_R, GR - z_lap * 0.11) @ Matrix.Diagonal((1.2, 1.2, 1.3, 1)), mano_R, sharp=40)

# izquierda: palma arriba, sujetando el cuaderno abierto por el lomo
S_L = Vector((0.157, 0.0, 0.765))
E_L = Vector((0.27, 0.0, 0.56))
W_L = Vector((0.22, -0.15, 0.45))
d2 = (W_L - E_L).normalized()
Yh = Vector((0, 0, 1)); Zh = (d2 - d2.dot(Yh) * Yh).normalized(); Xh = Yh.cross(Zh)
o_L = None
M_L = ejes(Xh, Yh, Zh, W_L)
lado_L = 1 if Xh.x > 0 else -1
brazo_L, ante_L, mano_L = brazo('L', 1, S_L, E_L, W_L, M_L, lado_L, lambda i, mcp, largos: juntas_flex(mcp, largos, (35, 50, 35)),
                                ((0.06, 0.03, 0.08), (0.058, 0.05, 0.122)), escuadra=True)

# placas de los hombros, atornilladas al costado del bloque
lc = bmesh.new()
for sx in (-1, 1):
    pletina(lc, (sx * (ANCHO_C / 2 + 0.004), 0, 0.765), (sx, 0, 0), (0, 1, 0), 0.06, 0.05, 2)
objeto('laton_cuerpo', lc, LATON, WM['cuerpo'], cuerpo, mundo=True)

# cuaderno de laboratorio de tapas duras
A_LIB = 13
z_b = Vector((0.06, 0.12, 1)).normalized()
y_b = Vector((-0.3, -1, 0)); y_b = (y_b - y_b.dot(z_b) * z_b).normalized()
x_b = y_b.cross(z_b)
M_B = ejes(x_b, y_b, z_b, M_L @ Vector((0, 0.03, 0.1)) - z_b * 0.004 + x_b * 0.075)
tapas = bmesh.new(); hojas = bmesh.new()
HOJAS = [(0.003, 0), (0.134, 0), (0.134, 0.0055), (0.08, 0.0074), (0.035, 0.0068), (0.012, 0.0046), (0.003, 0.0015)]
for s in (1, -1):
    Mm = R(s * A_LIB, 'Z') @ Matrix.Diagonal((s, 1, 1, 1))
    tp = bm_box(0.14, 0.0035, 0.2, 0.0008); bmesh.ops.translate(tp, vec=(0.07, -0.00175, 0.1), verts=tp.verts)
    merge(tapas, tp, Mm)
    merge(hojas, bm_prisma(HOJAS, 0.004, 0.196), Mm)
merge(tapas, bm_cyl(0.0055, 0.2, 16, 0.0006), T(0, -0.003, 0.1))
objeto('cuaderno_tapas', tapas, TAPA, M_B, mano_L, sharp=40)
objeto('cuaderno_hojas', hojas, CUADERNO, M_B, mano_L, sharp=40)

# ───────────────────────── piernas y pies ─────────────────────────
lp = bmesh.new()
PIE_Z = 0.106
COLLAR = [(0, 0), (0.044, 0), (0.044, 0.006), (0.038, 0.009), (0.031, 0.012), (0.031, 0.02), (0.035, 0.023), (0.035, 0.028), (0.027, 0.03), (0, 0.03)]
for nom, sx in (('R', -1), ('L', 1)):
    x = sx * 0.09
    for k, dx in (('a', -0.0155), ('b', 0.0155)):
        regla('pierna_' + nom + k, (x + dx, 0, PIE_Z + 0.02), (x + dx, 0, Z0 + 0.012), (0, -1, 0), raiz, ext=0.0)
    for zc in (Z0 - 0.012, 0.285, PIE_Z + 0.045):
        for sy in (-1, 1):
            pletina(lp, (x, sy * G_R / 2, zc), (0, sy, 0), (1, 0, 0), 0.068, 0.026, 2)
    giro = sx * 6
    pie = bm_box(0.168, 0.178, 0.016, 0.003, 2); bmesh.ops.translate(pie, vec=(0, 0, 0.008), verts=pie.verts)
    pir = bm_box(0.15, 0.16, 0.09, 0.005, 2)
    for v in pir.verts:
        if v.co.z > 0: v.co.x *= 0.62; v.co.y *= 0.6
    bmesh.ops.translate(pir, vec=(0, 0, 0.016 + 0.045), verts=pir.verts)
    merge(pie, pir)
    objeto('pie_' + nom, pie, FUNDICION, T(x, 0, 0) @ R(giro, 'Z'), raiz, sharp=40)
    merge(lp, bm_lathe(COLLAR, 40, 0.0006), T(x, 0, PIE_Z))
objeto('laton_piernas', lp, LATON, None, raiz, mundo=True)

print('Loyola: modelo listo,', len([o for o in scene.objects if o.type == 'MESH']), 'mallas')

# ───────────────────────── vista previa y exportación ─────────────────────────
if '--preview' in ARGS:
    extra = {}
    if '--cam' in ARGS:
        v = [float(x) for x in ARGS[ARGS.index('--cam') + 1].split(',')]
        extra = dict(cam_pos=tuple(v[0:3]), mira=tuple(v[3:6]), lente=v[6])
    if '--samples' in ARGS: extra['samples'] = int(ARGS[ARGS.index('--samples') + 1])
    extra.setdefault('mira', (0.0, 0, 0.56)); extra.setdefault('lente', 80)
    scene.view_settings.exposure = -0.6
    preview(ARGS[ARGS.index('--preview') + 1], **extra)

GRUPOS = {
    'cabeza':  (2048, ['caja', 'fichas', 'cabeza_laton', 'etiqueta', 'sonrisa', 'ceja_R', 'ceja_L', 'ceja_R_asa', 'ceja_L_asa']),
    'cuerpo':  (2048, ['papel_pila', 'hoja_frente', 'hoja_espalda', 'cinchas', 'hebillas', 'laton_cuerpo']),
    'reglas':  (2048, ['brazo_R', 'antebrazo_R', 'brazo_L', 'antebrazo_L', 'escuadra', 'pierna_Ra', 'pierna_Rb', 'pierna_La', 'pierna_Lb',
                       'laton_brazo_R', 'laton_brazo_L', 'laton_piernas']),
    'manos':   (1024, ['mano_R', 'mano_L']),
    'cuaderno': (1024, ['cuaderno_tapas', 'cuaderno_hojas', 'lapiz']),
    'pies':    (1024, ['pie_R', 'pie_L']),
}
SIN_HORNEAR = ('lente', 'lampara')
if '--export' in ARGS:
    exportar(GRUPOS, SIN_HORNEAR, SALIDA, 'mascota-loyola')
