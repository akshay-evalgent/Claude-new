"""Shot timeline for the quake-house short (pure Python, shared by the Blender scene and the sound). Shots are
cut to the narration line timings in $QS_SCRATCH/vo_timing.json, and inside a line on a word (word times are
split by character count, as the burned-in captions are).

The last shot (the neighbours' TV wobbling) is framed like the first (yours), so the Short loops: "They
think it's just..." / "A tiny earthquake."

view (lighting): "room" = inside your living room by day, "street" = outside on the hill, "ride" = inside
your living room while the house rolls, "room2" = the neighbours' living room."""
import json, os

FPS = 24
TIMING = json.load(open(os.path.join(os.environ["QS_SCRATCH"], "vo_timing.json")))
LN = TIMING["lines"]
END = TIMING["total"]


def f(t):
    return int(round(t * FPS)) + 1


def s(i):  # start of narration line i
    return LN[i]["start"]


def e(i):  # end of narration line i
    return LN[i]["end"]


def w(i, frac):
    """Time at a fraction of line i."""
    return LN[i]["start"] + (LN[i]["end"] - LN[i]["start"]) * frac


def word(i, k):
    """Start time of word k of line i, split by character count like the captions."""
    words = LN[i].get("caption", LN[i]["text"]).replace("...", "").split()
    n = sum(len(x) for x in words)
    return w(i, sum(len(x) for x in words[:k]) / n)


# (name, t0, t1, view)
SHOTS = [
    ("quake", 0.0, s(1) - 0.1, "room"),                         # A tiny earthquake.
    ("tv", s(1) - 0.1, s(2) - 0.1, "room"),                     # Your TV doesn't survive.
    ("bolt", s(2) - 0.1, s(3) - 0.06, "room"),                  # So you bolt everything down.
    ("shelves", s(3) - 0.06, s(4) - 0.06, "room"),              # Shelves.
    ("fridge", s(4) - 0.06, s(5) - 0.06, "room"),               # Fridge.
    ("plant", s(5) - 0.06, s(6) - 0.1, "room"),                 # Even the plant.
    ("ground", s(6) - 0.1, s(7) - 0.1, "street"),               # But the house is bolted to the ground.
    ("springs", s(7) - 0.1, s(8) - 0.1, "street"),              # So you put the house on springs.
    ("truck", s(8) - 0.1, s(9) - 0.1, "street"),                # Now it bounces when a truck goes by.
    ("shocks", s(9) - 0.1, s(10) - 0.06, "street"),             # So you add shock absorbers.
    ("bearings", s(10) - 0.06, s(11) - 0.1, "street"),          # And giant ball bearings.
    ("engineer", s(11) - 0.1, s(12) - 0.1, "street"),           # Engineers call it base isolation.
    ("next", s(12) - 0.1, s(13) - 0.1, "room"),                 # The next quake is even smaller.
    ("still", s(13) - 0.1, s(14) - 0.1, "room"),                # Nothing falls. Nothing moves.
    ("except", s(14) - 0.1, s(15) - 0.1, "street"),             # Except the house.
    ("roll", s(15) - 0.1, s(16) - 0.1, "street"),               # It rolls all the way down the hill,
    ("inside", s(16) - 0.1, word(16, 3) - 0.04, "ride"),        # into your neighbors'
    ("crash", word(16, 3) - 0.04, s(17) - 0.1, "street"),       # living room.
    ("just", s(17) - 0.1, END, "room2"),                        # They think it's just... (their TV: the loop)
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})


def F(name, u):
    """Frame at fraction u through a shot."""
    t0, t1, _ = SHOT[name]
    return f(t0 + (t1 - t0) * u)


if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
    print("frames", f(END) - 1)
