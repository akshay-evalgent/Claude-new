#!/usr/bin/env python3
"""Batched version of fetch_commons.py, for many photos at once under Commons' rate limits.

    python3 tvn/bfetch_commons.py manifest.tsv

Each manifest line: <outdir><TAB>File:Name.jpg=local_name.jpg. Sizes and credits come from a few batched API
queries (40 titles each) instead of two queries per file; then each standard-width thumbnail (1920 px or the
next size below the original) is downloaded. Writes <outdir>/credits.json in the same format as fetch_commons.py.
"""
import collections, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

UA = {"User-Agent": "ShortsPhotoResearch/1.0 (non-commercial research script)"}
STANDARD = [1920, 1280, 960, 500, 330, 250]
API = "https://commons.wikimedia.org/w/api.php?"


def get(url, tries=8, pause=1.5):
    for k in range(tries):
        try:
            time.sleep(pause)
            return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1:
                raise
            w = int(e.headers.get("Retry-After") or 0) or 20 * (k + 1)
            print(f"   (429, waiting {w}s)", flush=True); time.sleep(w)


def api(titles, **extra):
    q = {"action": "query", "titles": "|".join(titles), "prop": "imageinfo", "format": "json", "formatversion": 2, **extra}
    r = json.loads(get(API + urllib.parse.urlencode(q)))["query"]
    norm = {n["to"]: n["from"] for n in r.get("normalized", [])}
    return {norm.get(p["title"], p["title"]): p for p in r["pages"]}


def main():
    jobs = []
    for line in open(sys.argv[1]):
        if line.strip() and not line.startswith("#"):
            out, arg = line.rstrip("\n").split("\t")
            title, local = arg.rsplit("=", 1)
            jobs.append((out, title.strip(), local.strip()))
    creds = {}
    for out, _, _ in jobs:
        os.makedirs(out, exist_ok=True)
        p = os.path.join(out, "credits.json")
        creds[out] = json.load(open(p)) if os.path.exists(p) else {}
    todo = [j for j in jobs if not (os.path.exists(os.path.join(j[0], j[2])) and j[2] in creds[j[0]])]
    titles = sorted({t for _, t, _ in todo})
    info = {}
    for i in range(0, len(titles), 40):                       # pass 1: sizes
        for t, p in api(titles[i:i + 40], iiprop="size").items():
            if "imageinfo" in p:
                info[t] = {"w0": p["imageinfo"][0]["width"]}
            else:
                print(f"MISSING {t}", flush=True)
    by_w = collections.defaultdict(list)
    for t, v in info.items():
        by_w[next((w for w in STANDARD if w < v["w0"]), STANDARD[-1])].append(t)
    for tw, ts in by_w.items():                               # pass 2: thumb urls and credits, per width
        for i in range(0, len(ts), 40):
            for t, p in api(ts[i:i + 40], iiprop="url|size|extmetadata", iiurlwidth=tw).items():
                x = p["imageinfo"][0]; md = x.get("extmetadata", {})
                g = lambda k: re.sub(r"<[^>]+>", "", md.get(k, {}).get("value", "")).strip()
                info[t].update(url=x["thumburl"].split("?")[0], meta={"file": t, "page": x["descriptionurl"],
                               "date": g("DateTimeOriginal") or g("DateTime"), "license": g("LicenseShortName"),
                               "license_url": g("LicenseUrl"), "author": g("Artist")[:200], "w": x["width"], "h": x["height"]})
    for out, t, local in todo:                                # pass 3: downloads
        if t not in info or "url" not in info[t]:
            continue
        try:
            data = get(info[t]["url"])
        except Exception as e:
            print(f"FAILED {local}: {e}", flush=True); continue
        open(os.path.join(out, local), "wb").write(data)
        creds[out][local] = info[t]["meta"]
        json.dump(creds[out], open(os.path.join(out, "credits.json"), "w"), indent=1)
        m = info[t]["meta"]; print(f"{os.path.basename(out.rstrip('/').rsplit('/', 1)[0])}/{local}: {m['date'][:10]} | {m['license']} | {m['author'][:40]}", flush=True)
    print("BFETCH DONE", flush=True)


if __name__ == "__main__":
    main()
