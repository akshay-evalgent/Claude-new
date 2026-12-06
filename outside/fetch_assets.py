"""Download the CC0 Poly Haven assets the don't-look-outside short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "leafy_grass": "2k",              # lawns
    "asphalt_02": "2k",               # the street
    "concrete_pavement": "2k",        # sidewalks, the driveway, the porch
    "exterior_wall_cladding": "2k",   # siding
    "weathered_plank_siding": "2k",   # a neighbour's siding
    "grey_roof_tiles": "2k",          # roofs
    "red_brick_03": "1k",             # the chimney
    "weathered_brown_planks": "2k",   # the boards over the windows
    "fine_grained_wood": "1k",        # doors, trim, the sign
    "painted_plaster_wall": "2k",     # inside walls
    "laminate_floor_02": "2k",        # floors
    "dirty_carpet": "1k",             # the rug
    "velour_velvet": "1k",            # curtains
    "rough_concrete": "1k",           # foundations
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"kloofendal_48d_partly_cloudy_puresky": "2k", "qwantani_morning_puresky": "2k",
         "qwantani_dusk_2_puresky": "2k", "kloppenheim_02_puresky": "2k"}
MODELS = ["sofa_02", "CoffeeTable_01", "throw_pillows_01", "potted_plant_02", "side_table_01", "street_lamp_01",
          "fire_hydrant", "shrub_01", "shrub_02", "shrub_04", "cross_pein_hammer", "flood_lights", "security_light",
          "picke_dirty_01", "metal_trash_can", "Rockingchair_01", "tree_small_02", "jacaranda_tree", "trashbag",
          "planter_box_01", "television_02", "wooden_ladder"]


def get(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0:
        return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": "asset-fetch"})
    with urllib.request.urlopen(req, timeout=300) as r, open(dst, "wb") as f:
        f.write(r.read())


def files(name):
    req = urllib.request.Request(API + name, headers={"User-Agent": "asset-fetch"})
    return json.load(urllib.request.urlopen(req, timeout=60))


if __name__ == "__main__":
    for name, res in TEXTURES.items():
        d = files(name)
        for key, short in MAPS.items():
            if key in d and res in d[key]:
                entry = d[key][res].get("jpg") or d[key][res].get("png")
                get(entry["url"], os.path.join(OUT, "tex", name, f"{short}.{entry['url'].rsplit('.', 1)[1]}"))
        print("texture", name)
    for name, res in HDRIS.items():
        get(files(name)["hdri"][res]["hdr"]["url"], os.path.join(OUT, "hdri", name + ".hdr"))
        print("hdri", name)
    for name in MODELS:
        d = files(name)
        if "gltf" not in d:
            print("no gltf, skipped:", name)
            continue
        g = d["gltf"]["1k"]["gltf"]
        base = os.path.join(OUT, "models", name)
        get(g["url"], os.path.join(base, name + ".gltf"))
        for rel, inc in g.get("include", {}).items():
            get(inc["url"], os.path.join(base, rel))
        print("model", name)
