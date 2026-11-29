"""Shot timeline for "The Falling Elevator" (pure Python, shared by the Blender scene and the sound).
Shots are cut to the narration line timings in $QS_SCRATCH/vo_timing.json (written by voiceover.py),
in the same format as ../doghouse/timeline.py.

view: "lobby" = the 40th-floor landing and stairwell; "car" = inside the elevator car;
"shaft" = the shaft in cutaway (the near wall removed), the car, rails, cables and machine."""
import json, os

FPS = 24
TIMING = json.load(open(os.path.join(os.environ["QS_SCRATCH"], "vo_timing.json")))
LN = TIMING["lines"]
END = TIMING["total"] - 1.0


def f(t):
    return int(round(t * FPS)) + 1


def s(i):
    return LN[i]["start"]


def e(i):
    return LN[i]["end"]


def w(i, frac):
    return LN[i]["start"] + (LN[i]["end"] - LN[i]["start"]) * frac


C = 0.1
# (name, t0, t1, view)
SHOTS = [
    ("alone", 0.0, s(1) - C, "lobby"),            # "You're alone in an elevator, 40 floors up."  doors close on him
    ("snap", s(1) - C, s(2) - C, "shaft"),        # "Then you hear a snap."  a cable parts at the machine
    ("drop", s(2) - C, s(3) - C, "shaft"),        # "And the car drops."  cutaway, floors flying past
    ("jump", s(3) - C, s(4) - C, "car"),          # "Most people think you should jump, right before it hits."
    ("speed", s(4) - C, w(4, 0.55), "shaft"),     # "But you'd be falling at 170 km/h."
    ("hop", w(4, 0.55), s(5) - C, "car"),         # "Your best jump takes off about 10."  a feeble hop
    ("flat", s(5) - C, s(6) - 0.05, "car"),       # "So lie flat on the floor instead,"  top-down
    ("cover", s(6) - 0.05, s(7) - C, "car"),      # "spread the impact, and cover your head."
    ("thing", s(7) - C, s(8) - C, "shaft"),       # "But here's the thing."  back to normal, the car hanging still
    ("cables", s(8) - C, w(8, 0.5), "shaft"),     # "Elevators hang from several steel cables,"
    ("onecable", w(8, 0.5), s(9) - C, "shaft"),   # "and just one can usually hold the whole car."
    ("allsnap", s(9) - C, w(9, 0.52), "shaft"),   # "And if every cable snapped,"
    ("clamp", w(9, 0.52), s(10) - C, "shaft"),    # "the safety brakes would clamp onto the rails,"
    ("stop", s(10) - C, s(11) - C, "car"),        # "and stop you within a few meters."
    ("stairs", s(11) - C, s(12) - 0.05, "lobby"), # "The real danger is the stairs."
    ("trip", s(12) - 0.05, END, "lobby"),         # "In America alone, they send over a million people to the hospital..."
]
SHOT = {n: (t0, t1, v) for n, t0, t1, v in SHOTS}
CUT_FRAMES = sorted({f(t0) for _, t0, _, _ in SHOTS})

if __name__ == "__main__":
    for n, t0, t1, v in SHOTS:
        print(f"{n:10s} {t0:6.2f} {t1:6.2f} {t1 - t0:5.2f}s  f{f(t0):04d}-f{f(t1) - 1:04d}  {v}")
