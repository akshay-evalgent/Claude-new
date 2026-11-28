"""The living room and the cardboard castle.

World (metres): floor z = 0; the castle stands at the room's centre facing -Y (the camera side).
  main tower   boxes A (the bed's box, with the gate), B, C, D stacked, holes between them
  side towers  left (with a lookout on top) and right (with a parapet; the tiny tape box ends up there)
  walls        a crenellated box between each side tower and the main tower
  ramp         from the floor up to the right tower's roof
  tubes        cardboard tubes bracing the main tower; a hammock slung on the left
  tunnel       a row of boxes from the left tower to the sofa
Cutaway shots hide the front panels of the main tower (FRONT) so the cat can be seen climbing inside.
"""
import importlib.util, math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("apple_props", os.path.join(HERE, "..", "apple", "props.py"))
P = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(P)
A = os.path.join(os.environ["QS_SCRATCH"], "assets")
GEN = os.path.join(os.environ["QS_SCRATCH"], "gen")
T = 0.006                       # cardboard thickness
FRONT = []                      # hidden in the cutaway shots


def model(name, coll, loc, rot_z=0.0, scale=1.0):
    return S.import_gltf(name, coll, Vector(loc), math.radians(rot_z), scale)


def emit_mat(name, col, strength):
    m, nt, b = S._new_mat(name)
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Emission Color"].default_value = (*col, 1)
    b.inputs["Emission Strength"].default_value = strength
    return m


def window_mat():
    """The view out of the window: a soft, out-of-focus garden under a pale sky."""
    m, nt, b = S._new_mat("WindowView")
    N, L = nt.nodes, nt.links
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Generated"], sep.inputs[0])
    noise = N.new("ShaderNodeTexNoise"); noise.inputs["Scale"].default_value = 3.0; noise.inputs["Detail"].default_value = 3.0
    L.new(tc.outputs["Generated"], noise.inputs["Vector"])
    hz = N.new("ShaderNodeMath"); hz.operation = "MULTIPLY_ADD"
    L.new(noise.outputs["Fac"], hz.inputs[0]); hz.inputs[1].default_value = 0.35; L.new(sep.outputs["Z"], hz.inputs[2])
    ramp = N.new("ShaderNodeValToRGB"); L.new(hz.outputs[0], ramp.inputs[0])
    el = ramp.color_ramp.elements
    el[0].position = 0.18; el[0].color = (0.2, 0.32, 0.14, 1)
    el[1].position = 0.62; el[1].color = (0.62, 0.78, 0.95, 1)
    e = el.new(0.42); e.color = (0.42, 0.55, 0.36, 1)
    L.new(ramp.outputs[0], b.inputs["Base Color"]); L.new(ramp.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.6
    return m


# ============================================================================= printed things
def make_textures():
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(GEN, exist_ok=True)
    fb = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    # the bed's box: a printed banner above the door
    im = Image.new("RGBA", (1000, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((8, 8, 992, 232), 26, fill=(245, 240, 228, 255), outline=(40, 70, 120, 255), width=9)
    d.ellipse((40, 70, 230, 190), outline=(40, 70, 120, 255), width=10)             # a bed with a cat in it
    d.ellipse((72, 92, 198, 170), fill=(220, 200, 210, 255))
    d.ellipse((105, 60, 165, 118), fill=(90, 90, 95, 255))
    d.polygon([(110, 72), (116, 40), (130, 66)], fill=(90, 90, 95, 255))
    d.polygon([(140, 66), (154, 40), (160, 72)], fill=(90, 90, 95, 255))
    fnt = ImageFont.truetype(fb, 118)
    w1 = d.textlength("COZY ", font=fnt)
    d.text((262, 122), "COZY ", font=fnt, fill=(40, 70, 120, 255), anchor="lm")
    d.text((262 + w1, 122), "CAT BED", font=fnt, fill=(200, 70, 60, 255), anchor="lm")
    im.save(os.path.join(GEN, "bedbox.png"))
    # handling marks
    im = Image.new("RGBA", (400, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (120, 250):
        d.polygon([(x, 60), (x - 45, 130), (x - 18, 130), (x - 18, 220), (x + 18, 220), (x + 18, 130), (x + 45, 130)],
                  fill=(30, 30, 30, 235))
    d.text((200, 265), "THIS SIDE UP", font=ImageFont.truetype(fb, 34), fill=(30, 30, 30, 235), anchor="mm")
    im.save(os.path.join(GEN, "arrows.png"))
    im = Image.new("RGBA", (400, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((10, 10, 390, 150), outline=(190, 40, 30, 235), width=10)
    d.text((200, 80), "FRAGILE", font=ImageFont.truetype(fb, 80), fill=(190, 40, 30, 235), anchor="mm")
    im.save(os.path.join(GEN, "fragile.png"))
    # the tape's little box
    im = Image.new("RGB", (512, 256), (238, 236, 230)); d = ImageDraw.Draw(im)
    d.rectangle((0, 170, 512, 256), fill=(30, 90, 170))
    d.text((256, 90), "TAPE", font=ImageFont.truetype(fb, 120), fill=(30, 90, 170), anchor="mm")
    d.text((256, 212), "48 mm x 50 m", font=ImageFont.truetype(fb, 40), fill=(240, 240, 240), anchor="mm")
    im.save(os.path.join(GEN, "tapebox.png"))
    # price tag
    im = Image.new("RGB", (300, 180), (250, 248, 240)); d = ImageDraw.Draw(im)
    d.text((150, 92), "$50", font=ImageFont.truetype(fb, 120), fill=(200, 30, 30), anchor="mm")
    d.ellipse((18, 75, 42, 99), fill=(160, 160, 160))
    im.save(os.path.join(GEN, "pricetag.png"))


def decal(name, img, w, h, coll, loc, rot, parent=None, rough=0.7):
    m = P.image_mat(name + "M", os.path.join(GEN, img), rough, alpha=img != "tapebox.png" and img != "pricetag.png")
    o = P.card(name, w, h, m, coll)
    o.location = loc; o.rotation_euler = rot
    if parent:
        o.parent = parent
    return o


# ============================================================================= materials
def materials():
    M = {}
    m, nt, b = S._new_mat("Cardboard")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1, 1, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    stretch = nt.nodes.new("ShaderNodeMapping"); stretch.inputs["Scale"].default_value = (90, 6, 90)
    nt.links.new(tc.outputs["Object"], stretch.inputs["Vector"])
    fib = S._noise(nt, stretch.outputs[0], 1.0, 6, 0.6)
    blot = S._noise(nt, tc.outputs["Object"], 3.0, 3, 0.5)
    col = S._mix(nt, S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", fib, 0.35), 1.4, clamp=True), (0.36, 0.23, 0.12), (0.5, 0.34, 0.19))
    col = S._mix(nt, S._math(nt, "MULTIPLY", S._math(nt, "SUBTRACT", blot, 0.45), 1.5, clamp=True), col,
                 S._mix(nt, 1.0, col, (0.86, 0.84, 0.8), blend="MULTIPLY"))
    nt.links.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.85
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.12; bump.inputs["Distance"].default_value = 0.002
    nt.links.new(fib, bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    M["card"] = m
    M["card_in"] = S.flat("CardboardInside", (0.38, 0.27, 0.16), 0.9)
    M["tape"] = S.flat("Tape", (0.62, 0.45, 0.22), 0.18, coat=0.6)
    M["tape"].node_tree.nodes["Principled BSDF"].inputs["Alpha"].default_value = 0.88
    M["tube"] = S.flat("Tube", (0.32, 0.21, 0.12), 0.75)
    M["floor"] = S.pbr("Parquet", "herringbone_parquet", 1.4, tint=(1.0, 0.92, 0.82))
    M["wall"] = S.pbr("Plaster", "painted_plaster_wall", 2.0, tint=(1.0, 0.93, 0.84))
    M["wood"] = S.pbr("Wood", "fine_grained_wood", 0.8, tint=(0.9, 0.7, 0.5))
    M["white"] = S.flat("Paint", (0.92, 0.9, 0.86), 0.45)
    rug, nt, b = S._new_mat("Rug")                 # a woven rug: cream with terracotta bands
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs[0])
    # border: within 0.18 m of the rug's edge (rug spans x -1.6..1.8, y -1.4..1.8)
    ex = S._math(nt, "MINIMUM", S._math(nt, "SUBTRACT", sep.outputs[0], -1.6), S._math(nt, "SUBTRACT", 1.8, sep.outputs[0]))
    ey = S._math(nt, "MINIMUM", S._math(nt, "SUBTRACT", sep.outputs[1], -1.4), S._math(nt, "SUBTRACT", 1.8, sep.outputs[1]))
    edge = S._math(nt, "MINIMUM", ex, ey)
    band = S._math(nt, "MULTIPLY", S._math(nt, "GREATER_THAN", edge, 0.08), S._math(nt, "LESS_THAN", edge, 0.16))
    weave = S._noise(nt, tc.outputs["Object"], 220.0, 2, 0.5)
    col = S._mix(nt, band, (0.16, 0.27, 0.3), (0.78, 0.7, 0.56))
    col = S._mix(nt, S._math(nt, "MULTIPLY", weave, 0.3), col, (0.4, 0.35, 0.3))
    nt.links.new(col, b.inputs["Base Color"]); b.inputs["Roughness"].default_value = 0.95
    b.inputs["Sheen Weight"].default_value = 0.6
    M["rug"] = rug
    M["velvet"] = S.pbr("Velvet", "velour_velvet", 0.4, tint=(1.0, 0.6, 0.72))
    M["velvet"].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 1.0
    M["cushion"] = S.flat("BedCushion", (0.86, 0.82, 0.8), 0.9)
    M["cushion"].node_tree.nodes["Principled BSDF"].inputs["Sheen Weight"].default_value = 0.8
    M["flag"] = S.flat("Flag", (0.8, 0.08, 0.06), 0.6)
    M["flag2"] = S.flat("Flag2", (0.1, 0.3, 0.75), 0.6)
    M["stick"] = S.flat("Stick", (0.85, 0.75, 0.55), 0.6)
    M["hammock"] = S.flat("Hammock", (0.2, 0.55, 0.6), 0.85)
    M["window"] = window_mat()
    M["string"] = S.flat("String", (0.85, 0.85, 0.82), 0.7)
    M["yellow"] = S.flat("CutterYellow", (0.95, 0.75, 0.05), 0.35)
    M["blade"] = S.flat("Blade", (0.8, 0.82, 0.85), 0.15, 1.0)
    M["red"] = S.flat("DispenserRed", (0.75, 0.08, 0.06), 0.35)
    return M


# ============================================================================= boxes
class Box:
    """A cardboard box with separate panels (so holes can be cut and the front can be hidden).
    loc = centre of the base; size = (w, d, h). Holes: list of (face, centre_uv, size_uv, shape)
    with face in front/back/left/right/top/bottom, centre and size in metres on that face, shape
    'rect' or 'arch'. crenel = battlements cut along the top edges (open top)."""

    def __init__(self, name, size, loc, M, coll, holes=(), crenel=False, open_top=False, lid_seam=True,
                 front_cut=False, parapet=False):
        self.name, self.size = name, Vector(size)
        self.root = bpy.data.objects.new(name, None); S.link(self.root, coll); self.root.location = loc
        self.front_cut = front_cut
        w, d, h = size
        self.panels = {}
        spec = {"front": ((w, T, h), (0, -d / 2 + T / 2, h / 2)), "back": ((w, T, h), (0, d / 2 - T / 2, h / 2)),
                "left": ((T, d - 2 * T, h), (-w / 2 + T / 2, 0, h / 2)), "right": ((T, d - 2 * T, h), (w / 2 - T / 2, 0, h / 2)),
                "bottom": ((w - 2 * T, d - 2 * T, T), (0, 0, T / 2))}
        if not open_top and not crenel:
            spec["top"] = ((w, d, T), (0, 0, h - T / 2))
        for face, (sz, c) in spec.items():
            o = P.rbox(f"{name}_{face}", sz, M["card"], coll, c, parent=self.root)
            o.data.materials.append(M["card_in"])
            self.panels[face] = o
            if face == "front" and front_cut:
                FRONT.append(o)
        self.cutters = []
        for face, cu, su, shape in holes:
            self.hole(face, cu, su, shape, coll)
        if crenel:
            n = max(3, int(round(w / 0.07)))
            for face in ("front", "back", "left", "right"):
                L = w if face in ("front", "back") else d
                k = max(3, int(round(L / 0.07)))
                step = L / k
                for i in range(1, k, 2):
                    u = -L / 2 + (i + 0.5) * step
                    self.hole(face, (u, h - 0.03), (step, 0.065), "rect", coll)
        if parapet:
            for face in ("front", "back", "left", "right"):
                L = w if face in ("front", "back") else d
                sz = (L, T, 0.08) if face in ("front", "back") else (T, L, 0.08)
                off = {"front": (0, -d / 2 + T / 2, h + 0.04), "back": (0, d / 2 - T / 2, h + 0.04),
                       "left": (-w / 2 + T / 2, 0, h + 0.04), "right": (w / 2 - T / 2, 0, h + 0.04)}[face]
                pp = P.rbox(f"{name}_par_{face}", sz, M["card"], coll, off, parent=self.root)
                self.panels["par_" + face] = pp
                k = max(3, int(round(L / 0.07)))
                step = L / k
                for i in range(1, k, 2):
                    u = -L / 2 + (i + 0.5) * step
                    self.hole("par_" + face, (u, h + 0.06), (step, 0.05), "rect", coll)
        # seam flaps on the top
        self.meshes = list(self.panels.values())

    def hole(self, face, cu, su, shape, coll):
        """Boolean hole in a panel. cu = (u, v) in metres on the face (u across, v up from the base or,
        for top/bottom, (x, y)); su = (width, height)."""
        w, d, h = self.size
        pan = self.panels[face]
        u, v = cu; sw, sh = su
        if face in ("front", "back", "par_front", "par_back"):
            y = -d / 2 if "front" in face else d / 2
            loc, dims = (u, y, v), (sw, 0.08, sh)
        elif face in ("left", "right", "par_left", "par_right"):
            x = -w / 2 if "left" in face else w / 2
            loc, dims = (x, u, v), (0.08, sw, sh)
        else:
            z = h if face == "top" else 0.0
            loc, dims = (u, v, z), (sw, sh, 0.08)
        c = P.rbox(f"{self.name}_cut{len(self.cutters)}", dims, S.flat("CutM", (1, 0, 1)), coll, loc, parent=self.root)
        c.data.materials.clear()
        if shape == "arch":
            r = sw / 2
            cyl = P.cyl(f"{self.name}_arch{len(self.cutters)}", r, dims[1] if face in ("front", "back") else dims[0],
                        S.flat("CutM", (1, 0, 1)), coll, (u, loc[1], v + sh / 2) if face in ("front", "back") else (loc[0], u, v + sh / 2),
                        rot=(math.pi / 2, 0, 0) if face in ("front", "back") else (0, math.pi / 2, 0), verts=32, parent=self.root)
            cyl.data.materials.clear(); cyl.hide_render = True; cyl.display_type = "WIRE"
            md = pan.modifiers.new("arch", "BOOLEAN"); md.object = cyl; md.solver = "EXACT"; md.operation = "DIFFERENCE"
            self.cutters.append(cyl)
        c.hide_render = True; c.display_type = "WIRE"
        md = pan.modifiers.new("hole", "BOOLEAN"); md.object = c; md.solver = "EXACT"; md.operation = "DIFFERENCE"
        self.cutters.append(c)
        return c

    def tape(self, M, coll):
        """Tape along the top seam and down the front and back (taped like a shipped box)."""
        w, d, h = self.size
        strips = [((0.05, d + 0.004, 0.002), (0, 0, h + 0.001)), ((0.05, 0.002, 0.08), (0, -d / 2 - 0.001, h - 0.04)),
                  ((0.05, 0.002, 0.08), (0, d / 2 + 0.001, h - 0.04))]
        for sx in (-1, 1):
            for sy in (-1, 1):
                strips.append(((0.002, 0.05, h - 0.02), (sx * (w / 2 + 0.001), sy * (d / 2 - 0.025), h / 2)))
        out = []
        for i, (sz, c) in enumerate(strips):
            o = P.rbox(f"{self.name}_tape{i}", sz, M["tape"], coll, c, parent=self.root)
            out.append(o)
            if self.front_cut and c[1] < -0.01:
                FRONT.append(o)
        self.tapes = out
        return out


# ============================================================================= the room
def room(M, coll):
    S.box("Floor", (-4.0, -4.0, -0.02), (4.0, 3.0, 0.0), M["floor"], coll)
    S.box("WallBack", (-4.0, 3.0, 0.0), (4.0, 3.1, 2.8), M["wall"], coll)
    S.box("WallLeft", (-4.1, -4.0, 0.0), (-4.0, 3.0, 2.8), M["wall"], coll)
    S.box("WallRight", (4.0, -4.0, 0.0), (4.1, 3.0, 2.8), M["wall"], coll)
    S.box("Ceiling", (-4.1, -4.0, 2.8), (4.1, 3.1, 2.9), M["white"], coll)
    for x0, x1, y0, y1 in ((-4.0, 4.0, 2.98, 3.0), (-4.0, -3.98, -4.0, 3.0), (3.98, 4.0, -4.0, 3.0)):
        S.box("Skirting", (x0, y0, 0.0), (x1, y1, 0.09), M["white"], coll)
    # a big window in the back wall (left of centre) with a frame and sunlight
    wx0, wx1, wz0, wz1 = -2.6, -0.6, 0.7, 2.3
    S.box("WindowGlow", (wx0, 2.99, wz0), (wx1, 3.0, wz1), M["window"], coll)
    for (a, b) in (((wx0 - 0.06, 2.95, wz0 - 0.06), (wx1 + 0.06, 2.99, wz0)), ((wx0 - 0.06, 2.95, wz1), (wx1 + 0.06, 2.99, wz1 + 0.06)),
                   ((wx0 - 0.06, 2.95, wz0), (wx0, 2.99, wz1)), ((wx1, 2.95, wz0), (wx1 + 0.06, 2.99, wz1)),
                   (((wx0 + wx1) / 2 - 0.025, 2.95, wz0), ((wx0 + wx1) / 2 + 0.025, 2.99, wz1)),
                   ((wx0, 2.95, (wz0 + wz1) / 2 - 0.025), (wx1, 2.99, (wz0 + wz1) / 2 + 0.025))):
        S.box("WindowFrame", a, b, M["white"], coll)
    ld = bpy.data.lights.new("WindowLight", "AREA"); ld.energy = 420; ld.size = 2.0; ld.size_y = 1.6; ld.shape = "RECTANGLE"
    ld.color = (1.0, 0.96, 0.9)
    lo = bpy.data.objects.new("WindowLight", ld); S.link(lo, coll); lo.location = ((wx0 + wx1) / 2, 2.9, (wz0 + wz1) / 2)
    lo.rotation_euler = (math.radians(-90), 0, 0)          # shines into the room
    lo.visible_camera = False; lo.visible_glossy = False
    sun = bpy.data.lights.new("SunIn", "SUN"); sun.energy = 3.0; sun.angle = math.radians(2.0); sun.color = (1.0, 0.92, 0.8)
    so = bpy.data.objects.new("SunIn", sun); S.link(so, coll)
    d = Vector((0.35, 1.0, 0.75)).normalized()
    so.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    fill = bpy.data.lights.new("Fill", "AREA"); fill.energy = 350; fill.size = 3.0; fill.color = (0.92, 0.95, 1.0)
    fo = bpy.data.objects.new("Fill", fill); S.link(fo, coll); fo.location = (1.0, -3.0, 2.4)
    fo.visible_camera = False
    fo.rotation_euler = (Vector((0, 0.5, 0.3)) - fo.location).to_track_quat("-Z", "Y").to_euler()
    # furniture
    model("sofa_02", coll, (-2.75, 0.42, 0.0), 90, 1.0)
    model("CoffeeTable_01", coll, (-2.1, -2.1, 0.0), 90, 1.0)
    model("wooden_bookshelf_worn", coll, (2.6, 2.7, 0.0), 180, 1.0)
    model("potted_plant_04", coll, (3.4, 2.4, 0.0), 0, 1.0)
    model("potted_plant_02", coll, (-3.5, 2.5, 0.0), 30, 1.3)
    model("hanging_picture_frame_02", coll, (1.2, 2.97, 1.6), 0, 1.4)
    model("wicker_basket_01", coll, (3.3, 1.2, 0.0), 0, 1.0)
    S.box("Rug", (-1.6, -1.4, 0.0), (1.8, 1.8, 0.003), M["rug"], coll)


def cat_bed(M, coll, loc):
    """The plush $50 bed: a round velvet bolster and a cushion, with a price tag on a string."""
    root = bpy.data.objects.new("CatBed", None); S.link(root, coll); root.location = loc
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=1.0)
    for v in bm.verts:                                     # a torus-ish bolster from a squashed sphere ring
        x, y, z = v.co
        r = math.sqrt(x * x + y * y) + 1e-6
        v.co = Vector((x / r * (0.25 + 0.07 * r), y / r * (0.25 + 0.07 * r), z * 0.09 + 0.08))
    me = bpy.data.meshes.new("BedBolster"); bm.to_mesh(me); bm.free(); me.materials.append(M["velvet"])
    for p in me.polygons:
        p.use_smooth = True
    bol = S.new_obj("CatBedBolster", me, coll); bol.parent = root
    cush = P.cyl("CatBedCushion", 0.24, 0.07, M["cushion"], coll, (0, 0, 0.05), parent=root, verts=48)
    cush.modifiers.new("bev", "BEVEL").width = 0.025
    tag = decal("PriceTag", "pricetag.png", 0.1, 0.06, coll, (0.1, -0.33, 0.17), (math.radians(80), 0, math.radians(12)), root)
    s = P.cyl("TagString", 0.0015, 0.08, M["string"], coll, (0.3, -0.03, 0.2), rot=(0, math.radians(30), 0), parent=root)
    return root


def tiny_box(M, coll, loc):
    """The box the tape came in: 12 x 10 x 7 cm, printed, flaps open."""
    root = bpy.data.objects.new("TapeBox", None); S.link(root, coll); root.location = loc
    m = P.image_mat("TapeBoxPrint", os.path.join(GEN, "tapebox.png"), 0.6)
    w, d, h = 0.12, 0.1, 0.07
    for face, sz, c in (("front", (w, 0.003, h), (0, -d / 2, h / 2)), ("back", (w, 0.003, h), (0, d / 2, h / 2)),
                        ("left", (0.003, d, h), (-w / 2, 0, h / 2)), ("right", (0.003, d, h), (w / 2, 0, h / 2)),
                        ("bottom", (w, d, 0.003), (0, 0, 0.0015))):
        P.rbox(f"TapeBox_{face}", sz, M["white"], coll, c, parent=root)
    for sy, ang in ((-1, 30), (1, -30)):
        f = P.rbox(f"TapeBoxFlap{sy}", (w, 0.003, 0.045), M["white"], coll, (0, sy * (d / 2 + 0.01), h + 0.018), parent=root)
        f.rotation_euler = (math.radians(ang), 0, 0)
    pr = P.card("TapeBoxLabel", w - 0.006, h - 0.006, m, coll); pr.parent = root
    pr.location = (0, -d / 2 - 0.0025, h / 2); pr.rotation_euler = (math.radians(90), 0, 0)
    return root


def tape_roll(M, coll):
    root = bpy.data.objects.new("TapeRoll", None); S.link(root, coll)
    bm = bmesh.new(); bmesh.ops.create_circle(bm, segments=32, radius=0.05)
    me = bpy.data.meshes.new("TapeRollM"); bm.to_mesh(me); bm.free()
    o = P.cyl("TapeRollOuter", 0.05, 0.048, M["tape"], coll, (0, 0, 0), rot=(0, math.pi / 2, 0), parent=root, verts=32)
    i = P.cyl("TapeRollCore", 0.038, 0.05, M["tube"], coll, (0, 0, 0), rot=(0, math.pi / 2, 0), parent=root, verts=32)
    h = P.rbox("TapeGun", (0.06, 0.04, 0.12), M["red"], coll, (0, -0.02, -0.08), 0.01, root)
    return root


def box_cutter(M, coll):
    root = bpy.data.objects.new("BoxCutter", None); S.link(root, coll)
    P.rbox("CutterBody", (0.02, 0.14, 0.012), M["yellow"], coll, (0, 0, 0), 0.004, root)
    P.rbox("CutterBlade", (0.002, 0.03, 0.008), M["blade"], coll, (0, 0.082, 0), parent=root)
    return root


def flag(name, M, coll, loc, mat):
    root = bpy.data.objects.new(name, None); S.link(root, coll); root.location = loc
    P.cyl(name + "Stick", 0.004, 0.32, M["stick"], coll, (0, 0, 0.16), parent=root)
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in ((0, 0, 0.32), (0, 0, 0.22), (0.14, 0, 0.27))]
    bm.faces.new(v)
    me = bpy.data.meshes.new(name + "Cloth"); bm.to_mesh(me); bm.free(); me.materials.append(mat)
    c = S.new_obj(name + "Cloth", me, coll); c.parent = root
    c.modifiers.new("t", "SOLIDIFY").thickness = 0.002
    return root


# ============================================================================= the castle
def castle(M, coll):
    """Every piece of the castle, in build order, with handles for the animation."""
    C = {"boxes": {}}
    cy = 0.4

    def box(key, size, loc, **kw):
        b = Box(key, size, loc, M, coll, **kw); C["boxes"][key] = b
        return b
    # the main tower: A (the bed's box) .. D
    A_ = box("A", (0.62, 0.46, 0.42), (0, cy, 0), front_cut=True,
             holes=[("front", (0.0, 0.09), (0.2, 0.18), "arch"), ("right", (0.0, 0.22), (0.14, 0.14), "rect"),
                    ("top", (0.0, 0.0), (0.22, 0.22), "rect")])
    B_ = box("B", (0.5, 0.44, 0.4), (0, cy, 0.42), front_cut=True,
             holes=[("bottom", (0.0, 0.0), (0.22, 0.22), "rect"), ("front", (0.0, 0.2), (0.13, 0.13), "rect"),
                    ("top", (0.08, 0.0), (0.2, 0.2), "rect")])
    C_ = box("C", (0.44, 0.4, 0.38), (0, cy, 0.82), front_cut=True,
             holes=[("bottom", (0.08, 0.0), (0.2, 0.2), "rect"), ("front", (0.0, 0.17), (0.12, 0.16), "arch"),
                    ("top", (-0.06, 0.0), (0.19, 0.19), "rect")])
    D_ = box("D", (0.38, 0.36, 0.34), (0, cy, 1.2), front_cut=True, crenel=True,
             holes=[("bottom", (-0.06, 0.0), (0.19, 0.19), "rect"), ("front", (0.0, 0.12), (0.1, 0.12), "arch")])
    # side towers and walls
    L1 = box("L1", (0.36, 0.34, 0.38), (-0.8, cy + 0.02, 0), holes=[("front", (0.0, 0.08), (0.14, 0.16), "arch"),
                                                                  ("left", (0.0, 0.0), (0.2, 0.2), "rect")])
    L2 = box("L2", (0.32, 0.3, 0.34), (-0.8, cy + 0.02, 0.38), holes=[("front", (0.0, 0.16), (0.1, 0.1), "rect")])
    LK = box("LK", (0.22, 0.22, 0.2), (-0.8, cy + 0.02, 0.72), crenel=True,
             holes=[("front", (0.0, 0.07), (0.09, 0.09), "rect")])
    R1 = box("R1", (0.36, 0.34, 0.38), (0.8, cy + 0.02, 0), holes=[("front", (0.0, 0.08), (0.14, 0.16), "arch")])
    R2 = box("R2", (0.32, 0.3, 0.34), (0.8, cy + 0.02, 0.38), parapet=True, holes=[("front", (0.0, 0.16), (0.1, 0.1), "rect")])
    R2.hole("par_front", (0.0, 0.34 + 0.04), (0.16, 0.1), "rect", coll)       # a gap where the ramp arrives
    WL = box("WL", (0.32, 0.3, 0.28), (-0.465, cy + 0.03, 0), crenel=True)
    WR = box("WR", (0.32, 0.3, 0.28), (0.465, cy + 0.03, 0), crenel=True)
    # a back row ("thirty boxes"): keep and annex boxes behind the towers
    extra = []
    for i, (x, y, z, s) in enumerate(((-0.45, cy + 0.42, 0, 0.34), (0.45, cy + 0.42, 0, 0.34), (-0.45, cy + 0.42, 0.34, 0.28),
                                      (0.45, cy + 0.42, 0.34, 0.28), (0.0, cy + 0.48, 0, 0.4), (-1.15, cy + 0.3, 0, 0.3),
                                      (1.15, cy + 0.3, 0, 0.3), (1.15, cy + 0.3, 0.3, 0.24))):
        extra.append(box(f"X{i}", (s, s * 0.9, s), (x, y, z), crenel=(i in (2, 3, 7))))
    # the tunnel to the sofa
    tunnel = []
    for i in range(5):
        x = -0.98 - 0.145 - 0.3 * i            # the last one runs in under the sofa's front
        tunnel.append(box(f"T{i}", (0.3, 0.3, 0.28), (x, cy + 0.02, 0),
                          holes=[("left", (0.0, 0.0), (0.2, 0.2), "rect"), ("right", (0.0, 0.0), (0.2, 0.2), "rect")]))
    C["main"] = [A_, B_, C_, D_]
    C["towers"] = [L1, L2, LK, R1, R2, WL, WR]
    C["extra"] = extra
    C["tunnel"] = tunnel
    for b in C["main"]:
        b.tape(M, coll)
    # cardboard tubes bracing the main tower
    tubes = []
    for i, (x, y) in enumerate(((-0.34, cy - 0.27), (0.34, cy - 0.27), (-0.34, cy + 0.27), (0.34, cy + 0.27))):
        t = P.cyl(f"Tube{i}", 0.035, 1.55, M["tube"], coll, (x, y, 0.775), verts=24)
        tubes.append(t)
    for i, sx in enumerate((-1, 1)):
        a = Vector((sx * 0.34, cy - 0.27, 0.05)); b = Vector((sx * 0.2, cy - 0.25, 1.15))
        d = b - a
        t = P.cyl(f"Brace{i}", 0.025, d.length, M["tube"], coll, (a + b) / 2, verts=20)
        t.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
        tubes.append(t)
    C["tubes"] = tubes
    # the ramp up to the right tower's roof
    top = Vector((0.8, cy + 0.02 - 0.15, 0.72))
    foot = Vector((1.75, cy - 0.85, 0.0))
    dvec = top - foot
    ramp = P.rbox("Ramp", (0.2, dvec.length, 0.008), M["card"], coll, (foot + top) / 2)
    ramp.rotation_euler = dvec.to_track_quat("Y", "Z").to_euler()
    rails = []
    for k in range(9):
        u = (k + 0.5) / 9
        p = foot + dvec * u
        r = P.rbox(f"RampStep{k}", (0.19, 0.012, 0.012), M["tube"], coll, p + Vector((0, 0, 0.01)))
        r.rotation_euler = ramp.rotation_euler
        rails.append(r)
    C["ramp"] = [ramp] + rails
    C["ramp_foot"], C["ramp_top"] = foot, top
    # hammock slung between the left tower and the main tower, above the wall
    cu = bpy.data.curves.new("Hammock", "CURVE"); cu.dimensions = "3D"; cu.extrude = 0.085; cu.bevel_depth = 0.0
    sp = cu.splines.new("BEZIER"); sp.bezier_points.add(2)
    for bp, p in zip(sp.bezier_points, ((-0.64, cy - 0.07, 0.62), (-0.445, cy - 0.07, 0.47), (-0.25, cy - 0.07, 0.62))):
        bp.co = p; bp.handle_left_type = bp.handle_right_type = "AUTO"; bp.tilt = math.pi / 2
    cu.materials.append(M["hammock"])
    ham = S.new_obj("Hammock", cu, coll)
    ham.modifiers.new("t", "SOLIDIFY").thickness = 0.004
    C["hammock"] = [ham]
    # flags
    C["flags"] = [flag("FlagD", M, coll, (0.0, cy, 1.54), M["flag"]), flag("FlagLK", M, coll, (-0.8, cy + 0.02, 0.92), M["flag2"]),
                  flag("FlagX7", M, coll, (1.15, cy + 0.3, 0.54), M["flag"])]
    # printed marks
    C["decals"] = [decal("BedPrint", "bedbox.png", 0.5, 0.12, coll, (0.0, -0.234, 0.352), (math.radians(90), 0, 0), A_.root),
                   decal("Arrows1", "arrows.png", 0.12, 0.09, coll, (0.15, -0.204, 0.2), (math.radians(90), 0, 0), C_.root),
                   decal("Fragile1", "fragile.png", 0.2, 0.08, coll, (0.0, -0.154, 0.28), (math.radians(90), 0, 0), L2.root),
                   decal("Fragile2", "fragile.png", 0.2, 0.08, coll, (0.0, -0.154, 0.26), (math.radians(90), 0, 0), R2.root)]
    FRONT.extend(C["decals"][:2])
    # the bed box's top flaps (open) for the start of the film
    flaps = []
    for sy in (-1, 1):
        ang = math.radians(70)
        f = P.rbox(f"A_flap{sy}", (0.6, 0.23, T), M["card"], coll,
                   (0, sy * (0.23 + 0.115 * math.cos(ang)), 0.42 + 0.115 * math.sin(ang)), parent=A_.root)
        f.rotation_euler = (sy * ang, 0, 0)
        flaps.append(f)
    C["flaps"] = flaps
    return C


def build_all():
    make_textures()
    M = materials()
    coll = S.collection("Room")
    room(M, coll)
    cc = S.collection("Castle")
    C = castle(M, cc)
    props = S.collection("CatProps")
    C["bed"] = cat_bed(M, props, (1.6, -1.2, 0.0))
    C["tinybox"] = tiny_box(M, props, (0.8, C["ramp_top"].y + 0.15, 0.72))
    C["taperoll"] = tape_roll(M, props)
    C["cutter"] = box_cutter(M, props)
    C["M"] = M
    return C
