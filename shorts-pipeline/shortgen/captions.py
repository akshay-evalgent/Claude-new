"""Captions and on-screen graphics as one ASS subtitle file, burned in by ffmpeg (libass).

The look follows the reference short: two or three words at a time in the lower third,
bold geometric sans, yellow fill, black outline, a small pop as each group lands.
"""
from __future__ import annotations

MAX_WORDS = 3
MAX_CHARS = 16
HOLD_AFTER = 0.30   # a group stays this long after its last word, unless the next group arrives


def group_words(words: list[dict], max_words: int = MAX_WORDS, max_chars: int = MAX_CHARS) -> list[dict]:
    """Split the spoken words into caption groups. A group never crosses a line or a sentence end."""
    groups: list[dict] = []
    cur: list[dict] = []

    def flush():
        if cur:
            groups.append({"text": " ".join(w["w"] for w in cur), "start": cur[0]["start"], "end": cur[-1]["end"],
                           "beat": cur[0]["beat"], "who": cur[0]["who"]})
            cur.clear()

    for word in words:
        if cur and (word["beat"] != cur[0]["beat"] or len(cur) >= max_words
                    or len(" ".join(w["w"] for w in cur)) + 1 + len(word["w"]) > max_chars):
            flush()
        cur.append(word)
        if word["w"][-1:] in ".?!,;:" :
            flush()
    flush()
    for i, group in enumerate(groups):
        nxt = groups[i + 1]["start"] if i + 1 < len(groups) else None
        show_end = group["end"] + HOLD_AFTER
        group["show_start"] = max(0.0, group["start"] - 0.03)
        group["show_end"] = min(show_end, nxt - 0.03) if nxt is not None and nxt - 0.03 > group["show_start"] else show_end
    return groups


def _ts(seconds: float) -> str:
    cs = max(0, round(seconds * 100))
    return f"{cs // 360000}:{cs // 6000 % 60:02d}:{cs // 100 % 60:02d}.{cs % 100:02d}"


def _esc(text: str) -> str:
    return text.replace("\\", "/").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def build_ass(timeline: dict, fonts: dict, look: dict | None = None) -> str:
    look = look or {}
    width, height = timeline["width"], timeline["height"]
    k = height / 1920
    size = round(look.get("caption_size", 120) * k)
    margin_v = round(height * (1 - look.get("caption_y", 0.775)))
    yellow = look.get("caption_colour", "&H0038E0FF")  # ASS colours are BGR: this is #FFE038
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Caption,{fonts['caption']},{size},{yellow},{yellow},&H00101010,&H78000000,0,0,0,0,100,100,{round(2 * k)},0,1,{round(10 * k)},{round(4 * k)},2,{round(80 * k)},{round(80 * k)},{margin_v},1
Style: Title,{fonts['title']},{round(150 * k)},&H00FFFFFF,&H00FFFFFF,&H00303030,&H64000000,0,0,0,0,100,100,1,0,1,{round(2 * k)},{round(5 * k)},8,{round(60 * k)},{round(60 * k)},{round(250 * k)},1
Style: Tag,{fonts['caption']},{round(190 * k)},&H00D6F3FF,&H00D6F3FF,&H00202020,&H64000000,0,0,0,0,100,100,0,0,1,{round(6 * k)},{round(5 * k)},5,{round(40 * k)},{round(40 * k)},{round(40 * k)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for graphic in timeline["graphics"]:
        style = "Title" if graphic["style"] == "title" else "Tag"
        tags = "\\fad(120,120)" if style == "Title" else "\\fscx60\\fscy60\\t(0,110,\\fscx108\\fscy108)\\t(110,180,\\fscx100\\fscy100)\\fad(0,90)"
        if graphic.get("pos"):
            tags += f"\\an5\\pos({round(graphic['pos'][0] * width)},{round(graphic['pos'][1] * height)})"
        lines.append(f"Dialogue: 1,{_ts(graphic['start'])},{_ts(graphic['end'])},{style},,0,0,0,,{{{tags}}}{_esc(graphic['text'])}")
    for group in group_words(timeline["words"]):
        pop = "\\fscx84\\fscy84\\t(0,80,\\fscx104\\fscy104)\\t(80,140,\\fscx100\\fscy100)"
        lines.append(f"Dialogue: 2,{_ts(group['show_start'])},{_ts(group['show_end'])},Caption,,0,0,0,,{{{pop}}}{_esc(group['text'])}")
    return header + "\n".join(lines) + "\n"
