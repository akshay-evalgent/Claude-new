"""December daylight: a clear winter sky (Poly Haven "winter_sky") and a low sun from the south-west of
the yard (behind the shed, over the fence), with keyable strengths."""
import math, os
import bpy
from mathutils import Vector

import sets as S

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
SUN_AZ, SUN_EL = 62.0, 19.0          # degrees; azimuth from +X towards +Y (the yard is +Y)


def world(sc, hdri="winter_sky", strength=0.9, rot=40.0):
    w = bpy.data.worlds.new("WinterSky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(A, "hdri", hdri + ".hdr"), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(rot))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs["Vector"])
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun, S.collection("Lights"))
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.86, 0.68)
    sun.data.angle = math.radians(1.5)
    aim_sun(sun, SUN_AZ, SUN_EL)
    return {"world": w, "bg": bg.inputs["Strength"], "sun": sun}


def aim_sun(sun, az, el):
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
