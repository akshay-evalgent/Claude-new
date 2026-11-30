"""Download the CC0 Poly Haven assets for "How A Hole In Your Yard Becomes A Fridge" into $QS_SCRATCH/assets
(same layout as ../doghouse/fetch_assets.py)."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "stone_wall": "2k",            # the dry-stone lining
    "excavated_soil_wall": "2k",   # the dug soil in section
    "brown_mud_dry": "1k",         # the floor and the soil heaped on the roof
    "bark_brown_02": "1k",         # the roof logs
    "brown_planks_07": "1k",       # shelves, door
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
HDRIS = {"suburban_garden": "4k",  # summer: a sunny back yard
         "snowy_park_01": "4k"}    # winter: the same idea under snow
MODELS = ["rusted_spade_01", "wicker_basket_01", "food_apple_01", "Lantern_01"]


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
        g = files(name)["gltf"]["1k"]["gltf"]
        base = os.path.join(OUT, "models", name)
        get(g["url"], os.path.join(base, name + ".gltf"))
        for rel, inc in g.get("include", {}).items():
            get(inc["url"], os.path.join(base, rel))
        print("model", name)
