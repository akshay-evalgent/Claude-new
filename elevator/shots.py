"""Motion, performance, sparks, ropes, doors, lights and cameras for "The Falling Elevator".

The car is fixed at the origin; car_z(fr) is where the car is in the shaft (its floor, shaft-local), and
the shaft root is keyed to -car_z every frame. Falls follow gravity; the safety-gear stop decelerates at
about 0.9 g over a little over a metre."""
import math, random
import bpy
from mathutils import Vector, Quaternion

import sets as S
import shaft as H
import actor as A
import poses as P
from actor import V, fwd, left, ease, lerp, key_xf, look_at
from timeline import FPS, SHOTS, SHOT, END, f

G = 9.81


# ============================================================================= timing (as doghouse/shots.py)
def ends(name):
    t0, t1, _ = SHOT[name]
    return f(t0), f(t1) - 1


def F(name, u):
    a, b = ends(name)
    return a + int(round((b - a) * u))


def U(name, fr):
    a, b = ends(name)
    return (fr - a) / max(1, b - a)


def shot_of(fr):
    for name, t0, t1, v in SHOTS:
        a, b = ends(name)
        if a <= fr <= b:
            return name
    return SHOTS[-1][0]


def frames(name, step):
    a, b = ends(name)
    out = list(range(a, b + 1, step))
    if out[-1] != b:
        out.append(b)
    return out


def whip(t, k=220.0, c=16.0, m=0.6):
    if t <= 0:
        return 0.0
    w0 = math.sqrt(k / m); z = c / (2 * math.sqrt(k * m)); wd = w0 * math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w0 * t) * (math.cos(wd * t) + z * w0 / wd * math.sin(wd * t))


# ============================================================================= where the car is
SNAP_U = 0.35          # the cable parts this far into "snap"
ALLSNAP_U = 0.38       # every cable parts this far into "allsnap"
TRIP_V = 4.6           # the governor trips the brakes at about this speed (m/s)


def car_z(fr):
    """Car floor height in the shaft (shaft-local) at frame fr."""
    name = shot_of(fr)
    a, b = ends(name)
    t = (fr - a) / FPS
    top = H.LOBBY_Z
    if name == "drop":                       # free fall from rest
        return top - 0.5 * G * t * t
    if name == "speed":                      # well into the fall: ~30 -> 60 m/s, floors streaming past
        v0 = 30.0
        return top - 30.0 - (v0 * t + 0.5 * G * t * t)
    if name == "allsnap":
        ts = (b - a) * ALLSNAP_U / FPS
        dt = max(0.0, t - ts)
        return top - 0.5 * G * dt * dt
    if name == "clamp":                      # brakes bite: from TRIP_V down to rest at ~0.9 g
        dec = 0.9 * G
        ts = TRIP_V / dec
        tt = min(t, ts)
        prev_drop = 0.5 * G * ((ends("allsnap")[1] - ends("allsnap")[0]) * (1 - ALLSNAP_U) / FPS) ** 2
        return top - prev_drop - (TRIP_V * tt - 0.5 * dec * tt * tt)
    if name == "stop":
        return car_z(ends("clamp")[1])
    return top                               # lobby, interiors, and the "here's the thing" reset


def shake_amp(fr):
    name = shot_of(fr)
    u = U(name, fr)
    if name == "snap":
        return 6.0 if u > SNAP_U else 0.3
    if name in ("drop", "speed"):
        return 2.5
    if name in ("jump", "hop", "flat", "cover"):
        return 1.6
    if name == "allsnap":
        return 3.5 if u > ALLSNAP_U else 0.2
    if name == "clamp":
        return 6.0 * max(0.0, 1 - u * 1.6) + 0.4
    return 0.15


# ============================================================================= sparks
def spark_system(name, n):
    coll = S.collection("Sparks")
    mat = S.flat(name + "_glow", (1.0, 0.7, 0.3), 0.4)
    b = mat.node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.62, 0.25, 1); b.inputs["Emission Strength"].default_value = 60.0
    out = []
    for k in range(n):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.004, depth=1.0, vertices=6, location=(0, 0, 0))
        o = bpy.context.active_object; o.name = f"{name}{k}"
        o.data.materials.append(mat)
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
        o.rotation_mode = "QUATERNION"
        o.scale = (1, 1, 0.0); o.keyframe_insert("scale", frame=1)
        o.visible_shadow = False
        out.append(o)
    return out


def burst(sparks, fr0, origin, vdir, speed=(3.0, 7.0), spread=0.8, life=12, seed=1, gravity=True, stream=0):
    """Ballistic spark streaks from origin (or a stream: one new spark every frame for `stream` frames)."""
    r = random.Random(seed)
    for k, o in enumerate(sparks):
        start = fr0 + (k % stream if stream else 0)
        v = (Vector(vdir).normalized() + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-1, 1))) * spread).normalized()
        v *= r.uniform(*speed)
        p0 = Vector(origin(start) if callable(origin) else origin)
        lf = int(life * r.uniform(0.6, 1.2))
        o.scale = (1, 1, 0.0); o.keyframe_insert("scale", frame=start - 1)
        for i in range(lf + 1):
            t = i / FPS
            vel = v + Vector((0, 0, -G * t if gravity else 0))
            o.location = p0 + v * t + Vector((0, 0, -0.5 * G * t * t if gravity else 0))
            o.keyframe_insert("location", frame=start + i)
            o.rotation_quaternion = vel.normalized().to_track_quat("Z", "Y"); o.keyframe_insert("rotation_quaternion", frame=start + i)
            o.scale = (1, 1, min(0.12, vel.length * 0.012) * (1 - i / (lf + 1))); o.keyframe_insert("scale", frame=start + i)
        o.scale = (1, 1, 0.0); o.keyframe_insert("scale", frame=start + lf + 1)


# ============================================================================= the performance
def perform(rig):
    R = rig["sets"]
    W = rig["worker"]
    root = R["shaft"]["root"]
    car = R["car"]
    sc = bpy.context.scene
    want = rig["want"]
    last = f(END)

    # ---------------------------------------------------------------- the shaft moves; the counterweight opposite
    cw = R["shaft"]["counterweight"]
    for fr in range(1, last + 1):
        z = car_z(fr)
        root.location = (0, 0, -z); root.keyframe_insert("location", index=2, frame=fr)
        cw.location = (0, 0, -z + (H.TOP - 4.0 - z)); cw.keyframe_insert("location", index=2, frame=fr)

    # ---------------------------------------------------------------- ropes: taut, snapping, slack
    ropes = car["ropes"]
    base = ropes[0].location.z
    rng = random.Random(4)
    ph = [rng.uniform(0, 6.3) for _ in ropes]
    for fr in range(1, last + 1):
        name = shot_of(fr); u = U(name, fr)
        taut = H.SHEAVE.z - car_z(fr) - base
        for k, rp in enumerate(ropes):
            t = fr / FPS
            snapped_at = None
            if name == "snap" and k == 2 and u > SNAP_U:
                snapped_at = F("snap", SNAP_U)
            if name == "allsnap" and u > ALLSNAP_U:
                snapped_at = F("allsnap", ALLSNAP_U) + (k % 3)
            if name in ("drop", "speed", "clamp", "stop"):
                snapped_at = -100
            if snapped_at is not None and fr >= snapped_at:
                el = (fr - snapped_at) / FPS
                length = max(1.2, taut * math.exp(-el * 9)) if snapped_at > 0 else 1.6 + 0.4 * math.sin(t * 3 + ph[k])
                sway = 0.35 * math.sin(t * 7 + ph[k]) + 0.25 * min(1.0, el * 3)
                rp.scale = (1, 1, length)
                rp.rotation_euler = (sway * (1 if k % 2 else -1) * 0.4, sway * 0.5, 0)
            else:
                rp.scale = (1, 1, taut); rp.rotation_euler = (0, 0, 0)
            rp.keyframe_insert("scale", index=2, frame=fr); rp.keyframe_insert("rotation_euler", frame=fr)
        # "just one can hold it": all but rope 2 vanish in onecable
    for k, rp in enumerate(ropes):
        if k != 2:
            want([rp], {n for n, *_ in SHOTS if n != "onecable"} | set())
    rig["onecable_split"] = True

    # ---------------------------------------------------------------- sparks: the snap, all snapping, the brakes
    sp1 = spark_system("SparkA", 36)
    sheave_w = lambda fr: Vector((0.0, 0.0, H.SHEAVE.z - car_z(fr) - H.SHEAVE_R + 0.05))
    burst(sp1, F("snap", SNAP_U), sheave_w(F("snap", SNAP_U)), (0, -0.3, -1), speed=(2.0, 6.0), spread=0.9, life=14, seed=2)
    sp2 = spark_system("SparkB", 40)
    burst(sp2, F("allsnap", ALLSNAP_U), Vector((0, 0, H.HITCH_Z + 0.4)), (0, 0, 1), speed=(2.5, 6.0), spread=1.0, life=12, seed=3)
    sp3 = spark_system("SparkC", 90)
    a, b = ends("clamp")
    stop_fr = a + int(TRIP_V / (0.9 * G) * FPS)
    jaw = Vector((-H.RAIL_X, 0.0, -0.3))
    burst(sp3, a + 1, jaw, (0, -0.4, -1), speed=(2.0, 5.0), spread=0.6, life=10, seed=5, stream=max(1, stop_fr - a - 1))
    # the safety-gear jaws close on the rail blades
    for g in car["gear"]:
        for j, side in g["jaws"]:
            for fr, y in ((1, 0.045), (a, 0.045), (a + 3, 0.013), (last, 0.013)):
                j.location = (0, side * y, 0); j.keyframe_insert("location", frame=fr)

    # ---------------------------------------------------------------- doors (car and landing, together)
    def doors(fr, open_k):
        for d, sg in zip(car["car_doors"] + R["lobby"]["landing_doors"], (-1, 1, -1, 1)):
            d.location = (sg * (H.DOOR_W / 4 + open_k * (H.DOOR_W / 2 - 0.02)), 0, 0); d.keyframe_insert("location", frame=fr)
    doors(1, 1.0); doors(F("alone", 0.62), 1.0); doors(F("alone", 0.95), 0.0)
    doors(ends("stop")[1], 0.0); doors(ends("stairs")[0], 0.0); doors(F("stairs", 0.12), 1.0); doors(last, 1.0)

    # ---------------------------------------------------------------- car light: steady, flickering in the fall, steady again
    pm = car["panel_mat"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    cl = car["light"].data
    r2 = random.Random(9)
    for fr in range(1, last + 1):
        name = shot_of(fr)
        k = 1.0
        if name in ("drop", "jump", "speed", "hop", "flat", "cover", "allsnap", "clamp"):
            k = 0.15 if r2.random() < 0.18 else r2.uniform(0.6, 1.0)
        if name == "stop" and U(name, fr) < 0.3:
            k = 0.2 if r2.random() < 0.3 else 1.0
        pm.default_value = 6.0 * k; pm.keyframe_insert("default_value", frame=fr)
        cl.energy = 120 * k; cl.keyframe_insert("energy", frame=fr)
    lit = bpy.data.materials["ButtonLit"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, e in ((1, 0.0), (F("alone", 0.35), 0.0), (F("alone", 0.38), 8.0)):
        lit.default_value = e; lit.keyframe_insert("default_value", frame=fr)

    # ---------------------------------------------------------------- the worker
    t_of = lambda fr: fr / FPS
    # alone: steps in, presses 40, turns to face the doors
    for fr in frames("alone", 3):
        u = U("alone", fr)
        if u < 0.25:
            W.pose(fr, (0.1, -0.15, 0), 0, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(-4, 30)))
        elif u < 0.55:
            push = min(1.0, (u - 0.25) / 0.12)
            W.pose(fr, (0.18, -0.25, 0), 55, lambda a_, push=push: P.press(a_, 0, push))
        else:
            W.pose(fr, (0.1, -0.05, 0), 0, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(2, 0)))
        W.face(fr, calm=0.5 if u < 0.6 else 0.3)
    # snap: he hears it, looks up (seen only through the roof in a cutaway, but keep him alive)
    for fr in frames("snap", 4):
        u = U("snap", fr)
        W.pose(fr, (0.1, -0.05, 0), 0, lambda a_, fr=fr, u=u: A.idle(a_, t_of(fr), look=(28 if u > SNAP_U else 2, 0)))
        W.face(fr, shock=1.0 if u > SNAP_U else 0.0)
    # drop / speed: weightless, floating up off the floor
    for name in ("drop", "speed"):
        for fr in frames(name, 2):
            u = U(name, fr)
            lift = (0.08 + 0.3 * ease(u)) if name == "drop" else 0.35 + 0.05 * math.sin(fr * 0.3)
            hips = Vector((0.0, 0.0, 0.95 + lift))
            W.pose(fr, hips, 15, lambda a_, fr=fr: P.floating(a_, t_of(fr)), seated=True, pitch=8)
            W.face(fr, panic=1.0)
    # jump: crouched, then springs up right before the imagined impact
    for fr in frames("jump", 2):
        u = U("jump", fr)
        if u < 0.7:
            W.pose(fr, Vector((0.0, -0.1, 0.62)), 0, lambda a_, fr=fr: P.crouch(a_, t_of(fr)), seated=True)
            W.face(fr, strain=0.7)
        else:
            k = (u - 0.7) / 0.3
            W.pose(fr, Vector((0.0, -0.1, 0.62 + 0.75 * math.sin(k * math.pi * 0.8))), 0, lambda a_, k=k: P.airborne(a_, 0, 0.4 * k), seated=True)
            W.face(fr, strain=0.4, panic=0.6)
    # hop: the jump barely leaves the floor (slow motion)
    for fr in frames("hop", 2):
        u = U("hop", fr)
        h = 0.14 * max(0.0, math.sin(min(1.0, max(0.0, (u - 0.15) / 0.6)) * math.pi))
        if h > 0.01:
            W.pose(fr, Vector((0.0, -0.1, 0.95 + h)), 0, lambda a_, h=h: P.airborne(a_, 0, 0.2), seated=True)
        else:
            W.pose(fr, Vector((0.0, -0.1, 0.0)), 0, lambda a_, fr=fr: A.stand(a_, look=(10, 0)))
        W.face(fr, worry=0.8)
    # thing / cables / onecable: the rewind: standing calmly in a car that hangs perfectly still
    for name in ("thing", "cables", "onecable"):
        for fr in frames(name, 8):
            W.pose(fr, (0.1, -0.05, 0), 0, lambda a_, fr=fr: A.idle(a_, t_of(fr), look=(2, 0)))
            W.face(fr, calm=0.5)
    # allsnap: every rope goes: he looks up, then he is weightless for a moment
    for fr in frames("allsnap", 2):
        u = U("allsnap", fr)
        if u < ALLSNAP_U + 0.05:
            W.pose(fr, (0.1, -0.05, 0), 0, lambda a_, fr=fr, u=u: A.idle(a_, t_of(fr), look=(4 + 30 * (u > ALLSNAP_U), 0)))
            W.face(fr, calm=0.4 if u < ALLSNAP_U else 0.0, shock=1.0 if u >= ALLSNAP_U else 0.0)
        else:
            k = ease((u - ALLSNAP_U - 0.05) / 0.4)
            W.pose(fr, Vector((0.05, 0.0, 0.95 + 0.12 * k)), 15, lambda a_, fr=fr: P.floating(a_, t_of(fr)), seated=True, pitch=5)
            W.face(fr, panic=1.0)
    # clamp: the brakes slam him to the floor; he curls up on his back
    LIE0 = Vector((-0.12, 0.15, 0.13))
    for fr in frames("clamp", 3):
        W.pose(fr, LIE0, 140, lambda a_: P.lying(a_, cover=True), seated=True, pitch=-90)
        W.face(fr, strain=0.8, exhale=0.4)
    # flat / cover / stop: on his back, diagonal across the floor
    LIE = Vector((-0.12, 0.15, 0.13)); LIE_YAW = 140
    for fr in frames("flat", 3):
        W.pose(fr, LIE, LIE_YAW, lambda a_: P.lying(a_, cover=False), seated=True, pitch=-90)
        W.face(fr, worry=0.9, panic=0.3)
    for fr in frames("cover", 3):
        W.pose(fr, LIE, LIE_YAW, lambda a_: P.lying(a_, cover=True), seated=True, pitch=-90)
        W.face(fr, strain=0.6, exhale=0.6)
    for fr in frames("stop", 3):
        u = U("stop", fr)
        W.pose(fr, LIE, LIE_YAW, lambda a_, u=u: P.lying(a_, cover=u < 0.35, lift_head=ease((u - 0.45) / 0.3)), seated=True, pitch=-90)
        W.face(fr, **({"strain": 0.6, "exhale": 0.6} if u < 0.4 else {"exhale": 0.5, "calm": 0.6} if u < 0.75 else {"shock": 0.4, "calm": 0.4}))
    # stairs: steps out of the car, past the camera, toward the stair head, very pleased
    path = [Vector((0.0, -0.1, 0)), Vector((0.0, -2.0, 0)), Vector((2.2, -3.5, 0))]
    a, b = ends("stairs")
    for fr in range(a, b + 1, 2):
        u = U("stairs", fr)
        k = min(1.0, max(0.0, (u - 0.1) / 0.9))
        p = path[0].lerp(path[1], min(1, k * 2)) if k < 0.5 else path[1].lerp(path[2], (k - 0.5) * 2)
        d = (path[1] - path[0]) if k < 0.5 else (path[2] - path[1])
        yaw = math.degrees(math.atan2(d.x, -d.y))
        W.pose(fr, p, yaw, lambda a_, fr=fr: A.walk(a_, t_of(fr), 0.95, look=(0, -20)))
        W.face(fr, smug=0.9)
    # trip: the toe catches, he dives down the flight, lands at the bottom, thumbs up
    zf = -H.STAIR_N * H.STAIR_RISE
    xt = H.STAIR_X0
    xb = H.STAIR_X0 + H.STAIR_N * H.STAIR_RUN
    a, b = ends("trip")
    for fr in range(a, b + 1, 2):
        u = U("trip", fr)
        y = -3.5
        if u < 0.08:
            W.pose(fr, Vector((xt - 0.35 + u * 4, y, 0)), 90, lambda a_, fr=fr: A.walk(a_, t_of(fr), 0.95))
            W.face(fr, smug=0.8)
        elif u < 0.14:
            k = (u - 0.08) / 0.06
            W.pose(fr, Vector((xt + 0.05 + 0.25 * k, y, 0.95 - 0.1 * k)), 90, lambda a_: P.stumble(a_, 0), seated=True, pitch=20 + 25 * k)
            W.face(fr, shock=1.0)
        elif u < 0.42:
            k = (u - 0.14) / 0.28
            x = xt + 0.3 + (xb - xt) * 0.55 * k
            zz = 0.85 - 1.45 * k - 0.6 * k * k
            W.pose(fr, Vector((x, y, zz)), 90, lambda a_: P.dive(a_, 0), seated=True, pitch=70 + 10 * k)
            W.face(fr, panic=1.0)
        elif u < 0.6:
            k = (u - 0.42) / 0.18
            x = xt + 0.3 + (xb - xt) * (0.55 + 0.45 * k)
            stair_z = -(x - xt) / H.STAIR_RUN * H.STAIR_RISE
            W.pose(fr, Vector((x, y, max(zf, stair_z) + 0.18)), 90, lambda a_: P.sprawl(a_, 0), seated=True, pitch=90 - 32 * (1 - k))
            W.face(fr, strain=1.0)
        else:
            k = (u - 0.6) / 0.4
            thumb = ease((u - 0.82) / 0.1)
            W.pose(fr, Vector((xb + 0.75, y, zf + 0.13)), 90, lambda a_, thumb=thumb: P.sprawl(a_, 0, thumb), seated=True, pitch=90)
            W.face(fr, **({"strain": 0.8} if u < 0.8 else {"exhale": 0.4, "smug": 0.5}))

    # ---------------------------------------------------------------- what is seen when
    views = {n: v for n, t0, t1, v in SHOTS}
    want([car["near_wall"]], {n for n, v in views.items() if v != "shaft"})
    # the near rail is part of the cutaway too, except in the brake close-up
    want([R["shaft"]["rails"][1]], {n for n, v in views.items() if v != "shaft"} | {"clamp"})
    want(sp1, {"snap"}); want(sp2, {"allsnap"}); want(sp3, {"clamp"})
    return R


# ============================================================================= cameras
def head_of(actor, fr):
    bpy.context.scene.frame_set(fr)
    return A.bone_world(actor.arm, "mixamorig:Head").translation + Vector((0, 0, 0.05))


def cam_plan(rig):
    """name: fn(u, fr) -> (loc, target, lens, roll), fstop, shake"""
    W = rig["worker"]
    H_ = H

    def push(a, b, ta, tb, lens=32, roll=0.0):
        return lambda u, fr: (lerp(a, b, ease(u)), lerp(ta, tb, ease(u)), lens, roll)

    def lie_head(fr):
        return head_of(W, fr)

    def inside_cam(hd, dist, up):
        """Beside his face, across from his crossed forearms, but inside the car: step off the head
        at right angles to the body, on whichever side has room."""
        body = Vector((-math.sin(math.radians(140)), math.cos(math.radians(140)), 0)).normalized()   # toward the head
        perp = Vector((-body.y, body.x, 0))
        best = None
        for sgn in (1, -1):
            p = Vector((hd.x, hd.y, hd.z)) + perp * sgn * dist + body * 0.12 + Vector((0, 0, up))
            room = min(H_.CAR_X - abs(p.x), H_.CAR_Y - abs(p.y))
            if best is None or room > best[0]:
                best = (room, p)
        p = best[1]
        p.x = max(-H_.CAR_X + 0.07, min(H_.CAR_X - 0.07, p.x)); p.y = max(-H_.CAR_Y + 0.07, min(H_.CAR_Y - 0.07, p.y))
        return p

    def trip_cam(u, fr):
        bpy.context.scene.frame_set(fr)
        hips = A.bone_world(W.arm, "mixamorig:Hips").translation
        zf = -H_.STAIR_N * H_.STAIR_RISE
        xb = H_.STAIR_X0 + H_.STAIR_N * H_.STAIR_RUN
        k = ease((u - 0.55) / 0.35)
        loc = lerp(V(xb + 2.2, -3.3, zf + 0.9), V(xb + 2.2, -2.45, zf + 2.0), k)
        tgt = lerp(V(H_.STAIR_X0 + 0.6, -3.5, 0.4), hips + Vector((0.5 * k, 0, 0)), ease(min(1.0, u * 1.6)))
        return (loc, tgt, 26 - 2 * k, 0.0)

    def snap_cam(u, fr):
        t = (fr - ends("snap")[0]) / FPS - SNAP_U * (ends("snap")[1] - ends("snap")[0]) / FPS
        w = whip(t) if t > 0 else 0.0
        top = H_.SHEAVE.z - H_.LOBBY_Z
        return (V(-0.5, -0.65, H_.HITCH_Z + 0.5), V(0.0, 0.15, top * (0.75 + 0.25 * w)), 20 + 10 * w, 0.0)

    def clamp_cam(u, fr):
        return (V(-1.3, -0.98, 0.35), V(-0.98, 0.0, -0.18), 30, 0.0)

    stop_mid = ends("stop")[0] + 2
    return {
        "alone": (push((0.35, -5.4, 1.55), (0.15, -3.6, 1.5), (0.05, 0.0, 1.35), (0.05, 0.0, 1.45), 30), 3.5, 0.1),
        "snap": (snap_cam, None, 1.0),
        "drop": (push((-5.4, -1.0, 2.2), (-4.8, -0.9, 1.9), (0, 0, 1.5), (0, 0, 1.4), 24), None, 1.0),
        "jump": (push((-0.62, -0.78, 0.35), (-0.6, -0.76, 0.42), (0.05, 0.05, 1.2), (0.05, 0.05, 1.6), 15), None, 1.0),
        "speed": (push((-10.5, -1.0, 3.5), (-9.6, -0.9, 2.0), (0, 0, 1.6), (0, 0, 1.2), 26), None, 1.0),
        "hop": (push((-0.66, 0.7, 1.0), (-0.64, 0.66, 0.95), (0.05, -0.1, 1.0), (0.05, -0.1, 1.05), 16), None, 1.0),
        "flat": (push((0.02, 0.0, 2.3), (0.0, 0.02, 2.2), (0.0, 0.06, 0.0), (0.0, 0.05, 0.0), 12, 50.0), None, 1.0),
        "cover": (lambda u, fr: (inside_cam(lie_head(fr), 0.55, 0.32 - 0.08 * ease(u)), lie_head(fr), 24, 0.0), 2.8, 1.0),
        "thing": (push((-5.6, -1.0, 1.9), (-4.9, -0.9, 2.0), (0, 0, 1.4), (0, 0, 1.6), 24), None, 0.15),
        "cables": (push((-0.75, -0.55, 4.6), (-0.6, -0.45, 7.2), (0, 0, 6.2), (0, 0, 9.5), 32), 3.0, 0.1),
        "onecable": (push((-1.0, -0.7, 6.0), (-4.4, -1.0, 3.6), (0, 0, 5.5), (0, 0, 3.0), 30), None, 0.1),
        "allsnap": (push((-4.8, -1.0, 4.2), (-4.8, -1.0, 4.0), (0, 0, 3.6), (0, 0, 3.2), 24), None, 1.0),
        "clamp": (clamp_cam, 4.0, 1.0),
        "stop": (lambda u, fr: (inside_cam(lie_head(stop_mid), 0.6, 0.38), lie_head(fr), 24, 0.0), 2.8, 0.3),
        "stairs": (push((3.4, -6.4, 1.6), (3.0, -6.0, 1.55), (0.6, -1.4, 1.3), (2.0, -3.3, 1.3), 28), None, 0.12),
        "trip": (trip_cam, None, 0.2),
    }


def cameras(rig):
    """One camera per shot with a per-frame path; timeline markers bind them (as doghouse/shots.py)."""
    sc = bpy.context.scene
    coll = S.collection("Cameras")
    plan = cam_plan(rig)
    for name, t0, t1, v in SHOTS:
        fn, fstop, shake = plan[name]
        a, b = f(t0), f(t1) - 1
        cd = bpy.data.cameras.new("Cam_" + name)
        cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0
        cd.clip_start = 0.01; cd.clip_end = 2000
        cam = bpy.data.objects.new("Cam_" + name, cd); coll.objects.link(cam)
        tgt = bpy.data.objects.new("Tgt_" + name, None); coll.objects.link(tgt)
        r = random.Random(hash(name) % 1000)
        ph = [r.uniform(0, 6.28) for _ in range(6)]
        for fr in range(a, b + 1):
            u = (fr - a) / max(1, b - a)
            loc, g, lens, roll = fn(u, fr)
            t = fr / FPS
            amp = 0.006 * shake * (shake_amp(fr) if shake >= 1.0 else 1.0)
            jit = Vector((math.sin(t * 2.1 + ph[0]) + 0.5 * math.sin(t * 15.3 + ph[1]),
                          math.sin(t * 1.7 + ph[2]) + 0.5 * math.sin(t * 13.1 + ph[3]),
                          math.sin(t * 2.6 + ph[4]) + 0.5 * math.sin(t * 17.2 + ph[5]))) * amp
            cam.location = Vector(loc) + jit; cam.keyframe_insert("location", frame=fr)
            tgt.location = Vector(g); tgt.keyframe_insert("location", frame=fr)
            cam.rotation_euler = look_at(cam.location, g, roll); cam.keyframe_insert("rotation_euler", frame=fr)
            cd.lens = lens; cd.keyframe_insert("lens", frame=fr)
        if fstop:
            cd.dof.use_dof = True; cd.dof.focus_object = tgt; cd.dof.aperture_fstop = fstop
        m = sc.timeline_markers.new(name, frame=a)
        m.camera = cam
