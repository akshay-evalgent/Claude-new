"""Check render of the cast in a neutral studio: python3 -I test_cast.py [names...] [--res W H] [--samples N]"""
import math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "pool"), os.path.join(HERE, "..", "quicksand")]
import bpy
from mathutils import Vector

import sets as S
import cast
import actor as A


def main():
    args = sys.argv[1:]
    w, h, smp = 540, 960, 24
    if "--res" in args:
        i = args.index("--res"); w, h = int(args[i + 1]), int(args[i + 2]); del args[i:i + 3]
    if "--samples" in args:
        i = args.index("--samples"); smp = int(args[i + 1]); del args[i:i + 2]
    names = args or ["hero_kid", "mayor", "sister"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    w_ = bpy.data.worlds.new("W"); sc.world = w_; w_.use_nodes = True
    w_.node_tree.nodes["Background"].inputs["Color"].default_value = (0.32, 0.34, 0.38, 1)
    floor = S.grid("Floor", 30, 30, 1, 1, S.flat("floor", (0.35, 0.33, 0.3), 0.8))
    key = bpy.data.objects.new("Key", bpy.data.lights.new("Key", "AREA")); S.link(key)
    key.data.energy = 900; key.data.size = 3; key.location = (2.5, -4, 4)
    key.rotation_euler = (-(Vector((0, 0, 1)) - key.location)).to_track_quat("-Z", "Y").to_euler()
    actors = []
    for k, n in enumerate(names):
        ch = getattr(cast, n)() if not n[-1].isdigit() else getattr(cast, n[:-1])(int(n[-1]))
        a = A.Actor(ch)
        x = (k - (len(names) - 1) / 2) * 0.75
        a.pose(1, (x, 0, 0), 0, lambda a_: A.stand(a_, look=(0, 0)))
        a.face(1, smug=0.6) if k == 0 else a.face(1, laugh=1.0) if k == 1 else a.face(1, calm=0.3)
        actors.append(a)
    cd = bpy.data.cameras.new("Cam"); cd.lens = 40; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24
    cam = bpy.data.objects.new("Cam", cd); S.link(cam); sc.camera = cam
    cam.location = (0.0, -4.2, 1.15); cam.rotation_euler = A.look_at(cam.location, (0, 0, 1.0))
    A.render_settings(w, h, smp)
    sc.frame_set(1)
    out = os.path.join(os.environ["QS_SCRATCH"], "stills"); os.makedirs(out, exist_ok=True)
    sc.render.filepath = os.path.join(out, "cast_" + "_".join(names) + ".png")
    bpy.ops.render.render(write_still=True)
    print("wrote", sc.render.filepath)


if __name__ == "__main__":
    main()
