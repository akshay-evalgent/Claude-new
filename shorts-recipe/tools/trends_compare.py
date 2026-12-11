"""trends_compare.py <outfile.json> <youtube|web> <geo> <time> kw1 ... kw5 : interest over time for up to five terms on one scale
(Google Trends 0-100). Prints each term's average, first-quarter and last-quarter level and peak, so rising terms stand out."""
import json, subprocess, sys, time, urllib.parse
out, prop, geo, tm, kws = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:]
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36'
import os
CJ = os.path.join(os.path.dirname(os.path.abspath(out)) or '.', 'cj.txt')
def get(url, params):
    for attempt in range(5):
        r = subprocess.run(['curl', '-s', '-b', CJ, '-c', CJ, '-A', UA, '-w', '\n%{http_code}', f'{url}?{urllib.parse.urlencode(params)}'], capture_output=True, text=True)
        body, code = r.stdout.rsplit('\n', 1)
        if code == '200': return json.loads(body[body.index('{'):])
        time.sleep(8 * (attempt + 1))
    raise RuntimeError(code)
subprocess.run(['curl', '-s', '-c', CJ, '-A', UA, '-o', '/dev/null', 'https://trends.google.com/trends/?geo=US'])
req = {"comparisonItem": [{"keyword": k, "geo": geo, "time": tm} for k in kws], "category": 0, "property": "" if prop == 'web' else prop}
ex = get('https://trends.google.com/trends/api/explore', {'hl': 'en-US', 'tz': '0', 'req': json.dumps(req)})
w = next(w for w in ex['widgets'] if w['id'] == 'TIMESERIES'); time.sleep(2)
d = get('https://trends.google.com/trends/api/widgetdata/multiline', {'hl': 'en-US', 'tz': '0', 'req': json.dumps(w['request']), 'token': w['token']})
pts = d['default']['timelineData']; json.dump({'kws': kws, 'pts': [(p['formattedTime'], p['value']) for p in pts]}, open(out, 'w'))
n = len(pts); q = max(1, n // 4)
print(f'{prop} {geo} {tm}  ({n} points; avg = whole window, early = first quarter, late = last quarter)')
for i, k in enumerate(kws):
    v = [p['value'][i] for p in pts]; a, e, l = sum(v)/n, sum(v[:q])/q, sum(v[-q:])/q
    print(f'  {k:38s} avg {a:5.1f}  early {e:5.1f}  late {l:5.1f}  peak {max(v):3d}')
