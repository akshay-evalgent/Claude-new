"""Every light display in the film, with its timing baked into the bulbs (see bulbs.py).

The neighbour's: one string along his porch roof (on batteries, so it never goes out), then a wire
reindeer and his wrapped fir. Yours: the whole roof, eight reindeer and a sleigh, both firs and the
shrubs, the picket fence, the mailbox, a 20-foot wire snowman, eleven arches over the driveway and the
car. All of yours join the music show and black out in a quick wave from the plug.
"""
import math, os, random
import numpy as np
import bpy
from mathutils import Vector, Matrix

import sets as S
import bulbs as B
import street as ST_
from timeline import f, s, w, SHOT, NB_ON, SYNC_T, BLACKOUT

GEN = os.path.join(os.environ["QS_SCRATCH"], "gen")
FONT_B = "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"


def F(name, u):
    t0, t1, _ = SHOT[name]
    return f(t0) + int(round((f(t1) - 1 - f(t0)) * u))


def mine(b, base_off):
    """A bulb of yours: joins the show (phase sweeps across the yard) and blacks out in the wave."""
    p = Vector(b["pos"])
    b["sync"] = 1.0
    b["ph"] = (p.x * 0.085 + p.z * 0.06) % 1.0
    b["off"] = ST_.wave_off(p.x, p.y, base_off)
    return b


def sag_line(a, b, clip=0.6, sag=0.05, step=0.1):
    """A string between clips: dips between every pair of clips."""
    a, b = Vector(a), Vector(b)
    L = (b - a).length
    n = max(1, int(round(L / clip)))
    pts = []
    for i in range(n):
        for j in range(int(clip / step)):
            u = (i + j / (clip / step)) / n
            v = (j / (clip / step))
            pts.append(a.lerp(b, u) - Vector((0, 0, sag * 4 * v * (1 - v))))
    pts.append(b)
    return pts


def string_bulbs(pts, spacing, cols, on, size, dirn=(0, 0, -1), race=0.0, offset=0.0):
    """Bulbs along a polyline; race > 0 lights them one after another over `race` frames."""
    out = []
    pp = B.polyline_points(pts, spacing, offset)
    for i, (p, d) in enumerate(pp):
        out.append({"pos": p, "dir": dirn if dirn is not None else d, "col": cols[i % len(cols)],
                    "on": on + (race * i / max(1, len(pp) - 1)), "size": size})
    return out


# ============================================================================= the neighbour's string
def neighbour_string(H, coll):
    nb = H["nb"]
    a, b = [ST_.local(nb, p) for p in nb["anchors"]["porch_eave"]]
    pts = sag_line(a, b, 0.6, 0.06, 0.05)
    on = f(NB_ON)
    bl = string_bulbs(pts, 0.3, [B.RED, B.GREEN, B.BLUE, B.AMBER, B.WARM], on, 0.075, (0, -0.25, -1))
    for x in bl:
        x["off"] = B.NEVER
    objs = [B.build("NBString", bl, coll), B.wire("NBStringWire", pts, coll)]
    # the drop down the porch post to the battery box
    post = ST_.local(nb, (0.95, -2.34, 0.0))
    box_c = Vector((post.x, post.y - 0.05, 1.62))
    drop = [b, Vector((post.x + 0.05, b.y + 0.05, b.z - 0.05)), Vector((post.x, post.y - 0.02, 2.6)), box_c + Vector((0, 0, 0.1))]
    objs.append(B.wire("NBDropWire", drop, coll))
    return {"objs": objs, "battery_at": box_c}


def battery_box(at, coll):
    os.makedirs(GEN, exist_ok=True)
    path = os.path.join(GEN, "battery_label.png")
    from PIL import Image, ImageDraw, ImageFont
    im = Image.new("RGB", (300, 440), (14, 14, 16)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((60, 40, 240, 150), 10, outline=(235, 235, 235), width=10)
    d.rectangle((120, 22, 180, 40), fill=(235, 235, 235))
    d.rectangle((78, 58, 150, 132), fill=(90, 220, 90))
    fb = ImageFont.truetype(FONT_B, 54); fs = ImageFont.truetype(FONT_B, 40)
    d.text((150, 230), "BATTERY", fill=(240, 240, 240), font=fb, anchor="mm")
    d.text((150, 300), "4 x AA", fill=(200, 200, 200), font=fs, anchor="mm")
    d.text((150, 370), "ON", fill=(90, 220, 90), font=fs, anchor="mm")
    im.save(path)
    m, nt, bsdf = S._new_mat("BatteryLabel")
    tx = S._tex(nt, path); nt.links.new(tx.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.45
    body = S.flat("BatteryBody", (0.015, 0.015, 0.017), 0.4)
    root = bpy.data.objects.new("Battery", None); S.link(root, coll); root.location = at
    S.box("BatteryCase", (-0.065, -0.035, -0.1), (0.065, 0.035, 0.1), body, coll, bevel=0.008).parent = root
    me = bpy.data.meshes.new("BatteryLabelCard")
    me.from_pydata([(-0.055, -0.0365, -0.085), (0.055, -0.0365, -0.085), (0.055, -0.0365, 0.085), (-0.055, -0.0365, 0.085)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for li, uv in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        me.uv_layers[0].data[li].uv = uv
    me.materials.append(m)
    S.new_obj("BatteryLabel", me, coll).parent = root
    led = S.flat("BatteryLED", (0.1, 0.8, 0.1), 0.3)
    led.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = (0.2, 1.0, 0.2, 1)
    led.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 6.0
    S.box("BatteryLED", (0.035, -0.04, 0.07), (0.05, -0.034, 0.085), led, coll).parent = root
    S.box("BatteryZip", (-0.075, -0.04, 0.02), (0.075, 0.12, 0.035), S.flat("ZipTie", (0.02, 0.02, 0.02), 0.5), coll).parent = root
    return root


# ============================================================================= wire reindeer and sleigh
DEER = [  # side outline (x forward, z up), one closed loop
    (-0.72, 0.98), (-0.68, 0.88), (-0.62, 0.56), (-0.57, 0.34), (-0.6, 0.0), (-0.5, 0.0), (-0.47, 0.34), (-0.42, 0.56),
    (-0.25, 0.6), (0.25, 0.6), (0.34, 0.52), (0.36, 0.0), (0.46, 0.0), (0.47, 0.52), (0.55, 0.76), (0.66, 1.05),
    (0.78, 1.26), (0.98, 1.32), (1.03, 1.4), (0.9, 1.52), (0.82, 1.62), (0.77, 1.52), (0.63, 1.3), (0.45, 1.08),
    (0.0, 1.02), (-0.5, 1.0), (-0.72, 0.98)]
ANTLER = [[(0.82, 1.55), (0.72, 1.8), (0.62, 2.0), (0.46, 2.1)], [(0.73, 1.77), (0.86, 1.93)], [(0.65, 1.95), (0.75, 2.1)]]


def deer_lines(loc, yaw, scale=1.0, head_down=False):
    """World polylines of a wire reindeer (both sides, antlers, a few cross wires)."""
    mw = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(scale, 4)
    lines = []
    for sy in (0.14, -0.14):
        lines.append([mw @ Vector((x, sy, z)) for x, z in DEER])
        for a in ANTLER:
            lines.append([mw @ Vector((x, sy * (1.0 + 1.6 * max(0.0, z - 1.55)), z)) for x, z in a])
    for x, z in ((0.0, 1.02), (-0.5, 1.0), (0.0, 0.6), (0.66, 1.05), (0.98, 1.32)):
        lines.append([mw @ Vector((x, 0.14, z)), mw @ Vector((x, -0.14, z))])
    return lines


SLEIGH = [  # side profile, x forward
    [(-1.0, 0.12), (0.9, 0.12), (1.15, 0.25), (1.22, 0.5), (1.12, 0.66), (0.98, 0.6), (1.05, 0.45)],   # runner with curl
    [(-0.85, 0.3), (0.65, 0.3), (0.82, 0.55), (0.75, 0.82), (0.45, 0.72), (-0.35, 0.72), (-0.6, 1.25), (-0.85, 1.25), (-0.95, 0.9), (-0.85, 0.3)],
    [(-0.6, 0.12), (-0.6, 0.3)], [(0.4, 0.12), (0.4, 0.3)],
]


def sleigh_lines(loc, yaw, scale=1.0):
    mw = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(math.radians(yaw), 4, "Z") @ Matrix.Scale(scale, 4)
    out = []
    for sy in (0.48, -0.48):
        for k, ln in enumerate(SLEIGH):
            out.append((k, [mw @ Vector((x, sy, z)) for x, z in ln]))
    for x, z in ((-0.85, 1.25), (0.75, 0.82), (-0.85, 0.3), (0.65, 0.3)):
        out.append((1, [mw @ Vector((x, 0.48, z)), mw @ Vector((x, -0.48, z))]))
    return out


def frame_mat():
    return bpy.data.materials.get("WireFrame") or S.flat("WireFrame", (0.7, 0.72, 0.74), 0.35, 0.8)


def frame_curve(name, lines, coll, depth=0.006):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = depth; cu.bevel_resolution = 1
    for ln in lines:
        sp = cu.splines.new("POLY"); sp.points.add(len(ln) - 1)
        for p, q in zip(sp.points, ln):
            p.co = (*q, 1.0)
    cu.materials.append(frame_mat())
    return S.new_obj(name, cu, coll)


def figure_bulbs(lines, cols, on, race, size, spacing, sweep_axis=None):
    """Bulbs along several polylines; with race they light in order along sweep_axis (or line order)."""
    out = []
    for li, ln in enumerate(lines):
        for i, (p, d) in enumerate(B.polyline_points(ln, spacing)):
            out.append({"pos": p, "dir": d.cross(Vector((0, 0, 1))) if abs(d.z) < 0.9 else Vector((1, 0, 0)),
                        "col": cols[(li + i) % len(cols)] if isinstance(cols, list) else cols, "size": size})
    if out:
        if sweep_axis is None:
            for k, b in enumerate(out):
                b["on"] = on + race * k / len(out)
        else:
            vals = [Vector(b["pos"]).dot(Vector(sweep_axis)) for b in out]
            lo, hi = min(vals), max(vals)
            for b, v in zip(out, vals):
                b["on"] = on + race * (v - lo) / max(1e-6, hi - lo)
    return out


# ============================================================================= tree spirals, nets
def cone_profile(obj, bins=24):
    """Radius of a fir (world) against height: the 80th-percentile distance of its vertices from its axis."""
    me = obj.data
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    mw = np.array(obj.matrix_world)
    wc = co @ mw[:3, :3].T + mw[:3, 3]
    cx, cy = obj.matrix_world.translation.x, obj.matrix_world.translation.y
    r = np.hypot(wc[:, 0] - cx, wc[:, 1] - cy)
    z0, z1 = wc[:, 2].min(), wc[:, 2].max()
    zs = np.linspace(z0, z1, bins + 1)
    prof = []
    for a, b in zip(zs, zs[1:]):
        m = (wc[:, 2] >= a) & (wc[:, 2] < b)
        prof.append(((a + b) / 2, float(np.percentile(r[m], 80)) if m.sum() > 20 else 0.05))
    return (cx, cy), prof


def spiral(obj, turns, z_from=0.35, z_to=0.96, inset=0.92, n=900):
    (cx, cy), prof = cone_profile(obj)
    zs = [p[0] for p in prof]; rs = [p[1] for p in prof]
    z0, z1 = zs[0], zs[-1]
    pts = []
    for i in range(n + 1):
        u = i / n
        z = z0 + (z1 - z0) * (z_from + (z_to - z_from) * u)
        r = float(np.interp(z, zs, rs)) * inset
        a = 2 * math.pi * turns * u
        pts.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    return pts


def tree_bulbs(obj, turns, cols, on, race, size=0.042, spacing=0.14, z_from=0.04):
    pts = spiral(obj, turns, z_from)
    bl = string_bulbs(pts, spacing, cols, on, size, None, race)
    for b in bl:
        b["dir"] = (Vector(b["pos"]) - obj.matrix_world.translation).normalized()
    return bl, pts


def bush_net(c, r, cols, on, race, size=0.03, seed=0):
    rnd = random.Random(seed)
    out = []
    for la in range(0, 6):
        el = math.radians(8 + la * 15)
        n = int(16 * math.cos(el)) + 4
        for k in range(n):
            az = 2 * math.pi * (k + 0.5 * (la % 2)) / n
            d = Vector((math.cos(az) * math.cos(el) * 1.15, math.sin(az) * math.cos(el) * 0.9, math.sin(el) * 0.85))
            out.append({"pos": c + d * (r + 0.04), "dir": d.normalized(), "col": cols[rnd.randrange(len(cols))],
                        "on": on + race * la / 5, "size": size})
    return out


# ============================================================================= your yard props
def picket_fence(M, coll):
    bx = []
    runs = [(-1.3, 6.75), (8.25, 13.35)]
    y = 6.12
    z0 = ST_.LAWN_Z - 0.05
    posts = []
    for x0, x1 in runs:
        x = x0
        while x < x1 - 0.05:
            bx.append(((x, y - 0.012, z0), (x + 0.075, y + 0.012, 1.12)))
            x += 0.155
        bx += [((x0, y + 0.012, 0.42), (x1, y + 0.04, 0.5)), ((x0, y + 0.012, 0.92), (x1, y + 0.04, 1.0))]
        n = max(1, int(round((x1 - x0) / 2.0)))
        for i in range(n + 1):
            xp = x0 + (x1 - x0) * i / n
            bx.append(((xp - 0.05, y + 0.04, z0), (xp + 0.05, y + 0.14, 1.2)))
            posts.append(xp)
    o = ST_.boxes("PicketFence", bx, [M["trim"]], coll)
    return o, runs, y, posts


def mailbox(M, coll, at=(12.9, 4.72)):
    x, y = at
    z0 = ST_.WALK_Z
    parts = [S.box("MailPost", (x - 0.05, y - 0.05, z0), (x + 0.05, y + 0.05, 1.02), M["wood"], coll)]
    parts.append(S.box("MailBox", (x - 0.1, y - 0.26, 1.02), (x + 0.1, y + 0.22, 1.16), M["metal"], coll))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.1, depth=0.48, location=(x, y - 0.02, 1.16), rotation=(math.pi / 2, 0, 0), vertices=20)
    cyl = bpy.context.active_object; cyl.name = "MailBoxTop"; cyl.data.materials.append(M["metal"])
    for c in list(cyl.users_collection):
        c.objects.unlink(cyl)
    coll.objects.link(cyl); parts.append(cyl)
    parts.append(S.box("MailFlag", (x + 0.1, y + 0.02, 1.1), (x + 0.12, y + 0.06, 1.34), M["bow"], coll))
    parts.append(S.box("MailFlagTip", (x + 0.1, y - 0.06, 1.26), (x + 0.12, y + 0.06, 1.34), M["bow"], coll))
    return parts, Vector((x, y, z0))


TOTE_C = Vector((7.0, 11.42, 0.42))
TOTE_TOP = 0.42 + 0.38


def tote(coll):
    """A storage tote on the stoop (the strips sit on its lid), labelled in marker."""
    from PIL import Image, ImageDraw, ImageFont
    os.makedirs(GEN, exist_ok=True)
    path = os.path.join(GEN, "tote_label.png")
    im = Image.new("RGB", (600, 200), (232, 228, 214)); d = ImageDraw.Draw(im)
    d.text((300, 100), "XMAS LIGHTS", fill=(20, 20, 24), font=ImageFont.truetype(FONT_B, 92), anchor="mm")
    im.save(path)
    m, nt, b = S._new_mat("ToteLabel")
    tx = S._tex(nt, path); nt.links.new(tx.outputs["Color"], b.inputs["Base Color"])
    body = S.flat("ToteBody", (0.04, 0.16, 0.07), 0.45)
    lid = S.flat("ToteLid", (0.4, 0.03, 0.03), 0.4)
    c = TOTE_C
    S.box("ToteBox", (c.x - 0.31, c.y - 0.21, c.z), (c.x + 0.31, c.y + 0.21, c.z + 0.34), body, coll, bevel=0.015)
    S.box("ToteLid", (c.x - 0.33, c.y - 0.23, c.z + 0.34), (c.x + 0.33, c.y + 0.23, TOTE_TOP), lid, coll, bevel=0.01)
    me = bpy.data.meshes.new("ToteLabelCard")
    y = c.y - 0.2125
    me.from_pydata([(c.x - 0.2, y, c.z + 0.14), (c.x + 0.2, y, c.z + 0.14), (c.x + 0.2, y, c.z + 0.27), (c.x - 0.2, y, c.z + 0.27)], [], [(0, 1, 2, 3)])
    me.uv_layers.new(name="UVMap")
    for li, uv in zip(range(4), ((0, 0), (1, 0), (1, 1), (0, 1))):
        me.uv_layers[0].data[li].uv = uv
    me.materials.append(m)
    return S.new_obj("ToteLabel", me, coll)


def power_setup(M, coll, base_off):
    """Daisy-chained power strips on your front stoop, every socket full but one."""
    white = S.flat("StripWhite", (0.8, 0.8, 0.78), 0.4)
    black = S.flat("PlugBlack", (0.02, 0.02, 0.02), 0.5)
    sw = ST_.lamp_material("StripSwitch", base_off, (1.0, 0.25, 0.02), 4.0)
    out = {"strips": [], "plugs": [], "free": None}
    out["tote"] = tote(coll)
    z = TOTE_TOP
    rnd = random.Random(5)
    cords = []
    origin = Vector((6.55, 11.86, 0.75))
    for k in range(6):
        cx = TOTE_C.x - 0.155 + (k % 2) * 0.31
        cy = TOTE_C.y + 0.13 - (k // 2) * 0.13
        root = bpy.data.objects.new(f"Strip{k}", None); S.link(root, coll); root.location = (cx, cy, z)
        root.rotation_euler = (0, 0, math.radians(rnd.uniform(-4, 4)))
        S.box(f"Strip{k}Body", (-0.15, -0.03, 0), (0.15, 0.03, 0.035), white, coll, bevel=0.006).parent = root
        S.box(f"Strip{k}Sw", (0.105, -0.015, 0.035), (0.135, 0.015, 0.045), sw, coll).parent = root
        for j in range(5):
            sx = -0.12 + j * 0.05
            last = (k == 5 and j == 4)
            if last:
                out["free_local"] = (root, Vector((sx, 0, 0.04)))
                continue
            S.box(f"Strip{k}Plug{j}", (sx - 0.016, -0.02, 0.035), (sx + 0.016, 0.02, 0.07), black, coll, bevel=0.004).parent = root
        out["strips"].append(root)
    bpy.context.view_layer.update()
    out["free"] = out["free_local"][0].matrix_world @ out["free_local"][1]
    for k, root in enumerate(out["strips"]):
        for j in range(5):
            if k == 5 and j == 4:
                continue
            p = root.matrix_world @ Vector((-0.12 + j * 0.05, 0, 0.07))
            far = Vector((p.x + rnd.uniform(-2.5, 1.0), p.y - rnd.uniform(1.4, 3.5), ST_.LAWN_Z + 0.01))
            edge = Vector((p.x + rnd.uniform(-0.04, 0.04), TOTE_C.y - 0.23, z + 0.01))
            cords.append([p, p + Vector((0, -0.03, 0.04)), edge, Vector((edge.x, edge.y - 0.05, 0.43)),
                          Vector((p.x * 0.6 + far.x * 0.4, TOTE_C.y - 0.7, 0.43)), far])
        if k > 0:
            prev = out["strips"][k - 1].matrix_world @ Vector((0.15, 0, 0.02))
            cords.append([prev, root.matrix_world @ Vector((-0.15, 0, 0.02))])
    cords.append([origin, out["strips"][0].matrix_world @ Vector((-0.15, 0, 0.02))])
    cu = bpy.data.curves.new("Cords", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.0045; cu.bevel_resolution = 1
    for ln in cords:
        sp = cu.splines.new("BEZIER"); sp.bezier_points.add(len(ln) - 1)
        for bp, q in zip(sp.bezier_points, ln):
            bp.co = q; bp.handle_left_type = bp.handle_right_type = "AUTO"
    cu.materials.append(S.flat("CordGreen", (0.02, 0.07, 0.02), 0.5))
    out["cords"] = S.new_obj("Cords", cu, coll)
    S.box("Outlet", (6.48, 11.9, 0.62), (6.62, 11.97, 0.84), white, coll)
    # the last plug (in your hand until it goes in)
    plug = bpy.data.objects.new("LastPlug", None); S.link(plug, coll)
    S.box("LastPlugBody", (-0.016, -0.02, 0.0), (0.016, 0.02, 0.05), black, coll, bevel=0.004).parent = plug
    S.box("LastPlugProngA", (-0.008, -0.003, -0.018), (-0.004, 0.003, 0.0), M["brass"], coll).parent = plug
    S.box("LastPlugProngB", (0.004, -0.003, -0.018), (0.008, 0.003, 0.0), M["brass"], coll).parent = plug
    out["plug"] = plug
    return out


def mug(coll):
    root = bpy.data.objects.new("Mug", None); S.link(root, coll)
    red = S.flat("MugRed", (0.45, 0.03, 0.03), 0.3, coat=0.5)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.042, depth=0.1, location=(0, 0, 0.05), vertices=24)
    c = bpy.context.active_object; c.name = "MugBody"; c.data.materials.append(red)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.03, minor_radius=0.008, location=(0.045, 0, 0.05), rotation=(math.pi / 2, 0, 0))
    h = bpy.context.active_object; h.name = "MugHandle"; h.data.materials.append(red)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.037, depth=0.004, location=(0, 0, 0.088), vertices=24)
    cocoa = bpy.context.active_object; cocoa.name = "MugCocoa"; cocoa.data.materials.append(S.flat("Cocoa", (0.08, 0.03, 0.015), 0.2))
    for o in (c, h, cocoa):
        for cl in list(o.users_collection):
            cl.objects.unlink(o)
        coll.objects.link(o); o.parent = root
    return root


# ============================================================================= everything
def build_all(R, car_root=None):
    M, H = R["M"], R["houses"]
    coll = S.collection("Lights")
    props = S.collection("YardProps")
    base_off = f(BLACKOUT)
    B.SYNC = (f(SYNC_T[0]), f(SYNC_T[1]))
    B.reset()
    D = {}
    # --- the neighbour: his one string (lit before the film starts its sentence ends), his reindeer, his tree
    D["nb_string"] = neighbour_string(H, coll)
    D["battery"] = battery_box(D["nb_string"]["battery_at"], props)
    nb_deer = deer_lines((-6.4, 8.3, ST_.LAWN_Z), 0.0, 1.0)
    D["nb_deer_frame"] = frame_curve("NBDeerFrame", nb_deer, props)
    bl = figure_bulbs(nb_deer, B.COOL, F("reindeer", 0.32), 6, 0.026, 0.055, (1, 0, 0.3))
    for b in bl:
        b["off"] = ST_.wave_off(b["pos"].x, b["pos"].y, base_off)
    D["nb_deer"] = B.build("NBDeerBulbs", bl, coll)
    fir_nb = R["firs"]["FirNB"]
    bl, _ = tree_bulbs(fir_nb, 9, [B.RED, B.GREEN, B.BLUE, B.AMBER, B.WARM], F("tree", 0.3), 14)
    for b in bl:
        b["off"] = ST_.wave_off(b["pos"].x, b["pos"].y, base_off)
    D["nb_tree"] = B.build("NBTreeBulbs", bl, coll)

    # --- yours: the roof
    you = H["you"]
    roof_on = F("roof", 0.12)
    bl = []
    rows = 18
    for r_ in range(rows):
        v = 0.03 + 0.94 * r_ / (rows - 1)
        a, b = ST_.roof_point(you, 0.01, v), ST_.roof_point(you, 0.99, v)
        nrm = (ST_.roof_point(you, 0.5, v, 1.0) - ST_.roof_point(you, 0.5, v, 0.0)).normalized()
        cols = B.MULTI[r_ % 5:] + B.MULTI[:r_ % 5]
        bl += string_bulbs([a, b], 0.2, cols, roof_on + 4 + r_ * 1.25, 0.06, nrm, 6)
    ea, eb = [ST_.local(you, p) for p in you["anchors"]["eave"]]
    bl += string_bulbs(sag_line(ea, eb, 0.5, 0.05, 0.05), 0.16, B.MULTI, roof_on, 0.065, (0, -0.2, -1), 5)
    ga, gb = [ST_.local(you, p) for p in you["anchors"]["garage_eave"]]
    bl += string_bulbs(sag_line(ga, gb, 0.5, 0.05, 0.05), 0.16, B.MULTI, roof_on + 3, 0.065, (0, -0.2, -1), 5)
    gx0, gx1, gye, gyr, gze, gzr = you["anchors"]["garage_roof"]
    for r_ in range(9):
        v = 0.05 + 0.9 * r_ / 8
        a = ST_.local(you, (gx0 + 0.1, gye + (gyr - gye) * v, gze + (gzr - gze) * v + 0.04))
        b = ST_.local(you, (gx1 - 0.1, gye + (gyr - gye) * v, gze + (gzr - gze) * v + 0.04))
        bl += string_bulbs([a, b], 0.2, B.MULTI[(r_ + 2) % 5:] + B.MULTI[:(r_ + 2) % 5], roof_on + 8 + r_ * 1.6, 0.06, (0, -0.6, 0.8), 4)
    D["roof"] = B.build("RoofBulbs", [mine(b, base_off) for b in bl], coll)

    # --- eight reindeer and a sleigh
    herd_on = F("herd", 0.06)
    bl, frames = [], []
    spots = [(10.6, 7.3), (10.6, 8.55), (9.2, 7.3), (9.2, 8.55), (7.8, 7.3), (7.8, 8.55), (6.4, 7.3), (6.4, 8.55)]
    for k, (x, y) in enumerate(spots):
        ln = deer_lines((x, y, ST_.LAWN_Z), 0.0 + (k % 3 - 1) * 4, 0.82)
        frames += ln
        bl += figure_bulbs(ln, B.COOL, herd_on + k * 3.2, 4, 0.024, 0.055, (0, 0, 1))
    D["herd_frame"] = frame_curve("HerdFrame", frames, props)
    sl = sleigh_lines((4.1, 7.95, ST_.LAWN_Z), 0.0, 1.0)
    D["sleigh_frame"] = frame_curve("SleighFrame", [ln for _, ln in sl], props)
    sleigh_on = f(w(3, 0.62))
    for k, ln in sl:
        bl += figure_bulbs([ln], B.AMBER if k == 0 else B.RED, sleigh_on, 5, 0.03, 0.06, (1, 0, 0))
    # reins from the sleigh to the lead pair
    reins = [[Vector((4.95, 7.95 + dy, ST_.LAWN_Z + 0.75)), Vector((10.95, 7.92 + dy * 1.3, ST_.LAWN_Z + 1.0))] for dy in (-0.3, 0.3)]
    bl += figure_bulbs(reins, B.GREEN, sleigh_on + 3, 4, 0.022, 0.12, (1, 0, 0))
    D["herd"] = B.build("HerdBulbs", [mine(b, base_off) for b in bl], coll)

    # --- every tree, the shrubs, the fence, the mailbox
    t_on = F("trees", 0.12)
    bl = []
    for k, nm in enumerate(("FirYouB", "FirYouA")):
        tb, _ = tree_bulbs(R["firs"][nm], 10, B.MULTI, t_on + k * 5, 12)
        bl += tb
    for k, (o, c, r) in enumerate(R["bushes"]):
        bl += bush_net(c, r, B.MULTI, t_on + 6 + k * 2, 6, seed=k)
    D["trees"] = B.build("YourTreeBulbs", [mine(b, base_off) for b in bl], coll)
    fence, runs, fy, posts = picket_fence(M, props)
    D["fence_obj"] = fence
    f_on = F("fence", 0.05)
    bl = []
    for x0, x1 in runs:
        pts = sag_line(Vector((x0, fy - 0.03, 1.2)), Vector((x1, fy - 0.03, 1.2)), 0.5, 0.06, 0.05)
        bl += string_bulbs(pts, 0.13, [B.RED, B.WARM, B.GREEN, B.WARM], f_on + (x0 + 1.3) * 0.8, 0.045, (0, -0.4, -1), 7)
    D["fence"] = B.build("FenceBulbs", [mine(b, base_off) for b in bl], coll)
    mb, mb_at = mailbox(M, props)
    D["mailbox_obj"] = mb
    m_on = F("mailbox", 0.12)
    pts = [Vector((mb_at.x + 0.065 * math.cos(a), mb_at.y + 0.065 * math.sin(a), 0.2 + 0.8 * a / (2 * math.pi * 7)))
           for a in np.linspace(0, 2 * math.pi * 7, 300)]
    bl = string_bulbs(pts, 0.07, [B.RED, B.WARM], m_on, 0.03, None, 6)
    for b in bl:
        b["dir"] = (Vector(b["pos"]) - Vector((mb_at.x, mb_at.y, b["pos"].z))).normalized()
    loop = [Vector((mb_at.x + 0.125 * math.cos(a), mb_at.y + yy, 1.12 + 0.13 * math.sin(a))) for yy in (-0.26, 0.2) for a in np.linspace(-0.9, math.pi + 0.9, 20)]
    bl += figure_bulbs([loop[:20], loop[20:]], [B.RED, B.GREEN], m_on + 6, 4, 0.03, 0.05)
    D["mailbox"] = B.build("MailboxBulbs", [mine(b, base_off) for b in bl], coll)

    # --- the snowman: three wire globes, 6.2 m to the top of the hat
    sm_on = F("snowman", 0.06)
    sm_c = Vector((0.4, 9.3, 0.0))
    balls = [(1.4, ST_.LAWN_Z + 1.3), (1.0, None), (0.7, None)]
    zc, prev_r, lines = 0.0, 0.0, []
    centres = []
    for i, (r, z) in enumerate(balls):
        zc = z if z is not None else zc + prev_r * 0.86 + r * 0.86
        prev_r = r
        c = Vector((sm_c.x, sm_c.y, zc)); centres.append((c, r))
        for k in range(6):
            a = math.pi * k / 6
            lines.append([c + Vector((math.cos(a) * math.sin(t) * r, math.sin(a) * math.sin(t) * r, math.cos(t) * r))
                          for t in np.linspace(0, 2 * math.pi, 64)])
        for la in (-0.8, 0.0, 0.8):
            rr = r * math.cos(la)
            lines.append([c + Vector((math.cos(t) * rr, math.sin(t) * rr, math.sin(la) * r)) for t in np.linspace(0, 2 * math.pi, 48)])
    top = centres[2][0].z + centres[2][1]
    bl = figure_bulbs(lines, B.COOL, sm_on + 2, 30, 0.05, 0.11, (0, 0, 1))
    hc, hr = centres[2]
    feat = []
    for ex in (-0.22, 0.22):                                        # eyes
        p = hc + Vector((ex, -hr * 0.93, 0.18))
        feat += [{"pos": p + Vector((dx, 0, dz)), "dir": (0, -1, 0), "col": B.BLUE, "size": 0.05}
                 for dx, dz in ((0, 0), (0.05, 0), (-0.05, 0), (0, 0.05), (0, -0.05))]
    for i in range(9):                                              # carrot
        feat.append({"pos": hc + Vector((0, -hr - 0.06 * i, -0.02)), "dir": (0, -1, 0), "col": B.AMBER, "size": 0.05 - 0.003 * i})
    mc, mr = centres[1]
    for bz in (0.45, 0.1, -0.25):                                   # buttons
        feat.append({"pos": mc + Vector((0, -math.sqrt(max(0.0, mr * mr - bz * bz)) - 0.02, bz)), "dir": (0, -1, 0), "col": B.RED, "size": 0.08})
    for i, t in enumerate(np.linspace(0, 2 * math.pi, 46)):        # scarf
        rr = hr * 0.95
        feat.append({"pos": hc + Vector((math.cos(t) * rr, math.sin(t) * rr, -hr * 0.7)), "dir": (math.cos(t), math.sin(t), 0),
                     "col": B.RED if i % 2 else B.GREEN, "size": 0.05})
    hat = []
    hz = hc.z + hr * 0.82
    for k, (rr, zz) in enumerate(((0.75, hz), (0.48, hz + 0.05), (0.48, hz + 0.32), (0.48, hz + 0.6))):
        hat.append([Vector((hc.x + math.cos(t) * rr, hc.y + math.sin(t) * rr, zz)) for t in np.linspace(0, 2 * math.pi, 40)])
    for t in np.linspace(0, 2 * math.pi, 9)[:-1]:
        hat.append([Vector((hc.x + math.cos(t) * 0.48, hc.y + math.sin(t) * 0.48, hz + 0.05)),
                    Vector((hc.x + math.cos(t) * 0.48, hc.y + math.sin(t) * 0.48, hz + 0.6))])
    for side in (1, -1):                                            # stick arms
        a0 = mc + Vector((side * mr * 0.95, 0, 0.25))
        hat.append([a0, a0 + Vector((side * 1.1, 0, 0.7)), a0 + Vector((side * 1.45, 0, 1.25))])
        hat.append([a0 + Vector((side * 1.1, 0, 0.7)), a0 + Vector((side * 1.45, 0, 0.75))])
    hb = figure_bulbs(hat[:8], B.RED, sm_on + 34, 5, 0.05, 0.1, (0, 0, 1))
    hb += figure_bulbs(hat[8:], B.AMBER, sm_on + 20, 6, 0.045, 0.1)
    for b in feat:
        b["on"] = sm_on + 30
    D["snowman_frame"] = frame_curve("SnowmanFrame", lines + hat, props, 0.008)
    D["snowman"] = B.build("SnowmanBulbs", [mine(b, base_off) for b in bl + hb + feat], coll)
    D["snowman_top"] = top + 0.6

    # --- arches over the driveway: one, then ten more
    bl, arch_lines = [], []
    a_cols = [B.RED, B.GREEN, B.BLUE, B.AMBER, B.WARM]
    x0, x1, hgt = DRIVE_X0, DRIVE_X1, 3.3
    first = F("arch", 0.2)
    more = f(w(7, 0.62))
    for k in range(11):
        y = 6.3 + 0.58 * k
        ln = [Vector(((x0 + x1) / 2 + math.cos(t) * (x1 - x0) / 2, y, ST_.WALK_Z + math.sin(t) * hgt)) for t in np.linspace(0, math.pi, 40)]
        arch_lines.append(ln)
        on = first if k == 0 else more + (k - 1) * 2.2
        ab = figure_bulbs([ln], a_cols[k % 5], on, 4, 0.05, 0.12)
        if k == 0:
            n_first = len(ab)
        for b in ab:
            b["dir"] = (Vector(b["pos"]) - Vector(((x0 + x1) / 2, y, ST_.WALK_Z))).normalized()
        bl += ab
    D["arch_frame1"] = frame_curve("ArchFrame1", arch_lines[:1], props, 0.012)
    D["arch_frames"] = frame_curve("ArchFrames", arch_lines[1:], props, 0.012)
    n1 = n_first
    D["arch1"] = B.build("ArchBulbs1", [mine(b, base_off) for b in bl[:n1]], coll)
    D["arches"] = B.build("ArchBulbs", [mine(b, base_off) for b in bl[n1:]], coll)
    D["arch_y"] = [6.3 + 0.58 * k for k in range(11)]

    # --- the car
    if car_root is not None:
        D["car"] = B.build("CarBulbs", [mine(b, base_off) for b in car_bulbs(car_root, F("car", 0.2))], coll)

    # --- the plug and the strips
    D["power"] = power_setup(M, props, base_off)
    D["mug"] = mug(props)
    return D


DRIVE_X0, DRIVE_X1 = 13.85, 18.15


def car_bulbs(car_root, on):
    import car as CAR
    bpy.context.view_layer.update()
    mw = car_root.matrix_world
    lines = []
    for sy in (1, -1):
        xs = np.linspace(-2.25, 2.25, 40)
        lines.append([Vector((x, sy * (CAR.half_w(x) + 0.012), CAR.top(x) + 0.01)) for x in xs])        # shoulder
        xs = np.linspace(-1.95, 1.95, 30)
        lines.append([Vector((x, sy * (CAR.half_w(x) + 0.01), 0.3)) for x in xs])                         # rocker
        xs = np.linspace(1.0, -1.6, 30)
        lines.append([Vector((x, sy * (CAR.half_w(x) - 0.045) * 0.8, CAR.cab_top(x) + 0.005)) for x in xs])  # greenhouse
        for ax in (CAR.AXLE, -CAR.AXLE):                                                                 # wheel arches
            lines.append([Vector((ax + 0.44 * math.cos(t), sy * (CAR.half_w(ax) + 0.015), CAR.WHEEL_R + 0.44 * math.sin(t)))
                          for t in np.linspace(0.15, math.pi - 0.15, 14)])
    for xe in (2.3, -2.3):
        lines.append([Vector((xe, y, CAR.top(xe) - 0.02)) for y in np.linspace(-0.75, 0.75, 14)])
    lines.append([Vector((-0.2, y, CAR.cab_top(-0.2) + 0.012)) for y in np.linspace(-0.6, 0.6, 10)])
    world = [[mw @ p for p in ln] for ln in lines]
    bl = figure_bulbs(world, B.MULTI, on, 12, 0.036, 0.1, None)
    return bl
