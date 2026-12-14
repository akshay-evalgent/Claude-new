"""Download the CC0 Poly Haven assets the quake-house short uses into $QS_SCRATCH/assets."""
import json, os, urllib.request

OUT = os.path.join(os.environ["QS_SCRATCH"], "assets")
API = "https://api.polyhaven.com/files/"

TEXTURES = {  # name: resolution
    "asphalt_02": "2k",               # the steep street
    "concrete_pavement": "2k",        # sidewalks, curbs, the house pads
    "rough_concrete": "1k",           # foundations
    "exterior_wall_cladding": "2k",   # painted wood siding (your house, the neighbours')
    "white_stucco": "2k",             # stucco fronts down the hill
    "red_brick": "1k",                # a brick front or two
    "grey_roof_tiles": "2k",          # roofs
    "wood_floor": "2k",               # living-room floors
    "painted_plaster_wall": "1k",     # walls and ceilings inside
    "fine_grained_wood": "1k",        # trim, the TV stand
    "poly_wool_herringbone": "1k",    # the rug
    "metal_plate": "1k",              # the steel frame under the house
}
MAPS = {"Diffuse": "diff", "nor_gl": "nor", "Rough": "rough", "Displacement": "disp"}
HDRIS = {"kloofendal_48d_partly_cloudy_puresky": "4k"}
MODELS = ["sofa_02", "modern_coffee_table_01", "wooden_bookshelf_worn", "potted_plant_02", "hanging_picture_frame_01",
          "hanging_picture_frame_02", "modern_ceiling_lamp_01", "street_lamp_01", "fire_hydrant", "covered_car",
          "utility_box_01", "side_table_01", "standing_picture_frame_01", "metal_toolbox", "modern_arm_chair_01",
          "wall_clock"]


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
