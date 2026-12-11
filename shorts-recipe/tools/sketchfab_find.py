"""sketchfab_find.py "query" ... : search Sketchfab for downloadable CC BY / CC0 models and keep the ones in the Objaverse mirror on
Hugging Face, which can be downloaded without a login: https://huggingface.co/datasets/allenai/objaverse/resolve/main/<path>.
Sketchfab's own download needs a token; its search does not. Always credit CC BY models (name, author, licence)."""
import gzip, json, sys, urllib.parse, urllib.request
import os
CACHE = os.path.expanduser('~/.cache/objaverse-object-paths.json.gz')   # 20 MB: which Sketchfab uids the Objaverse mirror has
if not os.path.exists(CACHE):
    os.makedirs(os.path.dirname(CACHE), exist_ok=True)
    open(CACHE, 'wb').write(urllib.request.urlopen(urllib.request.Request('https://huggingface.co/datasets/allenai/objaverse/resolve/main/object-paths.json.gz', headers={'User-Agent': 'asset-fetch/1.0'})).read())
paths = json.load(gzip.open(CACHE))
for q in sys.argv[1:]:
    rows = []
    for lic in ('by', 'cc0'):
        u = 'https://api.sketchfab.com/v3/search?' + urllib.parse.urlencode({'type': 'models', 'q': q, 'downloadable': 'true', 'license': lic, 'sort_by': '-likeCount', 'count': 24})
        try: d = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'asset-fetch/1.0'}), timeout=30))
        except Exception as e: print('ERR', e); continue
        for r in d.get('results', []):
            if r['uid'] in paths: rows.append((r['likeCount'], lic, r['uid'], paths[r['uid']], r['faceCount'], r['name'][:40], r['user']['username'], r['animationCount']))
    rows.sort(key=lambda x: -x[0])
    print(f'### {q}')
    for r in rows[:8]: print(f'  likes={r[0]:<5} {r[1]:3s} {r[2]} {r[3]} faces={r[4]} anim={r[7]} | {r[5]} / {r[6]}')
