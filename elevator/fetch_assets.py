"""Download the CC0 Poly Haven assets for "The Falling Elevator" into $QS_SCRATCH/assets
(same layout as ../doghouse/fetch_assets.py, so ../quicksand/sets.py pbr() finds them)."""
import json, os, shutil, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "brushed_concrete": "2k",   # the shaft walls
    "terrazzo_tiles": "2k",     # lobby and stairwell floor
    "concrete": "2k",           # stair treads and risers
    "metal_plate": "1k",        # car roof, machine room
    "marble_tiles": "1k",       # the car floor
    "concrete_block_wall": "2k",  # stairwell walls
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough"}
HDRIS = {"studio_small_09": "2k"}   # soft reflections for the steel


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
