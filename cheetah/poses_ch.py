"""Poses for "How A Man Can Train His Body To Run Like A Cheetah", on ../nobody3d/actor.py's Actor
(two-bone IK to world targets, from ../quicksand/anim.py).

sprint() keys one frame of a run cycle at cycle phase c (cycles completed, any real number). Each
foot is on the ground for a fraction D of its cycle; during that stance its ankle slides back
relative to the hips, linearly from `land` (metres ahead of the hips) to `off` (behind), so with the
body moving at speed(P) = (land - off) * rate / D the planted foot stays still on the ground. In the
swing the heel kicks up under the seat, the knee drives forward and high, the shin unfolds and the
foot paws back down. `lift` scales the heel kick and knee drive, `bound` turns the flight into a leap.
"""
import math
from mathutils import Vector

import anim
from anim import spine, head, fingers, aim, shoulders, rot
from actor import fwd, left

TWIST = 0.0          # forearm roll (radians)

# parameter sets: rate in cycles/s (two steps per cycle)
SPRINT = dict(rate=2.0, D=0.25, land=0.30, off=-0.45, lift=1.0, lean=16.0, bound=0.0, arms=1.0)
HILL = dict(rate=1.8, D=0.30, land=0.22, off=-0.42, lift=1.1, lean=24.0, bound=0.0, arms=1.1)
BOUND = dict(rate=1.1, D=0.18, land=0.32, off=-0.42, lift=1.25, lean=12.0, bound=1.0, arms=1.2)
STRIDE = dict(rate=1.2, D=0.18, land=0.34, off=-0.48, lift=1.2, lean=14.0, bound=0.55, arms=1.1)
OVER = dict(rate=2.0, D=0.27, land=0.48, off=-0.33, lift=0.8, lean=4.0, bound=0.0, arms=0.8)     # reaching out in front
UNDER = dict(rate=2.0, D=0.20, land=0.12, off=-0.48, lift=1.1, lean=16.0, bound=0.0, arms=1.0)   # landing under the hips
JOG = dict(rate=1.4, D=0.32, land=0.22, off=-0.30, lift=0.4, lean=6.0, bound=0.0, arms=0.45)


def speed(P):
    return (P["land"] - P["off"]) * P["rate"] / P["D"]


def mix(A, B, u):
    return {k: A[k] * (1 - u) + B[k] * u for k in A}


def _cr(p0, p1, p2, p3, u):
    return 0.5 * (2 * p1 + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def ankle_rel(p, P):
    """Phase p in [0,1) of one foot -> (forward of the hips, height above the planted ankle)."""
    D, land, off, L = P["D"], P["land"], P["off"], P["lift"] * (1 + 0.5 * P["bound"])
    if p < D:
        s = p / D
        heel = 0.07 * max(0.0, (s - 0.6) / 0.4) ** 1.5           # heel peels up before toe-off
        return land + (off - land) * s, heel
    s = (p - D) / (1 - D)
    keys = [(-0.15, off + (off - land) * 0.15, 0.0), (0.0, off, 0.07), (0.15, off - 0.06, 0.22 * L),
            (0.38, -0.22, 0.52 * L), (0.62, 0.16 + 0.1 * P["bound"], 0.5 * L), (0.82, land + 0.16, 0.28 * L),
            (0.94, land + 0.07, 0.06 * L), (1.0, land, 0.0), (1.15, land - (land - off) * 0.15, 0.0)]
    i = max(k for k in range(1, len(keys) - 2) if keys[k][0] <= s)
    k0, k1, k2, k3 = keys[i - 1], keys[i], keys[i + 1], keys[i + 2]
    u = (s - k1[0]) / (k2[0] - k1[0])
    return _cr(k0[1], k1[1], k2[1], k3[1], u), max(0.0, _cr(k0[2], k1[2], k2[2], k3[2], u))


def hip_bob(c, P):
    """Hip height offset: lowest at mid-stance, highest mid-flight (two steps per cycle); bounding adds
    a leap in the flight."""
    q = (2 * c) % 1.0
    D2 = 2 * P["D"]
    z = -0.035 - 0.03 * math.cos(2 * math.pi * (q - P["D"]))
    if q > D2:
        z += P["bound"] * 0.2 * math.sin(math.pi * (q - D2) / (1 - D2))
    return z


def sprint(a, c, P, look=(0.0, 0.0), floor=None, twist_look=0.0):
    """Key the run at cycle phase c with parameters P (the actor is already placed at its hips)."""
    s = a.scale()
    c %= 1.0
    base_z = a.hips_w.z - a.hip
    for side, sg, off in (("Left", 1, 0.0), ("Right", -1, 0.5)):
        p = (c + off) % 1.0
        f_, up = ankle_rel(p, P)
        ankle = a.hips_w + fwd(a.yaw) * (f_ * s) + left(a.yaw) * (sg * 0.09 * s)
        gz = floor(ankle) if floor else base_z
        ankle.z = gz + anim.ANKLE_H * s + up * s
        # foot: flat on landing, pointing down through toe-off, pulled up through the swing
        D = P["D"]
        if p < D:
            toe = -0.25 - 1.2 * max(0.0, (p / D - 0.55) / 0.45) ** 1.3
        else:
            sw = (p - D) / (1 - D)
            toe = -1.4 + 1.5 * min(1.0, sw / 0.45) if sw < 0.85 else 0.1 - 0.4 * (sw - 0.85) / 0.15
        a.foot(side, ankle, (0, -1, toe), pole=(sg * 0.1, -1.0, 0.3))
    # trunk: forward lean, counter-rotation against the legs, a little roll
    sw = math.sin(2 * math.pi * c)
    lean = P["lean"]
    rot(a.arm, "Hips", ((1, 0, 0), lean * 0.5), ((0, 0, 1), 5 * sw * P["arms"]))
    spine(a.arm, lean * 0.6, -12 * sw * P["arms"] + twist_look * 0.6, 2 * math.sin(4 * math.pi * c))
    shoulders(a.arm, 0.05, 0.02)
    # arms: elbows near 90 degrees, driving forward to the chin and back past the hip (opposite the legs)
    for side, sg, off in (("Left", 1, 0.5), ("Right", -1, 0.0)):
        sw = math.sin(2 * math.pi * (c + off) + 0.4)
        th = math.radians(5 + 62 * sw * P["arms"])      # upper arm angle from straight down, + = forward
        el = math.radians(85 - 10 * sw)
        F, Z = math.sin(th), -math.cos(th)
        F2, Z2 = math.sin(th + el), -math.cos(th + el)
        aim(a.arm, f"{side}Arm", (sg * 0.16, -F, Z))
        aim(a.arm, f"{side}ForeArm", (sg * 0.08 - sg * 0.12 * max(0.0, sw), -F2, Z2), twist=sg * TWIST)
        aim(a.arm, f"{side}Hand", (sg * 0.02 - sg * 0.1 * max(0.0, sw), -F2, Z2 - 0.2))
    fingers(a.arm, 2.4)
    head(a.arm, look[0] + lean * 1.1, look[1] + twist_look * 0.4, 0)


def sit_rest(a, t=0.0, ph=0.0):
    """Sitting on a bench (the actor placed seated, hips on the bench), forearms on knees, breathing hard."""
    s = a.scale()
    b = math.sin(2 * math.pi * 0.45 * t + ph)
    spine(a.arm, 24 + 3 * b, 0, 0)
    shoulders(a.arm, 0.08 * b, 0.0)
    for side, sg in (("Left", 1), ("Right", -1)):
        ankle = a.hips_w + fwd(a.yaw) * (0.48 * s) + left(a.yaw) * (sg * 0.15 * s)
        ankle.z = a.hips_w.z - 0.4 * s
        a.foot(side, ankle, (0, -1, -0.3), pole=(sg * 0.1, -1.0, 0.4))
        a.hand(side, a.W(0.38 * s, sg * 0.06 * s, a.hips_w.z + 0.1 * s), pole=(sg * 1.0, 0.3, -1.0),
               dir_world=fwd(a.yaw) + Vector((0, 0, -0.5)))
    fingers(a.arm, 0.5)
    head(a.arm, -6 + 3 * b, 0, 0)
