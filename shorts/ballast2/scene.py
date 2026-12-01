# Ship ballast short, Timeless Momentz format, rebuilt in Blender (toon characters + textured CC0 sets).
# Everything is posed procedurally per frame (apply(t)), like the three.js version, then rendered.
# Usage:
#   blender -b -P ballast2/scene.py -- [--engine eevee|cycles] [--res 1080] [--samples 64]
#          [--frames a b] [--stills] [--out DIR] [--assets DIR] [--save]
import bpy, bmesh, math, os, sys, json, random
from mathutils import Vector, Matrix, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "toonkit"))
import toon
from toon import srgb, mat

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None, n=1):
    if name not in argv: return default
    i = argv.index(name); return argv[i + 1] if n == 1 else argv[i + 1:i + 1 + n]
ENGINE = arg("--engine", "cycles"); RES = int(arg("--res", "1080")); SAMPLES = int(arg("--samples", "64"))
OUT = arg("--out", os.path.join(HERE, "frames")); ASSETS = arg("--assets", os.path.join(ROOT, "assets", "ph"))
ATLAS = arg("--atlas", os.path.join(HERE, "atlas")); os.makedirs(ATLAS, exist_ok=True)

FPS = 24
TM = json.load(open(os.path.join(ROOT, "ballast", "timings.json")))
SEG = TM["segments"]; S = [s["start"] for s in SEG]; E = [s["end"] for s in SEG]; END = TM["duration"]
MOUTH = json.load(open(os.path.join(ROOT, "ballast", "mouth.json")))
NFR = int(math.ceil(END * FPS)) + 1

def clamp01(x): return max(0.0, min(1.0, x))
def lerp(a, b, k): return a + (b - a) * k
def ease(k): k = clamp01(k); return k * k * (3 - 2 * k)
def V(*a): return Vector(a)
def vl(a, b, k): return Vector(a).lerp(Vector(b), k)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS

# ============================================================== textures / materials
def tex_mat(name, tex, tint=(1, 1, 1), scale=0.25, rough_mul=1.0, nor_str=0.6, metal=0.0, tint_mix=1.0):
    """Poly Haven PBR set, box-projected in object space; tint multiplies the diffuse."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links; b = N["Principled BSDF"]
    b.inputs["Metallic"].default_value = metal
    d = os.path.join(ASSETS, "tex", tex)
    tc = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (scale, scale, scale)
    L.new(tc.outputs["Object"], mp.inputs["Vector"])
    def img(fn, noncolor):
        p = os.path.join(d, fn)
        if not os.path.exists(p): return None
        n = N.new("ShaderNodeTexImage"); n.image = bpy.data.images.load(p, check_existing=True)
        if noncolor: n.image.colorspace_settings.name = "Non-Color"
        n.projection = "BOX"; n.projection_blend = 0.2; L.new(mp.outputs[0], n.inputs[0]); return n
    di = img("diff.jpg", False)
    if di:
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = tint_mix
        L.new(di.outputs[0], mx.inputs["A"]); mx.inputs["B"].default_value = (*tint, 1)
        L.new(mx.outputs["Result"], b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = (*tint, 1)
    ro = img("rough.jpg", True)
    if ro:
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = rough_mul
        L.new(ro.outputs[0], mm.inputs[0]); L.new(mm.outputs[0], b.inputs["Roughness"])
    no = img("nor.jpg", True)
    if no:
        nm = N.new("ShaderNodeNormalMap"); nm.inputs["Strength"].default_value = nor_str
        L.new(no.outputs[0], nm.inputs["Color"]); L.new(nm.outputs[0], b.inputs["Normal"])
    return m

def water_mat(name, col=(20, 70, 85), rough=0.06, emit=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*srgb(*col), 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.6; b.inputs["Coat Weight"].default_value = 0.3
    if emit: b.inputs["Emission Color"].default_value = (*srgb(*col), 1); b.inputs["Emission Strength"].default_value = emit
    return m

def label_image(name, lines, size=(1024, 512), bg=(250, 245, 230), fg=(200, 30, 30), font_px=150):
    """Text texture made with Pillow (system python), returned as a Blender image."""
    p = os.path.join(ATLAS, f"{name}.png")
    code = ("from PIL import Image,ImageDraw,ImageFont\n"
            f"im=Image.new('RGBA',{size},{tuple(bg)+(255,)});d=ImageDraw.Draw(im)\n"
            f"f=ImageFont.truetype('{os.path.join(ROOT,'assets','fonts','Poppins-ExtraBold.ttf')}',{font_px})\n"
            f"L={lines!r};h=sum(f.getbbox(l)[3] for l in L)+20*(len(L)-1);y=({size[1]}-h)/2\n"
            f"for l in L:\n w=d.textlength(l,font=f);d.text((({size[0]}-w)/2,y),l,font=f,fill={tuple(fg)});y+=f.getbbox(l)[3]+20\n"
            f"im.save('{p}')\n")
    import subprocess; subprocess.run(["python3", "-c", code], check=True)
    return bpy.data.images.load(p)

M = {}
M["concrete"] = tex_mat("concrete", "concrete_floor_worn_001", srgb(215, 205, 190), 0.18)
M["planks"] = tex_mat("planks", "weathered_planks", srgb(235, 215, 190), 0.25)
M["corr"] = tex_mat("corr", "corrugated_iron_02", srgb(140, 175, 160), 0.2, metal=0.3)
M["corr_roof"] = tex_mat("corr_roof", "worn_corrugated_iron", srgb(150, 110, 90), 0.2)
M["deck_metal"] = tex_mat("deck_metal", "metal_plate", srgb(150, 60, 50), 0.35, metal=0.4)
M["dark"] = mat("dark", srgb(25, 25, 28), 0.5)
M["white"] = mat("whitepaint", srgb(238, 236, 228), 0.4)
M["red_af"] = tex_mat("red_af", "rusty_painted_metal", srgb(200, 60, 50), 0.25, nor_str=0.3, tint_mix=0.85)
M["glass"] = mat("glass", srgb(30, 45, 60), 0.05, spec=0.8)
M["glass_lit"] = mat("glass_lit", srgb(255, 200, 120), 0.2, emit=srgb(255, 190, 110), emit_str=0.0)
M["yellow"] = mat("yellow", srgb(240, 190, 40), 0.45)
M["black"] = mat("black", srgb(15, 15, 15), 0.5)
M["rope"] = mat("rope", srgb(190, 160, 110), 0.9)
M["wood"] = tex_mat("wood", "brown_planks_05", srgb(240, 220, 200), 0.6)
M["cut"] = mat("cutface", srgb(230, 90, 50), 0.6)
M["interior"] = mat("interior", srgb(120, 120, 115), 0.8)
M["tankwater"] = water_mat("tankwater", (40, 150, 230), 0.1, emit=2.0)
M["sea"] = water_mat("sea", (12, 62, 78), 0.05)
_sn = M["sea"].node_tree; _sb = _sn.nodes["Principled BSDF"]; _so = _sn.nodes["Material Output"]
_tr = _sn.nodes.new("ShaderNodeBsdfTransparent"); _tr.inputs[0].default_value = (0.55, 0.85, 0.9, 1)
_ms = _sn.nodes.new("ShaderNodeMixShader"); _ms.name = "SEA_ALPHA"; _ms.inputs[0].default_value = 0.0
_sn.links.new(_sb.outputs[0], _ms.inputs[1]); _sn.links.new(_tr.outputs[0], _ms.inputs[2]); _sn.links.new(_ms.outputs[0], _so.inputs["Surface"])
M["sea"].blend_method = "HASHED" if hasattr(M["sea"], "blend_method") else None
M["foam"] = mat("foam", srgb(245, 250, 255), 0.6)

def obj_mesh(name, verts, faces, m=None, coll=None):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    ob = bpy.data.objects.new(name, me); (coll or bpy.context.collection).objects.link(ob)
    if m: me.materials.append(m)
    return ob

def box(name, size, loc=(0, 0, 0), m=None, parent=None, bev=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name; ob.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if m: ob.data.materials.append(m)
    if bev: toon.bevel(ob, bev, 2)
    if parent: ob.parent = parent
    return ob

def cyl(name, r, depth, loc=(0, 0, 0), m=None, parent=None, rot=(0, 0, 0), verts=24, bev=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    ob = bpy.context.object; ob.name = name
    if m: ob.data.materials.append(m)
    if bev: toon.bevel(ob, bev, 2)
    bpy.ops.object.shade_smooth(); ob.data.shade_smooth() if hasattr(ob.data, "shade_smooth") else None
    if parent: ob.parent = parent
    return ob

def new_coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c)
    bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection.children[name]
    return c
def root_coll(): bpy.context.view_layer.active_layer_collection = bpy.context.view_layer.layer_collection

def import_model(name, scale=1.0, coll=None):
    """Import a Poly Haven glTF, join into one object under an empty; returns the empty."""
    p = os.path.join(ASSETS, "models", name, f"{name}.gltf")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    e = bpy.data.objects.new(f"M_{name}", None); bpy.context.collection.objects.link(e)
    for o in new:
        if o.parent is None: o.parent = e
    e.scale = (scale,) * 3
    return e

def instance(src, name, loc, rot=(0, 0, 0), scale=1.0):
    """Linked duplicate of an imported model hierarchy."""
    e = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(e)
    def dup(o, parent):
        n = o.copy(); bpy.context.collection.objects.link(n); n.parent = parent
        for c in o.children: dup(c, n)
    for c in src.children: dup(c, e)
    e.location = loc; e.rotation_euler = rot; e.scale = (src.scale.x * scale,) * 3
    return e

# ============================================================== ocean (python-driven grid so ships and waves agree)
STORM = 0.0
def waveH(x, y, t, st=None):
    st = STORM if st is None else st
    a = 1 + st * 5.5; f = 1 - st * 0.45
    return a * (0.12 * math.sin(0.33 * f * x + 1.1 * t) + 0.08 * math.sin(0.41 * f * y + 0.29 * f * x + 1.6 * t)
                + 0.04 * math.sin(1.1 * f * x - 0.8 * f * y + 2.3 * t))

import numpy as np
GN, GS = 181, 1.25            # grid verts per side, spacing (m) -> 225 m
ocean_coll = new_coll("OCEAN")
gx = (np.arange(GN) - GN // 2) * GS
GX, GY = np.meshgrid(gx, gx)
verts = np.stack([GX.ravel(), GY.ravel(), np.zeros(GN * GN)], 1)
faces = [(i * GN + j, i * GN + j + 1, (i + 1) * GN + j + 1, (i + 1) * GN + j) for i in range(GN - 1) for j in range(GN - 1)]
ocean = obj_mesh("ocean", verts.tolist(), faces, M["sea"])
for p in ocean.data.polygons: p.use_smooth = True
FALL = np.clip((GN // 2 * GS - np.maximum(np.abs(GX), np.abs(GY)).ravel()) / 30.0, 0, 1)
far = obj_mesh("ocean_far", [(-3000, -3000, -0.25), (3000, -3000, -0.25), (3000, 3000, -0.25), (-3000, 3000, -0.25)], [(0, 1, 2, 3)], M["sea"])
root_coll()

def update_ocean(cx, cy, t):
    cx = round(cx / GS) * GS; cy = round(cy / GS) * GS
    ocean.location = (cx, cy, 0)
    wx = GX.ravel() + cx; wy = GY.ravel() + cy
    a = 1 + STORM * 5.5; f = 1 - STORM * 0.45
    z = a * (0.12 * np.sin(0.33 * f * wx + 1.1 * t) + 0.08 * np.sin(0.41 * f * wy + 0.29 * f * wx + 1.6 * t)
             + 0.04 * np.sin(1.1 * f * wx - 0.8 * f * wy + 2.3 * t)) * FALL - 0.25 * (1 - FALL)
    co = np.stack([GX.ravel(), GY.ravel(), z], 1).astype(np.float32).ravel()
    ocean.data.vertices.foreach_set("co", co); ocean.data.update()

# ============================================================== ships
L, B, D = 34.0, 8.0, 6.5
DRAFT_EMPTY, DRAFT_HEAVY = 1.3, 4.3
BOOT = 2.9                       # red antifouling up to here (shows when the ship rides empty)

def hull_mat(name, rgb):
    m = tex_mat(name, "metal_plate", srgb(*rgb), 0.3, nor_str=0.35, tint_mix=0.6)
    nt = m.node_tree; N = nt.nodes; Ln = nt.links; b = N["Principled BSDF"]
    rgbn = N.new("ShaderNodeRGB"); rgbn.outputs[0].default_value = (*srgb(*rgb), 1); src = rgbn.outputs[0]
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ"); Ln.new(tc.outputs["Object"], sep.inputs[0])
    st = N.new("ShaderNodeMath"); st.operation = "LESS_THAN"; st.inputs[1].default_value = BOOT; Ln.new(sep.outputs["Z"], st.inputs[0])
    band = N.new("ShaderNodeMath"); band.operation = "COMPARE"; band.inputs[1].default_value = BOOT + 0.12; band.inputs[2].default_value = 0.12
    Ln.new(sep.outputs["Z"], band.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; Ln.new(st.outputs[0], mx.inputs["Factor"]); Ln.new(src, mx.inputs["A"])
    mx.inputs["B"].default_value = (*srgb(170, 45, 38), 1)
    mx2 = N.new("ShaderNodeMix"); mx2.data_type = "RGBA"; Ln.new(band.outputs[0], mx2.inputs["Factor"]); Ln.new(mx.outputs["Result"], mx2.inputs["A"])
    mx2.inputs["B"].default_value = (*srgb(240, 240, 235), 1)
    Ln.new(mx2.outputs["Result"], b.inputs["Base Color"])
    return m

def hull_mesh(name):
    bm = bmesh.new(); NS = 22
    def ring(z, x0, x1, wmul, bow):
        pts = []
        xs = [x0 + (x1 - x0) * i / (NS - 1) for i in range(NS)]
        def w(x):
            xb = x1 - bow
            if x <= xb: return B / 2 * wmul * (0.93 + 0.07 * min(1, (x - x0) / 2.5))
            u = (x - xb) / bow; return max(0.12, B / 2 * wmul * math.sqrt(max(0.0, 1 - u * u)))
        for x in xs: pts.append((x, -w(x), z))
        for x in reversed(xs): pts.append((x, w(x), z))
        return [bm.verts.new(p) for p in pts]
    rings = [ring(0.0, -L / 2 + 3.0, L / 2 - 2.5, 0.82, 6.0), ring(1.3, -L / 2 + 1.6, L / 2 - 0.9, 0.97, 8.0),
             ring(3.5, -L / 2 + 0.3, L / 2 + 0.2, 1.0, 9.0), ring(D, -L / 2, L / 2 + 0.9, 1.0, 9.5)]
    n = len(rings[0])
    for a, b2 in zip(rings[:-1], rings[1:]):
        for i in range(n):
            bm.faces.new((a[i], a[(i + 1) % n], b2[(i + 1) % n], b2[i]))
    bm.faces.new(list(reversed(rings[0])))
    top = bm.faces.new(rings[-1]); top.material_index = 1
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(ob)
    return ob

CONT_COLS = [(200, 60, 45), (40, 90, 160), (230, 160, 40), (60, 130, 80), (180, 180, 175), (120, 50, 120), (210, 100, 40)]
_cmats = {}
def container(name, loc, col, parent=None, rot=0.0):
    if col not in _cmats: _cmats[col] = tex_mat(f"cont_{col}", "container_side", srgb(*col), 0.4, nor_str=0.9, metal=0.3, tint_mix=0.95)
    ob = box(name, (6.0, 2.44, 2.6), loc, _cmats[col], parent, bev=0.04, rot=(0, 0, rot))
    return ob

class Ship: pass
def make_ship(name, rgb, house_rgb=(238, 236, 228), funnel_rgb=(220, 60, 40)):
    sh = Ship(); sh.name = name
    sh.coll = new_coll(f"SHIP_{name}")
    sh.root = bpy.data.objects.new(f"{name}_root", None); sh.coll.objects.link(sh.root)
    h = hull_mesh(f"{name}_hull"); h.parent = sh.root
    h.data.materials.append(hull_mat(f"{name}_hullm", rgb)); h.data.materials.append(M["deck_metal"]); h.data.materials.append(M["interior"])
    toon.bevel(h, 0.12, 2)
    sol = h.modifiers.new("shell", "SOLIDIFY"); sol.thickness = 0.22; sol.offset = -1; sol.material_offset = 2; sol.use_rim = True
    sh.cutter = box(f"{name}_cutter", (L - 11, B, D - 0.9), (-0.5, -B / 2, (D - 0.9) / 2 + 0.25), M["cut"], sh.root)
    sh.cutter.hide_render = True; sh.cutter.display_type = "WIRE"
    bo = h.modifiers.new("cut", "BOOLEAN"); bo.object = sh.cutter; bo.solver = "EXACT"; bo.material_mode = "TRANSFER"
    bo.show_render = bo.show_viewport = False
    sh.hull, sh.bool = h, bo
    # interior: double-bottom ballast tanks (3) + hold floor
    sh.tanks = []
    x0, x1 = -L / 2 + 6.0, L / 2 - 6.0; tw = (x1 - x0) / 3
    for i in range(3):
        cx = x0 + tw * (i + 0.5)
        w = box(f"{name}_tankwater{i}", (tw - 0.35, B - 1.6, 1.35), (cx, 0, 0.3 + 0.675), M["tankwater"], sh.root)
        sh.tanks.append(w)
        if i: box(f"{name}_tankwall{i}", (0.15, B - 1.4, 1.5), (x0 + tw * i, 0, 1.0), M["interior"], sh.root)
    box(f"{name}_tanktop", (x1 - x0, B - 1.4, 0.15), ((x0 + x1) / 2, 0, 1.75), M["interior"], sh.root)
    sh.water_h = 1.35
    # superstructure at the stern
    hm = mat(f"{name}_house", srgb(*house_rgb), 0.45)
    hx = -L / 2 + 3.6
    box(f"{name}_house1", (5.0, B * 0.78, 2.6), (hx, 0, D + 1.3), hm, sh.root, bev=0.08)
    box(f"{name}_house2", (4.2, B * 0.7, 2.4), (hx - 0.2, 0, D + 3.8), hm, sh.root, bev=0.08)
    box(f"{name}_bridge", (3.6, B * 0.98, 1.9), (hx + 0.1, 0, D + 5.95), hm, sh.root, bev=0.06)
    box(f"{name}_bridgeroof", (4.0, B * 1.02, 0.18), (hx + 0.1, 0, D + 6.98), M["dark"], sh.root, bev=0.03)
    sh.win = []
    for z, wx, wy in ((D + 1.6, 5.02, B * 0.6), (D + 4.0, 4.22, B * 0.55), (D + 6.1, 3.62, B * 0.92)):
        sh.win.append(box(f"{name}_win{z:.0f}", (wx, wy, 0.6 if z < D + 5 else 0.9), (hx + (0.1 if z > D + 5 else 0), 0, z), M["glass"], sh.root))
    # funnel + mast
    f = cyl(f"{name}_funnel", 0.9, 3.2, (hx - 1.6, 0, D + 6.6), mat(f"{name}_funm", srgb(*funnel_rgb), 0.4), sh.root, bev=0.05)
    f.scale = (1.3, 0.85, 1)
    ft = cyl(f"{name}_funtop", 0.92, 0.5, (hx - 1.6, 0, D + 8.3), M["black"], sh.root); ft.scale = (1.3, 0.85, 1)
    cyl(f"{name}_mast", 0.08, 3.0, (hx + 0.4, 0, D + 8.4), M["white"], sh.root)
    box(f"{name}_radar", (0.12, 1.6, 0.12), (hx + 0.4, 0, D + 9.3), M["white"], sh.root)
    cyl(f"{name}_foremast", 0.12, 4.0, (L / 2 - 3.0, 0, D + 2.0), M["yellow"], sh.root)
    # railings along the deck
    for s in (-1, 1):
        for i in range(24):
            x = -L / 2 + 6.5 + i * 1.0
            if x > L / 2 - 9.5: break
            cyl(f"{name}_post", 0.035, 1.0, (x, s * (B / 2 - 0.15), D + 0.5), M["white"], sh.root, verts=8)
        rl = cyl(f"{name}_rail", 0.04, 22.0, (-L / 2 + 6.5 + 11, s * (B / 2 - 0.15), D + 1.0), M["white"], sh.root, rot=(0, math.pi / 2, 0), verts=8)
    # propeller + rudder
    sh.prop = bpy.data.objects.new(f"{name}_prop", None); sh.coll.objects.link(sh.prop); sh.prop.parent = sh.root
    sh.prop.location = (-L / 2 + 1.1, 0, 1.05)
    brass = mat("brass", srgb(200, 150, 60), 0.25, metal=1.0)
    cyl(f"{name}_hub", 0.28, 0.6, (0, 0, 0), brass, sh.prop, rot=(0, math.pi / 2, 0))
    for i in range(4):
        a = i * math.pi / 2
        bl = box(f"{name}_blade{i}", (0.12, 0.55, 0.95), (0, 0, 0), brass, sh.prop, bev=0.04)
        bl.location = (0, math.sin(a) * 0.55, math.cos(a) * 0.55); bl.rotation_euler = (-a, 0.5, 0)
    box(f"{name}_rudder", (1.3, 0.18, 2.2), (-L / 2 + 0.0, 0, 1.4), M["red_af"], sh.root, bev=0.05)
    # cargo containers (on/off for loading)
    sh.cargo = bpy.data.objects.new(f"{name}_cargo", None); sh.coll.objects.link(sh.cargo); sh.cargo.parent = sh.root
    rnd = random.Random(hash(name) % 1000)
    for bx in range(3):
        for by in range(3):
            for bz in range(2):
                container(f"{name}_c", (-L / 2 + 9.6 + bx * 6.3, (by - 1) * 2.55, D + 1.32 + bz * 2.62), rnd.choice(CONT_COLS), sh.cargo)
    # name board on the bow
    root_coll()
    return sh

def float_ship(sh, x, y, draft, t, yaw=0.0, roll=0.0, pitch=0.0, heave=0.0):
    hz = waveH(x, y, t)
    dx = (waveH(x + L / 3, y, t) - waveH(x - L / 3, y, t)) / (2 * L / 3)
    dy = (waveH(x, y + B, t) - waveH(x, y - B, t)) / (2 * B)
    sh.root.location = (x, y, hz * 0.8 - draft + heave)
    sh.root.rotation_euler = (math.atan(dy) * 0.5 + roll, -math.atan(dx) * 0.6 + pitch, yaw)
    return sh

def ship_state(sh, cutaway=False, fill=None, cargo=None, cargo_lift=0.0, prop_t=0.0, lit=False):
    sh.bool.show_render = False
    if sh is hero_ship:
        for m in XRAY_MATS: m.node_tree.nodes["XRAY"].inputs[0].default_value = (0.6 if m is not M["deck_metal"] else 0.3) if cutaway else 0.0
    for w in sh.tanks: w.hide_render = not cutaway or fill is None or fill < 0.01
    if fill is not None:
        for w in sh.tanks:
            w.scale.z = max(0.01, fill); w.location.z = 0.3 + 1.35 * max(0.01, fill) / 2
    sh.cargo.hide_render = not cargo
    for c in sh.cargo.children: c.hide_render = not cargo
    sh.cargo.location.z = cargo_lift
    sh.prop.rotation_euler = (prop_t, 0, 0)
    for wn in sh.win: wn.material_slots[0].material = M["glass_lit"] if lit else M["glass"]

def add_xray(m):
    nt = m.node_tree; out = nt.nodes["Material Output"]; srf = out.inputs["Surface"].links[0].from_socket
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); ms = nt.nodes.new("ShaderNodeMixShader"); ms.name = "XRAY"; ms.inputs[0].default_value = 0.0
    nt.links.new(srf, ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2]); nt.links.new(ms.outputs[0], out.inputs["Surface"])
    return m
XRAY_MATS = []
hero_ship = make_ship("hero", (40, 85, 170), funnel_rgb=(240, 190, 40))
rival_ship = make_ship("rival", (225, 110, 35), funnel_rgb=(30, 30, 40))
SHIPS = [hero_ship, rival_ship]
for m in (hero_ship.hull.data.materials[0], M["deck_metal"], M["interior"]): XRAY_MATS.append(add_xray(m))

# ============================================================== harbor set
harbor = new_coll("HARBOR")
DOCK = 2.4
HX, RX, SY = -24.0, 21.0, -(B / 2 + 0.9)
box("quay", (240, 70, DOCK + 8), (0, 35, (DOCK - 8) / 2), M["concrete"], bev=0.1)
box("quay_edge", (240, 0.35, 0.25), (0, 0.18, DOCK + 0.12), M["yellow"], bev=0.05)
for i in range(-12, 13):
    if i % 2: continue
    box(f"bollard{i}", (0.5, 0.5, 0.5), (i * 9.0, 1.0, DOCK + 0.25), M["black"], bev=0.12)
tyre = import_model("old_tyre", 1.0)
tyre.location = (-6000, 0, 0)
for i in range(-10, 11):
    if i % 2 == 0: continue
    instance(tyre, f"tyre{i}", (i * 6.0, -0.25, DOCK - 1.2), (math.pi / 2, 0, 0), 1.6)
# warehouse
wh_x, wh_y = -26.0, 22.0
box("wh_walls", (36, 16, 11), (wh_x, wh_y, DOCK + 5.5), M["corr"], bev=0.05)
roof = box("wh_roof", (37, 17.2, 0.4), (wh_x, wh_y, DOCK + 11.2), M["corr_roof"], bev=0.05)
box("wh_door", (7, 0.2, 7.5), (wh_x + 6, wh_y - 8.05, DOCK + 3.75), M["dark"])
box("wh_door2", (7, 0.2, 7.5), (wh_x - 8, wh_y - 8.05, DOCK + 3.75), M["dark"])
for i in range(8):
    box(f"wh_win{i}", (2.6, 0.2, 1.0), (wh_x - 15 + i * 4.3, wh_y - 8.05, DOCK + 9.2), M["glass_lit"])
sign_img = label_image("harbor_sign", ["HARBOR 7"], (1600, 400), (25, 45, 75), (250, 245, 230), 230)
sm = bpy.data.materials.new("signm"); sm.use_nodes = True; tn = sm.node_tree.nodes.new("ShaderNodeTexImage"); tn.image = sign_img
sm.node_tree.links.new(tn.outputs[0], sm.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
sgn = box("wh_sign", (12, 0.15, 3), (wh_x - 1, wh_y - 8.15, DOCK + 12.8), sm)
# container stacks on the dock
rnd = random.Random(7)
for i in range(6):
    for j in range(2):
        for k in range(rnd.randint(1, 3)):
            container("dockc", (6 + i * 6.4, 16 + j * 2.6, DOCK + 1.3 + k * 2.62), rnd.choice(CONT_COLS))
# crane
cr = mat("crane", srgb(235, 170, 30), 0.45)
for x in (46, 56):
    for y in (4, 20):
        box("crane_leg", (0.8, 0.8, 26), (x, y, DOCK + 13), cr, bev=0.05)
box("crane_top", (12, 18, 1.6), (51, 12, DOCK + 26), cr, bev=0.08)
box("crane_boom", (3, 50, 1.4), (51, -6, DOCK + 26.5), cr, bev=0.08)
box("crane_cab", (3, 3, 2.5), (51, 2, DOCK + 24), M["white"], bev=0.1)
# lamps, crates, barrels, benches
lamp = import_model("street_lamp_01", 1.0); lamp.location = (-6000, 0, 0)
for i in range(-4, 5):
    instance(lamp, f"lamp{i}", (i * 16.0 + 3, 6.0, DOCK), (0, 0, math.pi), 1.0)
crate = import_model("wooden_crate_01", 1.0); crate.location = (-6000, 0, 0)
barrel = import_model("Barrel_01", 1.0); barrel.location = (-6000, 0, 0)
barrels = import_model("wooden_barrels_01", 1.0); barrels.location = (-6000, 0, 0)
bench = import_model("painted_wooden_bench", 1.0); bench.location = (-6000, 0, 0)
buoy = import_model("lifebuoy", 1.0); buoy.location = (-6000, 0, 0)
for (x, y, r, sc_) in ((-12, 5.5, 0.3, 1.6), (-10.6, 5.8, 0.9, 1.6), (-11.3, 5.6, 0.1, 1.6), (4, 4.5, 0.4, 1.6), (5.2, 4.8, 1.2, 1.6)):
    instance(crate, "crate", (x, y, DOCK), (0, 0, r), sc_)
instance(crate, "crate", (-11.3, 5.6, DOCK + 1.0), (0, 0, 0.7), 1.5)
for (x, y) in ((-31, 6.5), (-30.2, 7.0), (14, 5.5)):
    instance(barrel, "barrel", (x, y, DOCK), (0, 0, x), 1.3)
instance(barrels, "barrels", (-2, 8, DOCK), (0, 0, 0.4), 1.4)
instance(bench, "bench", (-18, 7.5, DOCK), (0, 0, 0), 1.3)
instance(buoy, "buoy", (-15, 0.4, DOCK + 0.9), (math.pi / 2, 0, 0), 1.6)
# harbor boss booth
booth = (-15.0, 8.5)
box("booth", (3.2, 3.2, 3.0), (booth[0], booth[1], DOCK + 1.5), M["planks"], bev=0.04)
box("booth_roof", (3.8, 3.8, 0.25), (booth[0], booth[1], DOCK + 3.1), M["red_af"], bev=0.05)
box("booth_win", (2.0, 0.1, 1.0), (booth[0], booth[1] - 1.62, DOCK + 2.0), M["glass_lit"])
# far shore
fs = mat("farshore", srgb(70, 95, 85), 0.9)
for i in range(14):
    box("hill", (90, 40, 10 + (i * 37) % 17), (-600 + i * 85, -650, 0), fs, rot=(0, 0, 0.05 * (i % 3)))
# pump + hose into the hero ship
pump = box("pump", (1.4, 1.1, 1.2), (-9.5, 2.0, DOCK + 0.6), mat("pumpm", srgb(60, 120, 70), 0.4), bev=0.08)
wheel = cyl("pumpwheel", 0.45, 0.1, (-9.5, 1.4, DOCK + 1.3), M["red_af"], rot=(math.pi / 2, 0, 0), verts=16)
for i in range(4):
    sp = box("spoke", (0.06, 0.06, 0.85), (0, 0, 0), M["red_af"], wheel, rot=(0, i * math.pi / 4, 0))
hose_cu = bpy.data.curves.new("hose", "CURVE"); hose_cu.dimensions = "3D"; hose_cu.bevel_depth = 0.14; hose_cu.bevel_resolution = 4
hsp = hose_cu.splines.new("BEZIER"); hsp.bezier_points.add(2)
hose = bpy.data.objects.new("hose", hose_cu); bpy.context.collection.objects.link(hose); hose_cu.materials.append(mat("hosem", srgb(40, 40, 45), 0.6))
gush = cyl("gush", 0.16, 1.0, (0, 0, 0), M["tankwater"], verts=12)
root_coll()

def set_hose(p_start, p_end, flowing, t):
    pts = hsp.bezier_points
    mid = (Vector(p_start) + Vector(p_end)) / 2 + Vector((0, 0, 1.6))
    for bp, p in zip(pts, (p_start, mid, p_end)):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"
    hose.hide_render = False
    gush.hide_render = not flowing
    if flowing:
        e = Vector(p_end); gush.location = e - Vector((0, 0, 0.9)); gush.scale = (1 + 0.15 * math.sin(t * 30), 1 + 0.15 * math.cos(t * 27), 1.8)

# ============================================================== props
props = new_coll("PROPS")
duck = import_model("rubber_duck_toy", 1.0)
duck_s = 12.0
def fish_make(i):
    f = bpy.data.objects.new(f"fish{i}", None); bpy.context.collection.objects.link(f)
    fm = mat("fishm", srgb(250, 130, 40), 0.35)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(0, 0, 0)); b = bpy.context.object; b.scale = (1.4, 0.5, 0.75); b.data.materials.append(fm); bpy.ops.object.shade_smooth(); b.parent = f
    t = box(f"fishtail{i}", (0.05, 0.4, 0.45), (-0.55, 0, 0), fm, f, rot=(0, 0, 0)); t.rotation_euler = (0, 0, 0)
    for s in (-1, 1):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.09, location=(0.28, s * 0.16, 0.08)); e = bpy.context.object; e.data.materials.append(M["white"]); e.parent = f
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.045, location=(0.33, s * 0.22, 0.08)); e2 = bpy.context.object; e2.data.materials.append(M["black"]); e2.parent = f
    return f
fishes = [fish_make(i) for i in range(5)]
# wobble toy on a table
wob = bpy.data.objects.new("wobble", None); bpy.context.collection.objects.link(wob)
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.5, location=(0, 0, 0.5)); wb = bpy.context.object; wb.scale = (1, 1, 1.15)
for v in wb.data.vertices:
    if v.co.z > 0: v.co.x *= 0.85 - 0.15 * v.co.z; v.co.y *= 0.85 - 0.15 * v.co.z
wobble_char_atlas = os.path.join(ATLAS, "face_wobble.png")
import subprocess
subprocess.run(["python3", os.path.join(ROOT, "toonkit", "faces.py"), wobble_char_atlas, json.dumps({"skin": [235, 70, 60], "blush": True})], check=True)
wbm = toon.face_mat("wobble_face", srgb(235, 70, 60), wobble_char_atlas, face_w=0.9, face_h=0.9, z0=0.05)
wb.data.materials.append(wbm); bpy.ops.object.shade_smooth(); wb.parent = wob
wb.data.materials[0].node_tree.nodes["FACE"].inputs["Location"].default_value = (0, toon.NROWS - 1 - 2, 0)  # happy
table = box("table", (3.0, 1.8, 0.12), (0, 0, -0.06), M["wood"], bev=0.02)
# for-sale sign (painted progressively by the boss)
sale_img = label_image("forsale", ["FOR SALE", "$1"], (1024, 768), (250, 245, 230), (200, 30, 30), 190)
sale_m = bpy.data.materials.new("salem"); sale_m.use_nodes = True
N = sale_m.node_tree.nodes; Ln = sale_m.node_tree.links
ti = N.new("ShaderNodeTexImage"); ti.image = sale_img
tc = N.new("ShaderNodeTexCoord"); sepu = N.new("ShaderNodeSeparateXYZ"); Ln.new(tc.outputs["UV"], sepu.inputs[0])
rev = N.new("ShaderNodeMath"); rev.name = "REVEAL"; rev.operation = "LESS_THAN"; rev.inputs[1].default_value = 1.0; Ln.new(sepu.outputs["X"], rev.inputs[0])
mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs["A"].default_value = (*srgb(250, 245, 230), 1)
Ln.new(rev.outputs[0], mx.inputs["Factor"]); Ln.new(ti.outputs[0], mx.inputs["B"]); Ln.new(mx.outputs["Result"], N["Principled BSDF"].inputs["Base Color"])
sale = bpy.data.objects.new("forsale", None); bpy.context.collection.objects.link(sale)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -0.05, 0), rotation=(math.pi / 2, 0, 0)); sp_ = bpy.context.object
sp_.name = "forsale_text"; sp_.scale = (2.4, 1.8, 1); sp_.data.materials.append(sale_m); sp_.parent = sale
box("forsale_board", (2.6, 0.08, 2.0), (0, 0.0, 0), M["wood"], sale, bev=0.02)
cyl("forsale_post", 0.08, 2.4, (0, 0.1, -1.6), M["wood"], sale)
# brush, dollar bill, keys
brush = bpy.data.objects.new("brush", None); bpy.context.collection.objects.link(brush)
cyl("brush_handle", 0.03, 0.45, (0, 0, 0.1), M["wood"], brush); box("brush_head", (0.14, 0.06, 0.14), (0, 0, -0.18), M["red_af"], brush)
bill_img = label_image("bill", ["$1"], (512, 256), (150, 200, 140), (30, 80, 40), 160)
bm_ = bpy.data.materials.new("billm"); bm_.use_nodes = True; tb = bm_.node_tree.nodes.new("ShaderNodeTexImage"); tb.image = bill_img
bm_.node_tree.links.new(tb.outputs[0], bm_.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
bpy.ops.mesh.primitive_plane_add(size=1); bill = bpy.context.object; bill.name = "bill"; bill.scale = (0.36, 0.18, 1); bill.data.materials.append(bm_)
keys = bpy.data.objects.new("keys", None); bpy.context.collection.objects.link(keys)
bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012, location=(0, 0, 0)); kr = bpy.context.object; kr.data.materials.append(mat("goldk", srgb(220, 180, 60), 0.25, 1.0)); kr.parent = keys
box("key1", (0.025, 0.012, 0.16), (0.02, 0, -0.12), kr.data.materials[0], keys); box("key2", (0.025, 0.012, 0.14), (-0.03, 0, -0.11), mat("silverk", srgb(200, 200, 205), 0.25, 1.0), keys)
# throttle console
throttle = bpy.data.objects.new("throttle", None); bpy.context.collection.objects.link(throttle)
box("thr_base", (0.5, 0.6, 1.0), (0, 0, 0.5), M["dark"], throttle, bev=0.04)
lever = bpy.data.objects.new("thr_lever", None); bpy.context.collection.objects.link(lever); lever.parent = throttle; lever.location = (0, 0, 1.0)
cyl("thr_stick", 0.03, 0.5, (0, 0, 0.25), M["white"], lever); bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0, 0, 0.5)); kn = bpy.context.object; kn.data.materials.append(M["red_af"]); kn.parent = lever
# tugboat
tug = bpy.data.objects.new("tug", None); bpy.context.collection.objects.link(tug)
tgh = box("tug_hull", (8, 3.6, 2.2), (0, 0, 0.4), hull_mat("tughull", (200, 40, 35)), tug, bev=0.4)
box("tug_cabin", (3, 2.6, 2.0), (-0.5, 0, 2.5), M["white"], tug, bev=0.12)
box("tug_win", (3.02, 2.0, 0.6), (-0.5, 0, 3.0), M["glass"], tug)
cyl("tug_funnel", 0.4, 1.4, (-1.5, 0, 4.0), M["yellow"], tug)
for i in range(6):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.4, minor_radius=0.15, location=(-3 + i * 1.2, -1.85, 1.0), rotation=(math.pi / 2, 0, 0))
    tb_ = bpy.context.object; tb_.data.materials.append(M["black"]); tb_.parent = tug
towrope = cyl("towrope", 0.06, 1.0, (0, 0, 0), M["rope"], verts=8)
root_coll()
PROP_OBJS = [duck, *fishes, wob, table, sale, brush, bill, keys, throttle, tug, towrope, gush, hose]

def show(ob, on=True):
    ob.hide_render = not on
    for c in ob.children_recursive: c.hide_render = not on

def stick(ob, a, b):
    """Place a z-aligned unit cylinder between points a and b."""
    a, b = Vector(a), Vector(b); d = b - a
    ob.location = (a + b) / 2; ob.rotation_euler = d.to_track_quat("Z", "Y").to_euler(); ob.scale = (1, 1, d.length)

def attach(ob, ch, side="R", off=(0, 0, 0), rot=(0, 0, 0)):
    bpy.context.view_layer.update()
    m = ch.hand[side].matrix_world
    ob.location = m @ Vector(off); ob.rotation_euler = (ch.root.rotation_euler.to_matrix() @ Euler(rot).to_matrix()).to_euler()

# ============================================================== characters
A = ATLAS
hero = toon.make_character("hero", {"shirt": (60, 110, 200), "pants": (50, 50, 60), "hat": ("beanie", (200, 40, 40)),
                                    "face": {"brow": 0.03, "blush": True}, "shoes": (240, 240, 235)}, A)
boss = toon.make_character("boss", {"shirt": (230, 225, 210), "coat": (60, 70, 65), "tie": (210, 160, 40), "hat": ("cap", (70, 75, 70)),
                                    "glasses": True, "face": {"mustache": (90, 90, 95), "brow": 0.035}, "girth": 1.15}, A)
rival = toon.make_character("rival", {"shirt": (200, 140, 40), "plaid": (120, 60, 20), "hat": ("captain", (30, 40, 80)),
                                      "face": {"mustache": (110, 62, 30)}, "height": 1.05}, A)
CHARS = {"H": hero, "B": boss, "R": rival}
CH_SCALE = 1.25     # cartoon proportions vs. the ships
for ch in CHARS.values(): ch.root.scale = (CH_SCALE,) * 3

# ============================================================== camera, lights, world
cam_ob = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam_ob); sc.camera = cam_ob
look = bpy.data.objects.new("LOOK", None); sc.collection.objects.link(look)
tr = cam_ob.constraints.new("TRACK_TO"); tr.target = look; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
cam_ob.data.sensor_fit = "VERTICAL"; cam_ob.data.clip_start = 0.05; cam_ob.data.clip_end = 5000
cam_ob.data.dof.use_dof = True; cam_ob.data.dof.focus_object = look
def cam(pos, tgt, fov=40, fstop=4.0, roll=0.0):
    cam_ob.location = pos; look.location = tgt
    cam_ob.data.angle = math.radians(fov); cam_ob.data.dof.aperture_fstop = fstop
def cam_move(k, p0, p1, t0, t1, fov=40, fstop=4.0):
    k = ease(k); cam(vl(p0, p1, k), vl(t0, t1, k), fov, fstop)

world = bpy.data.worlds.new("world"); world.use_nodes = True; sc.world = world
WN = world.node_tree.nodes; WL = world.node_tree.links
env1 = WN.new("ShaderNodeTexEnvironment"); env1.image = bpy.data.images.load(os.path.join(ASSETS, "hdri", "kloofendal_48d_partly_cloudy_puresky.hdr"))
env2 = WN.new("ShaderNodeTexEnvironment"); env2.image = bpy.data.images.load(os.path.join(ASSETS, "hdri", "kloofendal_overcast_puresky.hdr"))
wmap = WN.new("ShaderNodeMapping"); wtc = WN.new("ShaderNodeTexCoord"); WL.new(wtc.outputs["Generated"], wmap.inputs[0])
WL.new(wmap.outputs[0], env1.inputs[0]); WL.new(wmap.outputs[0], env2.inputs[0])
wmix = WN.new("ShaderNodeMix"); wmix.data_type = "RGBA"; WL.new(env1.outputs[0], wmix.inputs["A"]); WL.new(env2.outputs[0], wmix.inputs["B"])
tint = WN.new("ShaderNodeMix"); tint.data_type = "RGBA"; tint.blend_type = "MULTIPLY"; WL.new(wmix.outputs["Result"], tint.inputs["A"])
WL.new(tint.outputs["Result"], WN["Background"].inputs["Color"])
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN")); sc.collection.objects.link(sun)
sun.rotation_euler = (math.radians(58), 0, math.radians(-140)); sun.data.angle = math.radians(3)
flash = bpy.data.objects.new("flash", bpy.data.lights.new("flash", "SUN")); sc.collection.objects.link(flash)
flash.rotation_euler = (math.radians(20), 0, math.radians(30)); flash.data.color = (0.8, 0.85, 1.0)

def set_env(storm, flash_k=0.0):
    global STORM
    STORM = storm
    wmix.inputs["Factor"].default_value = storm
    tint.inputs["Factor"].default_value = 1.0
    c = (lerp(1, 0.32, storm), lerp(1, 0.38, storm), lerp(1, 0.5, storm), 1)
    tint.inputs["B"].default_value = c
    WN["Background"].inputs["Strength"].default_value = lerp(1.0, 0.45, storm) + flash_k * 1.5
    sun.data.energy = lerp(4.2, 0.25, storm); sun.data.color = (1.0, lerp(0.86, 0.9, storm), lerp(0.7, 1.0, storm))
    flash.data.energy = flash_k * 9
    M["sea"].node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*vl(srgb(12, 62, 78), srgb(10, 30, 40), storm), 1)
    for sh in SHIPS:
        for wn in sh.win: wn.material_slots[0].material = M["glass_lit"] if storm > 0.4 else M["glass"]
    M["glass_lit"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = lerp(1.5, 8.0, storm)

# ============================================================== render settings
sc.render.resolution_x, sc.render.resolution_y = RES * 9 // 16 * 16 // 16 if False else int(RES), int(RES * 16 / 9)
sc.render.resolution_percentage = 100
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "JPEG"; sc.render.image_settings.quality = 93
if ENGINE == "eevee":
    sc.render.engine = "BLENDER_EEVEE_NEXT"; ee = sc.eevee
    def se(o, k, v):
        try: setattr(o, k, v)
        except Exception as ex: print("eevee setting", k, ex)
    for k, v in (("taa_render_samples", SAMPLES), ("use_raytracing", True), ("ray_tracing_method", "SCREEN"), ("use_shadows", True),
                 ("shadow_ray_count", 2), ("shadow_step_count", 8), ("use_soft_shadows", True), ("fast_gi_method", "GLOBAL_ILLUMINATION"),
                 ("fast_gi_resolution", "2"), ("fast_gi_distance", 6.0), ("gi_diffuse_bounces", 2)):
        se(ee, k, v)
    for k, v in (("resolution_scale", "2"), ("trace_max_roughness", 0.5), ("use_denoise", True)):
        se(ee.ray_tracing_options, k, v)
else:
    sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 2; sc.cycles.transmission_bounces = 2; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    try:
        pr = bpy.context.preferences.addons["cycles"].preferences
        for dt in ("OPTIX", "CUDA"):
            try:
                pr.compute_device_type = dt; pr.get_devices()
                if any(d.type == dt for d in pr.devices):
                    for d in pr.devices: d.use = d.type == dt
                    sc.cycles.device = "GPU"; print("GPU", dt, [d.name for d in pr.devices if d.use]); break
            except Exception as ex: print("no", dt, ex)
    except Exception as ex: print("cycles prefs", ex)
# light bloom on lamps/windows (compositor glare)
sc.use_nodes = True; cn = sc.node_tree.nodes; cl = sc.node_tree.links
rl = cn["Render Layers"]; comp = cn["Composite"]
gl = cn.new("CompositorNodeGlare"); gl.glare_type = "FOG_GLOW"; gl.quality = "MEDIUM"; gl.threshold = 1.2; gl.size = 7; gl.mix = -0.75
cl.new(rl.outputs["Image"], gl.inputs["Image"]); cl.new(gl.outputs["Image"], comp.inputs["Image"])

# ============================================================== per-frame state
def reset(t):
    for ch in CHARS.values():
        ch.coll.hide_render = True
    for o in PROP_OBJS: show(o, False)
    for sh in SHIPS:
        sh.coll.hide_render = False
        ship_state(sh, cutaway=False, fill=None, cargo=False)
    harbor.hide_render = True
    ocean_coll.hide_render = False
    M["sea"].node_tree.nodes["SEA_ALPHA"].inputs[0].default_value = 0.0
    sale_m.node_tree.nodes["REVEAL"].inputs[1].default_value = 1.0
    hose.hide_render = gush.hide_render = True
    set_env(0.0)

def place(ch, pos, yaw=0.0, parent_ship=None, local=None):
    """Put a character at world pos (or at a ship-local deck position)."""
    ch.coll.hide_render = False
    if parent_ship is not None:
        bpy.context.view_layer.update()
        mw = parent_ship.root.matrix_world
        ch.root.location = mw @ Vector(local)
        e = parent_ship.root.rotation_euler
        ch.root.rotation_euler = (e.x, e.y, e.z + yaw)
    else:
        ch.root.location = pos; ch.root.rotation_euler = (0, 0, yaw)

def act(ch, key, t, frame, expr="neutral", pose="idle", walk=0.0):
    talk = False; mouth = 0
    if 0 <= frame < len(MOUTH):
        mo = MOUTH[frame]
        if mo["sp"] == key and mo["open"]:
            talk = True; mouth = 2 if (frame // 2) % 3 == 0 else 1
        elif mo["sp"] == key: talk = True
    toon.pose(ch, pose, t, talk=talk, walk=walk)
    closed = toon.blink_at(t, hash(key) % 10 / 10) or expr == "sleepy"
    toon.face(ch, expr, closed, mouth)

def sea_x(t): return 900.0 + t * 5.0
HERO_Y, RIVAL_Y = -14.0, 14.0
def lightning(t, at):
    d = t - at
    return (3.0 if d < 0.08 else 0.3 if d < 0.15 else 2.0 if d < 0.22 else 0) if 0 < d < 0.35 else 0.0

# ============================================================== shots
SHOTS = []
def shot(t0, t1):
    def deco(fn): SHOTS.append((t0, t1, fn)); return fn
    return deco
def face_to(a, b): return math.atan2(b[0] - a[0], -(b[1] - a[1]))
def cheat(pos, partner, campos, w=0.5):
    """Face partly toward the partner and partly toward the camera (TV staging)."""
    return face_to(pos, (lerp(partner[0], campos[0], w), lerp(partner[1], campos[1], w)))
Z = DOCK
PH, PB, PR = (-8.4, 2.0), (-6.8, 2.6), (-5.2, 2.4)      # dock marks: hero (at the pump), boss, rival
def dock_pos(p, z=Z): return (p[0], p[1], z)
def eye(p, z=Z, h=1.95): return V(p[0], p[1], z + h)
def harbor_base(t, hero_draft=DRAFT_HEAVY, rival_draft=DRAFT_EMPTY, bob=0.0):
    harbor.hide_render = False
    float_ship(hero_ship, HX, SY, hero_draft, t)
    float_ship(rival_ship, RX, SY, rival_draft, t, roll=math.sin(t * 3.2) * bob * 0.08, heave=math.sin(t * 3.2) * bob * 0.5)
    wheel.rotation_euler = (math.pi / 2, -t * 4, 0)
def hose_on(t, flowing=True):
    bpy.context.view_layer.update()
    end = hero_ship.root.matrix_world @ V(9.0, -1.0, D + 2.4)
    set_hose((-9.5, 1.2, Z + 1.2), tuple(end), flowing, t)
def see_through(a=0.7): M["sea"].node_tree.nodes["SEA_ALPHA"].inputs[0].default_value = a
def closeup(ch, key, p, partner, t, f, expr, pose_, side=1.0, dist=3.7, h=2.25, fov=30, fstop=2.0, k=0.0):
    cp = (p[0] + side * 1.2, p[1] + dist)
    place(ch, dock_pos(p), cheat(p, partner, cp, 0.55)); act(ch, key, t, f, expr, pose_)
    cam_move(k, (cp[0], cp[1], Z + h), (cp[0] - side * 0.1, cp[1] - 0.35, Z + h - 0.05), eye(p), eye(p), fov, fstop)

# ---- seg 0: he pumps seawater into his own empty ship
@shot(0, 1.75)
def _(t, k, f):
    harbor_base(t, lerp(DRAFT_EMPTY + 0.6, DRAFT_EMPTY + 1.4, k)); hose_on(t)
    place(hero, dock_pos((-8.6, 1.9)), face_to((-8.6, 1.9), (-9.5, 1.4))); act(hero, "H", t, f, "happy", "pull")
    cam_move(k, (-1.5, -7.5, Z + 4.5), (-2.5, -6.5, Z + 4.0), (-9.5, 1.6, Z + 1.2), (-9.3, 1.6, Z + 1.3), 44, 5)
@shot(1.75, S[1])
def _(t, k, f):
    harbor_base(t, lerp(DRAFT_EMPTY + 1.4, DRAFT_EMPTY + 2.0, k)); hose_on(t)
    cp = (-6.0, 9.5)
    place(hero, dock_pos(PH), cheat(PH, (-9.5, 1.4), cp, 0.6)); act(hero, "H", t, f, "smug", "pull")
    bx = lerp(-3.0, PB[0], ease(k * 1.5))
    place(boss, dock_pos((bx, PB[1])), -math.pi / 2 - 0.6 + math.pi * 0 if k < 0.67 else cheat(PB, PH, cp)); act(boss, "B", t, f, "neutral", "idle", walk=1.6 if k < 0.67 else 0)
    if k < 0.67: boss.root.rotation_euler.z = face_to((bx, PB[1]), PB) + 0.4
    cam_move(k, (cp[0], cp[1], Z + 2.4), (cp[0] - 0.3, cp[1] - 0.5, Z + 2.3), (-7.6, 2.2, Z + 1.5), (-7.6, 2.2, Z + 1.5), 42, 3.5)
# ---- seg 1: "Now she'll never tip."
@shot(S[1], S[2])
def _(t, k, f):
    harbor_base(t); hose_on(t, False)
    closeup(hero, "H", PH, PB, t, f, "happy", "thumbs", side=1.0, k=k)
    place(boss, dock_pos(PB), face_to(PB, PH)); act(boss, "B", t, f, "neutral", "idle")
# ---- seg 2: boss "You're sinking it on purpose?"
@shot(S[2], S[3])
def _(t, k, f):
    harbor_base(t); hose_on(t, False)
    place(hero, dock_pos(PH), face_to(PH, PB)); act(hero, "H", t, f, "smug", "hips")
    closeup(boss, "B", PB, PH, t, f, "shocked", "shrug", side=-1.0, k=k)
# ---- seg 3: rival's empty ship floats high, bobbing like a rubber duck
@shot(S[3], S[3] + 2.1)
def _(t, k, f):
    harbor_base(t, bob=1.0)
    place(rival, None, 0.3, rival_ship, (L / 2 - 7, -2.2, D)); act(rival, "R", t, f, "happy", "hips")
    cam_move(k, (RX + 13, -30, 1.4), (RX + 11, -27, 1.6), (RX, SY, 4.5), (RX, SY, 4.8), 40, 8)
@shot(S[3] + 2.1, S[4])
def _(t, k, f):
    harbor_base(t, bob=1.0)
    show(duck); x, y = RX - 2, SY - 12
    duck.location = (x, y, waveH(x, y, t) + math.sin(t * 3.2) * 0.5 - 0.2); duck.rotation_euler = (math.sin(t * 3.1) * 0.12, math.sin(t * 3.2) * 0.1, 0.4)
    duck.scale = (duck_s,) * 3
    cam_move(k, (RX - 9, SY - 27, 1.3), (RX - 8, SY - 25, 1.4), (RX - 1, SY - 6, 2.5), (RX - 1, SY - 6, 2.5), 38, 6)
# ---- seg 4: rival "Race you home through the storm. Loser sells his ship for one dollar."
@shot(S[4], S[4] + 2.0)
def _(t, k, f):
    harbor_base(t)
    closeup(rival, "R", PR, PH, t, f, "smug", "point", side=1.0, k=k)
    place(hero, dock_pos(PH), face_to(PH, PR)); act(hero, "H", t, f, "neutral", "idle")
@shot(S[4] + 2.0, S[5])
def _(t, k, f):
    harbor_base(t); cp = (-6.8, 13.5)
    place(rival, dock_pos(PR), cheat(PR, PH, cp, 0.45)); act(rival, "R", t, f, "smug", "give")
    show(bill); attach(bill, rival, "R", (0, -0.05, 0.12), (math.pi / 2, 0, 0.2))
    place(hero, dock_pos(PH), cheat(PH, PR, cp, 0.45)); act(hero, "H", t, f, "worried", "idle")
    place(boss, dock_pos((PB[0], PB[1] + 1.2)), math.pi); act(boss, "B", t, f, "shocked", "facepalm" if k > 0.5 else "idle")
    cam_move(k, (cp[0], cp[1], Z + 3.0), (cp[0], cp[1] - 1.3, Z + 2.8), (-6.8, 2.4, Z + 1.5), (-6.8, 2.4, Z + 1.5), 42, 4)
# ---- seg 5: both ships head out
@shot(S[5], S[5] + 1.8)
def _(t, k, f):
    x = sea_x(t); float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t); float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t)
    cam_move(k, (x + 70, -55, 32), (x + 62, -50, 28), (x + 2, 0, 3), (x + 6, 0, 3), 34, 16)
@shot(S[5] + 1.8, S[5] + 3.7)
def _(t, k, f):
    x = sea_x(t); float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t); float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t)
    place(rival, None, 0.4, rival_ship, (L / 2 - 8, -B / 2 + 0.8, D)); act(rival, "R", t, f, "happy", "wave2")
    bpy.context.view_layer.update(); p = rival.root.location
    cam_move(k, (p.x + 3.5, p.y - 9, p.z - 4.6), (p.x + 3, p.y - 8, p.z - 4.4), (p.x, p.y, p.z + 1.8), (p.x, p.y, p.z + 2.0), 40, 5)
@shot(S[5] + 3.7, E[5] + 0.12)
def _(t, k, f):
    x = sea_x(t); float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t); float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t)
    place(hero, None, math.pi - 0.3, hero_ship, (4, B / 2 - 0.9, D)); act(hero, "H", t, f, "happy", "wave")
    bpy.context.view_layer.update(); p = hero.root.location
    for i, fi in enumerate(fishes):
        show(fi); ph = (t * 0.9 + i * 0.21) % 1; fx = p.x - 1.5 + i * 1.3; fy = HERO_Y + B / 2 + 2.4
        fi.location = (fx, fy, waveH(fx, fy, t) + math.sin(ph * math.pi) * 2.6 - 0.2); fi.rotation_euler = (0, -math.cos(ph * math.pi) * 0.9, math.pi)
        fi.scale = (1.3,) * 3
    cam_move(k, (p.x + 2.5, p.y + 11, p.z + 0.6), (p.x + 2.2, p.y + 10, p.z + 0.7), (p.x + 1.0, p.y + 1.2, p.z + 1.2), (p.x + 1.0, p.y + 1.2, p.z + 1.3), 40, 5)
# ---- seg 6: the storm hits
@shot(S[6], E[6] + 0.12)
def _(t, k, f):
    set_env(clamp01((t - S[6]) / 0.8), lightning(t, S[6] + 0.4)); x = sea_x(t)
    float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t); float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t)
    cam_move(k, (x + 55, -60, 16), (x + 50, -55, 14), (x + 3, 0, 6), (x + 3, 0, 7), 40, 16)
# ---- seg 7: a wave lifts the rival's stern; propeller spins in thin air
@shot(S[7], S[7] + 2.2)
def _(t, k, f):
    set_env(1, lightning(t, S[7] + 1.5)); x = sea_x(t); kk = ease((t - S[7]) / 1.6)
    float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t, pitch=0.2 * kk, heave=1.6 * kk)
    ship_state(rival_ship, prop_t=t * 30); hero_ship.coll.hide_render = True
    cam_move(k, (x - 30, RIVAL_Y - 48, 3), (x - 26, RIVAL_Y - 44, 3.5), (x + 2, RIVAL_Y, 4), (x + 2, RIVAL_Y, 5), 36, 16)
@shot(S[7] + 2.2, E[7] + 0.12)
def _(t, k, f):
    set_env(1); x = sea_x(t)
    float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t, pitch=0.2, heave=1.6); ship_state(rival_ship, prop_t=t * 45)
    hero_ship.coll.hide_render = True
    bpy.context.view_layer.update(); p = rival_ship.root.matrix_world @ V(-L / 2 + 1.1, 0, 1.05)
    cam_move(k, (p.x - 7.5, p.y - 9.5, p.z - 0.2), (p.x - 6.8, p.y - 8.6, p.z), (p.x + 0.6, p.y, p.z), (p.x + 0.6, p.y, p.z), 38, 5)
# ---- seg 8: rival "Why am I going nowhere?"
@shot(S[8], E[8] + 0.12)
def _(t, k, f):
    set_env(1); x = sea_x(t)
    float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t, pitch=0.1, roll=math.sin(t * 2) * 0.05); hero_ship.coll.hide_render = True
    place(rival, None, math.pi / 2 - 0.35, rival_ship, (-L / 2 + 8.2, -1.0, D)); act(rival, "R", t, f, "angry", "pull")
    show(throttle); bpy.context.view_layer.update()
    throttle.location = rival_ship.root.matrix_world @ V(-L / 2 + 8.9, -1.0, D); throttle.rotation_euler = rival_ship.root.rotation_euler
    lever.rotation_euler = (0, math.sin(t * 14) * 0.5, 0)
    p = rival.root.location
    cam_move(k, (p.x + 3.4, p.y - 2.6, p.z + 2.6), (p.x + 3.2, p.y - 2.4, p.z + 2.55), (p.x, p.y, p.z + 1.9), (p.x, p.y, p.z + 1.95), 34, 2.4)
# ---- seg 9: wind slams the tall empty sides; the ship leans and leans
@shot(S[9], S[9] + 2.6)
def _(t, k, f):
    set_env(1, lightning(t, S[9] + 2.2)); x = sea_x(t); hero_ship.coll.hide_render = True
    float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t, roll=math.sin((t - S[9]) * 1.9) * 0.42)
    cam_move(k, (x + 52, RIVAL_Y, 6), (x + 46, RIVAL_Y, 6.5), (x + 6, RIVAL_Y, 5), (x + 6, RIVAL_Y, 5.5), 34, 16)
@shot(S[9] + 2.6, E[9] + 0.12)
def _(t, k, f):
    set_env(1); x = sea_x(t); hero_ship.coll.hide_render = True
    r = math.sin((t - S[9]) * 1.9) * 0.42
    float_ship(rival_ship, x + 6, RIVAL_Y, DRAFT_EMPTY, t, roll=r)
    place(rival, None, 0.2, rival_ship, (L / 2 - 8, -B / 2 + 1.0, D)); act(rival, "R", t, f, "shocked", "cheer")
    bpy.context.view_layer.update(); p = rival.root.location
    cam(V(p.x + 1.0, p.y - 6.0, p.z + 1.6), V(p.x, p.y, p.z + 1.6), 36, 3)
# ---- seg 10: boss paints a FOR SALE sign
SIGN = (-6.0, 4.2)
def sign_on(reveal=1.0):
    show(sale); sale.location = (SIGN[0], SIGN[1], Z + 2.0); sale.rotation_euler = (0, 0, math.pi)
    sale_m.node_tree.nodes["REVEAL"].inputs[1].default_value = reveal
@shot(S[10], S[10] + 2.3)
def _(t, k, f):
    set_env(0.6); harbor_base(t); hero_ship.coll.hide_render = rival_ship.coll.hide_render = True
    cp = (-5.0, 10.6); bp = (-4.5, 4.6)
    place(boss, dock_pos(bp), cheat(bp, SIGN, cp, 0.3)); act(boss, "B", t, f, "smug", "paint")
    sign_on(lerp(0.15, 0.8, k))
    show(brush); attach(brush, boss, "R", (0, -0.05, 0.05), (0.4, 0, 0))
    cam_move(k, (cp[0], cp[1], Z + 2.4), (cp[0] - 0.3, cp[1] - 0.6, Z + 2.35), (-5.4, 4.3, Z + 1.9), (-5.4, 4.3, Z + 1.9), 40, 3.2)
@shot(S[10] + 2.3, E[10] + 0.12)
def _(t, k, f):
    set_env(0.6); harbor_base(t); hero_ship.coll.hide_render = rival_ship.coll.hide_render = True
    cp = (-4.6, 9.4); bp = (-4.4, 4.7)
    place(boss, dock_pos(bp), cheat(bp, SIGN, cp, 0.75)); act(boss, "B", t, f, "happy", "hips")
    sign_on(1.0)
    cam_move(k, (cp[0], cp[1], Z + 2.2), (cp[0] - 0.2, cp[1] - 0.4, Z + 2.15), (-5.0, 4.5, Z + 1.95), (-5.0, 4.5, Z + 1.95), 40, 2.8)
# ---- seg 11: seawater low in the belly = weight in a wobble toy
def cut_cam(k, x, y):
    cam_move(k, (x + 30, y - 32, 10), (x + 27, y - 29, 9), (x - 2, y, 1.5), (x - 2, y, 1.5), 40, 16)
@shot(S[11], S[11] + 2.8)
def _(t, k, f):
    set_env(0.55); x = sea_x(t); rival_ship.coll.hide_render = True; see_through()
    lt = t - S[11]; roll = math.sin(lt * 2.2) * 0.32 * math.exp(-lt * 0.25)
    float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t, roll=roll); ship_state(hero_ship, cutaway=True, fill=1.0)
    cut_cam(k, x, HERO_Y)
@shot(S[11] + 2.8, S[11] + 4.3)
def _(t, k, f):
    for sh in SHIPS: sh.coll.hide_render = True
    ocean_coll.hide_render = True; harbor.hide_render = False
    lt = t - (S[11] + 2.8); a = -lt / 0.25 * 0.9 if lt < 0.25 else -0.9 * math.exp(-(lt - 0.25) * 3.2) * math.cos((lt - 0.25) * 9)
    show(table); table.location = (-12, 4, Z + 1.0)
    show(wob); wob.location = (-12, 4, Z + 1.0); wob.rotation_euler = (0, a, 0); wob.scale = (0.45,) * 3
    place(hero, dock_pos((-11.0, 5.0)), face_to((-11.0, 5.0), (-12, 4)) + 0.3); act(hero, "H", t, f, "neutral" if lt < 0.4 else "happy", "point" if lt < 0.3 else "idle")
    cam_move(k, (-12.6, 0.4, Z + 1.9), (-12.6, 0.8, Z + 1.85), (-12, 4, Z + 1.3), (-12, 4, Z + 1.3), 34, 2.4)
@shot(S[11] + 4.3, E[11] + 0.12)
def _(t, k, f):
    set_env(1, lightning(t, S[11] + 4.6)); x = sea_x(t); rival_ship.coll.hide_render = True
    lt = t - (S[11] + 4.3); roll = 0.45 * math.exp(-lt * 1.6) * math.cos(lt * 4.2)
    float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t, roll=roll)
    cam_move(k, (x + 40, HERO_Y, 5), (x + 36, HERO_Y, 5.5), (x, HERO_Y, 5), (x, HERO_Y, 5), 36, 16)
# ---- seg 12: its propeller stays deep, biting the water
@shot(S[12], E[12] + 0.12)
def _(t, k, f):
    set_env(1); x = sea_x(t); rival_ship.coll.hide_render = True
    float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t); ship_state(hero_ship, prop_t=t * 14); see_through(0.65)
    bpy.context.view_layer.update(); p = hero_ship.root.matrix_world @ V(-L / 2 + 1.1, 0, 1.05)
    for i, fi in enumerate(fishes[:3]):
        show(fi); fi.location = (p.x - 3 + i * 1.6, p.y - 3 - i * 0.6, p.z - 1 + math.sin(t * 2 + i) * 0.4); fi.rotation_euler = (0, 0, math.pi); fi.scale = (1.2,) * 3
    cam_move(k, (p.x - 7, p.y - 9, p.z + 2.2), (p.x - 6, p.y - 8, p.z + 2.0), (p.x + 0.5, p.y, p.z), (p.x + 0.5, p.y, p.z), 40, 5)
# ---- seg 13: how do you keep an empty ship from flipping? fill it with the ocean
@shot(S[13], S[13] + 1.75)
def _(t, k, f):
    set_env(1); x = sea_x(t); rival_ship.coll.hide_render = True
    float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t)
    place(hero, None, math.pi / 2 - 0.4, hero_ship, (-L / 2 + 9, -1.5, D)); act(hero, "H", t, f, "smug", "hips")
    bpy.context.view_layer.update(); p = hero.root.location
    cam_move(k, (p.x + 3.2, p.y - 3.6, p.z + 2.4), (p.x + 2.9, p.y - 3.2, p.z + 2.35), (p.x, p.y, p.z + 1.9), (p.x, p.y, p.z + 1.9), 32, 2.4)
@shot(S[13] + 1.75, E[13] + 0.12)
def _(t, k, f):
    set_env(0.55); x = sea_x(t); rival_ship.coll.hide_render = True; see_through()
    float_ship(hero_ship, x, HERO_Y, DRAFT_HEAVY, t); ship_state(hero_ship, cutaway=True, fill=ease(k * 1.3))
    cut_cam(k, x, HERO_Y)
# ---- seg 14: real ships: ballast in when unloading, out when loading
@shot(S[14], S[14] + 3.3)
def _(t, k, f):
    harbor_base(t, lerp(DRAFT_HEAVY, DRAFT_HEAVY - 0.3, k)); rival_ship.coll.hide_render = True; see_through()
    ship_state(hero_ship, cutaway=True, fill=ease((k - 0.35) * 1.6), cargo=True, cargo_lift=ease((k - 0.05) * 2) * 14)
    cam_move(k, (HX + 30, SY - 32, 11), (HX + 27, SY - 29, 10), (HX - 2, SY, 4.5), (HX - 2, SY, 5.5), 44, 16)
@shot(S[14] + 3.3, E[14] + 0.12)
def _(t, k, f):
    harbor_base(t); rival_ship.coll.hide_render = True; see_through()
    ship_state(hero_ship, cutaway=True, fill=1 - ease((k - 0.3) * 1.6), cargo=True, cargo_lift=(1 - ease(k * 1.8)) * 14)
    if 0.3 < k < 0.95:
        show(gush); bpy.context.view_layer.update(); g = hero_ship.root.matrix_world @ V(0, -B / 2 - 0.4, 3.2)
        stick(gush, g, g + V(0, -2.2, -2.6)); gush.scale = (1.4 + 0.2 * math.sin(t * 30), 1.4, gush.scale.z)
    cam_move(k, (HX + 27, SY - 29, 10), (HX + 25, SY - 27, 9.5), (HX - 2, SY, 5.5), (HX - 2, SY, 4.5), 44, 16)
# ---- seg 15: finale
@shot(S[15], S[15] + 2.3)
def _(t, k, f):
    harbor.hide_render = False; rival_ship.coll.hide_render = True
    sx = lerp(HX - 50, HX - 2, ease(k)); float_ship(hero_ship, sx, SY - 0.5, DRAFT_HEAVY, t)
    place(hero, None, math.pi - 0.3, hero_ship, (L / 2 - 9, B / 2 - 1.2, D)); act(hero, "H", t, f, "happy", "wave2")
    bp = (-4.5, 7.4); place(boss, dock_pos(bp), face_to(bp, (2.0, 10.0)) - 0.5); act(boss, "B", t, f, "shocked", "shrug")
    cam(V(2.0, 10.0, Z + 4.5), V(sx + 10, -2.0, Z + 2.6), 46, 10)
@shot(S[15] + 2.3, S[15] + 4.4)
def _(t, k, f):
    harbor.hide_render = False; hero_ship.coll.hide_render = True
    rx = lerp(RX + 55, RX + 6, ease(k)); float_ship(rival_ship, rx, SY - 1, DRAFT_EMPTY, t, yaw=0.0)
    show(tug); tx = rx + L / 2 + 14; tug.location = (tx, SY - 1, waveH(tx, SY, t) - 0.4); tug.rotation_euler = (0, 0, math.pi)
    show(towrope); bpy.context.view_layer.update()
    stick(towrope, tug.matrix_world @ V(-3.5, 0, 1.4), rival_ship.root.matrix_world @ V(L / 2 + 0.5, 0, D))
    place(rival, None, 0.3, rival_ship, (L / 2 - 5, -1.5, D)); act(rival, "R", t, f, "sleepy", "idle")
    cam(V(tx + 30, SY - 30, 10), V(rx + 8, SY, 4), 40, 16)
@shot(S[15] + 4.4, END + 1)
def _(t, k, f):
    harbor_base(t); cp = (-6.8, 13.0)
    place(rival, dock_pos(PR), cheat(PR, PH, cp, 0.4)); act(rival, "R", t, f, "sad", "give")
    show(keys); attach(keys, rival, "R", (0, -0.03, -0.06))
    place(hero, dock_pos(PH), cheat(PH, PR, cp, 0.4)); act(hero, "H", t, f, "smug", "give")
    show(bill); attach(bill, hero, "R", (0, -0.05, 0.12), (math.pi / 2, 0, 0.3))
    place(boss, dock_pos((PB[0], PB[1] + 1.4)), math.pi); act(boss, "B", t, f, "shocked", "facepalm")
    cam_move(k, (cp[0], cp[1], Z + 3.0), (cp[0], cp[1] - 1.6, Z + 2.8), (-6.8, 2.6, Z + 1.6), (-6.8, 2.6, Z + 1.7), 40, 3.5)

SHOTS.sort(key=lambda s: s[0])

def apply(f):
    t = f / FPS
    reset(t)
    for i, (t0, t1, fn) in enumerate(SHOTS):
        if t0 <= t < t1 or (i == len(SHOTS) - 1 and t >= t0):
            fn(t, clamp01((t - t0) / max(1e-6, t1 - t0)), f); break
    bpy.context.view_layer.update()
    c = cam_ob.location; l = look.location
    update_ocean((c.x + l.x) / 2, (c.y + l.y) / 2, t)
    # key light follows the camera: sun comes from behind-left of the camera, ~42 deg up
    d = (l - c); yaw = math.atan2(d.y, d.x) + math.radians(38)
    elev = math.radians(42)
    dirv = Vector((math.cos(yaw) * math.cos(elev), math.sin(yaw) * math.cos(elev), -math.sin(elev)))
    sun.rotation_euler = dirv.to_track_quat("-Z", "Y").to_euler()

def render(f, path):
    sc.frame_current = f; apply(f)
    sc.render.filepath = path; bpy.ops.render.render(write_still=True)

if "--save" in argv:
    apply(int(arg("--save-frame", "40")))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ballast2.blend"))
if "--stills" in argv:
    d = OUT + "_stills"; os.makedirs(d, exist_ok=True)
    only = [int(x) for x in arg("--only", "").split(",") if x] if "--only" in argv else None
    for i, (t0, t1, fn) in enumerate(SHOTS):
        if only and i not in only: continue
        f = int(((t0 + min(t1, END)) / 2) * FPS)
        render(f, os.path.join(d, f"shot_{i:02d}_f{f:05d}.jpg"))
elif "--frames" in argv:
    a, b = [int(x) for x in arg("--frames", n=2)]
    os.makedirs(OUT, exist_ok=True)
    import time
    for f in range(a, min(b, NFR)):
        p = os.path.join(OUT, f"f_{f:05d}.jpg")
        if os.path.exists(p) and os.path.getsize(p) > 0: continue
        t0 = time.time(); render(f, p); print(f"FRAME {f} {time.time() - t0:.2f}s", flush=True)
