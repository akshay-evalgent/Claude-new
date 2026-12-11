"""polyhaven_models.py <outdir> <res> id... : download Poly Haven models (glTF + textures) at a resolution."""
import json, os, sys, urllib.request
UA = {'User-Agent': 'asset-fetch/1.0'}
out, res = sys.argv[1], sys.argv[2]
def get(url, path):
    if os.path.exists(path) and os.path.getsize(path) > 0: return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    data = urllib.request.urlopen(urllib.request.Request(url, headers=UA)).read(); open(path, 'wb').write(data)
for m in sys.argv[3:]:
    f = json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{m}', headers=UA)))['gltf'][res]['gltf']
    get(f['url'], f'{out}/{m}/{m}_{res}.gltf')
    for rel, inc in f['include'].items(): get(inc['url'], f'{out}/{m}/{rel}')
    print(m, 'ok')
