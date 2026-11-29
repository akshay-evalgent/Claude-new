"""Download the CC0 Poly Haven assets for "They Voted Me Out" into $QS_SCRATCH/assets
(same layout as ../doghouse/fetch_assets.py). The home town square is ../nobody3d's set, so its
textures and the piazza HDRI are fetched here too."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "cobblestone_floor_001": "2k",  # both squares
    "brown_planks_05": "2k",        # stage, bleachers (../nobody3d/square.py)
    "velour_velvet": "1k",          # banner, skirt
    "brick_floor": "2k",            # (square.py's vault floor; built but never shown)
    "stony_dirt_path": "2k",        # the path out of town
    "sparse_grass": "2k",           # the night field, the hilltop
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
HDRIS = {"piazza_bologni": "4k",            # home
         "castle_zavelstein_cellar": "1k",  # (square.py's world loads it; unused here)
         "sunset_meadow_path": "4k",        # leaving at dusk
         "qwantani_night": "4k",            # walking all night
         "blaubeuren_hillside": "4k",       # the town in the valley at sunrise
         "cobblestone_parish_road": "4k"}   # the other town
MODELS = ["treasure_chest", "wooden_crate_01"]   # square.py's vault props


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
