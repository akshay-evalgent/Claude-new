# Blender 4.2 scene for "Never Plug the Pipe on Your Water Heater"
# Run: blender -b -P scene.py -- [--preview] [--frames a b]
import bpy, bmesh, math, json, random, sys, os
from mathutils import Vector, Euler

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "..", "assets")
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
PREVIEW = "--preview" in ARGS
FPS = 24
random.seed(7)

T = json.load(open(os.path.join(HERE, "timings.json")))
SEG = [s["start"] for s in T["segments"]]
END = T["duration"] + 1.0
F = lambda t: int(round(t * FPS)) + 1  # seconds -> frame

# shot boundaries (seconds): s1 | s2 | s3 | s4+s5 | s6 | s7 | s8 | s9 | s10 | s11
SH = {
    "drip": (0, SEG[1]), "cut": (SEG[1], SEG[2]), "burner": (SEG[2], SEG[3]),
    "heat": (SEG[3], SEG[5]), "split": (SEG[5], SEG[6]), "roof": (SEG[6], SEG[7]),
    "valve": (SEG[7], SEG[8]), "valvecut": (SEG[8], SEG[9]), "drip2": (SEG[9], SEG[10]),
    "wide": (SEG[10], END),
}

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
sc.frame_start, sc.frame_end = 1, F(END)
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.render.resolution_x, sc.render.resolution_y = (304, 540) if PREVIEW else (540, 960)
sc.cycles.samples = 4 if PREVIEW else 8
sc.cycles.adaptive_threshold = 0.05
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 4
sc.cycles.diffuse_bounces = 2
sc.cycles.glossy_bounces = 2
sc.cycles.transmission_bounces = 4
sc.cycles.volume_bounces = 0
sc.cycles.transparent_max_bounces = 8
sc.cycles.caustics_reflective = False
sc.cycles.caustics_refractive = False
sc.cycles.volume_step_rate = 4
sc.cycles.volume_max_steps = 64
sc.render.use_persistent_data = True
sc.render.use_overwrite = False
sc.render.use_placeholder = True
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 94

# ---------------------------------------------------------------- helpers
def link(ob):
    for c in ob.users_collection: c.objects.unlink(ob)
    sc.collection.objects.link(ob)
    return ob

def pmat(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, emit=None, estr=0.0, coat=0.0, trans=0.0, alpha=1.0, ior=1.45):
    m = bpy.data.materials.new(name); m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Transmission Weight"].default_value = trans
    p.inputs["IOR"].default_value = ior
    p.inputs["Alpha"].default_value = alpha
    if emit:
        p.inputs["Emission Color"].default_value = (*emit, 1)
        p.inputs["Emission Strength"].default_value = estr
    return m

def emat(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs[0].default_value = (*color, 1); e.inputs[1].default_value = strength
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(e.outputs[0], o.inputs[0])
    return m

def vmat(name, color=(1, 1, 1), density=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    v = nt.nodes.new("ShaderNodeVolumePrincipled")
    v.inputs["Color"].default_value = (*color, 1); v.inputs["Density"].default_value = density
    # soft falloff toward sphere edge
    tc = nt.nodes.new("ShaderNodeTexCoord"); vl = nt.nodes.new("ShaderNodeVectorMath"); vl.operation = "LENGTH"
    nt.links.new(tc.outputs["Object"], vl.inputs[0])
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 3
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    sub = nt.nodes.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.inputs[0].default_value = 1.0
    nt.links.new(vl.outputs["Value"], sub.inputs[1])
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(sub.outputs[0], mul.inputs[0]); nt.links.new(nz.outputs["Fac"], mul.inputs[1])
    mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = density * 3
    mul2.use_clamp = False
    nt.links.new(mul.outputs[0], mul2.inputs[0]); nt.links.new(mul2.outputs[0], v.inputs["Density"])
    o = nt.nodes.new("ShaderNodeOutputMaterial"); nt.links.new(v.outputs[0], o.inputs["Volume"])
    return m

def cyl(r, h, loc, mat=None, verts=48, rot=(0, 0, 0), name="cyl", smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, vertices=verts, rotation=rot)
    o = bpy.context.object; o.name = name
    if smooth: bpy.ops.object.shade_auto_smooth(angle=0.6)
    if mat: o.data.materials.append(mat)
    return o

def box(size, loc, mat=None, rot=(0, 0, 0), name="box", bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel:
        m = o.modifiers.new("bev", "BEVEL"); m.width = bevel; m.segments = 3
    if mat: o.data.materials.append(mat)
    return o

def sphere(r, loc, mat=None, name="sph", sub=3):
    bpy.ops.mesh.primitive_ico_sphere_add(radius=r, location=loc, subdivisions=sub)
    o = bpy.context.object; o.name = name
    bpy.ops.object.shade_smooth()
    if mat: o.data.materials.append(mat)
    return o

def key(ob, attr, frame, value, interp=None):
    setattr(ob, attr, value); ob.keyframe_insert(attr, frame=frame)
    if interp and ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            if fc.data_path == attr:
                for k in fc.keyframe_points:
                    if int(k.co[0]) == frame: k.interpolation = interp

def nkey(sock, frame, value):
    sock.default_value = value; sock.keyframe_insert("default_value", frame=frame)

def hide_between(ob, visible_ranges):
    """visible_ranges: list of (t0,t1) seconds; hidden elsewhere."""
    ob.hide_render = True; ob.keyframe_insert("hide_render", frame=1)
    for t0, t1 in visible_ranges:
        ob.hide_render = False; ob.keyframe_insert("hide_render", frame=F(t0))
        ob.hide_render = True; ob.keyframe_insert("hide_render", frame=F(t1))

def const_interp(ob):
    if ob.animation_data and ob.animation_data.action:
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = "CONSTANT"

# ---------------------------------------------------------------- world
world = bpy.data.worlds.new("world"); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; wn["Background"].inputs[0].default_value = (0.012, 0.016, 0.03, 1)
wn["Background"].inputs[1].default_value = 1.0

# ---------------------------------------------------------------- materials
concrete = bpy.data.materials.new("concrete"); concrete.use_nodes = True
nt = concrete.node_tree; p = nt.nodes["Principled BSDF"]
nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6; nz.inputs["Detail"].default_value = 10
cr = nt.nodes.new("ShaderNodeValToRGB"); cr.color_ramp.elements[0].color = (0.09, 0.09, 0.095, 1); cr.color_ramp.elements[1].color = (0.24, 0.235, 0.23, 1)
nt.links.new(nz.outputs["Fac"], cr.inputs[0]); nt.links.new(cr.outputs[0], p.inputs["Base Color"])
p.inputs["Roughness"].default_value = 0.55
bm_ = nt.nodes.new("ShaderNodeBump"); bm_.inputs["Strength"].default_value = 0.25
nt.links.new(nz.outputs["Fac"], bm_.inputs["Height"]); nt.links.new(bm_.outputs[0], p.inputs["Normal"])

block = bpy.data.materials.new("cinderblock"); block.use_nodes = True
nt = block.node_tree; p = nt.nodes["Principled BSDF"]
br = nt.nodes.new("ShaderNodeTexBrick"); br.inputs["Scale"].default_value = 2.2
br.inputs["Color1"].default_value = (0.2, 0.2, 0.195, 1); br.inputs["Color2"].default_value = (0.16, 0.16, 0.155, 1)
br.inputs["Mortar"].default_value = (0.1, 0.1, 0.1, 1); br.inputs["Mortar Size"].default_value = 0.012
br.offset = 0.5; br.squash = 1.0
tc = nt.nodes.new("ShaderNodeTexCoord"); bmap = nt.nodes.new("ShaderNodeMapping"); bmap.inputs["Rotation"].default_value = (math.pi / 2, 0, 0)
nt.links.new(tc.outputs["Object"], bmap.inputs["Vector"]); nt.links.new(bmap.outputs[0], br.inputs["Vector"])
nt.links.new(br.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.85
bb = nt.nodes.new("ShaderNodeBump"); bb.inputs["Strength"].default_value = 0.4; bb.invert = True
nt.links.new(br.outputs["Fac"], bb.inputs["Height"]); nt.links.new(bb.outputs[0], p.inputs["Normal"])

copper = pmat("copper", (0.95, 0.45, 0.25), rough=0.28, metal=1)
brass = pmat("brass", (0.95, 0.72, 0.3), rough=0.25, metal=1)
steel = pmat("steel", (0.62, 0.63, 0.65), rough=0.35, metal=1)
darkplastic = pmat("darkplastic", (0.03, 0.03, 0.035), rough=0.35)
redplastic = pmat("red", (0.6, 0.03, 0.02), rough=0.3)
waterdrop = pmat("drop", (0.8, 0.9, 1.0), rough=0.02, trans=1.0, ior=1.33)
puddle_m = pmat("puddle", (0.13, 0.13, 0.135), rough=0.02, coat=1.0)

# heater shell: enamel that fades to a glassy cutaway
shell_m = bpy.data.materials.new("shell"); shell_m.use_nodes = True
nt = shell_m.node_tree; p = nt.nodes["Principled BSDF"]; out = nt.nodes["Material Output"]
p.inputs["Base Color"].default_value = (0.78, 0.77, 0.72, 1); p.inputs["Roughness"].default_value = 0.28; p.inputs["Coat Weight"].default_value = 0.6
tr = nt.nodes.new("ShaderNodeBsdfTransparent")
gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.05
fr = nt.nodes.new("ShaderNodeLayerWeight"); fr.inputs["Blend"].default_value = 0.25
mixg = nt.nodes.new("ShaderNodeMixShader")  # glassy ghost = transparent + fresnel glossy
nt.links.new(fr.outputs["Fresnel"], mixg.inputs[0]); nt.links.new(tr.outputs[0], mixg.inputs[1]); nt.links.new(gl.outputs[0], mixg.inputs[2])
SHELL_MIX = nt.nodes.new("ShaderNodeMixShader")
nt.links.new(p.outputs[0], SHELL_MIX.inputs[1]); nt.links.new(mixg.outputs[0], SHELL_MIX.inputs[2])
nt.links.new(SHELL_MIX.outputs[0], out.inputs[0])

label_m = bpy.data.materials.new("label"); label_m.use_nodes = True
nt = label_m.node_tree; p = nt.nodes["Principled BSDF"]
img = nt.nodes.new("ShaderNodeTexImage"); img.image = bpy.data.images.load(os.path.join(ASSETS, "label.png"))
nt.links.new(img.outputs["Color"], p.inputs["Base Color"]); p.inputs["Roughness"].default_value = 0.4
LABEL_MIX = nt.nodes.new("ShaderNodeMixShader"); tr2 = nt.nodes.new("ShaderNodeBsdfTransparent")
nt.links.new(p.outputs[0], LABEL_MIX.inputs[1]); nt.links.new(tr2.outputs[0], LABEL_MIX.inputs[2])
nt.links.new(LABEL_MIX.outputs[0], nt.nodes["Material Output"].inputs[0])

water_m = bpy.data.materials.new("water"); water_m.use_nodes = True
nt = water_m.node_tree; WP = nt.nodes["Principled BSDF"]
WP.inputs["Base Color"].default_value = (0.05, 0.25, 0.6, 1); WP.inputs["Roughness"].default_value = 0.08
WP.inputs["Coat Weight"].default_value = 1.0; WP.inputs["Subsurface Weight"].default_value = 0.3
WP.inputs["Emission Color"].default_value = (0.1, 0.4, 1.0, 1); WP.inputs["Emission Strength"].default_value = 0.15
wnz = nt.nodes.new("ShaderNodeTexNoise"); wnz.inputs["Scale"].default_value = 9; wnz.inputs["Detail"].default_value = 4
wbump = nt.nodes.new("ShaderNodeBump"); wbump.inputs["Strength"].default_value = 0.15
nt.links.new(wnz.outputs["Fac"], wbump.inputs["Height"]); nt.links.new(wbump.outputs[0], WP.inputs["Normal"])
# animate shimmer
mapn = nt.nodes.new("ShaderNodeMapping"); tcw = nt.nodes.new("ShaderNodeTexCoord")
nt.links.new(tcw.outputs["Object"], mapn.inputs["Vector"]); nt.links.new(mapn.outputs[0], wnz.inputs["Vector"])
nkey(mapn.inputs["Location"], 1, (0, 0, 0)); nkey(mapn.inputs["Location"], F(END), (0, 0, 6))

flame_m = bpy.data.materials.new("flame"); flame_m.use_nodes = True
nt = flame_m.node_tree; nt.nodes.clear()
FE = nt.nodes.new("ShaderNodeEmission"); FE.inputs[0].default_value = (0.0, 0.15, 1.0, 1); FE.inputs[1].default_value = 0.6
ftr = nt.nodes.new("ShaderNodeBsdfTransparent"); flw = nt.nodes.new("ShaderNodeLayerWeight"); flw.inputs["Blend"].default_value = 0.6
fmx = nt.nodes.new("ShaderNodeMixShader"); nt.links.new(flw.outputs["Facing"], fmx.inputs[0])
nt.links.new(FE.outputs[0], fmx.inputs[1]); nt.links.new(ftr.outputs[0], fmx.inputs[2])
nt.links.new(fmx.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0])

steam_m = vmat("steam", (1, 1, 1), 1.2)

# ================================================================= SET A: basement (origin)
bpy.ops.mesh.primitive_plane_add(size=12, location=(0, 0, 0)); floor = bpy.context.object; floor.data.materials.append(concrete)
wall = box((8, 0.2, 4), (0, 0.75, 2), block, name="backwall")
wall2 = box((8, 0.2, 4), (0, 0, 0), block, name="sidewall"); wall2.rotation_euler = (0, 0, math.pi / 2); wall2.location = (-1.25, 0, 2)
ceil = box((8, 8, 0.1), (0, 0, 2.75), concrete, name="ceiling")
# joists
for i in range(6): box((0.06, 8, 0.2), (-1.0 + i * 0.5, 0, 2.6), pmat(f"wood{i}", (0.35, 0.22, 0.12), 0.8), name="joist")

H0, H1, R = 0.06, 1.5, 0.28
shell = cyl(R, H1 - H0, (0, 0, (H0 + H1) / 2), shell_m, verts=96, name="shell")
cap = cyl(R + 0.006, 0.05, (0, 0, H1 + 0.02), shell_m, verts=96, name="cap")
base = cyl(R + 0.006, 0.06, (0, 0, 0.03), darkplastic, verts=96, name="base")
flue = cyl(0.075, 1.1, (0, 0, H1 + 0.6), steel, name="flue")
hood = cyl(0.13, 0.12, (0, 0, H1 + 0.18), steel, name="hood")
for sx in (-0.17, 0.17):
    cyl(0.013, 1.1, (sx, 0.04, H1 + 0.55), copper, name="supply")
    cyl(0.022, 0.06, (sx, 0.04, H1 + 0.06), brass, name="nipple")
# T&P valve + discharge pipe (right side, facing camera a bit)
TPZ = 1.36
tp_body = cyl(0.026, 0.08, (R + 0.035, -0.06, TPZ), brass, rot=(0, math.pi / 2, 0), name="tp_body")
tp_bonnet = cyl(0.018, 0.06, (R + 0.06, -0.06, TPZ + 0.04), brass, name="tp_bonnet")
tp_lever = box((0.07, 0.012, 0.01), (R + 0.06, -0.06, TPZ + 0.075), brass, rot=(0, -0.3, 0), name="tp_lever")
PX = R + 0.085
pipe_h = cyl(0.012, 0.05, (PX - 0.01, -0.06, TPZ), copper, rot=(0, math.pi / 2, 0), name="pipe_h")
elbow = sphere(0.016, (PX + 0.012, -0.06, TPZ), copper, name="elbow")
PIPE_END = 0.16
pipe_v = cyl(0.012, TPZ - PIPE_END, (PX + 0.012, -0.06, (TPZ + PIPE_END) / 2), copper, name="pipe_v")
pipe_lip = cyl(0.0135, 0.008, (PX + 0.012, -0.06, PIPE_END), copper, name="pipe_lip")
DRIP = Vector((PX + 0.012, -0.06, PIPE_END - 0.006))
puddle = cyl(0.04, 0.002, (DRIP.x + 0.01, DRIP.y - 0.01, 0.001), puddle_m, verts=32, name="puddle")
puddle.scale = (1.0, 0.75, 1)
# front controls
door = box((0.2, 0.012, 0.1), (0, -R - 0.004, 0.2), darkplastic, name="door", bevel=0.004)
gasvalve = box((0.1, 0.07, 0.13), (0, -R - 0.03, 0.45), darkplastic, name="gasvalve", bevel=0.01)
dial = cyl(0.03, 0.02, (0, -R - 0.075, 0.47), redplastic, rot=(math.pi / 2, 0, 0), name="dial")
dial_mark = box((0.004, 0.004, 0.02), (0, -R - 0.086, 0.485), pmat("white", (0.9, 0.9, 0.9), 0.4), name="dialmark")
gasline = cyl(0.01, 0.4, (0.04, -R - 0.03, 0.45 - 0.2), steel, name="gasline")
gasline.location = (0.03, -R - 0.03, 0.45); gasline.rotation_euler = (0, math.pi / 2, 0); gasline.location.x = -0.75; gasline.scale = (1, 1, 2.6)
# label (curved via simple deform)
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, -R - 0.002, 0.92), rotation=(math.pi / 2, 0, 0))
label = bpy.context.object; label.scale = (0.17, 0.236, 1); label.data.materials.append(label_m)
# inner water column + burner
water = cyl(R - 0.035, (H1 - 0.05) - 0.16, (0, 0, (H1 - 0.05 + 0.16) / 2), water_m, verts=64, name="water")
tankwall = cyl(R - 0.03, (H1 - 0.04) - 0.15, (0, 0, (H1 - 0.04 + 0.15) / 2), pmat("tankin", (0.08, 0.09, 0.1), 0.4, 0.8), verts=64, name="tankwall")
# make tank wall open at front (so water visible) via boolean
cutter = box((1, 1, 2), (0, -0.5 + 0.003, 0.8), name="cutter"); cutter.hide_render = True; cutter.display_type = "WIRE"
bo = tankwall.modifiers.new("cut", "BOOLEAN"); bo.object = cutter; bo.operation = "DIFFERENCE"
flames = []
for i in range(14):
    a = i / 14 * math.tau
    bpy.ops.mesh.primitive_cone_add(radius1=0.011, radius2=0.0, depth=0.05, location=(math.cos(a) * 0.1, math.sin(a) * 0.1, 0.11), vertices=12)
    fo = bpy.context.object; fo.data.materials.append(flame_m); bpy.ops.object.shade_smooth(); flames.append(fo)
burner_light = bpy.ops.object.light_add(type="POINT", location=(0, -0.05, 0.13)); BL = bpy.context.object
BL.data.energy = 3; BL.data.color = (0.3, 0.5, 1.0); BL.data.shadow_soft_size = 0.05

# lights
bpy.ops.object.light_add(type="POINT", location=(-0.55, -0.7, 2.35)); bulb = bpy.context.object
bulb.data.energy = 90; bulb.data.color = (1.0, 0.72, 0.42); bulb.data.shadow_soft_size = 0.04
sphere(0.035, (-0.55, -0.7, 2.4), emat("bulbm", (1, 0.8, 0.55), 30), name="bulb")
cyl(0.004, 0.3, (-0.55, -0.7, 2.6), darkplastic, name="cord")
bpy.ops.object.light_add(type="AREA", location=(1.6, -1.2, 1.2)); fill = bpy.context.object
fill.data.energy = 10; fill.data.size = 1.5; fill.data.color = (0.45, 0.6, 1.0); fill.rotation_euler = (math.radians(80), 0, math.radians(55))
bpy.ops.object.light_add(type="AREA", location=(0.9, 0.55, 1.6)); rim = bpy.context.object
rim.data.energy = 45; rim.data.size = 0.5; rim.data.color = (0.6, 0.75, 1.0); rim.rotation_euler = (math.radians(70), 0, math.radians(125))

# drip animation: forms over 1.4s, falls in 0.25s, repeats every 2.0s
drop = sphere(0.0095, DRIP, waterdrop, name="drop", sub=3)
ring = cyl(0.01, 0.0005, (DRIP.x, DRIP.y, 0.003), pmat("ringm", (0.6, 0.7, 0.8), 0.05, coat=1), verts=32, name="ring")
t = 0.2
while t < END:
    f0, f1, f2, f3 = F(t), F(t + 1.4), F(t + 1.65), F(t + 1.66)
    key(drop, "scale", f0, (0.01, 0.01, 0.01)); key(drop, "location", f0, DRIP)
    key(drop, "scale", f1, (1, 1, 1.35)); key(drop, "location", f1, DRIP - Vector((0, 0, 0.006)))
    key(drop, "location", f2, Vector((DRIP.x, DRIP.y, 0.006))); key(drop, "scale", f2, (0.8, 0.8, 1.8))
    key(drop, "scale", f3, (0.01, 0.01, 0.01))
    key(ring, "scale", f2, (0.2, 0.2, 1)); key(ring, "scale", F(t + 2.0), (4.5, 4.5, 1))
    t += 2.0
for fc in drop.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = "QUAD"; k.easing = "EASE_IN"

# shell fade (cutaway) — opaque in drip shot, ghost from cut shot through split; opaque again at the end
s0, s1 = SH["cut"]
nkey(SHELL_MIX.inputs[0], 1, 0.0); nkey(SHELL_MIX.inputs[0], F(s0 + 0.6), 0.0); nkey(SHELL_MIX.inputs[0], F(s0 + 2.0), 1.0)
nkey(SHELL_MIX.inputs[0], F(SH["split"][1]) - 1, 1.0); nkey(SHELL_MIX.inputs[0], F(SH["split"][1]), 0.0)
nkey(LABEL_MIX.inputs[0], 1, 0.0); nkey(LABEL_MIX.inputs[0], F(s0 + 0.6), 0.0); nkey(LABEL_MIX.inputs[0], F(s0 + 1.4), 1.0)
nkey(LABEL_MIX.inputs[0], F(SH["split"][1]) - 1, 1.0); nkey(LABEL_MIX.inputs[0], F(SH["split"][1]), 0.0)
for o in (water, tankwall): hide_between(o, [(s0, SH["split"][1])])
hide_between(door, [(0, s0 + 1.0), (SH["split"][1], END + 1)])

# flames: small blue -> roaring orange during burner & heat shots
b0, b1 = SH["burner"]
for i, fo in enumerate(flames):
    key(fo, "scale", 1, (1, 1, 1)); key(fo, "scale", F(b0 + 0.8), (1, 1, 1))
    key(fo, "scale", F(b0 + 2.4), (1.6, 1.6, 3.2))
    fc = [c for c in fo.animation_data.action.fcurves if c.data_path == "scale" and c.array_index == 2][0]
    md = fc.modifiers.new("NOISE"); md.scale = 3; md.strength = 0.6; md.phase = i * 3.7
nkey(FE.inputs[0], 1, (0.0, 0.15, 1.0, 1)); nkey(FE.inputs[0], F(b0 + 0.8), (0.0, 0.15, 1.0, 1)); nkey(FE.inputs[0], F(b0 + 2.4), (1.0, 0.3, 0.02, 1))
key(BL.data, "energy", 1, 3); key(BL.data, "energy", F(b0 + 0.8), 3); key(BL.data, "energy", F(b0 + 2.4), 25)
BL.data.keyframe_insert("color", frame=F(b0 + 0.8)); BL.data.color = (1.0, 0.45, 0.1); BL.data.keyframe_insert("color", frame=F(b0 + 2.4))
# dial turns to max and stays
key(dial, "rotation_euler", F(b0 + 0.2), (math.pi / 2, 0, 0)); key(dial, "rotation_euler", F(b0 + 0.9), (math.pi / 2, 2.4, 0))

# water heats: blue -> glowing orange-red
h0, h1 = SH["heat"]
nkey(WP.inputs["Base Color"], F(h0), (0.05, 0.25, 0.6, 1)); nkey(WP.inputs["Base Color"], F(h0 + 1.6), (0.12, 0.04, 0.06, 1)); nkey(WP.inputs["Base Color"], F(h1 - 0.5), (0.5, 0.06, 0.01, 1))
nkey(WP.inputs["Emission Color"], F(h0), (0.1, 0.4, 1.0, 1)); nkey(WP.inputs["Emission Color"], F(h0 + 1.6), (0.6, 0.1, 0.05, 1)); nkey(WP.inputs["Emission Color"], F(h1 - 0.5), (1.0, 0.22, 0.02, 1))
nkey(WP.inputs["Emission Strength"], F(h0), 0.15); nkey(WP.inputs["Emission Strength"], F(h0 + 1.6), 0.1); nkey(WP.inputs["Emission Strength"], F(h1 - 0.5), 1.1)
bpy.ops.object.light_add(type="POINT", location=(0, -0.2, 0.8)); glow = bpy.context.object; glow.data.color = (1, 0.35, 0.08)
key(glow.data, "energy", 1, 0); key(glow.data, "energy", F(h0), 0); key(glow.data, "energy", F(h1 - 0.5), 60)

# steam burst on "splits"
p0, p1 = SH["split"]
tsplit = p0 + 0.75
key(glow.data, "energy", F(tsplit), 60); key(glow.data, "energy", F(tsplit + 0.12), 900); key(glow.data, "energy", F(tsplit + 1.2), 120)
glow.data.keyframe_insert("color", frame=F(tsplit)); glow.data.color = (1, 0.95, 0.9); glow.data.keyframe_insert("color", frame=F(tsplit + 0.15))
puffs = []
for i in range(16):
    d = Vector((random.uniform(-1, 1), random.uniform(-1.2, 0.3), random.uniform(-0.4, 1))).normalized()
    c = Vector((0, 0, random.uniform(0.3, 1.3)))
    o = sphere(1.0, c, steam_m, name="puff", sub=2); o.scale = (0.001,) * 3
    st = tsplit + random.uniform(0, 0.35)
    key(o, "scale", F(st) - 1, (0.001,) * 3); key(o, "location", F(st), c)
    r = random.uniform(0.18, 0.4)
    key(o, "scale", F(st + 0.5), (r,) * 3); key(o, "location", F(st + 0.5), c + d * random.uniform(0.5, 1.0))
    key(o, "scale", F(p1 + 0.2), (r * 2.0,) * 3); key(o, "location", F(p1 + 0.2), c + d * random.uniform(1.3, 2.4))
    hide_between(o, [(p0, p1)]); puffs.append(o)
hide_between(water, [(SH["cut"][0], tsplit + 0.1)])
# enamel shell fragments fly off at the split
frag_m = pmat("frag", (0.78, 0.77, 0.72), 0.3, coat=0.5)
for i in range(10):
    a_ = random.uniform(0, math.tau); z_ = random.uniform(0.3, 1.3)
    o = box((0.16, 0.012, random.uniform(0.15, 0.3)), (math.cos(a_) * R, math.sin(a_) * R, z_), frag_m, name="frag")
    o.rotation_euler = (0, 0, a_ + math.pi / 2)
    d = Vector((math.cos(a_), math.sin(a_) - 0.6, random.uniform(-0.2, 0.6))).normalized()
    key(o, "location", F(tsplit), o.location.copy()); key(o, "location", F(p1), o.location + d * random.uniform(1.5, 2.6))
    key(o, "rotation_euler", F(tsplit), o.rotation_euler.copy()); key(o, "rotation_euler", F(p1), (random.uniform(-6, 6), random.uniform(-6, 6), a_))
    hide_between(o, [(tsplit, p1)])
hide_between(shell, [(0, tsplit), (p1, END + 1)]); hide_between(cap, [(0, tsplit), (p1, END + 1)])


# ================================================================= SET B: house exterior (x=100)
HX = 100
bpy.ops.mesh.primitive_plane_add(size=80, location=(HX, 0, 0)); ground = bpy.context.object
gm = pmat("lawn", (0.03, 0.05, 0.025), 0.9); ground.data.materials.append(gm)
siding = pmat("siding", (0.2, 0.22, 0.26), 0.7)
house = box((7, 5, 3), (HX, 6, 1.5), siding, name="house")
bm = bmesh.new()
v = [bm.verts.new(p) for p in [(-3.8, -2.9, 0), (3.8, -2.9, 0), (3.8, 2.9, 0), (-3.8, 2.9, 0), (-3.8, 0, 2.1), (3.8, 0, 2.1)]]
bm.faces.new([v[0], v[1], v[5], v[4]]); bm.faces.new([v[3], v[4], v[5], v[2]]); bm.faces.new([v[0], v[4], v[3]]); bm.faces.new([v[1], v[2], v[5]])
me = bpy.data.meshes.new("roof"); bm.to_mesh(me); roof = bpy.data.objects.new("roof", me); sc.collection.objects.link(roof)
roof.location = (HX, 6, 3.0); roof.data.materials.append(pmat("shingle", (0.08, 0.07, 0.07), 0.85))
sol = roof.modifiers.new("sol", "SOLIDIFY"); sol.thickness = 0.12
winm = emat("window", (1.0, 0.68, 0.35), 4.0)
for wx in (-2.2, 2.2):
    box((1.1, 0.05, 1.2), (HX + wx, 3.48, 1.6), winm, name="win")
    box((1.25, 0.08, 0.08), (HX + wx, 3.46, 2.25), pmat("trim", (0.85, 0.85, 0.82), 0.5), name="trim")
box((1.0, 0.05, 2.1), (HX, 3.48, 1.05), pmat("doorm", (0.25, 0.08, 0.06), 0.5), name="door")
box((0.5, 0.05, 0.4), (HX - 1.0, 3.48, 0.25), emat("basewin", (1.0, 0.6, 0.3), 2.0), name="basementwin")
bpy.ops.object.light_add(type="AREA", location=(HX - 6, -4, 12)); moon = bpy.context.object
moon.data.energy = 900; moon.data.size = 6; moon.data.color = (0.55, 0.65, 1.0); moon.rotation_euler = (math.radians(30), math.radians(-25), 0)
bpy.ops.object.light_add(type="POINT", location=(HX + 4.5, 1.5, 3.5)); lamp = bpy.context.object
lamp.data.energy = 600; lamp.data.color = (1, 0.7, 0.4)
cyl(0.06, 3.5, (HX + 4.5, 1.5, 1.75), darkplastic, name="pole")
sphere(0.15, (HX + 4.5, 1.5, 3.55), emat("lampm", (1, 0.8, 0.5), 20), name="lampglobe")
# trees
for tx, ty, s in [(-7, 9, 1.2), (8, 10, 1.4), (-9, 3, 1.0)]:
    cyl(0.15, 2, (HX + tx, ty, 1), pmat("trunk", (0.1, 0.06, 0.03), 0.9), name="trunk")
    sphere(1.6 * s, (HX + tx, ty, 2.8 * s), pmat("leaves", (0.02, 0.05, 0.03), 0.9), name="tree", sub=2)
# rocket heater
r0, r1 = SH["roof"]
tl = r0 + 0.55
rocket = cyl(0.3, 1.5, (HX, 6, 2.6), pmat("rocketshell", (0.8, 0.79, 0.75), 0.3, coat=0.5), verts=48, name="rocket")
cyl(0.08, 0.5, (0, 0, 0.95), steel, name="rflue").parent = rocket
key(rocket, "location", F(r0), (HX, 6, 2.0)); key(rocket, "location", F(tl), (HX, 6, 2.0))
key(rocket, "location", F(tl + 0.25), (HX, 6, 6.5)); key(rocket, "location", F(r1 + 0.2), (HX + 0.6, 6, 28))
key(rocket, "rotation_euler", F(tl), (0, 0, 0)); key(rocket, "rotation_euler", F(r1 + 0.2), (0.25, 0.4, 2.5))
for fc in rocket.animation_data.action.fcurves:
    for k in fc.keyframe_points: k.interpolation = "LINEAR"
hide_between(rocket, [(r0, r1)])
shingle = pmat("shinglebit", (0.1, 0.09, 0.09), 0.8)
for i in range(22):
    o = box((random.uniform(0.2, 0.5), random.uniform(0.2, 0.4), 0.05), (HX, 6, 5.1), shingle, name="debris")
    d = Vector((random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(0.6, 1.6)))
    key(o, "location", F(tl), (HX + random.uniform(-0.3, 0.3), 6 + random.uniform(-0.3, 0.3), 5.05))
    key(o, "location", F(r1 + 0.2), (HX + d.x * 6, 6 + d.y * 6, 5 + d.z * 6))
    key(o, "rotation_euler", F(tl), (0, 0, 0)); key(o, "rotation_euler", F(r1 + 0.2), (random.uniform(-9, 9), random.uniform(-9, 9), 0))
    hide_between(o, [(tl, r1)])
for i in range(18):
    st = tl + i * 0.09
    z = 5.2 + i * 1.3
    o = sphere(1.0, (HX + random.uniform(-0.3, 0.3), 6, z), steam_m, name="trail", sub=2)
    key(o, "scale", F(st) - 1, (0.001,) * 3); key(o, "scale", F(st + 0.15), (0.6,) * 3); key(o, "scale", F(r1 + 0.2), (1.8,) * 3)
    hide_between(o, [(st, r1)])
bpy.ops.object.light_add(type="POINT", location=(HX, 6, 5.5)); burst = bpy.context.object; burst.data.color = (1, 0.9, 0.8)
key(burst.data, "energy", F(tl) - 1, 0); key(burst.data, "energy", F(tl + 0.1), 30000); key(burst.data, "energy", F(tl + 1.0), 2000)

# ================================================================= SET C: valve studio (x=200)
VX = 200
bpy.ops.mesh.primitive_plane_add(size=60, location=(VX, 8, 0), rotation=(math.pi / 2, 0, 0)); bd = bpy.context.object
bdm = bpy.data.materials.new("backdrop"); bdm.use_nodes = True; nt = bdm.node_tree; nt.nodes.clear()
grad = nt.nodes.new("ShaderNodeTexGradient"); grad.gradient_type = "SPHERICAL"
mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (0.08, 0.08, 0.08)
tcb = nt.nodes.new("ShaderNodeTexCoord"); nt.links.new(tcb.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], grad.inputs[0])
crb = nt.nodes.new("ShaderNodeValToRGB"); crb.color_ramp.elements[0].color = (0.004, 0.006, 0.015, 1); crb.color_ramp.elements[1].color = (0.05, 0.08, 0.16, 1)
nt.links.new(grad.outputs[0], crb.inputs[0])
emb = nt.nodes.new("ShaderNodeEmission"); nt.links.new(crb.outputs[0], emb.inputs[0]); emb.inputs[1].default_value = 1.0
nt.links.new(emb.outputs[0], nt.nodes.new("ShaderNodeOutputMaterial").inputs[0]); bd.data.materials.append(bdm)
bd.location = (VX, 8, 0); bd.scale = (1, 1, 1)
VZ = 0
inner_brass = pmat("brass_in", (0.75, 0.5, 0.2), 0.45, 1)
vparts = []
def vp(o): vparts.append(o); return o
vp(cyl(0.42, 1.0, (VX, 0, VZ), brass, verts=64, name="vbody"))                      # main body
vp(cyl(0.5, 0.25, (VX, 0, VZ - 0.62), brass, verts=6, name="vhex"))                    # hex
vp(cyl(0.3, 0.5, (VX, 0, VZ - 0.95), brass, verts=64, name="vinlet"))                   # inlet (to tank)
vp(cyl(0.3, 0.9, (VX + 0.7, 0, VZ - 0.1), brass, verts=64, rot=(0, math.pi / 2, 0), name="voutlet"))
vp(cyl(0.3, 0.7, (VX, 0, VZ + 0.85), brass, verts=64, name="vbonnet"))
vp(cyl(0.12, 2.2, (VX, 0, VZ - 2.2), steel, verts=32, name="probe"))                    # temp probe into tank
lever = box((0.9, 0.12, 0.08), (VX + 0.25, 0, VZ + 1.28), brass, name="vlever", bevel=0.02)
vparts.append(lever)
# internals
seat = cyl(0.22, 0.06, (VX, 0, VZ - 0.32), inner_brass, verts=48, name="seat")
disc = cyl(0.25, 0.1, (VX, 0, VZ - 0.24), pmat("disc", (0.15, 0.15, 0.16), 0.3, 0.6), verts=48, name="disc")
stem = cyl(0.05, 1.3, (VX, 0, VZ + 0.4), steel, verts=24, name="stem")
helix_pts = []
for i in range(6 * 24 + 1):
    a = i / 24 * math.tau; helix_pts.append((math.cos(a) * 0.2, math.sin(a) * 0.2, i / 24 * 0.15))
cd = bpy.data.curves.new("helix", "CURVE"); cd.dimensions = "3D"; spl = cd.splines.new("POLY"); spl.points.add(len(helix_pts) - 1)
for i, p in enumerate(helix_pts): spl.points[i].co = (*p, 1)
cd.bevel_depth = 0.03; cd.bevel_resolution = 3
spring = bpy.data.objects.new("spring", cd); sc.collection.objects.link(spring)
spring.location = (VX, 0, VZ - 0.18); spring.data.materials.append(steel)
# cutaway boolean on outer parts
vcut = box((3, 2, 6), (VX, -1.0 - 3.0, 0), pmat("cavity", (0.03, 0.025, 0.02), 0.6, 0.3), name="vcutter"); vcut.hide_render = True; vcut.display_type = "WIRE"
for o in vparts:
    m = o.modifiers.new("cut", "BOOLEAN"); m.object = vcut; m.operation = "DIFFERENCE"; m.solver = "EXACT"; m.material_mode = "TRANSFER"
for o in (seat,):
    m = o.modifiers.new("cut", "BOOLEAN"); m.object = vcut; m.operation = "DIFFERENCE"; m.solver = "EXACT"
# lights
bpy.ops.object.light_add(type="AREA", location=(VX - 3, -4, 3)); k1 = bpy.context.object
k1.data.energy = 1500; k1.data.size = 3; k1.data.color = (1, 0.92, 0.85); k1.rotation_euler = (math.radians(55), 0, math.radians(-35))
bpy.ops.object.light_add(type="AREA", location=(VX + 4, 2, 2)); k2 = bpy.context.object
k2.data.energy = 900; k2.data.size = 2; k2.data.color = (0.4, 0.6, 1.0); k2.rotation_euler = (math.radians(70), 0, math.radians(110))
bpy.ops.object.light_add(type="AREA", location=(VX, -6, 0)); k3 = bpy.context.object
k3.data.energy = 300; k3.data.size = 5; k3.rotation_euler = (math.radians(90), 0, 0)
v0, v1 = SH["valve"]
c0, c1 = SH["valvecut"]
key(vcut, "location", F(v0), (VX, -4.0, 0)); key(vcut, "location", F(c0), (VX, -4.0, 0)); key(vcut, "location", F(c0 + 0.8), (VX, -1.0 + 0.004, 0))
topen = c0 + 3.2  # "it pops open"
for o, dz in ((disc, 0.0), (stem, 0.0)):
    key(o, "location", F(topen - 0.1), o.location.copy()); key(o, "location", F(topen + 0.25), o.location + Vector((0, 0, 0.22)))
key(spring, "scale", F(topen - 0.1), (1, 1, 1)); key(spring, "scale", F(topen + 0.25), (1, 1, 0.72))
key(spring, "location", F(topen - 0.1), spring.location.copy()); key(spring, "location", F(topen + 0.25), spring.location + Vector((0, 0, 0.22)))
key(lever, "rotation_euler", F(topen - 0.1), (0, 0, 0)); key(lever, "rotation_euler", F(topen + 0.25), (0, -0.25, 0))
# hot jet: streaks moving up through seat and out the outlet
hot = emat("hotjet", (1.0, 0.55, 0.2), 6)
path = [Vector((VX, 0.05, VZ - 1.3)), Vector((VX, 0.05, VZ - 0.4)), Vector((VX + 0.15, 0.05, VZ - 0.1)), Vector((VX + 1.3, 0.05, VZ - 0.1)), Vector((VX + 2.6, 0.05, VZ - 0.3))]
for i in range(40):
    o = sphere(0.05, path[0], hot, name="jet", sub=2); o.scale = (1, 1, 1)
    ts = topen + 0.1 + i * 0.09
    for j, pnt in enumerate(path):
        key(o, "location", F(ts + j * 0.12), pnt + Vector((0, random.uniform(-0.05, 0.05), random.uniform(-0.05, 0.05))))
    for fc in o.animation_data.action.fcurves:
        for k in fc.keyframe_points: k.interpolation = "LINEAR"
    hide_between(o, [(ts, min(ts + 0.5, c1 + 0.2))])
# steam puffs out of outlet
for i in range(10):
    st = topen + 0.3 + i * 0.25
    o = sphere(1.0, (VX + 2.0, 0, VZ - 0.2), steam_m, name="vsteam", sub=2)
    key(o, "scale", F(st) - 1, (0.001,) * 3); key(o, "location", F(st), (VX + 1.6, 0, VZ - 0.15))
    key(o, "scale", F(st + 1.2), (0.7,) * 3); key(o, "location", F(st + 1.2), (VX + 3.2, random.uniform(-0.3, 0.3), VZ + random.uniform(-0.6, 0.4)))
    hide_between(o, [(st, c1)])

# ================================================================= cameras
def camera(name, keys, lens=50, focus=None, fstop=2.8):
    bpy.ops.object.camera_add(); c = bpy.context.object; c.name = name
    c.data.lens = lens; c.data.sensor_fit = "VERTICAL"; c.data.sensor_height = 24 * 16 / 9 * 0.75
    c.data.clip_start = 0.01
    if focus is not None:
        c.data.dof.use_dof = True; c.data.dof.aperture_fstop = fstop
        if isinstance(focus, bpy.types.Object): c.data.dof.focus_object = focus
        else: c.data.dof.focus_distance = focus
    tgt = bpy.data.objects.new(name + "_tgt", None); sc.collection.objects.link(tgt)
    tr = c.constraints.new("TRACK_TO"); tr.target = tgt; tr.track_axis = "TRACK_NEGATIVE_Z"; tr.up_axis = "UP_Y"
    for t, loc, look in keys:
        key(c, "location", F(t), Vector(loc)); key(tgt, "location", F(t), Vector(look))
    for ob in (c, tgt):
        for fc in ob.animation_data.action.fcurves:
            for k in fc.keyframe_points: k.interpolation = "BEZIER"; k.handle_left_type = k.handle_right_type = "AUTO_CLAMPED"
    return c

def mk_focus(name, loc):
    e = bpy.data.objects.new(name, None); sc.collection.objects.link(e); e.location = loc; return e

D = DRIP
cams = []
a, b = SH["drip"]
cams.append((a, camera("c_drip", [(a, (D.x + 0.2, D.y - 0.44, 0.1), (D.x - 0.01, D.y, 0.21)), (b, (D.x + 0.12, D.y - 0.27, 0.11), (D.x, D.y, 0.19))], lens=26, focus=mk_focus("f1", D), fstop=2.0)))
a, b = SH["cut"]
cams.append((a, camera("c_cut", [(a, (1.0, -2.2, 1.2), (0, 0, 0.82)), (b, (0.6, -2.0, 1.05), (0, 0, 0.8))], lens=26, focus=mk_focus("f2", (0, -0.2, 0.8)), fstop=4)))
a, b = SH["burner"]
cams.append((a, camera("c_burner", [(a, (0.22, -0.95, 0.32), (0, 0, 0.27)), (b, (0.14, -0.72, 0.3), (0, 0, 0.27))], lens=30, focus=mk_focus("f3", (0.05, -0.05, 0.12)), fstop=2.8)))
a, b = SH["heat"]
cams.append((a, camera("c_heat", [(a, (-0.5, -1.9, 0.35), (0, 0, 0.7)), (b, (-0.3, -1.7, 1.2), (0, 0, 0.85))], lens=26, focus=mk_focus("f4", (0, -0.2, 0.8)), fstop=4)))
a, b = SH["split"]
csplit = camera("c_split", [(a, (0.3, -2.1, 0.9), (0, 0, 0.8)), (b, (0.4, -2.9, 1.0), (0, 0, 0.9))], lens=24, focus=mk_focus("f5", (0, -0.2, 0.8)), fstop=5.6)
cams.append((a, csplit))
for fr in range(F(tsplit), F(tsplit + 0.8)):
    amp = 0.03 * (1 - (fr - F(tsplit)) / (0.8 * FPS))
    base_loc = csplit.location.copy()
    csplit.delta_location = (random.uniform(-amp, amp), random.uniform(-amp, amp), random.uniform(-amp, amp)); csplit.keyframe_insert("delta_location", frame=fr)
csplit.delta_location = (0, 0, 0); csplit.keyframe_insert("delta_location", frame=F(tsplit + 0.8))
a, b = SH["roof"]
cams.append((a, camera("c_roof", [(a, (HX - 3.0, -4.5, 0.8), (HX, 6, 4.0)), (b, (HX - 2.8, -4.2, 0.7), (HX + 0.3, 6, 11))], lens=20, focus=None)))
a, b = SH["valve"]
cams.append((a, camera("c_valve", [(a, (VX - 2.6, -4.6, 1.4), (VX + 0.3, 0, -0.1)), (b, (VX - 1.6, -4.2, 0.6), (VX + 0.3, 0, -0.1))], lens=40, focus=mk_focus("f7", (VX, 0, 0)), fstop=4)))
a, b = SH["valvecut"]
cams.append((a, camera("c_valvecut", [(a, (VX + 0.2, -4.8, 0.3), (VX + 0.4, 0, -0.2)), (b, (VX + 0.5, -4.2, 0.1), (VX + 0.6, 0, -0.25))], lens=32, focus=mk_focus("f8", (VX, 0, 0)), fstop=5.6)))
a, b = SH["drip2"]
cams.append((a, camera("c_drip2", [(a, (D.x - 0.25, D.y - 0.55, 0.12), (D.x, D.y, 0.12)), (b, (D.x - 0.18, D.y - 0.42, 0.1), (D.x, D.y, 0.1))], lens=50, focus=mk_focus("f9", D), fstop=1.8)))
a, b = SH["wide"]
cams.append((a, camera("c_wide", [(a, (0.55, -1.3, 0.9), (0.15, 0, 0.9)), (b, (1.1, -3.0, 1.3), (0.05, 0, 0.95))], lens=30, focus=mk_focus("f10", (0, -0.1, 0.9)), fstop=4)))
for t0, c in cams:
    m = sc.timeline_markers.new(c.name, frame=F(t0)); m.camera = c
sc.camera = cams[0][1]

# ---------------------------------------------------------------- render
out_dir = os.path.join(HERE, "frames_preview" if PREVIEW else "frames"); os.makedirs(out_dir, exist_ok=True)
sc.render.filepath = os.path.join(out_dir, "f_")
if "--save" in ARGS:
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "scene.blend"))
if "--stills" in ARGS:
    # one still per shot (middle), for composition checks
    for name, (a, b) in SH.items():
        sc.frame_set(F((a + b) / 2)); sc.render.filepath = os.path.join(out_dir, f"shot_{name}.jpg")
        bpy.ops.render.render(write_still=True)
elif "--frames" in ARGS:
    i = ARGS.index("--frames"); sc.frame_start, sc.frame_end = int(ARGS[i + 1]), int(ARGS[i + 2])
    bpy.ops.render.render(animation=True)
