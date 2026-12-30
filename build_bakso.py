# build_bakso.py - "Bakso Raksasa yang Mengejar Joko", studio route of ricksclips-style-shorts v1.4.0.
# Kit pieces used as-is: studio/puppets (cast unchanged, bakso_acting.ts poses), studio/world/painted.py
# (luz_suave, suelo_losas, pared_entramado, tejado_paja, casa, tapia, arce5, Malla, PAL, mat_*),
# studio/cards (mat_tarjeta em=0.3 tl=0.27 kd=0.85, sombra_doble, contacto_pies),
# studio/fx/fire.py (luz_viva lanterns), studio/render/render_recipe.py (ajustar, 48 spp).
# Own work: story staging only - six Indonesian sets, acting keys, camera keys, props built with kit Malla.
# Usage: blender -b --factory-startup --python build_bakso.py -- frames=0,300 res=540x960 out=stills
#        blender -b --factory-startup --python build_bakso.py -- from=0 to=91 res=1080x1920 out=frames
import bpy, bmesh, math, os, random, sys
from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, "studio"))
import studio_paths as sp  # noqa - puts world/fx/cards/render on sys.path
import painted as pg
from painted import srgb, PAL, T, R
import render_recipe
from card_material import mat_tarjeta
from double_shadow import sombra_doble, contacto_pies
import fire as fr

ARGS = dict(a.split("=", 1) for a in sys.argv[sys.argv.index("--") + 1:] if "=" in a) if "--" in sys.argv else {}
FPS, TOTAL = 30, 1804
def F(t): return int(round(t * FPS)) + 1  # seconds -> blender frame (1-based)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, TOTAL
res = ARGS.get("res", "1080x1920").split("x")
sc.render.resolution_x, sc.render.resolution_y = int(res[0]), int(res[1])
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = 'PNG'
sc.render.use_persistent_data = True

def coleccion(n):
    c = bpy.data.collections.new(n); sc.collection.children.link(c); return c
C_SUELO, C_OBJ, C_MUNDO, C_FX, C_MUN, C_LUZ = [coleccion(n) for n in
    ("SL_suelo", "SL_objetos", "SL_mundo", "SL_fx", "MUNECOS", "SL_luz")]

SOL, AL_SOL = pg.luz_suave(sc, C_LUZ, az=14.0, el=38.0, sol=4.6, cielo_f=0.48,
                           color_sol=(1.0, 0.87, 0.68), color_cielo=(0.56, 0.60, 1.0), angulo=1.6)
sc.cycles.blur_glossy = 1.0; sc.cycles.sample_clamp_indirect = 10.0
sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
pg.LUZ_P = Vector((0.35, -0.45, 0.82)).normalized()

# ---------- helpers (props built with the kit Malla + painted materials) ----------
rnd = random.Random(7)
def caja(col, nombre, c, tam, color, mat="liso", rot=None, bisel=0.02):
    m = pg.Malla(); m.caja(T(c) @ (rot or Matrix.Identity(4)), tam, color, bisel=bisel, seg=3, canto=0.32, rnd=rnd)
    return m.objeto(nombre, col, pg.M_(mat))
def torno(col, nombre, c, perfil, color, mat="liso", rot=None, n=28):
    m = pg.Malla(); m.torno(T(c) @ (rot or Matrix.Identity(4)), perfil, color, n=n, luz=0.28)
    return m.objeto(nombre, col, pg.M_(mat))
def bola(col, nombre, c, r, color, mat="liso", esc=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=r, location=c)
    ob = bpy.context.active_object; ob.name = nombre
    for cc in list(ob.users_collection): cc.objects.unlink(ob)
    col.objects.link(ob)
    for pol in ob.data.polygons: pol.use_smooth = True
    m = bpy.data.materials.new(nombre + "_mat"); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1); bs.inputs["Roughness"].default_value = 0.62
    if mat == "llama":
        bs.inputs["Emission Color"].default_value = (*color, 1); bs.inputs["Emission Strength"].default_value = 2.2
    ob.data.materials.append(m); ob.scale = esc; return ob

FONT = None
try:
    FONT = bpy.data.fonts.load(os.path.join(ROOT, "assets", "Montserrat[wght].ttf"))
except Exception as e:
    print("font fallback", e)
def mat_simple(nombre, color, emis=0.0):
    m = bpy.data.materials.new(nombre); m.use_nodes = True
    bs = m.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*color, 1); bs.inputs["Roughness"].default_value = 0.8
    if emis:
        bs.inputs["Emission Color"].default_value = (*color, 1); bs.inputs["Emission Strength"].default_value = emis
    return m
def letrero(nombre, texto, c, ancho=2.2, alto=0.52, fondo=srgb(146, 96, 52), tinta=srgb(250, 240, 210)):
    caja(C_OBJ, nombre + "_tabla", c, (ancho, 0.07, alto), fondo, "madera")
    cu = bpy.data.curves.new(nombre, 'FONT'); cu.body = texto; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    cu.size = alto * 0.62; cu.extrude = 0.015
    if FONT: cu.font = FONT
    ob = bpy.data.objects.new(nombre, cu); C_OBJ.objects.link(ob)
    ob.location = (c[0], c[1] - 0.055, c[2]); ob.rotation_euler = (math.pi / 2, 0, 0)
    cu.materials.append(mat_simple(nombre + "_tinta", tinta, emis=0.25))
    return ob
def farol(nombre, c, vatios=14.0):
    caja(C_FX, nombre + "_caja", c, (0.22, 0.22, 0.3), srgb(70, 52, 40), "madera")
    caja(C_FX, nombre + "_luz", c, (0.16, 0.16, 0.22), srgb(255, 196, 110), "llama")
    fr.luz_viva(C_LUZ, nombre + "_punto", (c[0], c[1] - 0.25, c[2]), vatios, bucle=48, semilla=hash(nombre) % 97)

# ---------- ground + backdrop shared ----------
pg.suelo_losas(C_SUELO, -9.0, -7.0, 79.0, 3.4,
               mat=pg.mat_losa(rug=0.14, reflejo=(0.25, 0.12), onda=0.12, mota=0.10),
               tintes=((1, 1, 1), (1.09, 1.0, 0.90), (0.93, 0.96, 1.09), (0.94, 0.95, 0.96), (1.05, 0.97, 0.99)),
               val=(0.86, 1.10))
CX = [0, 14, 28, 42, 56, 70]  # set centres: gang, warung, pasar, jembatan, voli, pos ronda

# S0 gang kampung
pg.casa(C_MUNDO, (-3.9, 5.6, 0), rz=math.radians(6), ancho=5.0, fondo=4.0, alto=2.8, cumbre=2.1, nombre="gang_casa_a", semilla=21)
pg.casa(C_MUNDO, (4.1, 6.0, 0), rz=math.radians(-8), ancho=4.6, fondo=3.8, alto=2.6, cumbre=1.9, nombre="gang_casa_b", semilla=22)
pg.tapia(C_MUNDO, -6.5, -1.6, 3.3, nombre="gang_tapia")
pg.arce5(C_MUNDO, (5.6, 4.6, 0), 3.4, 2.4, "arce_amarillo", semilla=31, hojas=320, racimos=0)
letrero("gang_letrero", "SUKAMAJU", (1.55, 2.9, 2.3), ancho=1.7)
caja(C_OBJ, "gang_poste", (1.55, 2.95, 1.05), (0.12, 0.12, 2.0), PAL["viga"], "madera")

# S1 warung kopi
pg.pared_entramado(C_MUNDO, CX[1] - 4.6, CX[1] + 4.6, 3.4, [CX[1] - 4.5, CX[1] - 2.7, CX[1] - 0.9, CX[1] + 0.9, CX[1] + 2.7, CX[1] + 4.5],
                   "warung", puerta=4, diagonales=(0, 2), semilla=41)
pg.tejado_paja(C_MUNDO, CX[1] - 5.0, CX[1] + 5.0, 2.65, 3.42, 5.85, 5.7, "warung_tejado", trazo=0)
letrero("warung_letrero", "WARUNG KOPI", (CX[1], 3.05, 2.75), ancho=2.5)
for i, dx in enumerate((-3.4, 2.9)):
    caja(C_OBJ, f"warung_mesa_{i}", (CX[1] + dx, 1.7, 0.72), (1.5, 0.8, 0.08), PAL["tabla"], "madera")
    for sx in (-0.6, 0.6):
        caja(C_OBJ, f"warung_pata_{i}_{sx}", (CX[1] + dx + sx, 1.7, 0.36), (0.09, 0.7, 0.72), PAL["viga"], "madera")
    caja(C_OBJ, f"warung_banca_{i}", (CX[1] + dx, 1.05, 0.42), (1.4, 0.34, 0.07), PAL["tabla"], "madera")
    for k in range(3):
        torno(C_OBJ, f"warung_taza_{i}_{k}", (CX[1] + dx - 0.45 + k * 0.45, 1.62, 0.76),
              [(0.0, 0.0), (0.05, 0.0), (0.065, 0.09), (0.06, 0.1)], srgb(240, 236, 224), "liso", n=18)
farol("warung_farol", (CX[1] - 4.2, 3.0, 2.5), 10)

# S2 pasar
letrero("pasar_letrero", "PASAR", (CX[2], 3.1, 3.0), ancho=2.2, fondo=srgb(178, 62, 44))
for i, dx in enumerate((-3.6, 0.2, 3.8)):
    caja(C_OBJ, f"pasar_mesa_{i}", (CX[2] + dx, 2.2, 0.78), (2.5, 1.0, 0.09), PAL["tabla"], "madera")
    for sx in (-1.1, 1.1):
        caja(C_OBJ, f"pasar_pata_{i}_{sx}", (CX[2] + dx + sx, 2.2, 0.39), (0.1, 0.9, 0.78), PAL["viga"], "madera")
        caja(C_OBJ, f"pasar_poste_{i}_{sx}", (CX[2] + dx + sx, 2.55, 1.55), (0.09, 0.09, 2.3), PAL["viga"], "madera")
    cols = [srgb(206, 74, 52), srgb(246, 232, 200)]
    for k in range(6):
        caja(C_OBJ, f"pasar_toldo_{i}_{k}", (CX[2] + dx - 1.25 + k * 0.5, 2.28, 2.62), (0.5, 1.7, 0.05),
             cols[k % 2], "liso", rot=R(math.radians(18), 'X'))
    for k in range(5):
        bola(C_OBJ, f"pasar_fruta_{i}_{k}", (CX[2] + dx - 0.9 + k * 0.45, 2.05, 0.95), 0.17,
             [srgb(232, 122, 44), srgb(120, 176, 70), srgb(216, 60, 52)][(i + k) % 3])
# kerupuk pile (Pak RT falls here)
for k in range(7):
    torno(C_OBJ, f"kerupuk_{k}", (CX[2] + 0.95 + rnd.uniform(-0.25, 0.25), 0.55, 0.08 + k * 0.09),
          [(0.0, 0.0), (0.42, 0.01), (0.46, 0.05), (0.3, 0.08), (0.0, 0.09)], srgb(244, 224, 178), "liso", n=22)

# S3 jembatan sungai
caja(C_MUNDO, "rio", (CX[3], 0.4, -0.32), (13.0, 9.0, 0.12), srgb(74, 140, 178), "liso", bisel=0.0)
for k in range(15):
    x = CX[3] - 4.2 + k * 0.6
    z = 0.62 - 0.42 * ((k - 7) / 7.0) ** 2
    caja(C_OBJ, f"puente_tabla_{k}", (x, 0.2, z), (0.56, 2.2, 0.09), pg.varia(PAL["tabla"], rnd), "madera",
         rot=R(math.atan2(0.42 * 2 * (k - 7) / 49.0, 0.6), 'Y'))
for sy in (-0.85, 1.25):
    for k in range(6):
        x = CX[3] - 4.0 + k * 1.6
        z = 0.62 - 0.42 * ((x - CX[3]) / 4.2) ** 2
        caja(C_OBJ, f"puente_poste_{sy}_{k}", (x, sy, z + 0.42), (0.1, 0.1, 0.9), PAL["viga"], "madera")
    caja(C_OBJ, f"puente_rail_{sy}", (CX[3], sy, 1.28), (8.6, 0.08, 0.1), PAL["viga"], "madera")
pg.arce5(C_MUNDO, (CX[3] - 5.6, 4.4, 0), 3.8, 2.6, "arce_amarillo", semilla=51, hojas=320, racimos=0)
pg.arce5(C_MUNDO, (CX[3] + 5.8, 4.8, 0), 3.4, 2.4, "arce_naranja", semilla=52, hojas=320, racimos=0)
letrero("rio_letrero", "SUNGAI", (CX[3] + 1.25, 2.6, 1.95), ancho=1.4)

# S4 lapangan voli
caja(C_OBJ, "voli_linea_a", (CX[4], -1.6, 0.015), (8.4, 0.12, 0.03), srgb(248, 246, 238), "liso", bisel=0.0)
caja(C_OBJ, "voli_linea_b", (CX[4], 2.2, 0.015), (8.4, 0.12, 0.03), srgb(248, 246, 238), "liso", bisel=0.0)
for sx in (-2.7, 2.7):
    caja(C_OBJ, f"voli_poste_{sx}", (CX[4] + sx, 0.9, 1.15), (0.12, 0.12, 2.3), PAL["hierro"], "metal")
for k in range(6):
    caja(C_OBJ, f"voli_red_h_{k}", (CX[4], 0.9, 1.35 + k * 0.17), (5.4, 0.02, 0.025), srgb(240, 240, 235), "liso", bisel=0.0)
for k in range(14):
    caja(C_OBJ, f"voli_red_v_{k}", (CX[4] - 2.6 + k * 0.4, 0.9, 1.78), (0.025, 0.02, 0.9), srgb(240, 240, 235), "liso", bisel=0.0)
pg.casa(C_MUNDO, (CX[4] - 4.6, 6.2, 0), rz=math.radians(10), ancho=4.6, fondo=3.8, alto=2.6, cumbre=1.9, nombre="voli_casa", semilla=61)
pg.arce5(C_MUNDO, (CX[4] + 5.2, 4.8, 0), 3.6, 2.5, "arce_amarillo", semilla=62, hojas=320, racimos=0)

# S5 pos ronda (night)
pg.pared_entramado(C_MUNDO, CX[5] - 3.6, CX[5] + 3.6, 3.4, [CX[5] - 3.5, CX[5] - 1.8, CX[5], CX[5] + 1.8, CX[5] + 3.5],
                   "posronda", puerta=2, diagonales=(1, 3), semilla=71)
pg.tejado_paja(C_MUNDO, CX[5] - 4.0, CX[5] + 4.0, 2.65, 3.42, 5.85, 5.7, "posronda_tejado", trazo=0)
letrero("pos_letrero", "POS RONDA", (CX[5], 3.02, 2.78), ancho=2.6, fondo=srgb(52, 96, 140))
bola(C_FX, "luna", (CX[5] + 4.4, 9.0, 5.6), 0.55, srgb(250, 244, 214), "llama")
farol("pos_farol_a", (CX[5] - 3.1, 2.9, 2.35), 36)
farol("pos_farol_b", (CX[5] + 3.1, 2.9, 2.35), 36)
caja(C_OBJ, "pos_banca", (CX[5] - 2.2, 1.9, 0.45), (2.2, 0.5, 0.09), PAL["tabla"], "madera")
torno(C_OBJ, "kentongan", (CX[5] + 2.5, 2.95, 1.55), [(0.0, 0.0), (0.13, 0.02), (0.15, 0.4), (0.1, 0.62), (0.0, 0.66)],
      srgb(150, 104, 62), "madera", n=20)
pg.arce5(C_MUNDO, (CX[5] - 5.4, 4.8, 0), 3.6, 2.5, "arce_naranja", semilla=72, hojas=320, racimos=0)

# ---------- gerobak bakso (cart) ----------
gerobak = bpy.data.objects.new("gerobak", None); C_OBJ.objects.link(gerobak); gerobak.scale = (0.82, 0.82, 0.82)
def gpart(ob):
    ob.parent = gerobak; return ob
gpart(caja(C_OBJ, "gerobak_caja", (0, 0, 0.78), (1.7, 0.85, 0.85), srgb(196, 84, 48), "madera"))
gpart(caja(C_OBJ, "gerobak_vitrina", (-0.35, 0, 1.5), (0.95, 0.78, 0.6), srgb(214, 232, 236), "liso"))
gpart(caja(C_OBJ, "gerobak_techo", (0, 0, 1.98), (1.95, 1.05, 0.09), srgb(52, 120, 140), "madera", rot=R(math.radians(6), 'X')))
for sx in (-0.85, 0.85):
    gpart(caja(C_OBJ, f"gerobak_poste_{sx}", (sx, 0.42, 1.55), (0.07, 0.07, 0.95), PAL["viga"], "madera"))
    gpart(caja(C_OBJ, f"gerobak_poste_b_{sx}", (sx, -0.42, 1.55), (0.07, 0.07, 0.95), PAL["viga"], "madera"))
for sy in (-0.48, 0.48):
    w = torno(C_OBJ, f"gerobak_rueda_{sy}", (-0.45, sy, 0.34), [(0.0, -0.05), (0.3, -0.05), (0.34, 0.0), (0.3, 0.05), (0.0, 0.05)],
              srgb(80, 58, 40), "madera", rot=R(math.pi / 2, 'X'), n=24)
    gpart(w)
gpart(caja(C_OBJ, "gerobak_pata", (0.72, 0, 0.3), (0.08, 0.7, 0.6), PAL["viga"], "madera"))
gpart(caja(C_OBJ, "gerobak_asa", (-1.25, 0, 0.95), (0.85, 0.07, 0.07), PAL["viga"], "madera", rot=R(math.radians(-14), 'Y')))
panci = torno(C_OBJ, "panci", (0.52, 0, 1.22), [(0.0, 0.0), (0.3, 0.0), (0.34, 0.1), (0.34, 0.42), (0.36, 0.46)],
              srgb(168, 172, 180), "metal", n=28)
gpart(panci)
gpart(torno(C_OBJ, "panci_tapa", (0.52, 0, 1.68), [(0.36, 0.0), (0.3, 0.07), (0.08, 0.13), (0.0, 0.14)],
            srgb(140, 146, 156), "metal", n=28))
sign_g = letrero("gerobak_letrero", "BAKSO JOKO", (0, -0.47, 0.82), ancho=1.45, alto=0.4, fondo=srgb(250, 240, 210), tinta=srgb(178, 52, 40))
gpart(sign_g); gpart(bpy.data.objects["gerobak_letrero_tabla"])
for k in range(4):
    gpart(bola(C_OBJ, f"gerobak_bakso_{k}", (-0.62 + (k % 2) * 0.42, -0.15 + (k // 2) * 0.3, 1.42), 0.14, srgb(150, 104, 78)))

# ---------- the giant bakso ----------
bakso = bola(C_OBJ, "bakso_raksasa", (0, 0, -5), 0.5, srgb(158, 110, 80))
for k in range(16):
    a, b = rnd.uniform(0, 6.28), rnd.uniform(-1.1, 1.1)
    p = Vector((0.47 * math.cos(b) * math.cos(a), 0.47 * math.cos(b) * math.sin(a), 0.47 * math.sin(b)))
    s = bola(C_OBJ, f"bakso_mota_{k}", tuple(p), rnd.uniform(0.045, 0.075), srgb(122, 84, 58))
    s.parent = bakso
    s.matrix_parent_inverse = Matrix.Identity(4)

# ---------- chickens (pasar) ----------
ayam = []
for i in range(3):
    root = bpy.data.objects.new(f"ayam_{i}", None); C_OBJ.objects.link(root)
    body = bola(C_OBJ, f"ayam_cuerpo_{i}", (0, 0, 0.22), 0.17, srgb(248, 244, 234), esc=(1.15, 0.9, 0.95)); body.parent = root
    head = bola(C_OBJ, f"ayam_cabeza_{i}", (0.17, 0, 0.42), 0.09, srgb(248, 244, 234)); head.parent = root
    comb = caja(C_OBJ, f"ayam_cresta_{i}", (0.17, 0, 0.54), (0.1, 0.03, 0.09), srgb(216, 52, 44)); comb.parent = root
    beak = caja(C_OBJ, f"ayam_pico_{i}", (0.29, 0, 0.42), (0.1, 0.05, 0.05), srgb(240, 160, 48)); beak.parent = root
    ayam.append(root)

# ---------- puppet cards ----------
CARDS = os.path.join(ROOT, "cards")
POSES = ["stand", "walk_a", "walk_b", "push", "run_a", "run_b", "shock", "point", "laugh", "pinch", "serve", "fall"]
CARD_W, CARD_H = 1.645, 2.55  # plane metres; drawn figure ~1.66 m tall, ground line at z=0
def card_mesh():
    me = bpy.data.meshes.new("tarjeta")
    z0, z1 = -CARD_H * 30 / 930, CARD_H * 900 / 930
    bm = bmesh.new(); uv = bm.loops.layers.uv.new("UVMap")
    fc = bm.faces.new([bm.verts.new(v) for v in
                       ((-CARD_W/2, 0, z0), (CARD_W/2, 0, z0), (CARD_W/2, 0, z1), (-CARD_W/2, 0, z1))])
    for l, u in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))): l[uv].uv = u
    bm.to_mesh(me); bm.free(); return me
MESH = card_mesh()
MATCACHE = {}
def card_mat(char, pose):
    k = (char, pose)
    if k not in MATCACHE:
        img = bpy.data.images.load(os.path.join(CARDS, f"{char}_{pose}.png"))
        MATCACHE[k] = mat_tarjeta(f"tarjeta_{char}_{pose}", img, em=0.3, tl=0.27, kd=0.85)
    return MATCACHE[k]

class Actor:
    def __init__(self, name, char, scale=1.0, scene=None):
        self.name, self.scale, self.scene = name, scale, scene
        self.planes = {}
        for pose in POSES:
            ob = bpy.data.objects.new(f"{name}_{pose}", MESH.copy())
            ob.data.materials.append(card_mat(char, pose))
            C_MUN.objects.link(ob); ob.scale = (scale, scale, scale)
            ob["personaje"] = char
            self.planes[pose] = ob
        self.keys = []  # (frame, x, y, z, pose, rot_y)
    def key(self, t, x, y, z, pose, rot_y=0.0):
        self.keys.append((F(t), x, y, z, pose, rot_y)); return self
    def build(self):
        self.keys.sort()
        # pose per frame (walk/run alternate a/b every 6 frames)
        def pose_at(f):
            cur = self.keys[0]
            for k in self.keys:
                if k[0] <= f: cur = k
            p = cur[4]
            if p in ("walk", "run"):
                p = p + ("_a" if (f // 6) % 2 == 0 else "_b")
            return p
        intervals = {p: [] for p in POSES}
        start, cur = 1, pose_at(1)
        for f in range(2, TOTAL + 2):
            p = pose_at(f) if f <= TOTAL else None
            if p != cur:
                intervals[cur].append((start, f - 1)); start, cur = f, p
        if self.scene:
            rng = [(F(a), F(b)) for a, b in self.scene]
            for p in intervals:
                intervals[p] = [(max(a, ra), min(b, rb)) for a, b in intervals[p] for ra, rb in rng if max(a, ra) <= min(b, rb)]
        for pose, ob in self.planes.items():
            for (f, x, y, z, _p, ry) in self.keys:
                ob.location = (x, y, z); ob.rotation_euler = (0, ry, 0)
                ob.keyframe_insert("location", frame=f)
                ob.keyframe_insert("rotation_euler", frame=f)
            # visibility
            vis = intervals[pose]
            ob.hide_render = not vis or vis[0][0] > 1
            ob.keyframe_insert("hide_render", frame=1)
            for a, b in vis:
                if a > 1:
                    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=a - 1)
                    ob.hide_render = False; ob.keyframe_insert("hide_render", frame=a)
                if b < TOTAL:
                    ob.hide_render = False; ob.keyframe_insert("hide_render", frame=b)
                    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=b + 1)
            if ob.animation_data and ob.animation_data.action:
                for fc in ob.animation_data.action.fcurves if hasattr(ob.animation_data.action, "fcurves") else []:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'LINEAR' if 'hide' in fc.data_path else 'BEZIER'
        return self

# Joko: gang push -> warung shock/pinch -> pasar run -> jembatan run -> voli point/laugh -> pos serve -> gang closing
# staging compressed to kit framing: action within +-1.1 m of camera centre, puppets big in frame
joko = Actor("joko", "mozo", 1.0)
(joko.key(0, -1.45, 0.1, 0, "push").key(3.9, -0.8, 0.1, 0, "push").key(4.1, -0.62, 0.1, 0, "stand")
     .key(7.83, -0.62, 0.1, 0, "stand")
     .key(7.94, CX[1] - 0.85, 0.1, 0, "stand").key(12.3, CX[1] - 0.85, 0.1, 0, "shock")
     .key(17.4, CX[1] - 0.85, 0.1, 0, "shock").key(17.6, CX[1] - 0.85, 0.1, 0, "pinch")
     .key(21.89, CX[1] - 0.85, 0.1, 0, "pinch")
     .key(22.0, CX[2] - 1.05, 0.0, 0, "run").key(26.9, CX[2] + 0.1, 0.0, 0, "run")
     .key(31.35, CX[2] + 0.95, 0.0, 0, "run")
     .key(31.45, CX[3] - 1.0, 0.2, 0.28, "run").key(35.5, CX[3] + 0.55, 0.2, 0.6, "run")
     .key(35.65, CX[3] + 0.85, 0.2, 0.45, "point").key(39.63, CX[3] + 0.85, 0.2, 0.45, "point")
     .key(39.73, CX[4] - 0.95, -0.3, 0, "shock").key(43.4, CX[4] - 0.95, -0.3, 0, "laugh")
     .key(47.34, CX[4] - 0.95, -0.3, 0, "laugh")
     .key(47.45, CX[5] - 0.9, 0.2, 0, "serve").key(55.44, CX[5] - 0.9, 0.2, 0, "serve")
     .key(55.55, -0.25, 0.1, 0, "push").key(59.5, 0.3, 0.1, 0, "push").key(60.14, 0.42, 0.1, 0, "laugh"))
anak = Actor("anak", "monaguillo", 0.72, scene=[(0, 7.83), (55.55, 60.14)])
(anak.key(0, 1.15, 0.75, 0, "stand").key(4.0, 1.15, 0.75, 0, "stand").key(5.2, 0.95, 0.6, 0, "run")
     .key(6.2, 0.85, 0.5, 0, "laugh").key(7.83, 0.85, 0.5, 0, "laugh")
     .key(7.94, 1.15, 0.75, 0, "stand").key(55.44, 1.15, 0.75, 0, "stand")
     .key(55.55, 1.3, 0.6, 0, "walk").key(59.5, 1.35, 0.55, 0, "laugh").key(60.14, 1.35, 0.55, 0, "laugh"))
ibu_warung = Actor("ibu_warung", "campesina", 0.95, scene=[(7.94, 21.89)])
(ibu_warung.key(0, CX[1] + 1.3, 1.1, 0, "stand").key(12.3, CX[1] + 1.3, 1.1, 0, "stand")
           .key(12.6, CX[1] + 1.3, 1.1, 0, "shock").key(21.89, CX[1] + 1.3, 1.1, 0, "shock")
           .key(22.0, CX[1] + 1.3, 1.1, 0, "stand").key(60.14, CX[1] + 1.3, 1.1, 0, "stand"))
ibu_pasar = Actor("ibu_pasar", "herrera", 0.98, scene=[(22.0, 31.35)])
(ibu_pasar.key(0, CX[2] - 0.15, 1.25, 0, "stand").key(24.5, CX[2] - 0.15, 1.25, 0, "stand")
          .key(24.8, CX[2] - 0.15, 1.25, 0, "shock").key(31.35, CX[2] - 0.15, 1.25, 0, "shock")
          .key(31.45, CX[2] - 0.15, 1.25, 0, "stand").key(60.14, CX[2] - 0.15, 1.25, 0, "stand"))
pak_rt = Actor("pak_rt", "viejo", 0.97, scene=[(22.0, 31.35)])
(pak_rt.key(0, CX[2] + 0.95, 0.55, 0, "stand").key(27.6, CX[2] + 0.95, 0.55, 0, "stand")
       .key(27.9, CX[2] + 0.95, 0.55, 0.1, "fall", rot_y=0.5).key(28.4, CX[2] + 1.1, 0.55, 0.35, "fall", rot_y=1.15)
       .key(31.35, CX[2] + 1.1, 0.55, 0.35, "fall", rot_y=1.15)
       .key(31.45, CX[2] + 0.95, 0.55, 0, "stand").key(60.14, CX[2] + 0.95, 0.55, 0, "stand"))
warga = []
for i, (char, dx, dy) in enumerate((("vecino", 0.95, -0.2), ("molinero", 1.4, 0.6), ("campesina", -1.35, 0.7), ("herrera", 0.35, 1.4))):
    a = Actor(f"warga_voli_{i}", char, 0.96, scene=[(39.73, 47.34)])
    (a.key(0, CX[4] + dx, dy, 0, "stand").key(39.73, CX[4] + dx, dy, 0, "shock")
      .key(43.5, CX[4] + dx, dy, 0, "laugh").key(47.34, CX[4] + dx, dy, 0, "laugh")
      .key(47.45, CX[4] + dx, dy, 0, "stand").key(60.14, CX[4] + dx, dy, 0, "stand"))
    warga.append(a)
for i, (char, dx, dy) in enumerate((("vecino", 0.85, 0.2), ("molinero", 1.35, 0.55), ("campesina", -1.35, 0.6), ("viejo", 0.25, 1.35))):
    a = Actor(f"warga_pos_{i}", char, 0.98, scene=[(47.45, 55.44)])
    (a.key(0, CX[5] + dx, dy, 0, "stand").key(47.45, CX[5] + dx, dy, 0, "stand")
      .key(51.2, CX[5] + dx, dy, 0, "laugh").key(55.44, CX[5] + dx, dy, 0, "laugh")
      .key(55.55, CX[5] + dx, dy, 0, "stand").key(60.14, CX[5] + dx, dy, 0, "stand"))
    warga.append(a)
ACTORS = [joko, anak, ibu_warung, ibu_pasar, pak_rt] + warga
for a in ACTORS: a.build()

# gerobak keys (pushed in gang, parked at warung, back in gang closing)
for t, x, y in ((0, -0.65, 0.1), (3.9, 0.0, 0.1), (7.83, 0.0, 0.1), (7.94, CX[1] + 0.25, 0.1),
                (55.44, CX[1] + 0.25, 0.1), (55.55, 0.55, 0.1), (59.5, 1.1, 0.1), (60.14, 1.22, 0.1)):
    gerobak.location = (x, y, 0); gerobak.keyframe_insert("location", frame=F(t))

# bakso keys: (t, x, y, z, scale) radius 0.5*scale, giant = scale 1.65 (1.65 m ball)
BAKSO_KEYS = [
    (0, -0.22, 0.1, 1.52, 0.24), (7.83, 0.43, 0.1, 1.52, 0.24),
    (7.94, CX[1] + 0.68, 0.1, 1.55, 0.32), (12.3, CX[1] + 0.68, 0.1, 1.65, 0.6),
    (14.5, CX[1] + 0.68, 0.1, 1.9, 1.0), (17.4, CX[1] + 0.68, 0.1, 2.2, 1.5),
    (19.5, CX[1] + 0.6, 0.1, 1.45, 1.6), (21.89, CX[1] + 0.45, 0.0, 0.85, 1.65),
    (22.0, CX[2] - 1.85, 0.0, 0.85, 1.65), (24.5, CX[2] - 1.15, 0.0, 0.85, 1.65),
    (27.0, CX[2] - 0.55, 0.0, 0.85, 1.65), (29.5, CX[2] - 0.2, 0.0, 0.85, 1.65),
    (31.35, CX[2] + 0.05, 0.0, 0.85, 1.65),
    (31.45, CX[3] - 1.7, 0.2, 0.95, 1.65), (32.6, CX[3] - 1.05, 0.2, 2.15, 1.65),
    (33.6, CX[3] - 0.45, 0.2, 1.15, 1.65), (34.6, CX[3] + 0.1, 0.2, 2.3, 1.65),
    (35.6, CX[3] + 0.35, 0.2, 1.3, 1.65), (37.5, CX[3] + 0.35, 0.2, 1.45, 1.65),
    (39.63, CX[3] + 0.35, 0.2, 1.45, 1.65),
    (39.73, CX[4], 0.35, 0.85, 1.65), (41.5, CX[4] - 0.45, 0.35, 1.85, 1.65),
    (43.5, CX[4] + 0.45, 0.35, 1.85, 1.65), (45.5, CX[4] - 0.35, 0.35, 1.7, 1.65),
    (47.34, CX[4], 0.35, 0.85, 1.65),
    (47.45, CX[5] + 0.05, 0.25, 0.8, 1.5), (51.2, CX[5] + 0.05, 0.25, 0.62, 1.15),
    (55.44, CX[5] + 0.05, 0.25, 0.4, 0.72),
    (55.55, 0.98, 0.1, 1.52, 0.24), (60.14, 1.65, 0.1, 1.52, 0.24),
]
roll = 0.0; prev_x = BAKSO_KEYS[0][1]
for t, x, y, z, s_ in BAKSO_KEYS:
    roll -= (x - prev_x) / max(0.2, 0.5 * s_); prev_x = x
    bakso.location = (x, y, z); bakso.scale = (s_, s_, s_); bakso.rotation_euler = (0, roll, 0)
    for dp in ("location", "scale", "rotation_euler"):
        bakso.keyframe_insert(dp, frame=F(t))

# chickens hop in pasar
for i, root in enumerate(ayam):
    bx, by = CX[2] - 0.9 + i * 0.75, -0.3
    for t, dx, z, ry in ((0, 0, 0, 0), (26.9, 0, 0, 0), (27.4, 0.7, 0.55, 0.6), (27.9, 1.3, 0, 0),
                         (28.6, 1.9, 0.5, -0.5), (29.2, 2.5, 0, 0), (31.35, 2.8, 0, 0), (60.14, 2.8, 0, 0)):
        root.location = (bx + dx, by, z); root.rotation_euler = (0, ry, 0)
        root.keyframe_insert("location", frame=F(t)); root.keyframe_insert("rotation_euler", frame=F(t))

# night at pos ronda: dim the sun, cool it; back to morning for closing
for t, energy, col in ((0, 4.6, (1.0, 0.87, 0.68)), (47.34, 4.6, (1.0, 0.87, 0.68)),
                       (47.45, 0.9, (0.55, 0.65, 1.0)), (55.44, 0.9, (0.55, 0.65, 1.0)),
                       (55.55, 4.6, (1.0, 0.87, 0.68)), (60.14, 4.6, (1.0, 0.87, 0.68))):
    SOL.data.energy = energy; SOL.data.color = col
    SOL.data.keyframe_insert("energy", frame=F(t)); SOL.data.keyframe_insert("color", frame=F(t))
_bg = [n for n in sc.world.node_tree.nodes if n.type == 'BACKGROUND']
for t, lc, ls, cc in ((0, (0.56, 0.60, 1.0), 0.48, srgb(96, 126, 188)), (47.34, (0.56, 0.60, 1.0), 0.48, srgb(96, 126, 188)),
                       (47.45, (0.16, 0.20, 0.42), 0.30, srgb(24, 38, 84)), (55.44, (0.16, 0.20, 0.42), 0.30, srgb(24, 38, 84)),
                       (55.55, (0.56, 0.60, 1.0), 0.48, srgb(96, 126, 188)), (60.14, (0.56, 0.60, 1.0), 0.48, srgb(96, 126, 188))):
    _bg[0].inputs[0].default_value = (*lc, 1); _bg[0].inputs[1].default_value = ls
    _bg[1].inputs[0].default_value = (*cc, 1); _bg[1].inputs[1].default_value = 1.0
    for n in _bg:
        n.inputs[0].keyframe_insert("default_value", frame=F(t)); n.inputs[1].keyframe_insert("default_value", frame=F(t))

# ---------- camera (kit lens ~112, smooth moves, hard cuts between sets) ----------
cd = bpy.data.cameras.new("cam_bakso"); cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36
cd.clip_start = 0.1; cd.clip_end = 500
cam = bpy.data.objects.new("cam_bakso", cd); sc.collection.objects.link(cam); sc.camera = cam
CAM_KEYS = [  # t, cam xyz, look xyz, lens -- close kit framing, puppets big
    (0, (-0.55, -6.5, 1.8), (-0.45, 0.4, 1.25), 102), (7.83, (0.15, -6.1, 1.75), (0.2, 0.4, 1.22), 108),
    (7.94, (CX[1] - 0.15, -6.3, 1.8), (CX[1] - 0.1, 0.5, 1.3), 104), (17.4, (CX[1] + 0.05, -6.15, 1.8), (CX[1] + 0.05, 0.5, 1.42), 110),
    (21.89, (CX[1], -6.0, 1.75), (CX[1], 0.5, 1.3), 106),
    (22.0, (CX[2] - 0.4, -6.6, 1.9), (CX[2] - 0.35, 0.4, 1.22), 100), (31.35, (CX[2] + 0.4, -6.6, 1.9), (CX[2] + 0.4, 0.4, 1.22), 100),
    (31.45, (CX[3] - 0.35, -6.8, 2.05), (CX[3] - 0.3, 0.5, 1.25), 98), (39.63, (CX[3] + 0.45, -6.2, 1.9), (CX[3] + 0.5, 0.5, 1.32), 104),
    (39.73, (CX[4], -6.9, 2.0), (CX[4], 0.6, 1.28), 96), (47.34, (CX[4] + 0.15, -6.5, 1.9), (CX[4] + 0.1, 0.6, 1.28), 100),
    (47.45, (CX[5] - 0.15, -6.5, 1.85), (CX[5] - 0.2, 0.6, 1.28), 102), (55.44, (CX[5] - 0.25, -6.2, 1.8), (CX[5] - 0.25, 0.6, 1.24), 106),
    (55.55, (0.45, -6.3, 1.8), (0.55, 0.4, 1.24), 104), (60.14, (0.7, -6.0, 1.75), (0.8, 0.4, 1.24), 110),
]
for t, loc, mira, lente in CAM_KEYS:
    cam.location = loc
    cam.rotation_euler = (Vector(mira) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    cd.lens = lente
    cam.keyframe_insert("location", frame=F(t)); cam.keyframe_insert("rotation_euler", frame=F(t))
    cd.keyframe_insert("lens", frame=F(t))

# double shadow for every card plane; twins copy the card animation
tarjetas = [ob for a in ACTORS for ob in a.planes.values()]
proxies = sombra_doble(sc, SOL, tarjetas)
for px in proxies:
    src = bpy.data.objects[px.name[:-len("_sombra")]]
    if src.animation_data and src.animation_data.action:
        px.animation_data_create(); px.animation_data.action = src.animation_data.action
        # rotation channel would fight the twin's sun-facing yaw: drop it via a copy
        act = px.animation_data.action.copy(); px.animation_data.action = act
        fcs = act.fcurves if hasattr(act, "fcurves") else []
        for fc in list(fcs):
            if fc.data_path == "rotation_euler":
                fcs.remove(fc)
# contact patches under static-ish warga (kit contacto_pies)
for a in warga:
    ob = a.planes["stand"]
    k0 = a.keys[0]
    ob.location = (k0[1], k0[2], 0)
    contacto_pies(sc, ob, [-0.14, 0.14], fuerza=0.85)

# hide off-scene static sets per scene range (optimisation only, picture unchanged)
_RANGES = [[(0, 7.83), (55.55, 60.14)], [(7.94, 21.89)], [(22.0, 31.35)], [(31.45, 39.63)], [(39.73, 47.34)], [(47.45, 55.44)]]
for ob in list(bpy.data.objects):
    if ob.type == 'CAMERA' or ob.name == 'sol': continue
    animated = bool(ob.animation_data and ob.animation_data.action) or bool(ob.parent and ob.parent.animation_data and ob.parent.animation_data.action)
    if animated and ob.type != 'LIGHT': continue
    if ob.type == 'LIGHT':
        cx_ = ob.location.x
    else:
        if not hasattr(ob, "bound_box") or not ob.bound_box: continue
        pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        xs = [q.x for q in pts]
        if max(xs) - min(xs) > 18: continue
        cx_ = sum(xs) / len(xs)
    si = min(range(6), key=lambda i: abs(CX[i] - cx_))
    if abs(CX[si] - cx_) > 6.5: continue
    vis = [(F(a), F(b)) for a, b in _RANGES[si]]
    ob.hide_render = not any(a <= 1 <= b for a, b in vis); ob.keyframe_insert("hide_render", frame=1)
    for a, b in vis:
        if a > 1:
            ob.hide_render = True; ob.keyframe_insert("hide_render", frame=a - 1)
            ob.hide_render = False; ob.keyframe_insert("hide_render", frame=a)
        if b < TOTAL:
            ob.hide_render = False; ob.keyframe_insert("hide_render", frame=b)
            ob.hide_render = True; ob.keyframe_insert("hide_render", frame=b + 1)

dev = render_recipe.ajustar(sc, muestras=int(ARGS.get("spp", 48)), dispositivo=ARGS.get("device", "auto"),
                            umbral=0.01, minimo=16, filtro=1.1)
print("BAKSO device", dev, "objects", len(bpy.data.objects))

out = ARGS.get("out", "frames"); os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(out, "f_")
if "frames" in ARGS:
    todo = [int(x) for x in ARGS["frames"].split(",") if x != ""]
else:
    todo = list(range(int(ARGS.get("from", 0)), int(ARGS.get("to", TOTAL))))
import time
for fr_ in todo:
    t0 = time.time(); sc.frame_set(fr_ + 1)
    sc.render.filepath = os.path.join(out, "f_%04d.png" % fr_)
    bpy.ops.render.render(write_still=True)
    print("BAKSO frame %d done %.1fs" % (fr_, time.time() - t0), flush=True)
print("BAKSO ALL DONE", len(todo))
