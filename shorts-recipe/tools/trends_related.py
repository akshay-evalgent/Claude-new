"""gt.py <outdir> <property:youtube|web> <geo> <time> seed... : Google Trends related queries (rising + top) for each seed term.
property "youtube" = YouTube Search (closest to Shorts viewers), "web" = Google web search. time e.g. "today 1-m", "now 7-d", "today 3-m".
Writes <outdir>/rq_<property>_<geo>_<time>.json and prints how many rising queries each seed has. Uses curl; spaces requests out."""
import json, subprocess, sys, time, urllib.parse, os
out, prop, geo, tm, seeds = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
CJ = f'{out}/cj.txt'
def get(url, params):
    q = urllib.parse.urlencode(params)
    for attempt in range(5):
        r = subprocess.run(['curl', '-s', '-b', CJ, '-c', CJ, '-A', UA, '-w', '\n%{http_code}', f'{url}?{q}'], capture_output=True, text=True)
        body, code = r.stdout.rsplit('\n', 1)
        if code == '200': return json.loads(body[body.index('{'):])
        time.sleep(8 * (attempt + 1))
    raise RuntimeError(f'{code} {url}')
subprocess.run(['curl', '-s', '-c', CJ, '-A', UA, '-o', '/dev/null', 'https://trends.google.com/trends/?geo=US'])
res = {}
for s in seeds:
    req = {"comparisonItem": [{"keyword": s, "geo": geo, "time": tm}], "category": 0, "property": "" if prop == 'web' else prop}
    try:
        ex = get('https://trends.google.com/trends/api/explore', {'hl': 'en-US', 'tz': '0', 'req': json.dumps(req)})
        w = next(w for w in ex['widgets'] if w['id'] == 'RELATED_QUERIES')
        time.sleep(2)
        d = get('https://trends.google.com/trends/api/widgetdata/relatedsearches', {'hl': 'en-US', 'tz': '0', 'req': json.dumps(w['request']), 'token': w['token']})
        lists = d['default']['rankedList']
        res[s] = {'top': [(k['query'], k['value']) for k in lists[0]['rankedKeyword']], 'rising': [(k['query'], k.get('formattedValue')) for k in lists[1]['rankedKeyword']]}
    except Exception as e:
        res[s] = {'error': str(e)}
    print(s, 'ok' if 'error' not in res[s] else res[s]['error'], len(res[s].get('rising', [])), file=sys.stderr)
    time.sleep(3)
fn = f"{out}/rq_{prop}_{geo or 'WW'}_{tm.replace(' ', '_')}.json"
old = json.load(open(fn)) if os.path.exists(fn) else {}
old.update(res); json.dump(old, open(fn, 'w'), indent=1); print(fn)
