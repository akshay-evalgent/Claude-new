"""Check renders of the set: summer cutaway (pit dug, lined, roofed, stocked), outside, winter cutaway."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [os.path.join(HERE, "..", d) for d in ("snowshelter", "votedout", "nobody3d", "pool", "quicksand")]
import bpy
from mathutils import Vector
import yard as Y
import actor as A

bpy.ops.wm.read_factory_settings(use_empty=True)
R = Y.build_all()
sc = bpy.context.scene
R["fill"].data.energy = 300.0
R["food"]["lantern_light"].data.energy = 8.0
cd = bpy.data.cameras.new("C"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
A.render_settings(int(sys.argv[1]) if len(sys.argv) > 1 else 270, int(sys.argv[2]) if len(sys.argv) > 2 else 480, 10)
sc.render.use_persistent_data = False
for o in [R["props"]["stone"], R["props"]["damp"]] + list(R["props"]["bar"].children):
    o.hide_render = True
out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
for tag, loc, tgt, lens, sec, season in (("cut", (0.3, -7.5, 0.2), (0.3, 0.5, -1.0), 24, True, "summer"),
                                          ("ext", (3.5, -6.5, 2.8), (0.5, 0.5, 0.0), 24, False, "summer"),
                                          ("winter", (0.3, -7.5, 0.8), (0.3, 0.5, -0.6), 22, True, "winter")):
    for m in (R["mods"]["sec"],):
        m.show_render = sec
    for pair in R["wall_mods"]:
        pair[1].show_render = sec
    for lg in R["logs"]:
        lg.scale.y = R["log_len"]["cut" if sec else "full"]
    for o in [R["cover"]] + R["frame"]:
        o.modifiers["section"].show_render = sec
    for k, sock in R["W"]["weights"].items():
        v = 1.0 if k == season else 0.0; sock.default_value = (v, v, v, 1)
    for m in R["ground_mats"]:
        m.node_tree.nodes["Snow"].outputs[0].default_value = 1.0 if season == "winter" else 0.0
    R["snowfall"].hide_render = season != "winter"
    for c in R["callouts"].values():
        for o in c:
            o.hide_render = True
    cam.location = loc; cam.rotation_euler = A.look_at(Vector(loc), Vector(tgt)); cd.lens = lens
    sc.render.filepath = os.path.join(out, f"set_{tag}.png")
    bpy.ops.render.render(write_still=True)
