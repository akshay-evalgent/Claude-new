"""The performance, props, callouts and cameras for "How A Man Can Train His Body To Run Like A Cheetah".

Every moving thing is keyed on every frame of the shots it appears in: the runner (poses_ch.sprint
with a parameter set per shot, moved along +X at that set's speed so the planted foot stays put), the
cheetah (cat.gallop / trot / lie, blended, moved along +X) and the cameras, which follow the recorded
paths. Callouts ride the shot's camera (so they sit still on screen) and pop in by scale; the hip
line, the stride bar and the contact rings sit in the world.
"""
import math, os, random
import bpy
from mathutils import Vector

import sets as S
import field as FD                    # ../snowshelter: glow()
import actor as A
import places as PL
import cat as C
import poses_ch as PO
from actor import ease, lerp, look_at
from timeline import FPS, SHOTS, SHOT, END, f

RUNNER_IN = ["you", "hill", "fibres", "bound", "arms", "land", "rest", "contact", "stride", "record", "twice", "hours", "chase"]
CAT_IN = ["cheetah", "cat", "twice", "thirty", "chase"]
WHITE, YELLOW, RED, GREEN, ORANGE = (1, 1, 1), (1.0, 0.78, 0.08), (1.0, 0.12, 0.08), (0.25, 1.0, 0.35), (1.0, 0.45, 0.06)
FONT = os.path.join(os.environ["QS_SCRATCH"], "..", "fonts", "OpenSans-ExtraBold.ttf")


def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def fcurves(idb):
    ad = idb.animation_data
    if not (ad and ad.action):
        return []
    act = ad.action
    if hasattr(act, "fcurves") and act.fcurves:
        return list(act.fcurves)
    return [fc for layer in getattr(act, "layers", []) for strip in layer.strips for bag in strip.channelbags for fc in bag.fcurves]


def key_value(sock, fr, v, idb=None):
    sock.default_value = v; sock.keyframe_insert("default_value", frame=fr)


def key_scale(o, fr, s, interp=None):
    o.scale = (s, s, s) if isinstance(s, (int, float)) else s
    o.keyframe_insert("scale", frame=fr)


def pop(o, a, b=None, size=1.0):
    """Scale 0 until frame a, overshoot, settle; back to 0 after b."""
    key_scale(o, 1, 0.0); key_scale(o, a, 0.0)
    key_scale(o, a + 4, 1.15 * size); key_scale(o, a + 7, size)
    if b:
        key_scale(o, b - 3, size); key_scale(o, b, 0.0)


# ============================================================================= performance
def run_shot(rig, name, place, Pfn, x0, y=0.0, slow=1.0, c0=0.0, look=lambda u: (0.0, 0.0), twist=lambda u: 0.0,
             face=lambda u: {"effort": 0.8}, yaw=90.0):
    """Run the runner through shot `name` along +X at `place` from hip x0 (place coordinates).
    Pfn(u) -> poses_ch parameter set at shot progress u. Records the hips path for the cameras and
    the frames where each foot lands."""
    R = rig["runner"]; o = PL.origin(place)
    a, b = ends(name)
    x, c = x0, c0
    path, plants = {}, []
    dt = slow / FPS
    floor = (lambda q, pl=place: PL.floor_z(pl, q))
    prev_c = c
    for fr in range(a, b + 1):
        u = (fr - a) / max(1, b - a)
        P = Pfn(u)
        hips = o + Vector((x, y, 0))
        gz = PL.floor_z(place, hips)
        loc = Vector((hips.x, hips.y, gz + PO.hip_bob(c, P)))
        R.pose(fr, loc, yaw, lambda act, c=c, P=P, u=u: PO.sprint(act, c, P, look=look(u), floor=floor, twist_look=twist(u)))
        if fr == a or (fr - a) % 6 == 0:
            R.face(fr, **face(u))
        path[fr] = loc + Vector((0, 0, R.hip))
        if fr > a and math.floor(c * 2) != math.floor(prev_c * 2):     # a foot just landed
            side = "Left" if math.floor(c * 2) % 2 == 0 else "Right"
            plants.append((fr, side, Vector((x + P["land"], y + (0.09 if side == "Left" else -0.09), 0)) + o))
        prev_c = c
        x += PO.speed(P) * dt
        c += P["rate"] * dt
    rig["path"][name] = path
    rig["plants"][name] = plants
    return path


def cat_shot(rig, name, place, plan, x0, y=0.0):
    """plan(u, t) -> (pose dict, speed m/s, gait rate strides/s)."""
    K = rig["cat"]; o = PL.origin(place)
    a, b = ends(name)
    x, ph = x0, 0.0
    path = {}
    for fr in range(a, b + 1):
        u = (fr - a) / max(1, b - a)
        t = (fr - a) / FPS
        P, v, rate = plan(u, t, ph)
        C.pose_cat(K, fr, o + Vector((x, y, 0)), 0.0, P)
        path[fr] = o + Vector((x, y, 0.6))
        x += v / FPS
        ph += rate / FPS
    rig["path"]["cat_" + name] = path
    return path


def gallop_plan(v=18.0, rate=2.6):
    return lambda u, t, ph: (C.gallop(ph), v, rate)


def perform(rig):
    want = rig["want"]
    W = rig["places"]["W"]
    rig["path"], rig["plants"] = {}, {}
    rig["callouts"] = []
    for name, t0, t1, v in SHOTS:
        PL.light_key(W, f(t0), v)
    # place grounds only in their own shots
    for place in PL.PLACES:
        want([rig["places"][place]], [n for n, t0, t1, v in SHOTS if v == place])
    want(rig["runner"].c["parts"] + [rig["runner"].arm], RUNNER_IN)
    want(rig["cat"]["parts"] + [rig["cat"]["arm"]], CAT_IN)
    glow = rig["runner"].c["glow"]
    for k in glow:
        key_value(glow[k], 1, 0.0)
    key_value(rig["cat"]["glow"], 1, 0.0)
    call = rig["callouts"].append

    # --- cheetah: full gallop across the savanna
    cat_shot(rig, "cheetah", "sav", gallop_plan(), -26.0)
    call(("cheetah", "100 km/h", (0.0, 0.3), 0.075, YELLOW, 0.3, None))

    # --- you: sprinting at the camera on the track
    run_shot(rig, "you", "track", lambda u: PO.SPRINT, -7.0, c0=0.1)

    # --- hill: sprinting uphill
    run_shot(rig, "hill", "hill", lambda u: PO.HILL, -5.0, c0=0.3, face=lambda u: {"effort": 1.0})
    call(("hill", "10 SEC", (0.0, 0.3), 0.08, WHITE, 0.4, None))

    # --- fibres: thighs and calves light up
    run_shot(rig, "fibres", "track", lambda u: PO.SPRINT, -6.0, c0=0.6)
    a, b = ends("fibres")
    key_value(glow["legs"], a, 0.0); key_value(glow["legs"], F("fibres", 0.3), 1.3); key_value(glow["legs"], b, 1.3)
    key_value(glow["legs"], b + 1, 0.0)
    call(("fibres", "FAST-TWITCH", (0.0, 0.3), 0.065, ORANGE, 0.5, None))

    # --- cat: the same fibres in the cheetah
    cat_shot(rig, "cat", "sav", gallop_plan(), -18.0)
    a, b = ends("cat")
    key_value(rig["cat"]["glow"], a, 0.0); key_value(rig["cat"]["glow"], F("cat", 0.3), 1.5)
    key_value(rig["cat"]["glow"], b, 1.5); key_value(rig["cat"]["glow"], b + 1, 0.0)

    # --- bound: leaping strides, calves flash at every landing; a spring squashes on screen
    run_shot(rig, "bound", "track", lambda u: PO.BOUND, -9.0, c0=0.3)
    a, b = ends("bound")
    key_value(glow["calf"], a, 0.0)
    for fr, side, p in rig["plants"]["bound"]:
        key_value(glow["calf"], max(a, fr - 1), 0.2); key_value(glow["calf"], fr + 1, 3.0); key_value(glow["calf"], min(b, fr + 6), 0.2)
    key_value(glow["calf"], b + 1, 0.0)
    spring = make_spring(rig)
    want([spring], ["bound"])
    key_scale(spring, a, (0.5, 0.5, 0.5))
    for fr, side, p in rig["plants"]["bound"]:
        key_scale(spring, max(a, fr - 2), (0.5, 0.5, 0.58)); key_scale(spring, fr + 1, (0.56, 0.56, 0.22)); key_scale(spring, fr + 5, (0.5, 0.5, 0.6))

    # --- arms: front on; arms glow, then the legs
    run_shot(rig, "arms", "track", lambda u: dict(PO.SPRINT, arms=1.1), -9.0, c0=0.2)
    a, b = ends("arms")
    key_value(glow["arms"], a, 0.0); key_value(glow["arms"], F("arms", 0.12), 1.8)
    key_value(glow["arms"], F("arms", 0.55), 1.8); key_value(glow["arms"], F("arms", 0.7), 0.0)
    key_value(glow["legs"], a, 0.0); key_value(glow["legs"], F("arms", 0.55), 0.0); key_value(glow["legs"], F("arms", 0.7), 1.8)
    key_value(glow["legs"], b, 1.8); key_value(glow["legs"], b + 1, 0.0); key_value(glow["arms"], b + 1, 0.0)

    # --- land: reaching out in front (brakes), then landing under the hips
    run_shot(rig, "land", "track", lambda u: PO.mix(PO.OVER, PO.UNDER, ease((u - 0.42) / 0.14)), -11.0, c0=0.1)
    bars = hip_bars(rig, "land")
    call(("land", "BRAKES", (0.0, 0.3), 0.07, RED, 0.12, 0.44))
    call(("land", "UNDER HIPS", (0.0, 0.3), 0.065, GREEN, 0.58, None))

    # --- rest: on the bench beside the track
    R = rig["runner"]; o = PL.origin("track")
    bench = rig["bench"]
    a, b = ends("rest")
    for fr in range(a, b + 1, 2):
        t = (fr - a) / FPS
        R.pose(fr, o + Vector((0.0, 7.0, 0.47)), 0.0, lambda act, t=t: PO.sit_rest(act, t), seated=True)
        if (fr - a) % 6 == 0:
            R.face(fr, puff=0.7 * (1 - 0.5 * (fr - a) / (b - a)))
    want([bench], ["rest"])
    call(("rest", "48 HRS", (0.0, 0.32), 0.08, WHITE, 0.08, None))
    call(("rest", "+ SPEED", (0.0, -0.3), 0.065, GREEN, 0.6, None))

    # --- contact: slow motion, low on the foot; rings flash at each landing
    run_shot(rig, "contact", "track", lambda u: PO.SPRINT, -1.0, c0=0.36, slow=0.15)
    rings = []
    for k, (fr, side, p) in enumerate(rig["plants"]["contact"]):
        rg = contact_ring(rig, f"Ring{k}", p)
        a_, b_ = fr, fr + 14
        key_scale(rg, 1, 0.0); key_scale(rg, a_ - 1, 0.0); key_scale(rg, a_ + 3, 1.0); key_scale(rg, b_, 1.8); key_scale(rg, b_ + 1, 0.0)
        rings.append(rg)
    want(rings, ["contact"])
    first = rig["plants"]["contact"][0][0] if rig["plants"]["contact"] else F("contact", 0.2)
    a, b = ends("contact")
    call(("contact", "0.09 s", (0.0, 0.3), 0.08, YELLOW, (first - a) / (b - a), None))

    # --- stride: wide; a bar measures one step
    run_shot(rig, "stride", "track", lambda u: PO.STRIDE, -9.0, c0=0.42)
    stride_bar(rig, call)

    # --- record: the speed readout counts up
    run_shot(rig, "record", "track", lambda u: PO.SPRINT, -13.0, c0=0.0)
    for k, (txt, u0, u1, col) in enumerate((("10 km/h", 0.15, 0.27, WHITE), ("20 km/h", 0.27, 0.39, WHITE),
                                            ("30 km/h", 0.39, 0.51, WHITE), ("40 km/h", 0.51, 0.6, WHITE), ("44 km/h", 0.6, None, YELLOW))):
        call(("record", txt, (0.0, 0.3), 0.08, col, u0, u1, k < 4))

    # --- twice: the cheetah blows past him in the next lane
    run_shot(rig, "twice", "track", lambda u: PO.SPRINT, -3.0, c0=0.5)
    cat_shot(rig, "twice", "track", gallop_plan(12.0, 2.0), -10.0, y=1.4)
    call(("twice", "2X", (0.0, 0.3), 0.1, YELLOW, 0.45, None))

    # --- thirty: the cheetah slows, then flops down panting
    def thirty(u, t, ph):
        if t < 1.1:
            return C.gallop(ph), 18.0, 2.6
        if t < 2.0:
            k = ease((t - 1.1) / 0.9)
            return C.blend(C.gallop(ph, 1 - 0.6 * k), C.trot(ph), k), 18.0 * (1 - k) + 1.2 * k, 2.6 * (1 - k) + 1.2 * k
        if t < 2.6:
            k = ease((t - 2.0) / 0.6)
            return C.blend(C.trot(ph), C.lie(t), k), 1.2 * (1 - k), 1.2
        return C.lie(t), 0.0, 1.0
    cat_shot(rig, "thirty", "sav", thirty, -24.0)
    call(("thirty", "30 SEC", (0.0, 0.3), 0.085, WHITE, 0.25, None))

    # --- hours: an easy jog into the sunset
    run_shot(rig, "hours", "dusk", lambda u: PO.JOG, -3.0, c0=0.2, face=lambda u: {"calm": 0.6})
    call(("hours", "HOURS", (0.0, 0.32), 0.08, ORANGE, 0.35, None))

    # --- chase: the cheetah closes in, gives up after its burst; he keeps going
    def chase_P(u):
        t = u * (SHOT["chase"][1] - SHOT["chase"][0])
        return PO.mix(PO.SPRINT, PO.JOG, ease((t - 2.4) / 1.2))
    run_shot(rig, "chase", "dusk", chase_P, -4.0, c0=0.0,
             twist=lambda u: 75.0 * ease((u - 0.5) / 0.12) * (1 - ease((u - 0.8) / 0.12)),
             look=lambda u: (0.0, 0.0),
             face=lambda u: {"panic": 0.9} if u < 0.5 else {"effort": 0.5})

    def chase(u, t, ph):
        if t < 1.9:
            return C.gallop(ph), 13.0, 2.0
        if t < 2.8:
            k = ease((t - 1.9) / 0.9)
            return C.blend(C.gallop(ph, 1 - 0.6 * k), C.trot(ph), k), 13.0 * (1 - k) + 1.0 * k, 2.0 * (1 - k) + 1.2 * k
        if t < 3.4:
            k = ease((t - 2.8) / 0.6)
            return C.blend(C.trot(ph), C.lie(t), k), 1.0 * (1 - k), 1.2
        return C.lie(t), 0.0, 1.0
    cat_shot(rig, "chase", "dusk", chase, -26.0, y=0.6)
    call(("chase", "30 SEC", (0.0, 0.3), 0.085, YELLOW, 0.66, None))


# ============================================================================= props
def make_spring(rig):
    """A glowing coil spring (bevelled helix), ridden on the bound camera in cameras()."""
    cu = bpy.data.curves.new("Spring", "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY")
    n, turns, r, h = 160, 7, 0.06, 0.32
    sp.points.add(n - 1)
    for i in range(n):
        a = 2 * math.pi * turns * i / (n - 1)
        sp.points[i].co = (r * math.cos(a), r * math.sin(a), h * i / (n - 1) - h / 2, 1)
    cu.bevel_depth = 0.009; cu.bevel_resolution = 3
    o = bpy.data.objects.new("Spring", cu); S.link(o, rig["props_coll"])
    o.data.materials.append(FD.glow("SpringGlow", ORANGE, 4.0))
    _camera_only(o)
    rig["spring"] = o
    return o


def _camera_only(o):
    for attr in ("visible_shadow", "visible_diffuse", "visible_glossy", "visible_transmission", "visible_volume_scatter"):
        setattr(o, attr, False)


def hip_bars(rig, name):
    """A thin vertical line from the hips to the ground, red while he reaches out in front, green once
    his feet land under it."""
    coll = rig["props_coll"]
    out = []
    path = rig["path"][name]
    a, b = ends(name)
    mid = F(name, 0.5)
    for col, nm, show in ((RED, "HipLineRed", (a, mid)), (GREEN, "HipLineGreen", (mid + 1, b))):
        me = bpy.data.meshes.new(nm)
        w = 0.012
        verts = [(-w, -w, 0), (w, -w, 0), (w, w, 0), (-w, w, 0), (-w, -w, 1), (w, -w, 1), (w, w, 1), (-w, w, 1)]
        faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
        me.from_pydata(verts, [], faces); me.materials.append(FD.glow(nm + "M", col, 5.0))
        o = S.new_obj(nm, me, coll)
        _camera_only(o)
        for fr in range(a, b + 1):
            p = path[fr]
            o.location = (p.x, p.y - 0.32, 0.0); o.keyframe_insert("location", frame=fr)
            on = show[0] <= fr <= show[1]
            o.scale = (1, 1, p.z - 0.0) if on else (0, 0, 0); o.keyframe_insert("scale", frame=fr)
        for fc in fcurves(o):
            if fc.data_path == "scale":
                for kp in fc.keyframe_points:
                    kp.interpolation = "CONSTANT"
        out.append(o)
    rig["want"](out, [name])
    return out


def contact_ring(rig, name, p):
    bpy.ops.mesh.primitive_torus_add(major_radius=0.14, minor_radius=0.008, major_segments=48, minor_segments=8,
                                     location=(p.x + 0.05, p.y, 0.012))
    o = bpy.context.active_object; o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    rig["props_coll"].objects.link(o)
    o.data.materials.append(FD.glow(name + "M", YELLOW, 6.0))
    _camera_only(o)
    return o


def stride_bar(rig, call):
    """A white bar on the track from one footprint to the next, growing as the foot lands, with end
    ticks and a "2.5 m" label above it."""
    plants = rig["plants"]["stride"]
    a, b = ends("stride")
    pick = [k for k, (fr, side, p) in enumerate(plants) if fr > F("stride", 0.38)]
    if len(pick) < 1:
        return
    k = pick[0]
    fr1, _, p1 = plants[k - 1] if k > 0 else (a, None, plants[k][2] - Vector((2.3, 0, 0)))
    fr2, _, p2 = plants[k]
    L = p2.x - p1.x
    me = bpy.data.meshes.new("StrideBar")
    y0, y1, h = -0.42, -0.36, 0.012
    verts = [(0, y0, 0.004), (1, y0, 0.004), (1, y1, 0.004), (0, y1, 0.004), (0, y0, h), (1, y0, h), (1, y1, h), (0, y1, h)]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(verts, [], faces)
    mat = FD.glow("StrideBarM", WHITE, 3.0)
    me.materials.append(mat)
    bar = S.new_obj("StrideBar", me, rig["props_coll"])
    oy = PL.origin("track").y
    bar.location = (p1.x, oy, 0.0)
    ticks = []
    for nm, x in (("TickA", p1.x), ("TickB", p2.x)):
        t = S.box(nm, (-0.012, -0.08, 0.0), (0.012, 0.08, 0.06), mat, rig["props_coll"])
        t.location = (x, oy - 0.39, 0.0)
        ticks.append(t)
    rig["stride_bar"] = (fr2, (p1.x + p2.x) / 2)
    key_scale(bar, 1, (0, 1, 1)); key_scale(bar, fr1, (0, 1, 1)); key_scale(bar, fr2, (L, 1, 1))
    pop(ticks[0], fr1 - 1); pop(ticks[1], fr2)
    for o in [bar] + ticks:
        _camera_only(o)
    rig["want"]([bar] + ticks, ["stride"])
    txt = FD.callout("StrideLabel", "2.5 m", ((p1.x + p2.x) / 2, oy - 0.45, 0.3), 0.38, WHITE, rig["props_coll"])
    for o in txt:
        _camera_only(o)
        pop(o, fr2)
    rig["want"](txt, ["stride"])


# ============================================================================= cameras
def cam_plan(rig):
    P = rig["path"]

    def follow(key, off0, off1, tgt0, tgt1, lens=32, lens1=None, ease_u=True):
        """Camera at path point + offset, aimed at path point + target offset; offsets ease over the shot."""
        def fn(u, fr):
            p = P[key][fr]
            k = ease(u) if ease_u else u
            return (p + lerp(off0, off1, k), p + lerp(tgt0, tgt1, k), lens + ((lens1 or lens) - lens) * k, 0.0)
        return fn

    def chase_cam(u, fr):
        """From behind the cheetah, looking down the path at the runner ahead; it slows to a stop as
        the cheetah gives up, so he runs on into the distance past it."""
        a, b = ends("chase")
        keys = sorted(P["cat_chase"])
        pc = P["cat_chase"][fr]
        k = ease((fr - a - 2.2 * FPS) / (1.6 * FPS))          # 0 while chasing, 1 once stopped
        stop = P["cat_chase"][min(b, a + int(3.6 * FPS))]
        cx = pc.x * (1 - k) + stop.x * k
        loc = Vector((cx - 4.2 + 1.2 * k, pc.y - 0.75 + 0.45 * k, 1.3 - 0.2 * k))
        tgt = Vector((cx + 6.0, pc.y - 0.45 + 0.3 * k, 0.45))
        return loc, tgt, 28.0, 0.0

    def hill_cam(u, fr):
        """Beside and a little ahead of him on the slope, kept 0.5 m above the ground under the camera."""
        p = P["hill"][fr]
        loc = p + lerp(Vector((2.6, -4.4, 0)), Vector((1.8, -3.8, 0)), ease(u))
        loc.z = PL.floor_z("hill", loc) + 0.5
        return loc, p + Vector((0.3, 0, -0.1)), 30.0, 0.0

    def stride_cam(u, fr):
        """Track him, then settle on the stride bar as the measured step lands; he runs out of frame."""
        p = P["stride"][fr]
        fr2, mid = rig.get("stride_bar", (10 ** 6, 0.0))
        k = ease((fr - (fr2 - 10)) / 12.0)
        x = (p.x + 0.6) * (1 - k) + (mid + 0.3) * k
        return Vector((x, p.y - 5.9, 1.0)), Vector((x, p.y, 0.5)), 26.0, 0.0

    def thirty_cam(u, fr):
        p = P["cat_thirty"][fr]
        k = ease((u - 0.6) / 0.4)
        return p + Vector((0.6, -4.2, 0.0)) + Vector((0, 0.9 * k, -0.05 + 0.35 * k)), p + Vector((0.6, 0, -0.2 - 0.15 * k)), 32.0, 0.0

    return {
        "cheetah": (follow("cat_cheetah", Vector((3.0, -2.9, -0.28)), Vector((2.1, -2.5, -0.28)), Vector((0.1, 0, -0.12)), Vector((0.1, 0, -0.12)), 30), 0.25),
        "you": (follow("you", Vector((4.8, -2.4, -0.05)), Vector((3.6, -1.9, -0.1)), Vector((0.0, 0, 0.1)), Vector((0.0, 0, 0.1)), 40), 0.3),
        "hill": (hill_cam, 0.3),
        "fibres": (follow("fibres", Vector((0.1, -2.5, -0.35)), Vector((0.15, -2.1, -0.4)), Vector((0.1, 0, -0.42)), Vector((0.1, 0, -0.45)), 40), 0.25),
        "cat": (follow("cat_cat", Vector((2.0, -2.6, -0.12)), Vector((1.6, -2.3, -0.12)), Vector((0.35, 0, -0.12)), Vector((0.35, 0, -0.12)), 32), 0.25),
        "bound": (follow("bound", Vector((0.4, -5.6, 0.0)), Vector((0.6, -5.2, 0.0)), Vector((0.3, 0, -0.2)), Vector((0.3, 0, -0.2)), 30), 0.3),
        "arms": (follow("arms", Vector((3.3, 0.35, 0.25)), Vector((2.7, 0.3, 0.2)), Vector((0.0, 0, 0.25)), Vector((0.0, 0, 0.2)), 45), 0.25),
        "land": (follow("land", Vector((0.2, -4.6, -0.1)), Vector((0.2, -4.6, -0.1)), Vector((0.15, 0, -0.15)), Vector((0.15, 0, -0.15)), 34), 0.2),
        "rest": (lambda u, fr: (lerp((0.9, 403.2, 1.05), (0.6, 403.8, 1.0), ease(u)), Vector((0.0, 407.0, 0.75)), 38.0, 0.0), 0.1),
        "contact": (follow("contact", Vector((0.35, -1.5, -0.8)), Vector((0.3, -1.3, -0.82)), Vector((0.25, 0, -0.88)), Vector((0.25, 0, -0.9)), 42), 0.08),
        "stride": (stride_cam, 0.2),
        "record": (follow("record", Vector((0.8, -5.0, 0.1)), Vector((0.3, -4.3, 0.05)), Vector((0.3, 0, 0.0)), Vector((0.2, 0, 0.0)), 34), 0.3),
        "twice": (follow("twice", Vector((0.4, -6.5, 0.1)), Vector((0.9, -6.5, 0.1)), Vector((0.4, 0.7, -0.15)), Vector((0.9, 0.7, -0.15)), 28), 0.3),
        "thirty": (thirty_cam, 0.2),
        "hours": (follow("hours", Vector((1.5, 5.5, 0.1)), Vector((1.0, 5.5, 0.1)), Vector((-0.5, 0, -0.1)), Vector((-0.5, 0, -0.1)), 30), 0.2),
        "chase": (chase_cam, 0.25),
    }


def cameras(rig):
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    cams = {}
    for name, t0, t1, v in SHOTS:
        fn, shake = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.02; cd.clip_end = 3000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        r = random.Random(hash(name) % 1000)
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            loc, g, lens, roll = fn(u, fr)
            t = fr / FPS
            jit = Vector((math.sin(t * 2.1 + ph[0]) + 0.5 * math.sin(t * 5.3 + ph[1]),
                          math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 4.1 + ph[3]),
                          math.sin(t * 2.6 + ph[4]) + 0.5 * math.sin(t * 6.2 + ph[5]))) * 0.02 * shake
            cam.location = Vector(loc) + jit; cam.keyframe_insert("location", frame=fr)
            cam.rotation_euler = look_at(cam.location, g, roll); cam.keyframe_insert("rotation_euler", frame=fr)
            cd.lens = lens; cd.keyframe_insert("lens", frame=fr)
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam
        cams[name] = (cam, cd)
    rig["cams"] = cams
    # the spring rides the bound camera at the upper right
    if "spring" in rig:
        cam, cd = cams["bound"]
        sp = rig["spring"]
        sp.parent = cam
        d = 1.2
        H = d * 24.0 / 30.0
        sp.location = (H * 9 / 16 * 0.32, H * 0.3, -d)
        sp.rotation_euler = (math.pi / 2, 0, 0)      # coil axis vertical on screen
    for spec in rig["callouts"]:
        screen_callout(rig, *spec)


def screen_callout(rig, shot, text, xy, height, col, u_in, u_out, hard_out=False):
    """Bold text with a drop shadow, riding the shot's camera: xy in frame units (x across, y up,
    -0.5..0.5), height as a fraction of the frame height. Pops in at u_in, out at u_out."""
    cam, cd = rig["cams"][shot]
    a, b = ends(shot)
    lens = cd.lens
    d = 1.5
    H = d * 24.0 / lens
    size = height * H
    out = []
    for k, (c, off, strength) in enumerate(((col, Vector((0, 0, 0)), 3.0), ((0, 0, 0), Vector((0.035, -0.035, -0.01)), 0.0))):
        cu = bpy.data.curves.new(f"{shot}_{text}_{k}", "FONT"); cu.body = text; cu.size = size; cu.extrude = 0.004 * d
        cu.align_x = "CENTER"; cu.align_y = "CENTER"
        try:
            cu.font = bpy.data.fonts.load(FONT, check_existing=True)
        except Exception:
            pass
        o = bpy.data.objects.new(f"{shot}_{text}_{k}", cu); S.link(o, rig["props_coll"])
        o.data.materials.append(FD.glow(f"{shot}_{text}_m{k}", c, strength if c == WHITE else 1.4) if strength else S.flat(f"{shot}_{text}_m{k}", c, 0.8))
        o.parent = cam
        o.location = Vector((xy[0] * H * 9 / 16, xy[1] * H, -d)) + off * size - Vector((0, 0, 0.01 * k))
        _camera_only(o)
        fa = a + int(round((b - a) * u_in))
        fb = a + int(round((b - a) * u_out)) if u_out is not None else None
        if hard_out and fb:
            key_scale(o, 1, 0.0); key_scale(o, fa - 1, 0.0); key_scale(o, fa, 1.0); key_scale(o, fb, 0.0)
            for fc in fcurves(o):
                if fc.data_path == "scale":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
        else:
            pop(o, fa, fb)
        out.append(o)
    rig["want"](out, [shot])
    return out
