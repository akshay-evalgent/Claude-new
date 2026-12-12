"""Shot timeline for the tornado-watch short (pure Python, shared by the Blender scene and the sound). Shots
are cut to the narration line timings in $QS_SCRATCH/vo_timing.json, and inside a line on the word where a
list names a new thing (word times are split by character count, as the burned-in captions are).

view (lighting): "storm" = outside under the supercell, "bath" = the bathroom (a window on the storm),
"hit" = outside with the tornado on top of you, "sky" = up inside the funnel."""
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
    ("phone", 0.0, s(1) - 0.1, "storm"),                          # There's a tornado watch.
    ("watch", s(1) - 0.1, s(2) - 0.1, "storm"),                   # So you watch.
    ("warning", s(2) - 0.1, s(3) - 0.1, "storm"),                 # Then it turns into a warning.
    ("tub", s(3) - 0.1, s(4) - 0.1, "bath"),                      # So you hide in the bathtub.
    ("peek", s(4) - 0.1, s(5) - 0.1, "bath"),                     # But what if the whole house goes?
    ("bolts", s(5) - 0.1, s(6) - 0.06, "storm"),                  # So you bolt it to the ground.
    ("chains", s(6) - 0.06, s(7) - 0.06, "storm"),                # Chain it down.
    ("concrete", s(7) - 0.06, s(8) - 0.1, "storm"),               # Pour concrete.
    ("hits", s(8) - 0.1, s(9) - 0.08, "hit"),                     # Then it hits.
    ("tramp", s(9) - 0.08, word(9, 3) - 0.05, "hit"),             # It takes the trampoline.
    ("mailbox", word(9, 3) - 0.05, word(9, 5) - 0.05, "hit"),     # The mailbox.
    ("shed", word(9, 5) - 0.05, s(10) - 0.1, "hit"),              # The neighbor's shed.
    ("budge", s(10) - 0.1, s(11) - 0.06, "hit"),                  # But your house doesn't budge...
    ("lift", s(11) - 0.06, s(12) - 0.1, "hit"),                   # so it takes the whole yard.
    ("inside", s(12) - 0.1, s(13) - 0.1, "bath"),                 # With you still in the tub.
    ("float", s(13) - 0.1, END, "sky"),                           # Should've just watched.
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
