# Face atlas for toon characters (drawn 2D faces projected onto a 3D egg head).
# Grid: rows = expression x eye state (open/closed), cols = mouth (rest, half-open, wide-open).
# Usage: python3 faces.py <out.png> <json traits>
import sys, json, math
from PIL import Image, ImageDraw

EXPR = ["neutral", "happy", "smug", "worried", "shocked", "angry", "sad", "sleepy"]
MOUTHS = 3
C = 512          # cell size (px); the face is drawn in the middle of the cell
SS = 2           # supersample

def draw_face(tr, expr, closed, mouth):
    S = C * SS; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    k = lambda v: int(v * S)
    ink = (20, 16, 14, 255); lw = k(0.022)
    # ---- eyes
    ex, ey, ew, eh = 0.135, 0.40, 0.115, 0.16
    if expr == "shocked": ew, eh = 0.135, 0.19
    if expr in ("sleepy",): closed_amt = 0.55
    else: closed_amt = 0.0
    look = tr.get("look", 0.0)
    for side in (-1, 1):
        cx = 0.5 + side * ex
        if closed:
            # closed eye: curved line
            y = ey + 0.01
            if expr == "happy": d.arc([k(cx - ew / 1.6), k(y - 0.05), k(cx + ew / 1.6), k(y + 0.05)], 200, 340, fill=ink, width=lw)
            else: d.arc([k(cx - ew / 1.6), k(y - 0.06), k(cx + ew / 1.6), k(y + 0.03)], 20, 160, fill=ink, width=lw)
            continue
        box = [k(cx - ew / 2), k(ey - eh / 2), k(cx + ew / 2), k(ey + eh / 2)]
        d.ellipse(box, fill=(255, 255, 255, 255), outline=ink, width=lw)
        pr = 0.032 if expr != "shocked" else 0.022
        px, py = cx + look * 0.025 + side * 0.004, ey + 0.012
        if expr == "sad": py += 0.02
        d.ellipse([k(px - pr), k(py - pr * 1.25), k(px + pr), k(py + pr * 1.25)], fill=ink)
        d.ellipse([k(px - pr * 0.35 + 0.012), k(py - pr * 0.9), k(px + pr * 0.25 + 0.012), k(py - pr * 0.25)], fill=(255, 255, 255, 255))
        lid = closed_amt
        if expr == "smug": lid = 0.42
        if expr == "angry": lid = 0.25
        if lid > 0:   # upper eyelid in skin colour with a line
            sk = tuple(tr["skin"]) + (255,)
            top = ey - eh / 2 - 0.01; cut = top + eh * lid
            d.rectangle([k(cx - ew / 2 - 0.01), k(top - 0.02), k(cx + ew / 2 + 0.01), k(cut)], fill=sk)
            d.line([k(cx - ew / 2 + 0.005), k(cut), k(cx + ew / 2 - 0.005), k(cut)], fill=ink, width=lw)
    # ---- eyebrows
    bw = k(tr.get("brow", 0.03)); by = ey - eh / 2 - 0.06
    for side in (-1, 1):
        cx = 0.5 + side * ex
        inner, outer = cx - side * 0.06, cx + side * 0.07
        yi, yo = by, by - 0.005
        if expr == "angry": yi, yo = by + 0.045, by - 0.02
        if expr in ("worried", "sad"): yi, yo = by - 0.035, by + 0.02
        if expr == "shocked": yi = yo = by - 0.05
        if expr == "smug": yi, yo = (by + 0.02, by - 0.03) if side == 1 else (by + 0.01, by)
        if expr == "happy": yi, yo = by - 0.01, by - 0.01
        d.line([k(inner), k(yi), k((inner + outer) / 2), k(min(yi, yo) - 0.012), k(outer), k(yo)], fill=ink, width=bw, joint="curve")
    # ---- nose (small)
    d.arc([k(0.475), k(0.48), k(0.525), k(0.535)], 10, 170, fill=ink, width=k(0.014))
    # ---- mouth
    my = 0.63; mc = (90, 25, 25, 255); tongue = (205, 80, 80, 255)
    if mouth == 0:
        if expr in ("happy", "smug"):
            off = 0.03 if expr == "smug" else 0
            d.arc([k(0.43 + off), k(my - 0.06), k(0.57 + off), k(my + 0.02)], 15, 165, fill=ink, width=lw)
        elif expr in ("sad", "worried"):
            d.arc([k(0.45), k(my - 0.005), k(0.55), k(my + 0.05)], 200, 340, fill=ink, width=lw)
        elif expr == "shocked":
            d.ellipse([k(0.475), k(my - 0.02), k(0.525), k(my + 0.035)], fill=mc, outline=ink, width=lw)
        elif expr == "angry":
            d.line([k(0.445), k(my + 0.005), k(0.555), k(my - 0.005)], fill=ink, width=lw)
        else:
            d.line([k(0.465), k(my), k(0.535), k(my)], fill=ink, width=lw)
    else:
        w = 0.045 if mouth == 1 else 0.07; h = 0.03 if mouth == 1 else 0.075
        if expr in ("happy", "smug"):
            d.chord([k(0.5 - w * 1.3), k(my - h), k(0.5 + w * 1.3), k(my + h)], 0, 180, fill=mc, outline=ink, width=lw)
            d.chord([k(0.5 - w * 0.7), k(my + h * 0.1), k(0.5 + w * 0.7), k(my + h)], 0, 180, fill=tongue)
        else:
            d.ellipse([k(0.5 - w), k(my - h * 0.6), k(0.5 + w), k(my + h)], fill=mc, outline=ink, width=lw)
            d.chord([k(0.5 - w * 0.6), k(my + h * 0.2), k(0.5 + w * 0.6), k(my + h * 0.95)], 180, 360, fill=tongue)
    # ---- mustache
    mu = tr.get("mustache")
    if mu:
        col = tuple(mu) + (255,); mx, myy = 0.5, 0.565
        for side in (-1, 1):
            d.chord([k(mx + (side - 1) * 0.06 + (0 if side < 0 else 0)), k(myy - 0.04), k(mx + (side + 1) * 0.06), k(myy + 0.05)], 180, 360, fill=col)
        d.ellipse([k(mx - 0.03), k(myy - 0.03), k(mx + 0.03), k(myy + 0.02)], fill=col)
    if tr.get("blush"):
        for side in (-1, 1):
            d.ellipse([k(0.5 + side * 0.2 - 0.04), k(0.53), k(0.5 + side * 0.2 + 0.04), k(0.575)], fill=(240, 140, 130, 90))
    return im.resize((C, C), Image.LANCZOS)

def atlas(tr):
    A = Image.new("RGBA", (C * MOUTHS, C * len(EXPR) * 2), (0, 0, 0, 0))
    for ei, e in enumerate(EXPR):
        for cl in (0, 1):
            for m in range(MOUTHS):
                A.paste(draw_face(tr, e, cl, m), (m * C, (ei * 2 + cl) * C))
    return A

if __name__ == "__main__":
    out, tr = sys.argv[1], json.loads(sys.argv[2])
    atlas(tr).save(out)
    print(out, len(EXPR) * 2, "rows x", MOUTHS, "cols")
