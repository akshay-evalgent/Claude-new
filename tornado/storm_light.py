"""Storm light: an overcast sky (a Poly Haven pure sky, darkened and pushed towards the sickly green of a
supercell), a low warm sun slanting in under the storm, all with keyable strengths."""
import math, os
import bpy
import numpy as np
from mathutils import Vector

import sets as S

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
SUN_AZ, SUN_EL = 200.0, 9.0          # from the south-south-west, low (degrees; azimuth from +X towards +Y)


def storm_world(sc, hdri="overcast_soil_puresky", strength=0.75, tint=(0.62, 0.68, 0.52)):
    w = bpy.data.worlds.new("StormSky"); sc.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes["Background"]
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(os.path.join(A, "hdri", hdri + ".hdr"), check_existing=True)
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Rotation"].default_value = (0, 0, math.radians(30.0))
    nt.links.new(tc.outputs["Generated"], mp.inputs["Vector"]); nt.links.new(mp.outputs[0], env.inputs["Vector"])
    # desaturate a little, tint, and keep the horizon brighter than the zenith (light under the storm)
    hs = nt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.7
    nt.links.new(env.outputs["Color"], hs.inputs["Color"])
    tn = S._mix(nt, 1.0, hs.outputs["Color"], tint, blend="MULTIPLY")
    nt.links.new(tn, bg.inputs["Color"])
    bg.inputs["Strength"].default_value = strength
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN")); S.link(sun, S.collection("Lights"))
    sun.data.energy = 2.4
    sun.data.color = (1.0, 0.78, 0.55)
    sun.data.angle = math.radians(2.0)
    aim_sun(sun, SUN_AZ, SUN_EL)
    return {"world": w, "bg": bg.inputs["Strength"], "sun": sun}


def aim_sun(sun, az, el):
    d = Vector((math.cos(math.radians(el)) * math.cos(math.radians(az)),
                math.cos(math.radians(el)) * math.sin(math.radians(az)), math.sin(math.radians(el))))
    sun.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
