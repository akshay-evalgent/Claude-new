"""Speech: one audio clip per beat, with a start and end time for every word.

Engine: Kokoro-82M (Apache-2.0), which runs on a CPU and reports word timings itself.
"""
from __future__ import annotations

import hashlib
import json
import warnings
from pathlib import Path

import numpy as np

SR = 24000  # Kokoro's sample rate
PAD_HEAD = 0.04
PAD_TAIL = 0.10

_pipes: dict[str, object] = {}


def _pipeline(lang: str):
    if lang not in _pipes:
        try:
            from kokoro import KPipeline
        except ImportError as exc:  # pragma: no cover - depends on the install
            raise RuntimeError("the voice stage needs Kokoro: pip install 'kokoro>=0.9.4' soundfile (Python 3.10-3.12)") from exc
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _pipes[lang] = KPipeline(lang_code=lang, repo_id="hexgrad/Kokoro-82M")
    return _pipes[lang]


def merge_tokens(tokens) -> list[dict]:
    """Kokoro tokens -> whitespace-separated words with times. Punctuation joins the word before it."""
    words: list[dict] = []
    cur = None
    for tok in tokens:
        if cur is None:
            cur = {"w": "", "start": None, "end": None}
        cur["w"] += tok.text
        start, end = getattr(tok, "start_ts", None), getattr(tok, "end_ts", None)
        spoken = any(ch.isalnum() for ch in tok.text)
        if start is not None and cur["start"] is None:
            cur["start"] = float(start)
        if end is not None and (spoken or cur["end"] is None):
            cur["end"] = float(end)
        if tok.whitespace:
            words.append(cur)
            cur = None
    if cur is not None and cur["w"]:
        words.append(cur)
    return words


def fit_words(text: str, timed: list[dict], duration: float) -> list[dict]:
    """Times for the words of `text` as written. Uses the engine's timings when they line up one to one,
    otherwise spreads the words over the spoken stretch in proportion to their length."""
    shown = text.split()
    usable = [w for w in timed if w["start"] is not None and w["end"] is not None]
    if len(timed) == len(shown) and len(usable) == len(shown):
        return [{"w": s, "start": t["start"], "end": max(t["end"], t["start"] + 0.04)} for s, t in zip(shown, timed)]
    lo = usable[0]["start"] if usable else 0.0
    hi = usable[-1]["end"] if usable else duration
    weights = [len(w) + 1.5 for w in shown]
    total = sum(weights)
    out, cursor = [], lo
    for word, weight in zip(shown, weights):
        span = (hi - lo) * weight / total
        out.append({"w": word, "start": cursor, "end": cursor + span})
        cursor += span
    return out


def synth_line(text: str, voice: str, speed: float = 1.0) -> tuple[np.ndarray, list[dict]]:
    """Speak one line. Returns mono float32 audio at 24 kHz, trimmed of silence, and its word timings."""
    pipe = _pipeline(voice[0])
    chunks, timed, offset = [], [], 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for result in pipe(text, voice=voice, speed=speed, split_pattern=None):
            audio = result.audio
            audio = audio.detach().cpu().numpy() if hasattr(audio, "detach") else np.asarray(audio)
            audio = audio.astype(np.float32)
            for word in merge_tokens(getattr(result, "tokens", None) or []):
                for key in ("start", "end"):
                    if word[key] is not None:
                        word[key] += offset
                timed.append(word)
            chunks.append(audio)
            offset += len(audio) / SR
    if not chunks:
        raise RuntimeError(f"the voice engine returned no audio for: {text!r}")
    audio = np.concatenate(chunks)
    words = fit_words(text, timed, len(audio) / SR)
    head = max(0.0, words[0]["start"] - PAD_HEAD)
    tail = min(len(audio) / SR, words[-1]["end"] + PAD_TAIL)
    audio = audio[int(head * SR):int(tail * SR)]
    for word in words:
        word["start"] = round(word["start"] - head, 4)
        word["end"] = round(min(word["end"], tail) - head, 4)
    return audio, words


def synth_beats(sb: dict, out_dir: Path, speed: float = 1.0, log=print) -> list[dict]:
    """Speak every beat (cached by text, voice and speed). Returns [{wav, duration, words}] in beat order."""
    import soundfile as sf

    out_dir.mkdir(parents=True, exist_ok=True)
    results = []
    for index, beat in enumerate(sb["beats"], 1):
        voice = sb["voices"][beat["who"]]
        beat_speed = float(beat.get("speed", speed))
        key = hashlib.sha1(json.dumps([beat["text"], voice, beat_speed]).encode()).hexdigest()[:12]
        wav, meta = out_dir / f"beat{index:02d}_{key}.wav", out_dir / f"beat{index:02d}_{key}.json"
        if wav.exists() and meta.exists():
            info = json.loads(meta.read_text())
        else:
            audio, words = synth_line(beat["text"], voice, beat_speed)
            sf.write(wav, audio, SR, subtype="PCM_16")
            info = {"duration": round(len(audio) / SR, 4), "words": words}
            meta.write_text(json.dumps(info))
            log(f"  voice {index:02d}/{len(sb['beats'])} {beat['who']} ({voice}) {info['duration']:.2f}s")
        results.append({"wav": str(wav), **info})
    return results
