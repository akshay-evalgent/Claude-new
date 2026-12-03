"""Download the CC0 Poly Haven assets the tomato-thief short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "leafy_grass": "2k",              # the lawn
    "farm_soil": "2k",                # the raised beds
    "brown_mud_02": "2k",             # the moat's banks, the dug earth
    "weathered_brown_planks": "2k",   # raised beds, the privacy fence
    "exterior_wall_cladding": "2k",   # the house's siding
    "concrete_pavers": "2k",          # the patio
    "grey_roof_tiles": "2k",          # roofs
    "rough_concrete": "1k",           # cinder blocks, the vault's portal
    "hessian_230": "1k",              # the scarecrow's sack head
    "gingham_check": "1k",            # the scarecrow's shirt
    "fine_grained_wood": "1k",        # doors, handles
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"qwantani_morning_puresky": "2k", "kloofendal_48d_partly_cloudy_puresky": "2k",
         "qwantani_dusk_2_puresky": "2k", "kloppenheim_02_puresky": "2k"}
MODELS = ["garden_sprinkler_01", "security_light", "security_camera_01", "gate_latch_01", "garden_gnome",
          "watering_can_metal_01", "rusted_spade_01", "cross_pein_hammer", "wooden_ladder", "outdoor_table_chair_set_01",
          "classic_laptop", "shrub_01", "shrub_02", "shrub_04", "potted_plant_02", "compost_bags", "wicker_basket_01",
          "garden_hose_wall_mounted_01", "cement_bag", "wooden_crate_01", "grass_medium_01", "garden_gloves_01"]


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
