# Overlay captions / chips onto rendered frames, build the audio mix, encode the final MP4.
# Usage: python3 tools/compose.py waterheater|ballast
import json, math, os, re, sys, glob, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONTS = os.path.join(ROOT, "assets", "fonts")
NAME = sys.argv[1]
D = os.path.join(ROOT, NAME)
W, H, FPS = 1080, 1920, 24
T = json.load(open(os.path.join(D, "timings.json")))
SEGS = T["segments"]
DUR = T["duration"] + (1.0 if NAME == "waterheater" else 0.8)
NF = int(math.ceil(DUR * FPS))

def font(name, size):
    if name.startswith("Montserrat"):
        f = ImageFont.truetype(os.path.join(FONTS, "Montserrat.ttf"), size)
        f.set_variation_by_name(name.split("-")[1].encode()); return f
    return ImageFont.truetype(os.path.join(FONTS, name + ".ttf"), size)

def spoken_words(seg):
    return [w for w in seg["words"] if re.search(r"[A-Za-z0-9]", w["w"])]

# ------------------------------------------------------------------ caption timelines
def why_captions():
    """Phrase captions (2-4 words) with highlighted keywords, timed to the voice."""
    S = json.load(open(os.path.join(D, "script.json")))
    spoken_for = {"1,600": "1 600", "150": "150 pounds of pressure", "PSI,": "", "210": "210"}  # matches whisper word tokens
    items = []
    for line, seg in zip(S["lines"], SEGS):
        sw = spoken_words(seg); i = 0
        for ci, chunk in enumerate(line["cap"]):
            n = 0
            for wd in chunk.split():
                n += len(spoken_for[wd].split()) if wd in spoken_for else 1
            n = min(n, len(sw) - i)
            start = sw[i]["s"] if i < len(sw) else seg["end"]
            items.append({"text": chunk, "start": start, "hl": line["hl"]})
            i += n
        items[-1]["seg_end"] = seg["end"]
    for a, b in zip(items, items[1:]):
        a["end"] = b["start"] if "seg_end" not in a else min(b["start"], a["seg_end"] + 0.35)
    items[-1]["end"] = DUR - 0.2
    return items

def tm_captions():
    """One word at a time, Title Case."""
    items = []
    for seg in SEGS:
        for w in spoken_words(seg):
            items.append({"text": w["w"].strip(), "start": w["s"]})
    for a, b in zip(items, items[1:]):
        a["end"] = min(b["start"], a["start"] + 0.9)
    items[-1]["end"] = items[-1]["start"] + 0.6
    return items

# ------------------------------------------------------------------ drawing
RED, BLUE, WHITE = (255, 70, 60), (90, 180, 255), (255, 255, 255)

def draw_why_caption(img, item, t):
    f = font("Montserrat-ExtraBold", 66)
    words = item["text"].split()
    hl = {k.lower(): v for k, v in item["hl"].items()}
    def colour(w):
        key = re.sub(r"[^\w,]", "", w).lower().rstrip(",")
        for k, v in hl.items():
            if key == k.rstrip(",") or key.startswith(k.lower()): return RED if v == "red" else BLUE
        return WHITE
    space = f.getlength(" ")
    widths = [f.getlength(w) for w in words]; total = sum(widths) + space * (len(words) - 1)
    k = min(1.0, (t - item["start"]) / 0.12)
    y = int(H * 0.64 + (1 - k) * 18)
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x = (W - total) / 2
    for w, wd in zip(words, widths):
        d.text((x, y), w, font=f, fill=(0, 0, 0, int(200 * k)), anchor="ls")
        x += wd + space
    sh = layer.filter(ImageFilter.GaussianBlur(9))
    img.alpha_composite(sh); img.alpha_composite(sh)
    d = ImageDraw.Draw(img); x = (W - total) / 2
    for w, wd in zip(words, widths):
        c = colour(w); d.text((x, y), w, font=f, fill=(*c, int(255 * k)), anchor="ls"); x += wd + space

def draw_chip(img, title, sub, t, t0, accent=(235, 60, 50)):
    k = min(1.0, max(0.0, (t - t0) / 0.25))
    if k <= 0: return
    ft, fs = font("Montserrat-ExtraBold", 34), font("Montserrat-SemiBold", 27)
    w = max(ft.getlength(title), fs.getlength(sub)) + 58; h = 104
    x, y = 54 - (1 - k) * 30, 170
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    d.rounded_rectangle([x, y, x + w, y + h], 10, fill=(10, 12, 18, int(185 * k)))
    d.rectangle([x, y + 12, x + 7, y + h - 12], fill=(*accent, int(255 * k)))
    d.text((x + 28, y + 20), title, font=ft, fill=(255, 255, 255, int(255 * k)))
    d.text((x + 28, y + 62), sub, font=fs, fill=(200, 205, 215, int(255 * k)))
    img.alpha_composite(ov)

def draw_readout(img, label, value, t, t0, colour):
    k = min(1.0, max(0.0, (t - t0) / 0.25))
    if k <= 0: return
    fl, fv = font("Montserrat-Bold", 30), font("Montserrat-Black", 96)
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    cx, y = W - 260, 190
    d.rounded_rectangle([cx - 200, y - 10, cx + 200, y + 160], 14, fill=(10, 12, 18, int(170 * k)))
    d.text((cx, y + 22), label, font=fl, fill=(200, 205, 215, int(255 * k)), anchor="mm")
    d.text((cx, y + 100), value, font=fv, fill=(*colour, int(255 * k)), anchor="mm")
    img.alpha_composite(ov)

def draw_tm_caption(img, item, t):
    f = font("Poppins-ExtraBold", 92)
    word = re.sub(r"[^\w'$-]", "", item["text"])
    word = word[:1].upper() + word[1:]
    if not word: return
    k = min(1.0, (t - item["start"]) / 0.07)
    s = 0.85 + 0.15 * k
    fs = font("Poppins-ExtraBold", int(92 * s))
    d = ImageDraw.Draw(img)
    d.text((W / 2, H * 0.74), word, font=fs, fill=WHITE, anchor="mm", stroke_width=10, stroke_fill=(15, 15, 15))

# ------------------------------------------------------------------ shot overlays (Why Side chips)
def why_overlays(img, t):
    st = [s["start"] for s in SEGS]
    chips = [
        (0.5, st[1], "T&P VALVE", "and its discharge pipe"),
        (st[1] + 0.4, st[2], "40-GALLON TANK", "held at 50-80 psi"),
        (st[2] + 0.3, st[3], "THERMOSTAT", "stuck on: burner never stops"),
        (st[3] + 0.3, st[5], "UNDER PRESSURE", "water stays liquid past 212°F"),
        (st[5] + 1.0, st[6], "WATER → STEAM", "about 1,600× the volume"),
        (st[6] + 0.3, st[7], "STEAM EXPLOSION", "the tank becomes a rocket"),
        (st[7] + 0.3, st[8], "T&P RELIEF VALVE", "temperature + pressure"),
        (st[8] + 0.3, st[9], "OPENS AT", "150 psi or 210°F"),
        (st[9] + 0.3, st[10], "A DRIP = IT WORKED", "frequent drips? call a plumber"),
    ]
    for t0, t1, a, b in chips:
        if t0 <= t < t1: draw_chip(img, a, b, t, t0)
    h0, h1 = st[3], st[5]
    if h0 + 0.3 <= t < h1:
        k = (t - h0) / (h1 - h0); temp = int(140 + (300 - 140) * min(1, k * 1.1))
        c = (255, int(220 - 170 * min(1, k * 1.2)), int(200 - 180 * min(1, k * 1.2)))
        draw_readout(img, "WATER TEMP", f"{temp}°F", t, h0 + 0.3, c)

# ------------------------------------------------------------------ audio
SR = 44100
def load_voice():
    w = wave.open(os.path.join(D, "voice.wav")); sr = w.getframerate(); n = w.getnframes()
    raw = w.readframes(n); a = np.frombuffer(raw, np.int16 if w.getsampwidth() == 2 else np.int32).astype(np.float32)
    a /= 32768.0 if w.getsampwidth() == 2 else 2147483648.0
    x = np.linspace(0, len(a) - 1, int(len(a) * SR / sr)); return np.interp(x, np.arange(len(a)), a).astype(np.float32)

def lowpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 / (1 + (f / fc) ** 4); return np.fft.irfft(X, len(x)).astype(np.float32)
def highpass(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X *= 1 - 1 / (1 + (f / max(fc, 1)) ** 4); return np.fft.irfft(X, len(x)).astype(np.float32)
rng = np.random.default_rng(3)
def noise(sec): return rng.standard_normal(int(sec * SR)).astype(np.float32)
def env(n, a, r):
    e = np.ones(n, np.float32); ai = int(a * SR); ri = int(r * SR)
    if ai: e[:ai] = np.linspace(0, 1, ai)
    if ri: e[-ri:] *= np.linspace(1, 0, ri) ** 2
    return e
def add(buf, x, t, gain=1.0):
    i = int(t * SR); j = min(len(buf), i + len(x))
    if i < len(buf) and j > i: buf[i:j] += x[: j - i] * gain
def tone(freq, sec, kind="sine"):
    tt = np.arange(int(sec * SR)) / SR
    if kind == "sine": return np.sin(2 * np.pi * freq * tt).astype(np.float32)
    if kind == "pluck": return (np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 7) + 0.4 * np.sin(4 * np.pi * freq * tt) * np.exp(-tt * 11)).astype(np.float32)
    if kind == "marimba": return (np.sin(2 * np.pi * freq * tt) * np.exp(-tt * 9) + 0.25 * np.sin(2 * np.pi * freq * 4 * tt) * np.exp(-tt * 25)).astype(np.float32)
def sweep(f0, f1, sec):
    tt = np.arange(int(sec * SR)) / SR; f = np.geomspace(f0, f1, len(tt)); return np.sin(2 * np.pi * np.cumsum(f) / SR).astype(np.float32)
def whoosh(sec=0.45):
    n = noise(sec); n = lowpass(highpass(n, 400), 3000); return n * np.sin(np.linspace(0, np.pi, len(n))) ** 2 * 0.5
def boom(sec=2.5):
    b = sweep(90, 30, sec) * np.exp(-np.arange(int(sec * SR)) / SR * 2.2); n = lowpass(noise(sec), 900) * np.exp(-np.arange(int(sec * SR)) / SR * 3)
    return (b * 0.9 + n * 1.2).astype(np.float32)
def hiss(sec):
    n = highpass(noise(sec), 2500); return n * env(len(n), 0.05, sec * 0.6) * 0.35
def plink():
    s = sweep(1400, 2600, 0.12) * np.exp(-np.arange(int(0.12 * SR)) / SR * 40); return s * 0.5

def audio_waterheater(total):
    st = [s["start"] for s in SEGS]
    m = np.zeros(total, np.float32)
    # dark drone bed: low fifth + slow filtered noise
    tt = np.arange(total) / SR
    drone = 0.5 * np.sin(2 * np.pi * 55 * tt) + 0.3 * np.sin(2 * np.pi * 82.4 * tt) + 0.15 * np.sin(2 * np.pi * 110 * tt + np.sin(tt * 0.3))
    drone *= 0.6 + 0.4 * np.sin(2 * np.pi * tt / 9)
    air = lowpass(noise(total / SR), 500) * 0.4
    bed = (drone + air).astype(np.float32); bed *= env(total, 1.5, 2.0)
    m += bed * 0.05
    # pulse that tightens during heating
    for b in np.arange(st[3], st[5], 0.5 - 0.25 * 0):
        k = (b - st[3]) / (st[5] - st[3]); add(m, tone(55, 0.35) * np.exp(-np.arange(int(0.35 * SR)) / SR * 9), b, 0.15 + 0.2 * k)
    add(m, sweep(200, 1200, st[5] - st[3]) * np.linspace(0, 1, int((st[5] - st[3]) * SR)) ** 2, st[3], 0.03)
    # cuts
    for s in st[1:]: add(m, whoosh(), s - 0.2, 0.25)
    # drips (only in drip shots)
    tt0 = 0.2
    while tt0 < total / SR:
        tl = tt0 + 1.65
        if tl < st[1] or tl > st[9]: add(m, plink(), tl, 0.35)
        tt0 += 2.0
    # burner roar
    r = lowpass(noise(st[5] - st[2]), 300) * np.linspace(0.2, 1, int((st[5] - st[2]) * SR)); add(m, r, st[2], 0.12)
    tsplit = st[5] + 0.75
    add(m, boom(), tsplit, 0.9); add(m, hiss(3.5), tsplit + 0.05, 0.6)
    tl = st[6] + 0.55; add(m, boom(2.0), tl, 0.8); add(m, hiss(2.5), tl, 0.4)
    topen = st[8] + 3.2; add(m, tone(2200, 0.05) * 0.6, topen, 0.4); add(m, hiss(3.0), topen + 0.1, 0.45)
    add(m, boom(1.5) * 0.5, st[10] - 0.1, 0.35)
    return m

def audio_ballast(total):
    st = [s["start"] for s in SEGS]
    m = np.zeros(total, np.float32)
    bpm = 116; beat = 60 / bpm
    major = [[261.6, 329.6, 392.0], [349.2, 440.0, 523.3], [392.0, 493.9, 587.3], [261.6, 329.6, 392.0]]
    minor = [[220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [164.8, 207.7, 246.9], [220.0, 261.6, 329.6]]
    t = 0.0; i = 0
    storm0, storm1 = st[6], st[14]
    while t < total / SR - 0.5:
        stormy = storm0 <= t < storm1
        chords = minor if stormy else major
        ch = chords[(i // 8) % 4]
        note = ch[[0, 1, 2, 1, 0, 2, 1, 2][i % 8]] * (1 if i % 16 < 8 else 2)
        add(m, tone(note, 0.5, "marimba"), t, 0.1)
        if i % 2 == 0: add(m, tone(ch[0] / 2, 0.45, "pluck"), t, 0.16)
        if stormy and i % 2 == 0: add(m, lowpass(noise(0.12), 180) * np.exp(-np.arange(int(0.12 * SR)) / SR * 30), t, 0.6)
        t += beat / 2; i += 1
    # rain bed in storm + harbor-in-rain
    rain = highpass(noise(storm1 - storm0), 1500) * 0.25; rain *= env(len(rain), 0.6, 0.8); add(m, rain, storm0, 0.35)
    for at in (st[6] + 0.45, st[9] + 2.4): add(m, boom(3.0), at + 0.15, 0.7)
    # water gush at the start
    g = lowpass(noise(3.6), 1200) * env(int(3.6 * SR), 0.1, 0.8); add(m, g, 0.0, 0.25)
    for s in st[1:]: add(m, whoosh(0.3), s - 0.12, 0.15)
    # propeller whirr in air
    tt = np.arange(int(4.5 * SR)) / SR; pr = (np.sign(np.sin(2 * np.pi * 38 * tt)) * 0.3 + lowpass(noise(4.5), 2000) * 0.5) * env(len(tt), 0.2, 0.5)
    add(m, pr.astype(np.float32), st[7] + 2.0, 0.18)
    # wobble boing
    bo = sweep(500, 180, 0.6) * (1 + 0.6 * np.sin(2 * np.pi * 14 * np.arange(int(0.6 * SR)) / SR)) * np.exp(-np.arange(int(0.6 * SR)) / SR * 4)
    add(m, bo.astype(np.float32), st[11] + 3.45, 0.35)
    # ding on the dollar
    add(m, tone(1568, 0.8, "marimba"), st[4] + 2.0, 0.4); add(m, tone(2093, 0.8, "marimba"), st[15] + 5.3, 0.4)
    # horn at arrival
    hn = (tone(110, 1.4) + 0.5 * tone(165, 1.4)) * env(int(1.4 * SR), 0.08, 0.4); add(m, hn, st[15] + 0.2, 0.25)
    return m

def build_audio(out):
    v = load_voice(); total = int((DUR + 0.2) * SR)
    m = audio_waterheater(total) if NAME == "waterheater" else audio_ballast(total)
    voice = np.zeros(total, np.float32); voice[: min(total, len(v))] = v[:total]
    # duck music/SFX a little under the voice
    e = np.abs(voice); k = int(0.15 * SR); e = np.convolve(e, np.ones(k) / k, "same"); duck = 1 - 0.45 * np.clip(e / 0.08, 0, 1)
    mix = voice * 0.95 + m * duck
    mix *= 0.97 / max(1e-6, np.abs(mix).max())
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(out, "w") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())

# ------------------------------------------------------------------ rain (ballast2: 3D scene has no rain)
def rain_amount(t):
    S = [g["start"] for g in T["segments"]]; E = [g["end"] for g in T["segments"]]
    if t < S[6] + 0.3 or t >= E[13] + 0.12: return 0.0
    if S[11] + 2.8 <= t < S[11] + 4.3: return 0.0          # wobble-toy insert
    if S[10] <= t < E[10] + 0.12: return 0.5               # back at the dock, lighter rain
    return min(1.0, (t - S[6] - 0.3) / 0.5)
def draw_rain(img, f, amt):
    import random
    rnd = random.Random(12345); d = ImageDraw.Draw(img)
    for i in range(int(220 * amt)):
        x0 = rnd.uniform(-200, W); y0 = rnd.uniform(0, H); sp = rnd.uniform(1700, 2600) / FPS; ln = rnd.uniform(40, 110)
        y = (y0 + f * sp) % (H + 200) - 100; x = x0 + (y - y0) * 0.18
        a = int(rnd.uniform(55, 120) * amt)
        d.line([(x, y), (x + ln * 0.18, y + ln)], fill=(215, 225, 240, a), width=2)

# ------------------------------------------------------------------ main
def main():
    out_frames = os.path.join(D, "final_frames"); os.makedirs(out_frames, exist_ok=True)
    if NAME == "waterheater":
        src = sorted(glob.glob(os.path.join(D, "frames", "f_*.jpg"))); caps = why_captions()
        def src_for(f): return src[min(f, len(src) - 1)]
    else:
        src = sorted(glob.glob(os.path.join(D, "frames", "f_*.jpg"))); caps = tm_captions()
        def src_for(f): return src[min(f, len(src) - 1)]
    for f in range(NF):
        t = f / FPS
        img = Image.open(src_for(f)).convert("RGB")
        if img.size != (W, H): img = img.resize((W, H), Image.LANCZOS)
        img = img.convert("RGBA")
        if NAME == "waterheater":
            # subtle vignette + grain for a filmic look
            why_overlays(img, t)
            for c in caps:
                if c["start"] <= t < c["end"]: draw_why_caption(img, c, t)
        else:
            if NAME == "ballast2" and rain_amount(t) > 0:
                lay = Image.new("RGBA", img.size, (0, 0, 0, 0)); draw_rain(lay, f, rain_amount(t)); img.alpha_composite(lay)
            for c in caps:
                if c["start"] <= t < c["end"]: draw_tm_caption(img, c, t)
        img.convert("RGB").save(os.path.join(out_frames, f"f_{f:05d}.jpg"), quality=93)
    wav = os.path.join(D, "mix.wav"); build_audio(wav)
    out = os.path.join(D, f"{NAME}_final.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", os.path.join(out_frames, "f_%05d.jpg"), "-i", wav,
                    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-movflags", "+faststart", "-shortest", out], check=True)
    print("wrote", out)

if __name__ == "__main__":
    main()
