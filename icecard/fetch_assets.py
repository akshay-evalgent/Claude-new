"""Download the CC0 Poly Haven assets the ice-card short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "withered_grass": "2k",           # the December lawn
    "leafy_grass": "2k",              # a little green mixed in
    "brown_mud_dry": "2k",            # the dug hole, the spoil heap
    "excavated_soil_wall": "2k",      # the sides of the pit under the shed
    "rough_concrete": "1k",           # the poured slab (wet sheen keyable)
    "hacked_concrete": "2k",          # the slab once the jackhammer has been at it
    "exterior_wall_cladding": "2k",   # the house siding
    "grey_roof_tiles": "2k",          # roofs
    "weathered_plank_siding": "2k",   # the shed
    "wood_planks_grey": "2k",         # the fence
    "wood_floor_deck": "2k",          # the deck
    "wood_floor": "2k",               # the kitchen floor
    "square_tiled_wall": "1k",        # the kitchen backsplash
    "marble_01": "1k",                # the counter tops
    "painted_plaster_wall": "1k",     # walls and ceiling
    "fine_grained_wood": "1k",        # trim, the shed door, handles
    "white_planks_clean": "1k",       # the shed's inside
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"winter_sky": "4k"}
MODELS = ["plastic_monobloc_chair_01", "rusted_spade_01", "bar_chair_round_01", "potted_plant_01", "vintage_electric_kettle",
          "wooden_cutting_board", "shrub_02", "shrub_04", "watering_can_metal_01",
          "compost_bags", "cardboard_box_01", "planter_box_01", "metal_trash_can", "wicker_basket_01"]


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
