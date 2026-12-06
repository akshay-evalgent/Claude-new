"""Everything you add to the house, in story order: boards over the windows, the rope to the mailbox
and the groceries, the tunnel to the car, the foil (a wipe in the house's own materials, keyed in
scene.py), spikes, floodlights, sirens, the bar across the front door, the drone that goes up the
chimney, and the neighbours' sign. Pop-in parts are Geometry Nodes instances carrying the frame they
appear on (geo.popin_object)."""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix, Euler

import sets as S
import geo as G
from geo import V
import house as HS
import street as ST

CAR_AT, CAR_YAW = V(9.05, -9.3, 0.0), 90.0          # backed into the driveway, nose to the street
TUNNEL = [V(2.2, -12.05, 0.0), V(5.6, -11.65, 0.0), V(7.75, -9.55, 0.0)]
TUN_R, TUN_WALL = 0.72, 1.45                          # arch radius, height of the straight sides


def materials(M):
    M["lumber"] = S.pbr("Lumber", "fine_grained_wood", 0.5, (1.05, 0.88, 0.68))
    M["rope"] = G.paint("Rope", (0.62, 0.52, 0.36), 0.8, 0.3)
    M["tarp"] = tarp_material()
    M["hoop"] = S.flat("HoopSteel", (0.3, 0.31, 0.33), 0.35, 1.0)
    M["spike"] = S.flat("SpikeSteel", (0.55, 0.56, 0.58), 0.22, 1.0)
    M["beacon"] = beacon_material()
    M["beacon_base"] = S.flat("BeaconBase", (0.04, 0.04, 0.045), 0.4)
    M["lens"] = G.emit_mat("FloodLens", (1.0, 0.97, 0.9), 0.0, base=(0.9, 0.9, 0.88))
    M["paper"] = G.paint("PaperBag", (0.55, 0.4, 0.24), 0.75, 0.2)
    M["drone"] = S.flat("DroneBody", (0.07, 0.07, 0.075), 0.35, 0.1, 0.4)
    M["drone_grey"] = S.flat("DroneGrey", (0.35, 0.36, 0.38), 0.4, 0.6)
    M["prop"] = prop_material()
    M["led_g"] = G.emit_mat("LedGreen", (0.1, 1.0, 0.2), 6.0)
    M["led_r"] = G.emit_mat("LedRed", (1.0, 0.06, 0.03), 6.0)
    M["camlens"] = S.flat("CamLens", (0.01, 0.01, 0.015), 0.05, 0.0, 1.0)
    M["soot"] = soot_material()
    M["jar_glass"] = jar_glass()
    M["pickle"] = G.paint("Pickle", (0.18, 0.26, 0.06), 0.5, 0.4)
    M["lid"] = S.flat("JarLid", (0.75, 0.62, 0.2), 0.3, 1.0)
    M["ketchup"] = S.flat("Ketchup", (0.5, 0.02, 0.01), 0.25, 0.0, 0.5)
    M["bread"] = G.paint("Bread", (0.62, 0.38, 0.14), 0.7, 0.3)
    M["lettuce"] = G.paint("Lettuce", (0.25, 0.5, 0.1), 0.6, 0.3)
    M["envelope"] = S.flat("Envelope", (0.92, 0.9, 0.84), 0.7)
    return M


def tarp_material():
    m, nt, b = S._new_mat("Tarp")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    n = S._noise(nt, tc.outputs["Object"], 3.0, 3.0, 0.6)
    nt.links.new(S._mix(nt, S._math(nt, "MULTIPLY", n, 0.35), (0.04, 0.2, 0.55), (0.02, 0.1, 0.3)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Coat Weight"].default_value = 0.3
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    w = nt.nodes.new("ShaderNodeTexWave"); w.inputs["Scale"].default_value = 18.0; w.inputs["Distortion"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], w.inputs["Vector"])
    nt.links.new(w.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def beacon_material():
    m, nt, b = S._new_mat("BeaconDome")
    b.inputs["Base Color"].default_value = (1.0, 0.05, 0.02, 1)
    b.inputs["Roughness"].default_value = 0.08
    b.inputs["Transmission Weight"].default_value = 0.7
    b.inputs["Emission Color"].default_value = (1.0, 0.06, 0.02, 1)
    b.inputs["Emission Strength"].default_value = 0.0
    return m


def prop_material():
    """A spinning propeller seen as a faint disc."""
    m, nt, b = S._new_mat("PropBlur")
    b.inputs["Base Color"].default_value = (0.05, 0.05, 0.05, 1)
    b.inputs["Alpha"].default_value = 0.22
    return m


def soot_material():
    m = bpy.data.materials.new("Soot"); m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.bl_idname != "ShaderNodeOutputMaterial":
            nt.nodes.remove(n)
    vol = nt.nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.08, 0.075, 0.07, 1)
    vol.inputs["Density"].default_value = 0.0
    # a soft ball of noisy smoke: density falls to zero at the sphere's edge, broken up by noise
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], ln.inputs[0])
    fall = nt.nodes.new("ShaderNodeMapRange")
    fall.inputs["From Min"].default_value = 0.25; fall.inputs["From Max"].default_value = 1.0
    fall.inputs["To Min"].default_value = 1.0; fall.inputs["To Max"].default_value = 0.0
    nt.links.new(ln.outputs["Value"], fall.inputs["Value"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 5.0; nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    nr = nt.nodes.new("ShaderNodeMapRange")
    nr.inputs["From Min"].default_value = 0.42; nr.inputs["From Max"].default_value = 0.68
    nt.links.new(nz.outputs["Fac"], nr.inputs["Value"])
    m1 = nt.nodes.new("ShaderNodeMath"); m1.operation = "MULTIPLY"
    nt.links.new(fall.outputs["Result"], m1.inputs[0]); nt.links.new(nr.outputs["Result"], m1.inputs[1])
    k = nt.nodes.new("ShaderNodeMath"); k.operation = "MULTIPLY"; k.name = "SootK"
    k.inputs[1].default_value = 0.0
    nt.links.new(m1.outputs[0], k.inputs[0])
    nt.links.new(k.outputs[0], vol.inputs["Density"])
    nt.links.new(vol.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def jar_glass():
    m, nt, b = S._new_mat("JarGlass")
    b.inputs["Base Color"].default_value = (0.85, 0.95, 0.8, 1)
    b.inputs["Roughness"].default_value = 0.03
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.45
    return m


# ============================================================================= boards
def plank_proto(M):
    bm = bmesh.new()
    G.add_box(bm, (-0.5, -0.5, 0.0), (0.5, 0.5, 1.0), 0, 0.02)
    return G.mesh_obj("PlankProto", bm, [M["lumber"]], G.protos())


def boards(M, coll, t0, t1, seed=3):
    """Planks nailed across every window (front and back), the front ones popping on from t0 to t1:
    upstairs first, the living-room window (where you are) last. Gaps between planks let light in."""
    rnd = random.Random(seed)
    proto = plank_proto(M)
    items = []
    order = ["up1", "up2", "up3", "study", "living"]
    for wi, name in enumerate(order):
        a, zb, b, zt = HS.WIN_FRONT[name]
        n = 4 if (zt - zb) > 1.3 else 3
        ta = t0 + (t1 - t0) * wi / len(order)
        tb = t0 + (t1 - t0) * (wi + 0.85) / len(order)
        for k in range(n):
            zc = zb - 0.06 + (zt - zb + 0.12) * (k + 0.5) / n
            tilt = rnd.uniform(-5, 5)
            L = (b - a) + 0.42
            H = rnd.uniform(0.17, 0.21)
            p = V((a + b) / 2 + rnd.uniform(-0.05, 0.05), HS.YF + 0.065, zc)
            items.append((p, (L, H, 0.028), (-math.pi / 2, math.radians(tilt), 0.0), ta + (tb - ta) * k / max(1, n - 1)))
        if name == "living":                                    # and a brace across the big one
            items.append((V((a + b) / 2, HS.YF + 0.095, (zb + zt) / 2), (math.hypot(b - a, zt - zb) + 0.1, 0.18, 0.028),
                          (-math.pi / 2, math.atan2(zt - zb, b - a), 0.0), tb + 2))
    front = G.popin_object("BoardsFront", items, proto, coll)
    back = []
    for name, (a, zb, b, zt) in HS.WIN_BACK.items():
        n = 4
        for k in range(n):
            zc = zb - 0.06 + (zt - zb + 0.12) * (k + 0.5) / n
            back.append((V((a + b) / 2, HS.YB - 0.065, zc), ((b - a) + 0.42, 0.19, 0.028),
                         (math.pi / 2, math.radians(rnd.uniform(-4, 4)), 0.0), t0))
    back_o = G.popin_object("BoardsBack", back, proto, coll)
    return front, back_o, items


def door_bar(M, coll):
    """Inside the front door, later: a 2x4 across it on two brackets, and two planks nailed on."""
    a, zb, b, zt = HS.DOOR
    y = HS.YF - HS.T - 0.04
    bx = [((a - 0.25, y - 0.06, 1.05), (b + 0.25, y - 0.0, 1.14), 0),
          ((a - 0.32, y - 0.09, 0.98), (a - 0.2, y + 0.02, 1.2), 1), ((b + 0.2, y - 0.09, 0.98), (b + 0.32, y + 0.02, 1.2), 1),
          ((a - 0.2, y - 0.035, 1.85), (b + 0.2, y + 0.0, 2.02), 0), ((a - 0.2, y - 0.035, 0.62), (b + 0.2, y + 0.0, 0.78), 0)]
    return G.boxes("DoorBar", bx, [M["lumber"], M["steel"]], coll)


# ============================================================================= rope, groceries
def rope(M, coll):
    """From the porch's east column to the mailbox post, sagging a little."""
    a = V(HS.PX1 - 0.15, HS.PY + 0.15, 1.02)
    b = ST.MAILBOX + V(0, 0.0, 0.92)
    cu = bpy.data.curves.new("Rope", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.011; cu.bevel_resolution = 3; cu.use_fill_caps = True
    sp = cu.splines.new("POLY")
    pts = []
    n = 24
    for i in range(n + 1):
        u = i / n
        p = a.lerp(b, u) + V(0, 0, -0.32 * 4 * u * (1 - u))
        pts.append(p)
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p.x, p.y, p.z, 1.0)
    cu.materials.append(M["rope"])
    o = S.new_obj("Rope", cu, coll)
    # a few turns round the column and the post
    bm = bmesh.new()
    for c, r in ((a, 0.1), (b, 0.06)):
        for k in range(3):
            G.add_cyl(bm, c + V(0, 0, -0.03 + 0.025 * k), c + V(0, 0, -0.012 + 0.025 * k), r + 0.012, seg=16, mi=0)
    knots = G.mesh_obj("RopeTurns", bm, [M["rope"]], coll)
    return o, knots, pts


def paper_bag(M, coll, name, loc, yaw, items=("bread", "lettuce")):
    bm = bmesh.new()
    w, d, h = 0.3, 0.18, 0.4
    G.add_box(bm, (-w / 2, -d / 2, 0.0), (w / 2, d / 2, h), 0)
    for k in range(3):                                         # the folded top lip
        G.add_box(bm, (-w / 2 - 0.004, -d / 2 - 0.004, h - 0.05), (w / 2 + 0.004, d / 2 + 0.004, h - 0.045), 0)
    if "bread" in items:
        G.add_cyl(bm, (-0.06, 0.0, h - 0.1), (-0.12, 0.03, h + 0.22), 0.035, mi=1, seg=12)
    if "lettuce" in items:
        G.add_sphere(bm, (0.06, 0.0, h + 0.02), 0.09, 2, 14, 8, (1.0, 0.85, 0.8))
    o = G.mesh_obj(name, bm, [M["paper"], M["bread"], M["lettuce"]], coll)
    o.location = loc; o.rotation_euler = (0, 0, math.radians(yaw))
    return o


# ============================================================================= tunnel
def hoop_proto(M):
    """One tunnel rib: two posts and a half-circle arch, in the local YZ plane, plus a tarp segment of
    unit length along +X (scaled per instance)."""
    bm = bmesh.new()
    r, hw = TUN_R, TUN_WALL
    pts = [V(0, -r, 0.0), V(0, -r, hw)] + [V(0, -r * math.cos(math.pi * k / 12), hw + r * math.sin(math.pi * k / 12)) for k in range(1, 12)] + \
          [V(0, r, hw), V(0, r, 0.0)]
    for p, q in zip(pts, pts[1:]):
        G.add_cyl(bm, p, q, 0.018, seg=8, mi=0)
    return G.mesh_obj("HoopProto", bm, [M["hoop"]], G.protos())


def tarp_proto(M):
    bm = bmesh.new()
    r, hw = TUN_R + 0.02, TUN_WALL
    prof = [(-r, 0.0), (-r, hw)] + [(-r * math.cos(math.pi * k / 16), hw + r * math.sin(math.pi * k / 16)) for k in range(1, 16)] + [(r, hw), (r, 0.0)]
    a = [bm.verts.new((-0.5, y, z)) for y, z in prof]
    b = [bm.verts.new((0.5, y, z)) for y, z in prof]
    for i in range(len(prof) - 1):
        f = bm.faces.new((a[i], a[i + 1], b[i + 1], b[i])); f.smooth = True
    o = G.mesh_obj("TarpProto", bm, [M["tarp"]], G.protos())
    o.modifiers.new("t", "SOLIDIFY").thickness = 0.004
    return o


def tunnel(M, coll, t0, t1):
    """Ribs every ~0.75 m along TUNNEL with tarp between them, popping on from the porch to the car."""
    hp, tp = hoop_proto(M), tarp_proto(M)
    ribs, tarps = [], []
    total = sum((b - a).length for a, b in zip(TUNNEL, TUNNEL[1:]))
    acc = 0.0
    for a, b in zip(TUNNEL, TUNNEL[1:]):
        L = (b - a).length
        d = (b - a).normalized()
        yaw = math.atan2(d.y, d.x)
        n = max(1, int(round(L / 0.75)))
        for k in range(n + 1):
            if k == 0 and acc > 0:
                continue
            s_ = L * k / n
            p = a + d * s_
            t = t0 + (t1 - t0) * (acc + s_) / total
            ribs.append((p, (1, 1, 1), (0, 0, yaw), t))
            if k < n:
                c = a + d * (s_ + L / n / 2)
                tarps.append((c, (L / n + 0.03, 1, 1), (0, 0, yaw), t + 1))
        acc += L
    o1 = G.popin_object("TunnelRibs", ribs, hp, coll)
    o2 = G.popin_object("TunnelTarp", tarps, tp, coll)
    return o1, o2


# ============================================================================= spikes
def spike_proto(M):
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, 0.03), 0.034, 0.03, seg=12, mi=0)
    G.add_cyl(bm, (0, 0, 0.03), (0, 0, 0.3), 0.024, 0.0005, seg=12, mi=0)
    return G.mesh_obj("SpikeProto", bm, [M["spike"]], G.protos())


def spike_runs(H):
    sh = H
    zf = sh["eave_z"]
    gy = sh["gutter_y"]
    gar = sh["garage"]["ridge"]
    pe = sh["porch"]["edge"]
    runs = [  # (a, b, tilt toward (unit vector or None), step)
        (V(HS.HX0 - 0.42, gy + 0.05, zf - 0.08), V(HS.HX1 + 0.42, gy + 0.05, zf - 0.08), V(0, 0.7, 0.7), 0.22),
        (V(HS.HX0 - 0.42, HS.YC, HS.RIDGE + 0.03), V(HS.HX1 + 0.42, HS.YC, HS.RIDGE + 0.03), None, 0.25),
        (pe[0] + V(0, 0, 0.02), pe[1] + V(0, 0, 0.02), V(0, 0.6, 0.8), 0.2),
        (gar[0] + V(0, 0, 0.03), gar[1] + V(0, 0, 0.03), None, 0.25),
    ]
    # the tunnel's crown
    for a, b in zip(TUNNEL, TUNNEL[1:]):
        runs.append((a + V(0, 0, TUN_WALL + TUN_R + 0.03), b + V(0, 0, TUN_WALL + TUN_R + 0.03), None, 0.3))
    return runs


def spikes(M, coll, H, t0, t1):
    proto = spike_proto(M)
    items = []
    runs = spike_runs(H)
    total = sum((b - a).length for a, b, _, _ in runs)
    acc = 0.0
    rnd = random.Random(9)
    for a, b, tilt, step in runs:
        L = (b - a).length
        n = max(1, int(L / step))
        for k in range(n + 1):
            p = a.lerp(b, k / n)
            if tilt is None:
                rot = (rnd.uniform(-0.05, 0.05), rnd.uniform(-0.05, 0.05), 0.0)
            else:
                q = Vector(tilt).normalized().to_track_quat("Z", "X").to_euler()
                rot = (q.x, q.y, q.z)
            t = t0 + (t1 - t0) * min(1.0, (acc + L * k / n) / total * 1.0)
            items.append((p, (1, 1, rnd.uniform(0.9, 1.15)), rot, t))
        acc += L
    return G.popin_object("Spikes", items, proto, coll)


# ============================================================================= floodlights, sirens
FLOODS = [  # (position, aim point, kind): kind "wall" mounted under the eaves, "stand" = a tripod on the lawn
    (V(-5.75, HS.YF + 0.02, 5.45), V(-7.0, 2.0, 0.0), "wall"),
    (V(5.75, HS.YF + 0.02, 5.45), V(9.0, 2.0, 0.0), "wall"),
    (V(0.9, HS.YF + 0.02, 5.45), V(0.0, 4.0, 0.0), "wall"),
    (V(9.0, HS.GY1 + 0.02, 4.1), V(9.0, 2.0, 0.0), "wall"),
    (V(-4.2, -7.6, 0.0), V(-4.0, 8.0, 3.0), "stand"),
    (V(4.6, -7.3, 0.0), V(4.0, 8.0, 3.0), "stand"),
]


def floodlights(M, coll):
    """Each: the model (wall-mounted or on a tripod), a glowing lens disc and a strong spot light, all
    switched on by scene.py. Returns [(root, lens objects, spot light)]."""
    out = []
    for i, (p, aim, kind) in enumerate(FLOODS):
        d = (aim - p); d.z = 0; d.normalize()
        yaw = math.degrees(math.atan2(d.y, d.x)) + 90.0          # the models face -Y
        if kind == "wall":
            root = G.model_parts("flood_lights", ["flood_lights_wall_"], coll, p + V(0, 0, -0.1), yaw, 1.6)
            heads = [p + V(0, 0, -0.05) + d * 0.3]
        else:
            root = G.model_parts("flood_lights", ["flood_lights_standing_double_a_"], coll, p, yaw, 1.0)
            side = V(-d.y, d.x, 0)
            heads = [p + V(0, 0, 1.57) + side * 0.2 + d * 0.06, p + V(0, 0, 1.57) - side * 0.2 + d * 0.06]
        lenses, lamps = [], []
        for k, hd in enumerate(heads):
            look = (aim - hd).normalized()
            bm = bmesh.new()
            res = bmesh.ops.create_circle(bm, cap_ends=True, segments=20, radius=0.095 if kind == "stand" else 0.12)
            o = G.mesh_obj("FloodLens%d_%d" % (i, k), bm, [M["lens"]], coll)
            o.location = hd + look * 0.02
            o.rotation_euler = look.to_track_quat("Z", "Y").to_euler()
            lenses.append(o)
            ld = bpy.data.lights.new("Flood%d_%d" % (i, k), "SPOT"); ld.energy = 0.0
            ld.spot_size = math.radians(75); ld.spot_blend = 0.35; ld.shadow_soft_size = 0.12; ld.color = (1.0, 0.96, 0.88)
            lo = bpy.data.objects.new(ld.name, ld); S.link(lo, coll)
            lo.location = hd + look * 0.05
            lo.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
            lamps.append(lo)
        out.append((root, lenses, lamps))
    return out


BEACONS = [V(-3.2, HS.YC, HS.RIDGE + 0.08), V(0.0, HS.YC, HS.RIDGE + 0.08), V(3.2, HS.YC, HS.RIDGE + 0.08),
           V(0.2, HS.PY - 0.1, 3.08), V(9.0, -17.3, HS.GZ + 1.62)]


def beacons(M, coll):
    """Rotating red beacons: a dome over a pair of back-to-back spots on a spinning empty."""
    out = []
    for i, p in enumerate(BEACONS):
        bm = bmesh.new()
        G.add_cyl(bm, p, p + V(0, 0, 0.06), 0.11, 0.1, seg=20, mi=0)
        base = G.mesh_obj("BeaconBase%d" % i, bm, [M["beacon_base"]], coll)
        bm = bmesh.new()
        G.add_cyl(bm, p + V(0, 0, 0.06), p + V(0, 0, 0.2), 0.085, 0.085, seg=24, mi=0)
        G.add_sphere(bm, p + V(0, 0, 0.2), 0.085, 0, 24, 8, (1, 1, 0.7))
        dome = G.mesh_obj("BeaconDome%d" % i, bm, [M["beacon"]], coll)
        spin = bpy.data.objects.new("BeaconSpin%d" % i, None); S.link(spin, coll); spin.location = p + V(0, 0, 0.15)
        lamps = []
        for k, ang in enumerate((0, 180)):
            ld = bpy.data.lights.new("Beacon%d_%d" % (i, k), "SPOT"); ld.energy = 0.0
            ld.spot_size = math.radians(38); ld.spot_blend = 0.4; ld.shadow_soft_size = 0.02; ld.color = (1.0, 0.08, 0.03)
            lo = bpy.data.objects.new(ld.name, ld); S.link(lo, coll); lo.parent = spin
            a = math.radians(ang)
            lo.location = (0.03 * math.cos(a), 0.03 * math.sin(a), 0)
            lo.rotation_euler = Vector((math.cos(a), math.sin(a), -0.18)).to_track_quat("-Z", "Y").to_euler()
            lamps.append(lo)
        out.append({"base": base, "dome": dome, "spin": spin, "lamps": lamps})
    return out


# ============================================================================= drone
def drone(M, coll):
    """A small quadcopter, nose along local +X: returns (root, parts, camera mount empty)."""
    root = bpy.data.objects.new("Drone", None); S.link(root, coll)
    bm = bmesh.new()
    G.add_box(bm, (-0.11, -0.065, -0.03), (0.12, 0.065, 0.035), 0, 0.012)
    G.add_box(bm, (-0.08, -0.05, 0.035), (0.08, 0.05, 0.05), 1, 0.008)
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        tip = V(0.17 * sx, 0.17 * sy, 0.02)
        G.add_cyl(bm, V(0.06 * sx, 0.04 * sy, 0.01), tip, 0.012, 0.009, seg=8, mi=0)
        G.add_cyl(bm, tip + V(0, 0, -0.02), tip + V(0, 0, 0.035), 0.022, seg=14, mi=1)
        G.add_cyl(bm, tip + V(0, 0, -0.08), tip + V(0, 0, -0.02), 0.006, seg=6, mi=0)     # landing legs
    # gimbal and camera under the nose
    G.add_box(bm, (0.1, -0.015, -0.05), (0.12, 0.015, -0.03), 1)
    G.add_sphere(bm, (0.125, 0.0, -0.06), 0.025, 1, 16, 8)
    G.add_cyl(bm, (0.14, 0, -0.06), (0.152, 0, -0.06), 0.012, seg=14, mi=2)
    body = G.mesh_obj("DroneBody", bm, [M["drone"], M["drone_grey"], M["camlens"]], coll)
    body.parent = root
    bm = bmesh.new()
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        c = V(0.17 * sx, 0.17 * sy, 0.058)
        bmesh.ops.create_circle(bm, cap_ends=True, segments=28, radius=0.11, matrix=Matrix.Translation(c))
    props = G.mesh_obj("DroneProps", bm, [M["prop"]], coll); props.parent = root
    bm = bmesh.new()
    G.add_sphere(bm, (-0.115, 0.04, 0.0), 0.007, 0, 8, 4)
    G.add_sphere(bm, (-0.115, -0.04, 0.0), 0.007, 1, 8, 4)
    leds = G.mesh_obj("DroneLeds", bm, [M["led_g"], M["led_r"]], coll); leds.parent = root
    eye = bpy.data.objects.new("DroneEye", None); S.link(eye, coll); eye.parent = root; eye.location = (0.155, 0, -0.06)
    return root, [body, props, leds], eye


def soot_puff(M, coll, at, n=7, seed=4):
    rnd = random.Random(seed)
    out = []
    for i in range(n):
        bm = bmesh.new()
        G.add_sphere(bm, (0, 0, 0), 1.0, 0, 12, 6)
        o = G.mesh_obj("Soot%d" % i, bm, [M["soot"]], coll)
        o.location = at + V(rnd.uniform(-0.1, 0.1), rnd.uniform(-0.1, 0.1), 0.05 + 0.05 * i)
        o["drift"] = (rnd.uniform(-0.3, 0.3), rnd.uniform(-0.3, 0.3), rnd.uniform(0.5, 1.1))
        o["r"] = rnd.uniform(0.18, 0.32)
        out.append(o)
    return out


# ============================================================================= sign, props for the cast
def sign_image(path):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    W, H = 900, 600
    im = Image.new("RGB", (W, H), (205, 170, 120))
    d = ImageDraw.Draw(im)
    rnd = random.Random(2)
    for k in range(60):                                       # plywood grain
        y = rnd.uniform(0, H); d.line((0, y, W, y + rnd.uniform(-20, 20)), fill=(190, 152, 104), width=rnd.randint(1, 4))
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 190)
    txt = Image.new("L", (W, H), 0)
    dt = ImageDraw.Draw(txt)
    dt.text((W // 2 - 8, 175), "DON'T", font=f, fill=255, anchor="mm")
    dt.text((W // 2 + 10, 400), "LOOK", font=f, fill=255, anchor="mm")
    txt = txt.rotate(-3, resample=Image.BICUBIC, center=(W // 2, H // 2)).filter(ImageFilter.GaussianBlur(1.2))
    red = Image.new("RGB", (W, H), (170, 18, 14))
    im.paste(red, (0, 0), txt)
    d = ImageDraw.Draw(im)
    for k in range(5):                                        # drips
        x = rnd.randint(120, 780); y = rnd.randint(250, 300)
        d.line((x, y, x, y + rnd.randint(25, 70)), fill=(170, 18, 14), width=6)
    im.save(path)
    return path


def sign(M, coll, at, yaw):
    img = sign_image(os.path.join(os.environ["QS_SCRATCH"], "sign.png"))
    m = G.image_mat("SignPaint", img, 0.7)
    root = bpy.data.objects.new("Sign", None); S.link(root, coll)
    bm = bmesh.new()
    G.add_box(bm, (-0.62, -0.012, 0.55), (0.62, 0.012, 1.38), 0)
    for x in (-0.45, 0.45):
        G.add_box(bm, (x - 0.03, 0.012, -0.25), (x + 0.03, 0.06, 1.3), 1)
    o = G.mesh_obj("SignBoard", bm, [m, M["lumber"]], coll)
    # UVs: map the front face (-Y) onto the image
    me = o.data
    uv = me.uv_layers.new()
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x + 0.62) / 1.24, (co.z - 0.55) / 0.83)
    o.parent = root
    root.location = at; root.rotation_euler = (0, 0, math.radians(yaw))
    return root


def pickle_jar(M, coll, loc):
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, 0.17), 0.055, seg=24, mi=0)
    G.add_cyl(bm, (0, 0, 0.17), (0, 0, 0.2), 0.05, seg=24, mi=1)
    rnd = random.Random(5)
    for k in range(5):
        a = 2 * math.pi * k / 5
        c = V(0.025 * math.cos(a), 0.025 * math.sin(a), 0.02)
        G.add_cyl(bm, c, c + V(rnd.uniform(-0.01, 0.01), rnd.uniform(-0.01, 0.01), 0.13), 0.016, 0.013, seg=10, mi=2)
    o = G.mesh_obj("PickleJar", bm, [M["jar_glass"], M["lid"], M["pickle"]], coll, smooth=True)
    o.location = loc
    return o


def ketchup(M, coll, loc):
    bm = bmesh.new()
    G.add_cyl(bm, (0, 0, 0), (0, 0, 0.16), 0.035, 0.028, seg=16, mi=0)
    G.add_cyl(bm, (0, 0, 0.16), (0, 0, 0.19), 0.02, seg=12, mi=1)
    o = G.mesh_obj("Ketchup", bm, [M["ketchup"], M["trim"]], coll, smooth=True)
    o.location = loc
    return o


def envelope(M, coll):
    bm = bmesh.new()
    G.add_box(bm, (-0.11, -0.003, -0.07), (0.11, 0.003, 0.07), 0)
    return G.mesh_obj("Envelope", bm, [M["envelope"]], coll)


def mower(M, coll):
    """A push lawn mower: deck, wheels, engine, handle (handle grip along local +Y from the deck)."""
    bm = bmesh.new()
    G.add_box(bm, (-0.25, -0.28, 0.08), (0.25, 0.28, 0.22), 0, 0.02)
    G.add_cyl(bm, (0, 0, 0.22), (0, 0, 0.38), 0.12, 0.1, seg=16, mi=1)
    for sx in (-1, 1):
        for sy in (-1, 1):
            G.add_cyl(bm, (0.27 * sx, 0.22 * sy, 0.09), (0.3 * sx, 0.22 * sy, 0.09), 0.09, seg=16, mi=1)
    for sx in (-1, 1):
        G.add_cyl(bm, (0.2 * sx, 0.25, 0.2), (0.22 * sx, 0.85, 0.95), 0.012, seg=8, mi=2)
    G.add_cyl(bm, (-0.24, 0.86, 0.96), (0.24, 0.86, 0.96), 0.016, seg=8, mi=2)
    o = G.mesh_obj("Mower", bm, [S.flat("MowerRed", (0.5, 0.05, 0.03), 0.35, 0.3, 0.5), M["drone"], M["steel"]], coll)
    return o


def mailbag(M, coll):
    bm = bmesh.new()
    G.add_box(bm, (-0.17, -0.06, -0.15), (0.17, 0.06, 0.15), 0, 0.02)
    G.add_box(bm, (-0.17, -0.065, 0.02), (0.17, 0.06, 0.16), 0, 0.01)
    return G.mesh_obj("MailBag", bm, [S.flat("BagCanvas", (0.25, 0.2, 0.13), 0.8)], coll)


def build_all(M, H, F):
    materials(M)
    coll = S.collection("Fort")
    D = {}
    D["boards"] = boards(M, coll, F("boards", 0.05), F("boards", 0.72))
    D["door_bar"] = door_bar(M, coll)
    D["rope"] = rope(M, coll)
    D["bags"] = [paper_bag(M, coll, "Bag0", ST.MAILBOX + V(-0.28, 0.25, 0.0), 20),
                 paper_bag(M, coll, "Bag1", ST.MAILBOX + V(0.12, 0.35, 0.0), -15, ("lettuce",))]
    D["tunnel"] = tunnel(M, coll, F("tunnel", 0.04), F("tunnel", 0.75))
    D["spikes"] = spikes(M, coll, H, F("spikes", 0.0), F("spikes", 0.85))
    D["floods"] = floodlights(M, coll)
    D["beacons"] = beacons(M, coll)
    D["drone"] = drone(M, coll)
    D["soot"] = soot_puff(M, coll, H["flue_top"])
    D["sign"] = sign(M, coll, V(-3.6, -4.65, 0.0), 180.0)
    D["jar"] = pickle_jar(M, coll, V(-5.24, -19.7, HS.FL + 1.008))
    D["ketchup"] = ketchup(M, coll, V(-5.48, -19.66, HS.FL + 0.558))
    D["envelope"] = envelope(M, coll)
    D["mower"] = mower(M, coll)
    D["mailbag"] = mailbag(M, coll)
    return D
