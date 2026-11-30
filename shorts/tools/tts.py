# Generate voiceover + word timings with Kokoro (Apache-2.0).
import json, sys, numpy as np, soundfile as sf
from kokoro import KPipeline
SR = 24000
pipes = {}
def pipe(lang):
    if lang not in pipes: pipes[lang] = KPipeline(lang_code=lang)
    return pipes[lang]
def say(lang, voice, speed, text):
    aud, words, off = [], [], 0.0
    for r in pipe(lang)(text, voice=voice, speed=speed):
        a = r.audio.numpy()
        for t in (r.tokens or []):
            if t.start_ts is None: continue
            words.append({"w": t.text, "s": off + t.start_ts, "e": off + (t.end_ts or t.start_ts)})
        aud.append(a); off += len(a) / SR
    a = np.concatenate(aud)
    # trim trailing silence
    nz = np.where(np.abs(a) > 0.01)[0]
    a = a[: (nz[-1] + int(0.05 * SR)) if len(nz) else len(a)]
    return a, words
def main(path, out_dir):
    S = json.load(open(path)); track, segs, t = [], [], 0.0
    if "cast" in S:
        items = [(sp, txt) for sp, txt in S["lines"]]
        gap = lambda i: 0.12
    else:
        items = [("N", l["text"]) for l in S["lines"]]
        S["cast"] = {"N": ["a", S["voice"], S["speed"]]}
        gap = lambda i: S["final_gap"] if i == len(items) - 2 else S["gap"]
    for i, (sp, txt) in enumerate(items):
        lang, voice, speed = S["cast"][sp]
        a, words = say(lang, voice, speed, txt)
        segs.append({"i": i, "speaker": sp, "text": txt, "start": t, "end": t + len(a) / SR,
                     "words": [{**w, "s": w["s"] + t, "e": w["e"] + t} for w in words]})
        track.append(a); t += len(a) / SR
        if i < len(items) - 1:
            g = gap(i); track.append(np.zeros(int(g * SR), np.float32)); t += g
    v = np.concatenate(track); v = v / max(1e-6, np.abs(v).max()) * 0.89
    sf.write(f"{out_dir}/voice.wav", v, SR)
    json.dump({"duration": t, "segments": segs}, open(f"{out_dir}/timings.json", "w"), indent=1)
    print(out_dir, "duration", round(t, 2), "s,", sum(len(s["words"]) for s in segs), "words")
main(sys.argv[1], sys.argv[2])
