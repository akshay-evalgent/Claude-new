"""polyhaven_textures.py <outdir> <res> id... : Poly Haven texture sets (diff, nor_gl, rough; arm if present) as JPG."""
import json, os, sys, urllib.request
UA = {'User-Agent': 'asset-fetch/1.0'}; out, res = sys.argv[1], sys.argv[2]
for t in sys.argv[3:]:
    f = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{t}', headers=UA)))
    os.makedirs(f'{out}/{t}', exist_ok=True)
    for key, nm in (('Diffuse', 'diff'), ('nor_gl', 'nor_gl'), ('Rough', 'rough'), ('AO', 'ao')):
        if key not in f: continue
        p = f'{out}/{t}/{t}_{nm}_{res}.jpg'
        if not os.path.exists(p): open(p, 'wb').write(urllib.request.urlopen(urllib.request.Request(f[key][res]['jpg']['url'], headers=UA)).read())
    print(t, sorted(os.listdir(f'{out}/{t}')))
