"""Check renders of the cat in its poses."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import catmodel as CM

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
cat = CM.Cat("Cat", fur="--nofur" not in sys.argv)
S.box("Floor", (-3, -3, -0.01), (3, 3, 0), S.flat("F", (0.55, 0.5, 0.45), 0.8))
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.75, 0.8, 0.9, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); sc.collection.objects.link(sun)
sun.data.energy = 3.5; sun.rotation_euler = (math.radians(50), 0, math.radians(-40))
cd = bpy.data.cameras.new("C"); cd.lens = 70; cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = 24; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 480, 480
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
out = os.path.join(os.environ["QS_SCRATCH"], "test"); os.makedirs(out, exist_ok=True)
poses = [("stand", lambda: CM.stand(cat)), ("sit", lambda: CM.sit(cat)), ("loaf", lambda: CM.loaf(cat)),
         ("walk", lambda: CM.walk(cat, 0.3)), ("crouch", lambda: CM.crouch(cat)), ("leap", lambda: CM.leap(cat))]
views = {"side": ((1.25, 0.05, 0.3), (0, 0.0, 0.17)), "headside": ((0.6, 0.3, 0.33), (0, 0.25, 0.3)), "back": ((0.3, -0.9, 0.5), (0, 0.1, 0.25)), "front34": ((0.55, 0.95, 0.38), (0, 0.08, 0.2)),
         "face": ((0.12, 0.62, 0.34), (0, 0.25, 0.3)), "ears": ((0.25, 0.5, 0.5), (0, 0.255, 0.34)),
         "wide": ((1.6, -0.6, 0.45), (0, -0.12, 0.2))}
which = [a for a in sys.argv[1:] if not a.startswith("--")] or ["stand", "sit", "loaf", "walk", "crouch", "leap"]
for name, fn in poses:
    if name not in which:
        continue
    fn(); bpy.context.view_layer.update()
    vlist = sys.argv[sys.argv.index("--views") + 1].split(",") if "--views" in sys.argv else (("side", "front34") if name != "stand" else ("side", "front34", "face"))
    for vn in vlist:
        loc, tgt = views[vn]
        cd.lens = {"face": 85, "ears": 85, "wide": 50}.get(vn, 70)
        cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, f"cat_{name}_{vn}.png")
        bpy.ops.render.render(write_still=True)
