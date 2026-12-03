"""Check renders of the runner: side views across one sprint cycle (plus bound / jog / overstride / rest).
usage: python3 -I test_run.py [W H]   -> $QS_SCRATCH/stills/run_*.png and run_sheet.png"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [os.path.join(HERE, "..", d) for d in ("rootcellar", "snowshelter", "votedout", "nobody3d", "pool", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import actor as A
import cast_ch
import poses_ch as PO

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
env = w.node_tree.nodes.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(S.A, "hdri", "orlando_stadium.hdr"))
w.node_tree.links.new(env.outputs["Color"], w.node_tree.nodes["Background"].inputs["Color"])
w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
sun.data.energy = 3.0; sun.rotation_euler = (math.radians(40), 0, math.radians(30))
S.grid("Ground", 30, 30, 1, 1, S.flat("G", (0.5, 0.12, 0.08), 0.8))
R = A.Actor(cast_ch.runner())
cd = bpy.data.cameras.new("C"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.lens = 50
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (240, 320)
A.render_settings(W, H, 10); sc.render.use_persistent_data = False
out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
SP = PO.SPRINT
poses = [(f"s{i}", lambda a, c=i / 8: PO.sprint(a, c, SP), i / 8, SP, False) for i in range(8)]
poses += [("bound", lambda a: PO.sprint(a, 0.4, PO.BOUND), 0.4, PO.BOUND, False),
          ("over", lambda a: PO.sprint(a, 0.05, PO.OVER), 0.05, PO.OVER, False),
          ("jog", lambda a: PO.sprint(a, 0.3, PO.JOG), 0.3, PO.JOG, False),
          ("rest", lambda a: PO.sit_rest(a, 0.0), 0.0, SP, True)]
tags = []
xs = {}
for fr, (tag, body, c, P, seated) in enumerate(poses, 1):
    x = c / P["rate"] * PO.speed(P) if tag.startswith("s") else 0.0
    xs[tag] = x
    loc = (0, 0, 0.47) if seated else (x, 0, PO.hip_bob(c, P))
    R.pose(fr, loc, 90, body, seated=seated)
    if tag == "s0":
        R.face(fr, effort=1.0)
    tags.append(tag)
for fr, tag in enumerate(tags, 1):
    sc.frame_set(fr)
    loc = (0.6, -4.6, 1.0); tgt = (0.6, 0, 0.85)
    cam.location = loc; cam.rotation_euler = A.look_at(Vector(loc), Vector(tgt))
    sc.render.filepath = os.path.join(out, f"run_{tag}.png")
    bpy.ops.render.render(write_still=True)
from PIL import Image
ims = [Image.open(os.path.join(out, f"run_{t}.png")) for t in tags]
w_, h_ = ims[0].size
sheet = Image.new("RGB", (w_ * 6, h_ * 2))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % 6) * w_, (i // 6) * h_))
sheet.save(os.path.join(out, "run_sheet.png"))
