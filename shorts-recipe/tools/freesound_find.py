"""freesound_find.py "query" ... : search Freesound (CC0 and CC BY) without an API key and list results: id, licence, downloads, duration, title, user, preview url."""
import re, subprocess, sys, urllib.parse, html
LIC = {'cc0': 'Creative Commons 0', 'by': 'Attribution'}
for q in sys.argv[1:]:
    rows = []
    for k, lic in LIC.items():
        url = 'https://freesound.org/search/?' + urllib.parse.urlencode({'q': q, 'f': f'license:"{lic}"', 's': 'Downloads (most first)'})
        h = subprocess.run(['curl', '-s', '-A', 'Mozilla/5.0', url], capture_output=True, text=True).stdout
        for b in h.split('class="bw-player"')[1:]:
            g = lambda a: (re.search(a + r'="([^"]*)"', b) or [None, ''])[1]
            rows.append((k, int(g('data-num-downloads') or 0), float(g('data-duration') or 0), html.unescape(g('data-title')), g('data-username'), g('data-sound-id'), g('data-mp3').replace('-lq.mp3', '-hq.mp3')))
    rows.sort(key=lambda r: -r[1])
    print(f'### {q}')
    for r in rows[:10]: print(f'  {r[5]:>7} {r[0]:3s} dl={r[1]:<6} {r[2]:5.1f}s  {r[3][:60]!r} by {r[4]}  {r[6]}')
