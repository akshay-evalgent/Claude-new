"""Storyboard file: loading, defaults and validation.

A storyboard is a list of beats. A beat is one spoken line plus the shots shown while it is spoken.
A shot ends when the phrase in its `until` has been spoken; the last shot of a beat runs to the end of the line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

CAMERAS = ("static", "push_in", "pull_out", "pan_left", "pan_right", "tilt_up", "tilt_down",
           "snap_in", "snap_out", "crash_zoom", "punch_in", "rush_left", "rush_right", "shake", "dutch_in", "impact")
OUTS = ("cut", "whip", "zoom", "chain", "flash")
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
    sb = prepare(sb, base=path.parent)
    sb["_source"] = str(path.resolve())
    return sb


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
    sb.setdefault("places", {})
    sb.setdefault("voices", {})
    sb["voices"].setdefault("narrator", "am_michael")
    for name, char in sb["characters"].items():
        if not isinstance(char, dict) or not char.get("look"):
            errors.append(f"character {name!r} needs a `look` description")
            continue
        if char.get("voice"):
            sb["voices"].setdefault(name, char["voice"])
        parent = char.get("base")
        if parent is not None and (parent not in sb["characters"] or parent == name or sb["characters"][parent].get("base")):
            errors.append(f"character {name!r}: `base` must name another character that has no `base` of its own")
    for name, place in sb["places"].items():
        if not isinstance(place, dict) or not place.get("look"):
            errors.append(f"place {name!r} needs a `look` description")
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
            if len(shot["cast"]) > 3:
                errors.append(f"{swhere}: at most three named characters per shot (the image model takes four references)")
            if shot.get("place") is not None and shot["place"] not in sb["places"]:
                errors.append(f"{swhere}: place {shot['place']!r} is not in `places`")
            expression = shot.get("expression")
            if expression is not None and not isinstance(expression, (str, dict)):
                errors.append(f"{swhere}: `expression` must be text, or an object of character name to text")
            if isinstance(expression, dict):
                for name in expression:
                    if name not in shot["cast"]:
                        errors.append(f"{swhere}: expression for {name!r}, who is not in this shot's `cast`")
            then = shot.get("then")
            if then is not None:
                if not isinstance(then, dict) or not (then.get("expression") or then.get("action")):
                    errors.append(f"{swhere}: `then` needs an `expression` or `action` (what changes by the end of the shot)")
                else:
                    then["at"] = float(then.get("at", 0.45))
                    if not 0.15 <= then["at"] <= 0.85:
                        errors.append(f"{swhere}: `then.at` is a fraction of the shot between 0.15 and 0.85")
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


def _expression_text(shot: dict) -> str:
    expression = shot.get("expression")
    if not expression:
        return ""
    if isinstance(expression, dict):
        return "; ".join(f"{name}: {text.rstrip('.')}" for name, text in expression.items())
    return expression.rstrip(".")


def image_prompt(sb: dict, shot: dict, style_first: bool = False) -> str:
    """A text-only prompt for a shot's key frame, for models that take no reference images.
    Models with a short prompt limit (Stable Diffusion 1.5 reads 77 tokens) need the style first,
    or it is cut off and the look drifts from shot to shot."""
    scene = [shot["image"].strip().rstrip(".")]
    if _expression_text(shot):
        scene.append(_expression_text(shot))
    for name in shot.get("cast", []):
        scene.append(sb["characters"][name]["look"].strip().rstrip("."))
    if shot.get("place"):
        scene.append(sb["places"][shot["place"]]["look"].strip().rstrip("."))
    style = [sb["style"].strip().rstrip(".")] if sb.get("style") else []
    return ". ".join(style + scene if style_first else scene + style) + "."


def references(sb: dict, shot: dict) -> list[tuple[str, str]]:
    """The reference images a shot is drawn from, in order: ("character", name) and ("place", name)."""
    refs = [("character", name) for name in shot.get("cast", [])]
    if shot.get("place"):
        refs.append(("place", shot["place"]))
    return refs


def guided_prompt(sb: dict, shot: dict) -> str:
    """The prompt for a reference-guided model (FLUX.2 [klein]): the scene and the acting first, then who is
    who in the reference images, then the style. Each character's look is restated, because the style's
    palette otherwise repaints clothes (a grey hat turns green when the palette says emerald)."""
    parts = [shot["image"].strip().rstrip(".")]
    if _expression_text(shot):
        parts.append("Facial expression and acting, exaggerated like a caricature: " + _expression_text(shot))
    for number, (kind, name) in enumerate(references(sb, shot), 1):
        if kind == "character":
            parts.append(f"The character in reference image {number}: {sb['characters'][name]['look'].rstrip('.')}")
        else:
            parts.append(f"The setting is the place in reference image {number}: {sb['places'][name]['look'].rstrip('.')}")
    if shot.get("cast"):
        parts.append("Keep each character's face, hair, build, clothes and their colours exactly as in the reference images")
    if sb.get("style"):
        parts.append(sb["style"].strip().rstrip("."))
    return ". ".join(parts) + "."


def then_prompt(sb: dict, shot: dict) -> str:
    """The prompt that turns a shot's key frame into its end state, by editing that frame."""
    then = shot["then"]
    change = "; ".join(t.rstrip(".") for t in (then.get("expression"), then.get("action")) if t)
    return (f"The same image with the same framing, background, lighting and characters, but now: {change}. "
            f"Make the expression big and exaggerated like a caricature. Keep every face, hairstyle, piece of clothing "
            f"and colour exactly as it is. {sb.get('style', '').rstrip('.')}.")


def stats(sb: dict) -> dict:
    shots = all_shots(sb)
    words = sum(len(b["text"].split()) for b in sb["beats"])
    return {"beats": len(sb["beats"]), "shots": len(shots), "words": words,
            "speakers": sorted({b["who"] for b in sb["beats"]})}
