"""Download the CC0 Poly Haven assets the tornado-watch short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "leafy_grass": "2k",              # your lawn
    "withered_grass": "2k",           # the plains around
    "farm_soil": "2k",                # the field furrows, the crater
    "excavated_soil_wall": "2k",      # the sides of the clod of earth under the yard
    "gravel_road": "2k",              # the country road
    "rough_concrete": "1k",           # foundations, the poured concrete
    "exterior_wall_cladding": "2k",   # your siding
    "grey_roof_tiles": "2k",          # roofs
    "weathered_plank_siding": "2k",   # the neighbour's shed and house
    "rusty_corrugated_iron": "2k",    # the shed roof
    "long_white_tiles": "2k",         # bathroom walls
    "floor_tiles_06": "1k",           # bathroom floor
    "painted_plaster_wall": "1k",     # ceilings
    "fine_grained_wood": "1k",        # doors, trim, the fence
    "rough_linen": "1k",              # the mattress
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"overcast_soil_puresky": "4k", "kloppenheim_01_puresky": "2k"}
MODELS = ["plastic_monobloc_chair_01", "binoculars", "rubber_duck_toy", "wooden_bowl_01", "modular_electricity_poles",
          "garden_gnome", "metal_trash_can", "old_tyre", "Barrel_01", "shrub_01", "shrub_04", "tree_small_02"]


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
