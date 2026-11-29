"""Christmas-light bulbs: strings of small glass bulbs whose timing lives in the mesh.

Every bulb carries per-vertex attributes that one shared material reads against a keyed clock (the
current frame), so thousands of bulbs switch on in sequence, flash to the music and black out without
a keyframe per bulb:
  on, off   frame the bulb lights / goes dark (off = 1e6 for the neighbour's battery string)
  ph        a phase in 0..1 (the chase pattern while the display flashes to the music)
  sync      1 if the bulb joins the music show
  bc        the bulb's colour
The bulbs are real emitters (they light the snow and the house around them); the glow around them is
the compositor's bloom.
"""
import math
import bmesh
import bpy
from mathutils import Vector

import sets as S

# colours of a classic multicolour string, and of white LEDs
RED, GREEN, BLUE = (1.0, 0.04, 0.02), (0.06, 1.0, 0.08), (0.05, 0.22, 1.0)
AMBER, WARM, COOL = (1.0, 0.42, 0.02), (1.0, 0.68, 0.36), (0.78, 0.88, 1.0)
MULTI = [RED, GREEN, BLUE, AMBER, WARM]
NEVER = 1.0e6

SYNC = (0, 0)          # (first, last) frame of the music show; set by the scene before materials are built
BEAT = 12.0            # frames per beat of the show
SURGE = 9              # frames of flicker before a bulb blacks out


def polyline_points(pts, spacing, offset=0.0):
    """Points every `spacing` metres along a polyline, with the direction of travel at each."""
    pts = [Vector(p) for p in pts]
    out, carry = [], offset
    for a, b in zip(pts, pts[1:]):
        seg = b - a; L = seg.length
        if L < 1e-9:
            continue
        d = seg / L
        t = carry
        while t <= L:
            out.append((a + d * t, d))
            t += spacing
        carry = t - L
    return out


def path_length(pts):
    return sum((Vector(b) - Vector(a)).length for a, b in zip(pts, pts[1:]))


_SHAPE = None


def _bulb_shape():
    """A small pointed C7-style bulb along +Z (unit size), as (verts, faces)."""
    global _SHAPE
    if _SHAPE is None:
        prof = [(0.0, -0.55), (0.38, -0.5), (0.5, -0.2), (0.48, 0.15), (0.34, 0.5), (0.14, 0.8), (0.0, 0.92)]
        seg = 6
        verts, faces = [], []
        for r, z in prof:
            for k in range(seg):
                a = 2 * math.pi * k / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
        for i in range(len(prof) - 1):
            for k in range(seg):
                a0, a1 = i * seg + k, i * seg + (k + 1) % seg
                faces.append((a0, a1, a1 + seg, a0 + seg))
        _SHAPE = (verts, faces)
    return _SHAPE


def build(name, bulbs, coll, size=0.045, mat=None):
    """bulbs: list of dicts with pos, dir (bulb axis), col, on, off, ph, sync. One mesh object."""
    sv, sf = _bulb_shape()
    nv = len(sv)
    verts, faces = [], []
    attrs = {"on": [], "off": [], "ph": [], "sync": []}
    cols = []
    up = Vector((0, 0, 1))
    for i, b in enumerate(bulbs):
        z = Vector(b.get("dir", (0, 0, -1))).normalized()
        x = z.cross(up if abs(z.dot(up)) < 0.95 else Vector((1, 0, 0))).normalized()
        y = z.cross(x)
        p = Vector(b["pos"])
        s = b.get("size", size)
        base = len(verts)
        for vx, vy, vz in sv:
            verts.append(p + (x * vx + y * vy) * s * 0.62 + z * vz * s)
        faces += [tuple(base + j for j in f) for f in sf]
        for k in attrs:
            attrs[k] += [float(b.get(k, {"on": 0.0, "off": NEVER, "ph": 0.0, "sync": 0.0}[k]))] * nv
        cols += [(*b["col"], 1.0)] * nv
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    for k, vals in attrs.items():
        a = me.attributes.new(k, "FLOAT", "POINT"); a.data.foreach_set("value", vals)
    a = me.attributes.new("bc", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", [c for t in cols for c in t])
    for p in me.polygons:
        p.use_smooth = True
    me.materials.append(mat or material())
    return S.new_obj(name, me, coll)


def wire(name, pts, coll, depth=0.0035, col=(0.01, 0.05, 0.015)):
    cu = bpy.data.curves.new(name, "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = depth; cu.bevel_resolution = 1
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, q in zip(sp.points, pts):
        p.co = (*q, 1.0)
    m = bpy.data.materials.get("BulbWire") or S.flat("BulbWire", col, 0.45)
    cu.materials.append(m)
    return S.new_obj(name, cu, coll)


# ----------------------------------------------------------------------------- the shared material
_MAT = {}


def clock(nt, last=4000):
    """A Value node that reads the current frame (two linear keys, linear extrapolation)."""
    v = nt.nodes.new("ShaderNodeValue"); v.label = "frame"
    for fr in (1, last):
        v.outputs[0].default_value = float(fr)
        v.outputs[0].keyframe_insert("default_value", frame=fr)
    return v


def _linear_clock(mat):
    import storm as ST
    for fc in ST._fcurves(mat.node_tree.animation_data.action):
        fc.extrapolation = "LINEAR"
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def material(name="Bulb", strength=10.0, glass=0.32, light=6.0):
    """strength: how bright the bulbs look to the camera (low enough to keep their colour);
    light: multiplier for the light they cast (on the snow, the walls, the car)."""
    if name in _MAT:
        return _MAT[name]
    m, nt, b = S._new_mat(name)
    M = lambda op, a, c=None, cl=False: S._math(nt, op, a, c, cl)
    t = clock(nt).outputs[0]

    def attr(n, kind="FLOAT"):
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = n; a.attribute_type = "GEOMETRY"
        return a.outputs["Fac"] if kind == "FLOAT" else a.outputs["Color"]
    on, off, ph, sync, col = attr("on"), attr("off"), attr("ph"), attr("sync"), attr("bc", "COLOR")
    lit = M("MULTIPLY", M("GREATER_THAN", t, M("SUBTRACT", on, 0.5)), M("LESS_THAN", t, M("SUBTRACT", off, 0.5)))
    # music show: a chase, each bulb on for half a beat at its own phase
    a0, a1 = SYNC
    inwin = M("MULTIPLY", M("MULTIPLY", M("GREATER_THAN", t, a0 - 0.5), M("LESS_THAN", t, a1 + 0.5)), sync)
    beat = M("FRACT", M("ADD", M("DIVIDE", M("SUBTRACT", t, a0), BEAT), ph))
    pulse = M("ADD", 0.08, M("MULTIPLY", 1.25, M("LESS_THAN", beat, 0.5)))
    show = M("ADD", M("MULTIPLY", inwin, pulse), M("SUBTRACT", 1.0, inwin))
    # surge: a few frames of flicker (and a brighter flash) before the blackout
    pre = M("MULTIPLY", M("GREATER_THAN", t, M("SUBTRACT", off, SURGE + 0.5)), M("LESS_THAN", off, NEVER * 0.5))
    flick = M("ADD", 0.15, M("MULTIPLY", 1.6, M("GREATER_THAN", M("FRACT", M("ADD", M("MULTIPLY", t, 0.37), M("MULTIPLY", ph, 7.3))), 0.4)))
    surge = M("ADD", M("MULTIPLY", pre, flick), M("SUBTRACT", 1.0, pre))
    lp = nt.nodes.new("ShaderNodeLightPath")
    cast = M("ADD", 1.0, M("MULTIPLY", M("SUBTRACT", 1.0, lp.outputs["Is Camera Ray"]), light - 1.0))
    k = M("MULTIPLY", M("MULTIPLY", M("MULTIPLY", M("MULTIPLY", lit, show), surge), strength), cast)
    nt.links.new(S._mix(nt, glass, (0.0, 0.0, 0.0), col), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 0.6
    nt.links.new(col, b.inputs["Emission Color"])
    nt.links.new(k, b.inputs["Emission Strength"])
    _linear_clock(m)
    _MAT[name] = m
    return m


def reset():
    _MAT.clear()
