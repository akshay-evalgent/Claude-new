"""Poses for "The Falling Elevator", on top of ../nobody3d/actor.py (IK hands/feet to world targets)."""
import math
from mathutils import Vector

import actor as A
from actor import fwd, left, head, spine, fingers, legs_stand, shoulders, aim
import shaft as H

BUTTON = Vector((H.CAR_X - 0.06, -H.CAR_Y + 0.21, 1.27))


def press(a, t, push=1.0):
    """Index finger to the 40 button on the side panel."""
    A.stand(a, look=(-8, 0))
    a.hand("Right", BUTTON + Vector((-0.02 - 0.03 * (1 - push), 0, 0)), pole=(-1.0, 0.0, -1.0), dir_world=Vector((1, 0, 0.1)))
    fingers(a.arm, 0.9)


def crouch(a, t, ph=0.0):
    """Knees bent, ready to spring: placed seated with the hips low."""
    sh = math.sin(t * 9 + ph) * 0.01
    spine(a.arm, 22, 0, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.foot(side, a.W(0.08, sg * 0.15, 0.08), (0, -1, -0.3), pole=(sg * 0.2, -1.0, 0.3))
        a.hand(side, a.W(0.32, sg * 0.25, a.hips_w.z + 0.25 + sh), pole=(sg * 1.0, 0.4, -1.0), dir_world=fwd(a.yaw) + Vector((0, 0, -0.3)))
    fingers(a.arm, 0.7)
    head(a.arm, 18, 0, 0)


def airborne(a, t, tuck=0.3):
    """Mid-jump: arms up, knees a little tucked."""
    spine(a.arm, -4, 0, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.foot(side, a.W(0.05 + 0.1 * tuck, sg * 0.13, a.hips_w.z - 0.9 + 0.25 * tuck), (0, -1, -0.6), pole=(sg * 0.2, -1.0, 0.3))
        a.hand(side, a.W(0.1, sg * 0.3, a.hips_w.z + 0.95), pole=(sg * 1.0, 0.2, 0.3), dir_world=Vector((0, 0, 1)))
    fingers(a.arm, 0.4)
    head(a.arm, 22, 0, 0)


def floating(a, t, ph=0.0):
    """Weightless in free fall: drifting off the floor, limbs spread, grabbing at nothing."""
    s1, s2 = math.sin(t * 2.3 + ph), math.sin(t * 3.1 + ph)
    spine(a.arm, -6 + 4 * s1, 4 * s2, 0)
    for side, sg in (("Left", 1), ("Right", -1)):
        a.foot(side, a.W(0.12 + 0.08 * s1 * sg, sg * 0.22, a.hips_w.z - 0.78), (0, -1, -0.7), pole=(sg * 0.3, -1.0, 0.2))
        a.hand(side, a.W(0.15, sg * (0.55 + 0.05 * s2), a.hips_w.z + 0.75 + 0.08 * s1 * sg), pole=(sg * 1.0, 0.3, -0.2),
               dir_world=left(a.yaw) * sg + Vector((0, 0, 0.4)))
    fingers(a.arm, 0.3)
    head(a.arm, 25 + 4 * s2, 6 * s1, 0)


def lying(a, cover=False, t=0.0, lift_head=0.0):
    """On his back (placed seated with pitch -90: head toward the character's +Y before yaw).
    cover: forearms crossed over the head; else arms and legs spread flat."""
    up = a.M.to_3x3() @ Vector((0, 0, 1))      # along the body, toward the head
    side_v = a.M.to_3x3() @ Vector((1, 0, 0))   # the character's left
    floor = 0.03
    hips = a.hips_w
    for side, sg in (("Left", 1), ("Right", -1)):
        foot = hips - up * 0.86 + side_v * sg * 0.2
        foot.z = floor + 0.07
        a.foot(side, foot, tuple(-up + Vector((0, 0, 0.6))), pole=tuple(Vector((0, 0, 1)) + side_v * sg * 0.2))
        if cover:
            hd = hips + up * 0.62
            tgt = hd + up * 0.06 + side_v * sg * 0.07 + Vector((0, 0, 0.16))
            a.hand(side, tgt, pole=tuple(side_v * sg + Vector((0, 0, 0.8))), dir_world=-side_v * sg + up * 0.3)
        else:
            tgt = hips + up * 0.35 + side_v * sg * 0.62
            tgt.z = floor + 0.04
            a.hand(side, tgt, pole=tuple(Vector((0, 0, 1)) + up * 0.3), dir_world=side_v * sg)
    fingers(a.arm, 0.5 if cover else 0.2)
    spine(a.arm, 8 * lift_head, 0, 0)
    head(a.arm, -30 * lift_head, 0, 0)


def stumble(a, t):
    """Toe caught on the top step: pitching forward, arms thrown up and out."""
    spine(a.arm, 18, 0, 0)
    a.foot("Left", a.W(-0.35, 0.12, a.hips_w.z - 0.8), (0, -1, -0.8), pole=(0.2, -1.0, 0.3))
    a.foot("Right", a.W(0.35, -0.12, a.hips_w.z - 0.82), (0, -1, -0.2), pole=(-0.2, -1.0, 0.3))
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.W(0.35, sg * 0.45, a.hips_w.z + 0.75), pole=(sg * 1.0, 0.0, 0.4), dir_world=fwd(a.yaw) + Vector((0, 0, 0.5)))
    fingers(a.arm, 0.2)
    head(a.arm, 10, 0, 0)


def dive(a, t):
    """Flying forward face-down (placed seated with pitch ~ +70): arms reaching ahead, legs trailing."""
    body = a.M.to_3x3() @ Vector((0, 0, 1))
    side_v = a.M.to_3x3() @ Vector((1, 0, 0))
    for side, sg in (("Left", 1), ("Right", -1)):
        a.hand(side, a.hips_w + body * 1.1 + side_v * sg * 0.3, pole=tuple(Vector((0, 0, -1)) + side_v * sg),
               dir_world=body)
        a.foot(side, a.hips_w - body * 0.85 + side_v * sg * 0.15 + Vector((0, 0, 0.1)), tuple(-body), pole=tuple(Vector((0, 0, 1))))
    fingers(a.arm, 0.2)
    head(a.arm, 40, 0, 0)


def sprawl(a, t, thumb=0.0):
    """Face-down at the bottom (placed seated with pitch +90): splayed, then a thumbs-up."""
    body = a.M.to_3x3() @ Vector((0, 0, 1))
    side_v = a.M.to_3x3() @ Vector((1, 0, 0))
    floor = a.hips_w.z - 0.12
    for side, sg in (("Left", 1), ("Right", -1)):
        f_ = a.hips_w - body * 0.86 + side_v * sg * 0.25; f_.z = floor + 0.08
        a.foot(side, f_, tuple(Vector((0, 0, -1)) - body * 0.3), pole=tuple(Vector((0, 0, 1))))
        h = a.hips_w + body * 0.45 + side_v * sg * 0.55; h.z = floor + 0.04
        if side == "Right" and thumb > 0:
            h = a.hips_w + body * 0.75 + side_v * sg * 0.35 + Vector((0, 0, 0.35 * thumb))
            a.hand(side, h, pole=tuple(Vector((0, 0, -1))), dir_world=Vector((0, 0, 1)))
        else:
            a.hand(side, h, pole=tuple(Vector((0, 0, 1))), dir_world=body * 0.5 + side_v * sg)
    fingers(a.arm, 0.3)
    if thumb > 0:
        import posing
        from mathutils import Quaternion
        posing.curl_fingers(a.arm, "Right", 1.4)                       # a fist...
        a.arm.pose.bones["mixamorig:RightHandThumb2"].rotation_quaternion = Quaternion()   # ...thumb up
        posing._update()
    head(a.arm, 25 * thumb, 0, 0)
