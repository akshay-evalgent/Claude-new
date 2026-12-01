# Download CC0 assets from Poly Haven (textures 1k, models 1k gltf, HDRIs 2k) into <out>/.
# Usage: python3 fetch_assets.py <out_dir>
import json, os, sys, urllib.request
OUT = sys.argv[1]
TEX = ["weathered_planks", "concrete_floor_worn_001", "container_side", "corrugated_iron_02", "rusty_painted_metal",
       "metal_plate", "blue_metal_plate", "brown_planks_05", "worn_corrugated_iron"]
MOD = ["rubber_duck_toy", "lifebuoy", "old_tyre", "wooden_crate_01", "Barrel_01", "street_lamp_01", "wooden_barrels_01",
       "ocean_buoy", "painted_wooden_bench", "Lantern_01"]
HDR = ["kloofendal_48d_partly_cloudy_puresky", "kloofendal_overcast_puresky"]
UA = {"User-Agent": "shorts-pipeline/1.0"}
def get(url, dst):
    if os.path.exists(dst) and os.path.getsize(dst) > 0: return
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=120) as r, open(dst + ".part", "wb") as f: f.write(r.read())
    os.replace(dst + ".part", dst)
def files(a): return json.load(urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{a}", headers=UA)))
for t in TEX:
    d = files(t)
    for key, nm in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
        if key in d: get(d[key]["1k"]["jpg"]["url"], f"{OUT}/tex/{t}/{nm}.jpg")
    print("tex", t, flush=True)
for m in MOD:
    g = files(m)["gltf"]["1k"]["gltf"]
    get(g["url"], f"{OUT}/models/{m}/{m}.gltf")
    for rel, inc in g.get("include", {}).items(): get(inc["url"], f"{OUT}/models/{m}/{rel}")
    print("model", m, flush=True)
for h in HDR:
    get(files(h)["hdri"]["2k"]["hdr"]["url"], f"{OUT}/hdri/{h}.hdr"); print("hdri", h, flush=True)
