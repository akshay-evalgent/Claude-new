"""Shot timeline for the tomato-thief short (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json, on the word where a list
names a new thing (word times are split by character count, as the burned-in captions are).

view (lighting): "night" = moonlight, "morning" = low golden sun (the discoveries, in pyjamas),
"day" = building in the afternoon, "dusk" = the motion light and the camera going up, "ir" = the night
camera's footage (lit by its infrared lamp; graded in post)."""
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
    ("grab", 0.0, word(0, 4) - 0.05, "night"),                    # Every night, someone takes
    ("find", word(0, 4) - 0.05, s(1) - 0.1, "morning"),          # a bite out of your tomatoes.
    ("fence", s(1) - 0.1, s(2) - 0.08, "day"),                    # So you build a fence.
    ("still", s(2) - 0.08, s(3) - 0.08, "morning"),               # But they still get in.
    ("scarecrow", s(3) - 0.08, word(3, 5) - 0.05, "day"),        # So you add a scarecrow.
    ("lights", word(3, 5) - 0.05, word(3, 7) - 0.05, "dusk"),     # Motion lights.
    ("sprinklers", word(3, 7) - 0.05, s(4) - 0.08, "day"),       # Sprinklers.
    ("anyway", s(4) - 0.08, s(5) - 0.1, "morning"),               # They get in anyway.
    ("moat", s(5) - 0.1, s(6) - 0.05, "day"),                     # So you dig a moat around the garden...
    ("wall", s(6) - 0.05, s(7) - 0.05, "day"),                    # build a wall...
    ("vault", s(7) - 0.05, s(8) - 0.08, "day"),                   # and lock it behind a bank-vault door.
    ("lasers", s(8) - 0.08, s(9) - 0.1, "night"),                 # With lasers.
    ("morning", s(9) - 0.1, s(10) - 0.1, "morning"),              # But every morning... another bite.
    ("camera", s(10) - 0.1, s(11) - 0.06, "dusk"),                # So you set up a night camera...
    ("footage", s(11) - 0.06, s(12) - 0.12, "ir"),                # and finally, there's the thief.
    ("you", s(12) - 0.12, e(12) + 0.45, "ir"),                    # It's you. Sleepwalking.
    ("gag", e(12) + 0.45, END, "morning"),                        # (the tomato in your pyjama pocket)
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
