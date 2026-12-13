"""Shot timeline for the ice-card short (pure Python, shared by the Blender scene and the sound). Shots are
cut to the narration line timings in $QS_SCRATCH/vo_timing.json, and inside a line on a word (word times are
split by character count, as the burned-in captions are).

The last shot ends on the TV exactly as the first shot starts, so the Short loops: "...because" / "The Fed
raised rates again."

view (lighting): "kitchen" = indoors by day, "freezer" = inside the chest freezer, "yard" = the backyard in
low December sun, "shed" = inside the shed (the light cycles through three days in "days")."""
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
    ("news", 0.0, s(1) - 0.1, "kitchen"),                         # The Fed raised rates again.
    ("fedup", s(1) - 0.1, s(2) - 0.1, "kitchen"),                 # So you're fed up.
    ("apr", s(2) - 0.1, s(3) - 0.06, "kitchen"),                  # Your card's interest hits 30%,
    ("drop", s(3) - 0.06, word(3, 3) - 0.04, "kitchen"),          # so you freeze
    ("ice", word(3, 3) - 0.04, s(4) - 0.1, "freezer"),            # your assets.
    ("see", s(4) - 0.1, s(5) - 0.1, "freezer"),                   # But you can still see them.
    ("dig", s(5) - 0.1, s(6) - 0.06, "yard"),                     # So you bury them.
    ("pour", s(6) - 0.06, s(7) - 0.06, "yard"),                   # Make the plan concrete.
    ("shed", s(7) - 0.06, s(8) - 0.06, "yard"),                   # Build wealth on top.
    ("lock", s(8) - 0.06, s(9) - 0.1, "yard"),                    # Lock in your rate.
    ("sales", s(9) - 0.1, s(10) - 0.1, "yard"),                   # Then the holiday sales hit.
    ("loan", s(10) - 0.1, s(11) - 0.06, "yard"),                  # So you take a payday loan at 400%...
    ("hammer", s(11) - 0.06, s(12) - 0.06, "yard"),               # for a jackhammer.
    ("breaking", s(12) - 0.06, s(13) - 0.1, "shed"),              # Breaking news.
    ("days", s(13) - 0.1, word(13, 3) - 0.04, "shed"),            # Three days later,
    ("reach", word(13, 3) - 0.04, s(14) - 0.1, "shed"),           # you hit rock bottom.
    ("expired", s(14) - 0.1, s(15) - 0.1, "shed"),                # The card? Expired.
    ("newcard", s(15) - 0.1, s(16) - 0.1, "kitchen"),             # And the new one? Even higher.
    ("because", s(16) - 0.1, END, "kitchen"),                     # Because... (back to the TV: the loop)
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
