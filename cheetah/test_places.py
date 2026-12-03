"""Check renders of the four places with the runner (and the cheetah on the savanna and plains).
usage: python3 -I test_places.py [W H]   -> $QS_SCRATCH/stills/place_*.png and places_sheet.png"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE] + [os.path.join(HERE, "..", d) for d in ("rootcellar", "snowshelter", "votedout", "nobody3d", "pool", "quicksand")]
import bpy
from mathutils import Vector
import actor as A
import places as PL
import cast_ch, cat as C, poses_ch as PO

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
R = PL.build_all()
run = A.Actor(cast_ch.runner())
cheetah = C.build()
cd = bpy.data.cameras.new("C"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24; cd.lens = 30
cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam); sc.camera = cam
W, H = (int(sys.argv[1]), int(sys.argv[2])) if len(sys.argv) > 2 else (270, 480)
A.render_settings(W, H, 10); sc.render.use_persistent_data = False
sc.view_settings.exposure = -0.3
out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
tags = []
for fr, place in enumerate(("sav", "track", "hill", "dusk"), 1):
    o = PL.origin(place)
    p = o + Vector((0, 0, 0)); p.z = PL.floor_z(place, p)
    run.pose(fr, p + Vector((0, 0, PO.hip_bob(0.2))), 90, lambda a: PO.sprint(a, 0.2, floor=lambda q, pl=place: PL.floor_z(pl, q)))
    C.pose_cat(cheetah, fr, o + Vector((-3.5 if place in ("sav", "dusk") else 500, 0.9, 0)), 0, C.gallop(0.3))
    PL.light_key(R["W"], fr, place)
    tags.append(place)
for fr, place in enumerate(tags, 1):
    sc.frame_set(fr)
    o = PL.origin(place)
    loc = o + Vector((2.5, -6.0, 1.3)); tgt = o + Vector((-0.8, 0, 0.9))
    if place == "hill":
        loc.z += 0.6; tgt.z += 0.1
    cam.location = loc; cam.rotation_euler = A.look_at(loc, tgt)
    sc.render.filepath = os.path.join(out, f"place_{place}.png")
    bpy.ops.render.render(write_still=True)
from PIL import Image
ims = [Image.open(os.path.join(out, f"place_{t}.png")) for t in tags]
w_, h_ = ims[0].size
sheet = Image.new("RGB", (w_ * 4, h_))
for i, im in enumerate(ims):
    sheet.paste(im, (i * w_, 0))
sheet.save(os.path.join(out, "places_sheet.png"))
