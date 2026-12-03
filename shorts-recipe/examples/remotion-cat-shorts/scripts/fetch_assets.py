"""Download every asset the Remotion cat shorts use into public/ (nothing here is stored in the repo).

usage: python3 scripts/fetch_assets.py            (run from the remotion-cat-shorts folder)

- Poly Haven (CC0): HDRIs
- ambientCG (CC0): PBR texture sets (colour, normal, roughness)
- Smithsonian 3D (CC0, Open Access): a pair of blue sneakers (NMAAHC 2014.46.5ab)
- Sketchfab models (CC BY 4.0, two CC0), downloaded through the Objaverse mirror on Hugging Face: the rigged cat, four cat scans, a cat skull,
  and the models of shorts #43-#45 (boot, skate, bear, lemur, bed, tree trunk, astronaut, heart, Mars, brain, keyboard, monitor, MRI, controller)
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
        'entrance_hall': '4k', 'palermo_sidewalk': '4k', 'aarfontein_pan': '4k', 'studio_small_08': '2k',
        'frozen_lake': '4k', 'dikhololo_night': '4k', 'forest_cave': '4k', 'hotel_room': '4k', 'hospital_room_2': '4k'}
for h, res in HDRI.items():
    f = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{h}', headers=UA)))
    get(f['hdri'][res]['hdr']['url'], os.path.join(A, f'{h}_{res}.hdr'))

# ambientCG texture sets (2K JPG)
for tid in ['WoodFloor051', 'WoodFloor043', 'Tiles107', 'Plaster001', 'Carpet016', 'Carpet012', 'Cardboard004', 'Paper005', 'Fabric061',
            'Concrete031', 'PavingStones138', 'Grass004', 'Ground037', 'Ice003', 'Snow006', 'Fabric069', 'Bark007', 'Rock030']:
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
    # shorts #43-#45 (ice, hibernation, mind games)
    'n3/boot_columbia.glb': 'glbs/000-121/5b8de4b88ab4493c8554a8ad3ae5d07e.glb',  # "Columbia Boot Scan", Milkislegit
    'n3/skate.glb': 'glbs/000-131/eb2f87f7efc74cfd91167bbf91be186b.glb',          # "Ice Hockey Skate", Lassi Kaukonen
    'n3/bear_grz.glb': 'glbs/000-148/95baabcbc8634f6dace4376767a6024e.glb',       # "Grizzly Bear", freddy1231
    'n3/bed_messy.glb': 'glbs/000-101/b49dc1778b0b430cabdbad327d6e2e0d.glb',      # "Messy Bed", thethieme
    'n3/lemur.glb': 'glbs/000-030/08306520d01d4f41aaf5537067e525b0.glb',          # "Lemur", Fundacja Collect
    'n3/trunk.glb': 'glbs/000-050/c727bca0d62f41b48fd4af28bd5a4502.glb',          # "Hollowed Tree Trunk", Terrie Simmons-Ehrhardt
    'n3/astro.glb': 'glbs/000-147/8fe5c8d3365e4d87bb7bc253d53a64e1.glb',          # "Animated Astronaut Character in Space Suit Loop", LasquetiSpice
    'n3/heart2.glb': 'glbs/000-095/3342c8c438904ee2b3b6b68fedf30531.glb',         # "Human heart", Freddan755
    'n3/mars.glb': 'glbs/000-127/f735027736264c41b980193ee0aaf651.glb',           # "Planet Mars - NASA Mars Landing 2021", Thomas Flynn (CC0)
    'n3/brain_pt.glb': 'glbs/000-056/0aa0e33c5c854d1bab7bac9e1c7acaec.glb',       # "Human brain, Cerebrum & Brainstem", FrankJohansson
    'n3/keyboard.glb': 'glbs/000-045/44bb12d306864e2cb4256a61d4168942.glb',       # "Mechanical Keyboard - Aesthetic", M.Reslan
    'n3/monitor.glb': 'glbs/000-132/d80755755dba4169a9605f591296f53e.glb',        # "Monitor", Microsoft
    'n3/mri2.glb': 'glbs/000-078/7878f152c2434026a7ebf84ce8bc791f.glb',           # "MRI Machine", Phillip Stephens
    'n3/ps5.glb': 'glbs/000-053/878c1f882808477ab81c2fe86d5a3936.glb',            # "Playstation 5 Dualsense", AHarmlessPotato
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
