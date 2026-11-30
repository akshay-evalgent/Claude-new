"""Shot timeline for the parking-spot short (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json, on the word where a list
names a new thing (word times are split by character count, as the burned-in captions are).

view (lighting): "overcast" = the days after the blizzard, "night" = spraying under the street lamp,
"sunny" = the morning the ice fortress gleams, "timelapse" = a winter of days and nights, "spring" =
the melt."""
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
    ("dig", 0.0, s(1) - 0.1, "overcast"),                   # After a blizzard, you dig out your parking spot.
    ("chair", s(1) - 0.1, s(2) - 0.08, "overcast"),         # So you save it with a lawn chair.
    ("moved", s(2) - 0.08, s(3) - 0.08, "overcast"),        # But someone moves the chair and parks there anyway.
    ("cone", s(3) - 0.08, word(3, 5) - 0.05, "overcast"),   # So you add a cone.
    ("table", word(3, 5) - 0.05, word(3, 7) - 0.05, "overcast"),  # A table.
    ("couch", word(3, 7) - 0.05, s(4) - 0.08, "overcast"),  # Your couch.
    ("pile", s(4) - 0.08, s(5) - 0.1, "overcast"),          # They move all of it.
    ("wall", s(5) - 0.1, s(6) - 0.08, "overcast"),          # So you build a wall of snow around the spot.
    ("gate", s(6) - 0.08, word(6, 3) - 0.05, "overcast"),   # Then a gate.
    ("tower", word(6, 3) - 0.05, s(7) - 0.1, "overcast"),   # And a watchtower.
    ("spray", s(7) - 0.1, s(8) - 0.06, "night"),            # Every night, you spray it with water...
    ("fortress", s(8) - 0.06, s(9) - 0.1, "sunny"),         # until it's an ice fortress.
    ("winter", s(9) - 0.1, s(10) - 0.1, "timelapse"),       # Nobody touches your spot all winter.
    ("melt", s(10) - 0.1, s(11) - 0.06, "spring"),          # Then spring comes, and the fortress finally melts...
    ("hydrant", s(11) - 0.06, s(12) - 0.12, "spring"),      # revealing a fire hydrant.
    ("never", s(12) - 0.12, END, "spring"),                 # It was never a parking spot.
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})


def F(name, u):
    """Frame at fraction u through a shot."""
    t0, t1, _ = SHOT[name]
    return f(t0 + (t1 - t0) * u)


# story beats (seconds)
MELT = (s(10) + 0.2, s(11) + 0.9)      # the spring melt, over the melt shot into the hydrant shot

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:9s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
    print("frames", f(END) - 1)
