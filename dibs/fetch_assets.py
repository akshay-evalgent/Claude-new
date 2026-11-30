"""Download the CC0 Poly Haven assets the parking-spot short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "snow_02": "2k",                  # snow cover, banks, walls, roofs
    "asphalt_snow": "2k",             # the plowed street
    "asphalt_02": "2k",               # the street in spring (the shared car code also expects it)
    "red_brick_03": "2k",             # the walk-ups
    "brown_brick_02": "2k",
    "yellow_bricks": "2k",
    "concrete_pavement": "2k",        # sidewalks
    "rough_concrete": "1k",           # limestone trim, stoops, curbs
    "withered_grass": "2k",           # the parkway in spring
    "fine_grained_wood": "1k",        # doors, the gate
    "fabric_leather_02": "1k",        # (car seats)
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"kloofendal_overcast_puresky": "2k", "syferfontein_18d_clear_puresky": "2k",
         "kloppenheim_02_puresky": "2k", "qwantani_morning_puresky": "2k"}
MODELS = ["plastic_monobloc_chair_01", "Sofa_01", "sofa_02", "sofa_03", "WoodenTable_01", "small_wooden_table_01",
          "fire_hydrant", "street_lamp_02", "street_lamp_01", "metal_trash_can", "garden_hose_wall_mounted_01"]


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
