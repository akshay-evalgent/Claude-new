"""Check renders of the street and the house (no cast): python3 -I test_set.py NAME ... [--res W H --samples N]
NAMEs are the views below, or x,y,z@lx,ly,lz@lens for a free camera."""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "quicksand"), os.path.join(HERE, "..", "tomato")]
import bpy
from mathutils import Vector

import sets as S
import street as ST
import house as HS
import fort as FT
import timeline as TL
sys.path.insert(0, os.path.join(HERE, "..", "lightning"))
import car as CAR

SCRATCH = os.environ["QS_SCRATCH"]
VIEWS = {
    "front": ((2.0, 4.0, 2.2), (0.5, -14.0, 3.2), 22),
    "street": ((-14.0, 1.0, 6.0), (6.0, 2.0, 1.5), 20),
    "far": ((0.0, -6.0, 1.7), (0.0, 13.0, 2.4), 24),
    "air": ((3.0, -2.0, 30.0), (1.0, -6.0, 0.0), 18),
    "living": ((-1.3, -18.6, 1.75), (-5.6, -15.0, 1.2), 16),
    "tv": ((-0.9, -17.8, 1.5), (-5.0, -15.6, 1.3), 20),
    "kitchen": ((-1.0, -19.6, 1.6), (-5.0, -22.6, 1.2), 16),
    "hall": ((-0.4, -18.6, 1.3), (0.2, -13.2, 1.35), 16),
    "fridge": ((-5.3, -19.25, 1.65), (-4.0, -22.0, 1.5), 16),
}


def lighting(sun_az=70.0, sun_el=42.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("Sky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(S.A, "hdri", "kloofendal_48d_partly_cloudy_puresky.hdr"))
    nt.links.new(env.outputs["Color"], nt.nodes["Background"].inputs["Color"])
    nt.nodes["Background"].inputs["Strength"].default_value = 1.0
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun)
    sun.data.energy = 3.8; sun.data.angle = math.radians(1.0)
    d = Vector((math.cos(math.radians(sun_el)) * math.cos(math.radians(sun_az)), math.cos(math.radians(sun_el)) * math.sin(math.radians(sun_az)),
                math.sin(math.radians(sun_el))))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()


def main():
    args = sys.argv[1:]
    w_, h_, smp = 360, 640, 16
    if "--res" in args:
        i = args.index("--res"); w_, h_ = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
    if "--samples" in args:
        i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = {}
    R = ST.build_all(M)
    H = HS.build_all(M)
    if "--fort" in args or "--cast" in args:
        D = FT.build_all(M, H, TL.F)
        c = CAR.build_car("Car", (0.55, 0.06, 0.05), S.collection("Cars"), rain=False)
        for k in ("head", "tail"):
            c["mats"][k].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
        for o in list(c["root"].children_recursive):
            if o.type == "LIGHT":
                bpy.data.objects.remove(o, do_unlink=True)
        c["root"].location = FT.CAR_AT; c["root"].rotation_euler = (0, 0, math.radians(FT.CAR_YAW))
    if "--cast" in args:
        import cast as CA
        C = CA.build()
        for i, (k, ch) in enumerate(C.items()):
            ch["arm"].location = (-2.0 + i * 0.9, -9.0, 0.0)
    for flag in ("--fort", "--cast"):
        if flag in args:
            args.remove(flag)
    if "--frame" in args:
        i = args.index("--frame"); bpy.context.scene.frame_set(int(args[i + 1])); del args[i:i + 2]
    lighting()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = smp
    sc.cycles.use_denoising = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = w_, h_
    if os.environ.get("THREADS"):
        sc.render.threads_mode = "FIXED"; sc.render.threads = int(os.environ["THREADS"])
    out = os.path.join(SCRATCH, "test"); os.makedirs(out, exist_ok=True)
    for a in args or list(VIEWS):
        if "@" in a:
            lo, lk, ln = a.split("@"); lo = Vector(eval(lo)); lk = Vector(eval(lk)); ln = float(ln); tag = "free_" + a.split("@")[0].replace(",", "_")
        else:
            lo, lk, ln = VIEWS[a]; lo, lk = Vector(lo), Vector(lk); tag = a
        cd = bpy.data.cameras.new("C"); cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0; cd.lens = ln; cd.clip_start = 0.02
        cam = bpy.data.objects.new("C", cd); sc.collection.objects.link(cam)
        cam.location = lo; cam.rotation_euler = (lk - lo).to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        sc.render.filepath = os.path.join(out, tag + ".png")
        bpy.ops.render.render(write_still=True)
    print("done")


if __name__ == "__main__":
    main()
