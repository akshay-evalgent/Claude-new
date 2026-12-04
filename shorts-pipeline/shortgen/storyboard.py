"""Storyboard file: loading, defaults and validation.

A storyboard is a list of beats. A beat is one spoken line plus the shots shown while it is spoken.
A shot ends when the phrase in its `until` has been spoken; the last shot of a beat runs to the end of the line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CAMERAS = ("static", "push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down")
OUTS = ("cut", "whip", "zoom", "chain")
GRAPHIC_STYLES = ("title", "tag")
DEFAULT_FORMAT = {"width": 1080, "height": 1920, "fps": 24}


class StoryboardError(ValueError):
    pass


def norm_word(word: str) -> str:
    """Lower-case a word and drop punctuation, so `Boston,` matches `boston`."""
    return re.sub(r"[^a-z0-9$%]+", "", word.lower())


def find_phrase_end(words: list[str], phrase: str, start: int = 0) -> int:
    """Index of the last word of the first occurrence of `phrase` at or after `start`, or -1."""
    want = [norm_word(w) for w in phrase.split()]
    want = [w for w in want if w]
    have = [norm_word(w) for w in words]
    if not want:
        return -1
    for i in range(start, len(have) - len(want) + 1):
        if have[i:i + len(want)] == want:
            return i + len(want) - 1
    return -1


def load(path: str | Path) -> dict:
    path = Path(path)
    try:
        sb = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise StoryboardError(f"{path}: not valid JSON ({exc})") from exc
    return prepare(sb, base=path.parent)


def prepare(sb: dict, base: Path | None = None) -> dict:
    """Fill defaults, assign shot ids and validate. Returns the same dict."""
    errors: list[str] = []
    if not isinstance(sb, dict):
        raise StoryboardError("storyboard must be a JSON object")
    sb["format"] = {**DEFAULT_FORMAT, **(sb.get("format") or {})}
    sb.setdefault("title", "untitled")
    sb.setdefault("style", "")
    sb.setdefault("negative", "")
    sb.setdefault("characters", {})
    sb.setdefault("voices", {})
    sb["voices"].setdefault("narrator", "am_michael")
    for name, char in sb["characters"].items():
        if not isinstance(char, dict) or not char.get("look"):
            errors.append(f"character {name!r} needs a `look` description")
        elif char.get("voice"):
            sb["voices"].setdefault(name, char["voice"])
    if sb.get("music") and base is not None:
        music = Path(sb["music"])
        sb["music"] = str(music if music.is_absolute() else (base / music))

    beats = sb.get("beats")
    if not isinstance(beats, list) or not beats:
        raise StoryboardError("storyboard needs a non-empty `beats` list")
    seen_ids: set[str] = set()
    for bi, beat in enumerate(beats, 1):
        where = f"beat {bi}"
        text = (beat.get("text") or "").strip()
        if not text:
            errors.append(f"{where}: empty `text`")
        beat["text"] = text
        beat.setdefault("who", "narrator")
        if beat["who"] not in sb["voices"]:
            errors.append(f"{where}: speaker {beat['who']!r} has no voice (add it to `voices` or give the character a `voice`)")
        shots = beat.get("shots")
        if not isinstance(shots, list) or not shots:
            errors.append(f"{where}: needs at least one shot")
            continue
        words = text.split()
        cursor = 0
        for si, shot in enumerate(shots, 1):
            swhere = f"{where} shot {si}"
            shot.setdefault("id", f"b{bi:02d}s{si}")
            if shot["id"] in seen_ids:
                errors.append(f"{swhere}: duplicate shot id {shot['id']!r}")
            seen_ids.add(shot["id"])
            if not (shot.get("image") or "").strip():
                errors.append(f"{swhere}: empty `image` prompt")
            shot.setdefault("camera", "push_in")
            if shot["camera"] not in CAMERAS:
                errors.append(f"{swhere}: camera {shot['camera']!r} is not one of {', '.join(CAMERAS)}")
            shot.setdefault("out", "cut")
            if shot["out"] not in OUTS:
                errors.append(f"{swhere}: out {shot['out']!r} is not one of {', '.join(OUTS)}")
            for name in shot.setdefault("cast", []):
                if name not in sb["characters"]:
                    errors.append(f"{swhere}: cast member {name!r} is not in `characters`")
            last = si == len(shots)
            if last:
                if shot.get("until"):
                    errors.append(f"{swhere}: the last shot of a beat runs to the end of the line, remove `until`")
            elif not shot.get("until"):
                errors.append(f"{swhere}: needs `until` (the words after which it cuts); only the last shot of a beat may omit it")
            else:
                end = find_phrase_end(words, shot["until"], cursor)
                if end < 0:
                    errors.append(f"{swhere}: `until` {shot['until']!r} is not in the line after the previous cut")
                elif end >= len(words) - 1:
                    errors.append(f"{swhere}: `until` {shot['until']!r} ends the line, leaving no words for the next shot")
                else:
                    shot["_until_word"] = end
                    cursor = end + 1
            graphic = shot.get("graphic")
            if graphic is not None:
                if not isinstance(graphic, dict) or not graphic.get("text"):
                    errors.append(f"{swhere}: graphic needs `text`")
                else:
                    graphic.setdefault("style", "title")
                    if graphic["style"] not in GRAPHIC_STYLES:
                        errors.append(f"{swhere}: graphic style {graphic['style']!r} is not one of {', '.join(GRAPHIC_STYLES)}")
    if errors:
        raise StoryboardError("storyboard has problems:\n  - " + "\n  - ".join(errors))
    return sb


def all_shots(sb: dict) -> list[dict]:
    return [shot for beat in sb["beats"] for shot in beat["shots"]]


def image_prompt(sb: dict, shot: dict, style_first: bool = False) -> str:
    """The full text prompt for a shot's key frame: the scene, who is in it, and the shared style.
    Models with a short prompt limit (Stable Diffusion 1.5 reads 77 tokens) need the style first,
    or it is cut off and the look drifts from shot to shot."""
    scene = [shot["image"].strip().rstrip(".")]
    for name in shot.get("cast", []):
        scene.append(sb["characters"][name]["look"].strip().rstrip("."))
    style = [sb["style"].strip().rstrip(".")] if sb.get("style") else []
    return ". ".join(style + scene if style_first else scene + style) + "."


def stats(sb: dict) -> dict:
    shots = all_shots(sb)
    words = sum(len(b["text"].split()) for b in sb["beats"])
    return {"beats": len(sb["beats"]), "shots": len(shots), "words": words,
            "speakers": sorted({b["who"] for b in sb["beats"]})}
