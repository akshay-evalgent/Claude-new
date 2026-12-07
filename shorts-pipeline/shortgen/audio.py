"""Sound: synthesised effects, an optional music bed, and the final mix.

Every effect is generated here from sine waves and noise, so there is nothing to license or download.
"""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 48000


def db(x: float) -> float:
    return 10 ** (x / 20)


def _env(n: int, attack: float, decay: float) -> np.ndarray:
    t = np.arange(n) / SR
    return np.minimum(1.0, t / max(attack, 1e-4)) * np.exp(-t / decay)


def sfx_pop() -> np.ndarray:
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    freq = 520 * np.exp(-t * 22) + 140
    return np.sin(2 * np.pi * np.cumsum(freq) / SR) * _env(n, 0.002, 0.022)


def sfx_tick() -> np.ndarray:
    n = int(0.03 * SR)
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * 1900 * t) * _env(n, 0.0005, 0.006)


def sfx_ding() -> np.ndarray:
    n = int(0.7 * SR)
    t = np.arange(n) / SR
    tone = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t / d)
               for f, a, d in ((1318.5, 1.0, 0.22), (2637.0, 0.35, 0.12), (3955.5, 0.12, 0.07)))
    return tone * np.minimum(1.0, t / 0.002)


def sfx_whoosh(seconds: float = 0.36) -> np.ndarray:
    n = int(seconds * SR)
    rng = np.random.default_rng(7)
    noise = rng.standard_normal(n)
    # a band of noise that sweeps upward: one-pole low-pass with a moving cutoff, minus a slower copy
    out = np.zeros(n)
    fast = slow = 0.0
    sweep = np.linspace(0.02, 0.35, n) ** 1.5
    for i in range(n):
        fast += sweep[i] * (noise[i] - fast)
        slow += sweep[i] * 0.25 * (noise[i] - slow)
        out[i] = fast - slow
    return out / (np.abs(out).max() + 1e-9) * np.hanning(n) ** 1.3


def sfx_hit() -> np.ndarray:
    """A low thump with a short noisy crack on top: lands with crash zooms, impacts and flashes."""
    n = int(0.45 * SR)
    t = np.arange(n) / SR
    freq = 120 * np.exp(-t * 9) + 42
    body = np.sin(2 * np.pi * np.cumsum(freq) / SR) * _env(n, 0.001, 0.12)
    crack = np.random.default_rng(3).standard_normal(n) * _env(n, 0.0005, 0.012) * 0.5
    out = body + crack
    return out / np.abs(out).max()


def sfx_swish() -> np.ndarray:
    """A short, quick whoosh for snap zooms."""
    return sfx_whoosh(0.2)


SFX = {"pop": sfx_pop, "tick": sfx_tick, "ding": sfx_ding, "whoosh": sfx_whoosh, "hit": sfx_hit, "swish": sfx_swish}
SFX_GAIN_DB = {"pop": -17.0, "tick": -22.0, "ding": -19.0, "whoosh": -15.0, "hit": -13.0, "swish": -18.0}
SNAP_SOUND = {"snap_in": "swish", "snap_out": "swish", "punch_in": None, "rush_left": "swish", "rush_right": "swish",
              "crash_zoom": "hit", "impact": "hit"}


def place_sfx(timeline: dict, caption_groups: list[dict], density: float = 1.0) -> list[dict]:
    """Decide which effect plays when. Mirrors the reference: sounds land on scene changes,
    on a share of the caption pops, and on every on-screen graphic."""
    events: list[dict] = []
    if density <= 0:
        return events
    shots = timeline["shots"]
    for i, shot in enumerate(shots[:-1]):
        if shot["out"] in ("whip", "zoom", "chain"):
            events.append({"t": shot["end"] - 0.17, "name": "whoosh"})
        elif shot["out"] == "flash":
            events.append({"t": shot["end"] - 0.02, "name": "hit"})
        elif i % 2 == 0 and SNAP_SOUND.get(shots[i + 1]["camera"]) is None:
            events.append({"t": shot["end"], "name": "tick"})
    # fast camera moves get their own sound, unless a transition sound already lands on that cut
    for i, shot in enumerate(shots):
        name = SNAP_SOUND.get(shot["camera"])
        if name is None or (i > 0 and shots[i - 1]["out"] in ("whip", "zoom", "flash")):
            continue
        events.append({"t": shot["start"] + (0.04 if name == "hit" else -0.03), "name": name})
    step = max(1, round(3 / density))
    for i, group in enumerate(caption_groups):
        if i % step == 1:
            events.append({"t": group["show_start"], "name": "pop"})
    for graphic in timeline["graphics"]:
        events.append({"t": graphic["start"], "name": "ding"})
    return sorted((e for e in events if e["t"] >= 0), key=lambda e: e["t"])


def upsample2(x: np.ndarray) -> np.ndarray:
    """24 kHz -> 48 kHz, band-limited (zero-padding in the frequency domain)."""
    if len(x) == 0:
        return x
    spec = np.fft.rfft(x)
    out = np.fft.irfft(np.concatenate([spec, np.zeros(len(x) - len(x) // 2, dtype=spec.dtype)]), n=2 * len(x))
    return (out * 2).astype(np.float32)


def read_wav_mono(path: str | Path) -> tuple[np.ndarray, int]:
    with wave.open(str(path)) as wf:
        sr, n, ch, width = wf.getframerate(), wf.getnframes(), wf.getnchannels(), wf.getsampwidth()
        raw = wf.readframes(n)
    data = np.frombuffer(raw, dtype={2: np.int16, 4: np.int32}[width]).astype(np.float32) / float(2 ** (8 * width - 1))
    return data.reshape(-1, ch).mean(axis=1), sr


def decode_any(path: str | Path) -> np.ndarray:
    """Any audio file -> 48 kHz mono float32, through ffmpeg."""
    proc = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                          capture_output=True, check=False)
    if proc.returncode != 0:
        raise RuntimeError(f"could not read the music file {path}: {proc.stderr.decode(errors='replace').strip()}")
    return np.frombuffer(proc.stdout, dtype=np.float32)


def synth_pad(seconds: float) -> np.ndarray:
    """A quiet sustained bed: four slow chords of soft sine partials. Used when no music file is given."""
    n = int(seconds * SR)
    t = np.arange(n) / SR
    chords = [(110.0, 164.81, 220.0, 261.63), (87.31, 130.81, 174.61, 220.0),
              (130.81, 196.0, 261.63, 329.63), (98.0, 146.83, 196.0, 246.94)]
    bar = 6.0
    out = np.zeros(n)
    for ci in range(int(seconds / bar) + 2):
        start = ci * bar - 1.0
        env = np.clip((t - start) / 1.5, 0, 1) * np.clip((start + bar + 1.5 - t) / 1.5, 0, 1)
        if not env.any():
            continue
        for j, freq in enumerate(chords[ci % len(chords)]):
            wobble = 1 + 0.15 * np.sin(2 * np.pi * (0.11 + 0.03 * j) * t + j)
            out += env * wobble * (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * freq * 2.003 * t)) / (j + 2)
    return (out / (np.abs(out).max() + 1e-9)).astype(np.float32)


def _add(track: np.ndarray, clip: np.ndarray, at: float, gain: float) -> None:
    start = int(round(at * SR))
    if start < 0:
        clip, start = clip[-start:], 0
    end = min(len(track), start + len(clip))
    if end > start:
        track[start:end] += clip[:end - start] * gain


def mix(timeline: dict, sfx_events: list[dict], out_wav: Path, music: str | None = None,
        bed: str = "pad", bed_db: float = -31.0, voice_db: float = -19.0) -> dict:
    """Voice + effects + bed -> one 48 kHz stereo WAV the length of the video."""
    n = int(round(timeline["duration"] * SR))
    voice = np.zeros(n, dtype=np.float32)
    for beat in timeline["beats"]:
        clip, sr = read_wav_mono(beat["wav"])
        if sr == SR // 2:
            clip = upsample2(clip)
        elif sr != SR:
            clip = decode_any(beat["wav"])
        _add(voice, clip, beat["start"], 1.0)
    spoken = voice[np.abs(voice) > 1e-3]
    if len(spoken):
        voice *= db(voice_db) / (np.sqrt(np.mean(spoken ** 2)) + 1e-9)

    effects = np.zeros(n, dtype=np.float32)
    cache: dict[str, np.ndarray] = {}
    for event in sfx_events:
        clip = cache.setdefault(event["name"], SFX[event["name"]]().astype(np.float32))
        _add(effects, clip, event["t"], db(SFX_GAIN_DB[event["name"]] + event.get("gain_db", 0.0)))

    under = np.zeros(n, dtype=np.float32)
    bed_used = "none"
    if music:
        track = decode_any(music)
        if len(track):
            track = np.tile(track, int(np.ceil(n / len(track))))[:n]
            under, bed_used = track / (np.sqrt(np.mean(track ** 2)) + 1e-9) * db(bed_db), "file"
    elif bed == "pad":
        pad = synth_pad(timeline["duration"])[:n]
        under[:len(pad)] = pad / (np.sqrt(np.mean(pad ** 2)) + 1e-9) * db(bed_db)
        bed_used = "pad"
    fade = np.minimum(1.0, np.minimum(np.arange(n) / (0.5 * SR), (n - np.arange(n)) / (1.2 * SR)))
    under *= fade

    total = voice + effects + under
    peak = float(np.abs(total).max())
    if peak > 0.89:
        total *= 0.89 / peak
    pcm = (np.clip(total, -1, 1) * 32767).astype("<i2")
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(np.repeat(pcm, 2).tobytes())
    return {"bed": bed_used, "sfx": len(sfx_events), "peak": round(min(peak, 0.89), 3)}
