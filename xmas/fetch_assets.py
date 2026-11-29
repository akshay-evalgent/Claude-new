"""Download the CC0 Poly Haven assets the Christmas lights short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "snow_02": "2k",                  # lawns, roofs, drifts
    "asphalt_snow": "2k",             # the street
    "weathered_plank_siding": "2k",   # house siding (repainted in the shader)
    "grey_roof_01": "2k",             # roof shingles where the snow is thin
    "concrete_floor_painted": "1k",   # sidewalk, driveway, porch
    "painted_brick": "1k",            # chimneys and foundations
    "fine_grained_wood": "1k",        # doors, posts, railings
    "asphalt_02": "2k",               # (the shared car code expects these two)
    "fabric_leather_02": "1k",
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"kloppenheim_02_puresky": "2k"}
MODELS = ["fir_sapling_medium", "fir_tree_01", "street_lamp_01", "Rockingchair_01", "wooden_ladder", "fire_hydrant"]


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
