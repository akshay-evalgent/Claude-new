"""Timeline: where every beat, shot, word and graphic sits in time. The voice sets the pace."""
from __future__ import annotations

DEFAULT_GAP = 0.16       # pause after a line
DEFAULT_TAIL = 0.7       # hold on the last picture
MIN_SHOT = 0.42          # shorter than this and a shot only flickers


def build(sb: dict, voiced: list[dict], gap: float = DEFAULT_GAP, tail: float = DEFAULT_TAIL) -> dict:
    fps = sb["format"]["fps"]
    snap = lambda t: round(t * fps) / fps  # noqa: E731 - cuts sit on frame boundaries

    beats, shots, words, graphics, warnings = [], [], [], [], []
    cursor = 0.0
    for bi, (beat, voice) in enumerate(zip(sb["beats"], voiced)):
        start = cursor
        last_beat = bi == len(sb["beats"]) - 1
        end = snap(start + voice["duration"] + (tail if last_beat else float(beat.get("gap", gap))))
        beats.append({"index": bi, "who": beat["who"], "start": start, "end": end, "wav": voice["wav"],
                      "speech_end": start + voice["duration"]})
        for wi, word in enumerate(voice["words"]):
            words.append({"w": word["w"], "start": start + word["start"], "end": start + word["end"],
                          "beat": bi, "who": beat["who"], "index": wi})
        shot_start = start
        for si, shot in enumerate(beat["shots"]):
            if si == len(beat["shots"]) - 1:
                shot_end = end
            else:
                cut_word = voice["words"][shot["_until_word"]]
                next_word = voice["words"][shot["_until_word"] + 1]
                # cut in the breath between the two words, never after the next one has started
                shot_end = snap(start + min(cut_word["end"] + 0.03, next_word["start"]))
                shot_end = max(shot_end, snap(shot_start) + 1 / fps)
            if shot_end - shot_start < MIN_SHOT:
                warnings.append(f"shot {shot['id']} lasts {shot_end - shot_start:.2f}s; it will flash by")
            entry = {"id": shot["id"], "beat": bi, "start": shot_start, "end": shot_end,
                     "camera": shot["camera"], "out": shot["out"], "focus": shot.get("focus")}
            shots.append(entry)
            graphic = shot.get("graphic")
            if graphic:
                g_start = shot_start + float(graphic.get("at", 0.12))
                g_end = min(shot_end, g_start + float(graphic["dur"])) if graphic.get("dur") else shot_end
                graphics.append({"text": graphic["text"], "style": graphic["style"], "start": g_start,
                                 "end": max(g_end, g_start + 0.3), "pos": graphic.get("pos")})
            shot_start = shot_end
        cursor = end
    duration = cursor
    frame = 0
    for shot in shots:  # whole frames per shot, no gaps and no overlaps
        shot["first_frame"] = frame
        frame = round(shot["end"] * fps)
        shot["frames"] = max(1, frame - shot["first_frame"])
        frame = shot["first_frame"] + shot["frames"]
    shots[-1]["out"] = "cut"
    return {"fps": fps, "width": sb["format"]["width"], "height": sb["format"]["height"],
            "duration": frame / fps, "frames": frame, "beats": beats, "shots": shots, "words": words,
            "graphics": graphics, "warnings": warnings, "speech_seconds": sum(v["duration"] for v in voiced)}
