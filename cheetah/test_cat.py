"""Check renders of the procedural cheetah: side views across one gallop stride, the trot and lying down.
usage: python3 -I test_cat.py [W H]   -> $QS_SCRATCH/stills/cat_*.png"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [os.path.join(HERE, "..", d) for d in ("snowshelter", "votedout", "nobody3d", "pool", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import actor as A
import cat as C

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(S.A, "hdri", "countrytrax_midday.hdr"))
w.node_tree.links.new(env.outputs["Color"], w.node_tree.nodes["Background"].inputs["Color"])
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
sun.data.energy = 4.0; sun.rotation_euler = (math.radians(40), 0, math.radians(30))
S.grid("Ground", 30, 30, 1, 1, S.flat("G", (0.45, 0.36, 0.22), 0.9))
cat = C.build()
cd = bpy.data.cameras.new("C"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.lens = 50
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (320, 240)
A.render_settings(W, H, 10); sc.render.use_persistent_data = False
out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
poses = [(f"gallop{i}", C.gallop(i / 6)) for i in range(6)] + [("trot", C.trot(0.25)), ("lie", C.lie(0.0))]
for fr, (tag, P) in enumerate(poses, 1):
    C.pose_cat(cat, fr, (0, 0, 0), 0, P)
views = {"side": ((0.1, -4.2, 0.7), (0.1, 0, 0.5)), "q": ((2.6, -2.4, 1.1), (0.2, 0, 0.5))}
for fr, (tag, P) in enumerate(poses, 1):
    sc.frame_set(fr)
    for vn, (loc, tgt) in views.items():
        if vn == "q" and tag not in ("gallop0", "gallop3", "lie"):
            continue
        cam.location = loc; cam.rotation_euler = A.look_at(Vector(loc), Vector(tgt))
        sc.render.filepath = os.path.join(out, f"cat_{vn}_{tag}.png")
        bpy.ops.render.render(write_still=True)
