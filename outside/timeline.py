"""Shot timeline for the don't-look-outside short (pure Python, shared by the Blender scene and the
sound). Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json, on the word where a
list names a new thing (word times are split by character count, as the burned-in captions are).

view (lighting): "tvroom" = night indoors by the TV's light, "dark" = indoors by day behind the boarded
windows (slits of light), "day" = building in the afternoon sun, "dusk", "night" (the floodlights and
sirens), "hall" = the front hall at night, floodlight leaking round the door, "morning" = the drone goes
up, "feed" = the drone camera's picture (graded in post)."""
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
    ("tv", 0.0, s(1) - 0.1, "tvroom"),                            # Something is out there.
    ("shut", s(1) - 0.1, s(2) - 0.1, "tvroom"),                   # Anyone who sees it goes mad.
    ("boards", s(2) - 0.1, s(3) - 0.1, "day"),                    # So you board up the windows.
    ("fridge", s(3) - 0.1, s(4) - 0.1, "dark"),                   # But you still need food.
    ("rope", s(4) - 0.1, s(5) - 0.1, "day"),                      # So you go out blindfolded... on a rope.
    ("slip", s(5) - 0.1, s(6) - 0.1, "day"),                      # But the blindfold slips.
    ("tunnel", s(6) - 0.1, s(7) - 0.06, "day"),                   # So you build a tunnel to the car.
    ("foil", s(7) - 0.06, s(8) - 0.06, "day"),                    # Wrap the house in foil.
    ("spikes", s(8) - 0.06, word(8, 2) - 0.05, "dusk"),          # Add spikes.
    ("flood", word(8, 2) - 0.05, word(8, 3) - 0.05, "night"),    # Floodlights.
    ("sirens", word(8, 3) - 0.05, s(9) - 0.1, "night"),          # Sirens.
    ("knock", s(9) - 0.1, s(10) - 0.1, "hall"),                   # But every night... something knocks at the door.
    ("drone", s(10) - 0.1, s(11) - 0.06, "morning"),              # So you send out a camera...
    ("see", s(11) - 0.06, s(12) - 0.1, "feed"),                   # and finally, you see it.
    ("street", s(12) - 0.1, s(13) - 0.1, "feed"),                 # The whole street is wearing blindfolds.
    ("house", s(13) - 0.1, END, "morning"),                       # Because of your house.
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
