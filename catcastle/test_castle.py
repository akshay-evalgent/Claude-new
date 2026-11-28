"""Check renders of the room and the castle (no cat)."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector
import sets as S
import castle as K
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.85, 0.95, 1); w.node_tree.nodes["Background"].inputs[1].default_value = 0.3
C = K.build_all()
cd = bpy.data.cameras.new("C"); cd.lens = 22; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
sc.render.engine = "CYCLES"; sc.cycles.samples = 16; sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = 360, 640
sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
out = os.path.join(os.environ["QS_SCRATCH"], "test"); os.makedirs(out, exist_ok=True)


def shoot(tag, loc, tgt, lens=22):
    cd.lens = lens
    cam.location = loc; cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(out, f"castle_{tag}.png"); bpy.ops.render.render(write_still=True)


shoot("wide", (0.9, -3.6, 1.2), (0.0, 0.4, 0.7), 20)
shoot("front", (0.0, -1.7, 0.45), (0.0, 0.4, 0.45), 26)
for o in K.FRONT:
    o.hide_render = True
shoot("cut", (0.0, -2.4, 0.8), (0.0, 0.4, 0.8), 24)
shoot("room", (2.6, -3.6, 1.5), (-1.0, 0.8, 0.6), 18)
