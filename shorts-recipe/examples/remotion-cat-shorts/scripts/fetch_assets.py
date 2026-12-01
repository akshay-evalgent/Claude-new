"""Download every asset the Remotion cat shorts use into public/ (nothing here is stored in the repo).

usage: python3 scripts/fetch_assets.py            (run from the remotion-cat-shorts folder)

- Poly Haven (CC0): HDRIs
- ambientCG (CC0): PBR texture sets (colour, normal, roughness)
- Smithsonian 3D (CC0, Open Access): a pair of blue sneakers (NMAAHC 2014.46.5ab)
- Sketchfab models (CC BY 4.0), downloaded through the Objaverse mirror on Hugging Face: the rigged cat, four cat scans, a cat skull
- Nunito ExtraBold (SIL Open Font License), from the Google Fonts repository
"""
import json, os, sys, urllib.request, zipfile, io

UA = {'User-Agent': 'asset-fetch/1.0'}
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PUB = os.path.join(HERE, 'public'); A = os.path.join(PUB, 'assets')


def get(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return
    print('get', url)
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA)) as r:
        open(path, 'wb').write(r.read())


# Poly Haven HDRIs (4k, except the snowy view through the window)
HDRI = {'small_empty_room_3': '4k', 'veranda': '4k', 'wooden_lounge': '4k', 'snowy_forest_path_01': '2k', 'kiara_interior': '4k',
        'entrance_hall': '4k', 'palermo_sidewalk': '4k', 'aarfontein_pan': '4k', 'studio_small_08': '2k'}
for h, res in HDRI.items():
    f = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{h}', headers=UA)))
    get(f['hdri'][res]['hdr']['url'], os.path.join(A, f'{h}_{res}.hdr'))

# ambientCG texture sets (2K JPG)
for tid in ['WoodFloor051', 'WoodFloor043', 'Tiles107', 'Plaster001', 'Carpet016', 'Carpet012', 'Cardboard004', 'Paper005', 'Fabric061',
            'Concrete031', 'PavingStones138', 'Grass004', 'Ground037']:
    d = os.path.join(A, 'acg', tid)
    if os.path.exists(os.path.join(d, f'{tid}_2K-JPG_Color.jpg')):
        continue
    os.makedirs(d, exist_ok=True)
    z = urllib.request.urlopen(urllib.request.Request(f'https://ambientcg.com/get?file={tid}_2K-JPG.zip', headers=UA)).read()
    with zipfile.ZipFile(io.BytesIO(z)) as zf:
        for m in ['Color', 'NormalGL', 'Roughness']:
            n = f'{tid}_2K-JPG_{m}.jpg'
            open(os.path.join(d, n), 'wb').write(zf.read(n))

# Smithsonian Open Access (CC0): "Pair of blue sneakers worn by Wellington Webb while campaigning"
get('https://3d-api.si.edu/content/document/3d_package:3ab80a3a-6099-48f7-9861-c454daa048ef/resources/textured-0524288-150k-4096_std.glb',
    os.path.join(A, 'si', 'sneakers.glb'))

# Sketchfab models (CC BY 4.0) via the Objaverse mirror on Hugging Face
OBJ = 'https://huggingface.co/datasets/allenai/objaverse/resolve/main/'
MODELS = {
    'cats/fripouille.glb': 'glbs/000-125/0ab14bf98e754f8d90fe1bf1c84ca66c.glb',   # "3d modelling my cat: Fripouille", guillaume bolis
    'cats/scan_other.glb': 'glbs/000-127/188c5a603ca64993b89bdc57ae0e047d.glb',   # "My other cat", Abby Crawford
    'cats/scan_bed.glb': 'glbs/000-076/ae07a741be6944e8ba5e2657069d3aaf.glb',     # "Sleeping Cat On The Bed 1 - 3D scan", Alben Tan
    'cats/scan_table.glb': 'glbs/000-088/d9c2ee02107a456eac00356bb43ea4bd.glb',   # "Sleeping Cat On The Table - 3D Scan", Alben Tan
    'fx/skull_risd.glb': 'glbs/000-086/1254ff5a110a45299b39a9469f565ea3.glb',     # "Domestic Cat skull", RISD Nature Lab
    'new/hand_bc.glb': 'glbs/000-092/64f39342e89640febc3a3f9f4c26efbf.glb',       # "Hand", BC-Studio
}
for dst, src in MODELS.items():
    get(OBJ + src, os.path.join(A, dst))

# Poly Haven models (CC0), glTF at 1k: a dining chair
for m in ['dining_chair_02']:
    f = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{m}', headers=UA)))['gltf']['1k']['gltf']
    get(f['url'], os.path.join(A, m, f'{m}_1k.gltf'))
    for rel, inc in f['include'].items():
        get(inc['url'], os.path.join(A, m, rel))

# the caption / label font: Nunito ExtraBold (SIL OFL), the static 800 weight from the @expo-google-fonts/nunito package
get('https://cdn.jsdelivr.net/npm/@expo-google-fonts/nunito@0.2.3/Nunito_800ExtraBold.ttf', os.path.join(PUB, 'fonts', 'Nunito-ExtraBold.ttf'))
print('assets ready in', A)
