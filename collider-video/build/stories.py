"""Five Short stories for shortkit.py. Each line: (on-screen text, spoken text or None, [scenes]).
Scene keys: s (scene type), cam (push/pull/panL/panR/shake/none), w (time weight), texts [(t0, text, y, size, colour)],
stamp (t0, text[, colour]); plus scene-specific parameters. Colours: y yellow, r red, w white, i ice, g green.
"""

def P(src, cam="push", **kw): return dict(s="photo", src=src, cam=cam, **kw)
def F(src, cam="push", **kw): return dict(s="photo", src=src, cam=cam, frame="film", **kw)
def C(key, cam="push", **kw): return dict(s="clip", key=key, cam=cam, **kw)
def N(a, b, cam="push", **kw): return dict(s="counter", a=a, b=b, cam=cam, **kw)
def T(cam="pull", bg="dark", **kw): return dict(s="bigtext", cam=cam, bg=bg, **kw)
def M(view, cam="none", **kw): return dict(s="map", view=view, cam=cam, **kw)
def G(name, cam="push", **kw): return dict(s=name, cam=cam, **kw)

STORIES = {}

# ------------------------------------------------------------------ 1. Camp Century / Project Iceworm
STORIES["iceworm"] = dict(
    title="The US Army Hid a Nuclear City Inside a Glacier",
    bass=[36, 36, 39, 34], bpm=116,
    clips={
        "painting": dict(src="raw/cc_progress.mp4", ss=501), "trench": dict(src="raw/cc_progress.mp4", ss=596),
        "tunnel": dict(src="raw/cc_progress.mp4", ss=1693), "mess": dict(src="raw/cc_progress.mp4", ss=1789),
        "reactor": dict(src="raw/cc_progress.mp4", ss=1407), "radiation": dict(src="raw/cc_progress.mp4", ss=1503),
        "bigtunnel": dict(src="raw/cc_bigpicture.mp4", ss=1669),
        "icebergs": dict(src="commons:v_ice", ss=20, mode="full"),
        "icebergs2": dict(src="commons:v_ice", ss=75, mode="full"),
    },
    lines=[
        ("In 1959, the US Army built a city inside a glacier.", "In nineteen fifty-nine, the US Army built a city inside a glacier.",
         [C("icebergs", texts=[(.2, "1959", 520, 200, "w")]), C("painting", texts=[(.3, "A CITY IN THE ICE", 420, 96, "y")])]),
        ("Camp Century. 21 tunnels carved into the Greenland ice sheet.", "Camp Century. Twenty-one tunnels carved into the Greenland ice sheet.",
         [M((-75, -10, 58, 84), z0=1.6, hl=["Greenland"], pins=[(-61.1, 77.2, "CAMP CENTURY")]), C("trench", texts=[(.3, "21 TUNNELS", 420, 120, "y")])]),
        ("Bunks, kitchens, labs... and a nuclear reactor.", None,
         [C("mess", cam="panL"), C("reactor", texts=[(.25, "NUCLEAR REACTOR", 420, 100, "r")])]),
        ("But it was a cover story.", None, [F("cc_layout", cam="push", stamp=(.35, "COVER STORY"))]),
        ("The real plan, Project Iceworm, was to hide 600 nuclear missiles under the ice, aimed at the Soviet Union.",
         "The real plan, Project Iceworm, was to hide six hundred nuclear missiles under the ice, aimed at the Soviet Union.",
         [G("ice", mode="missiles", texts=[(.3, "PROJECT ICEWORM", 300, 100, "y"), (.9, "600 MISSILES", 430, 110, "r")]),
          C("tunnel", texts=[(.2, "UNDER THE ICE", 420, 110, "w")]),
          M((-80, 50, 40, 88), arc=((-61.1, 77.2), (37.6, 55.75)), hl=["Greenland", "Russia"], texts=[(.4, "TARGET: USSR", 360, 110, "r")])]),
        ("There was one problem. Ice moves.", None, [C("icebergs2", cam="pull", texts=[(.5, "ICE MOVES", 520, 170, "w")])]),
        ("The glacier slowly crushed the tunnels, and in 1967 the Army walked away.",
         "The glacier slowly crushed the tunnels, and in nineteen sixty-seven the Army walked away.",
         [G("ice", mode="crush", texts=[(.3, "CRUSHED", 400, 150, "r")]), C("bigtunnel", stamp=(.4, "ABANDONED 1967"))]),
        ("They left the waste behind: fuel, sewage, and radioactive coolant.", None,
         [C("radiation", cam="push"), G("ice", mode="waste", texts=[(.3, "LEFT BEHIND", 380, 120, "y")])]),
        ("It was meant to stay frozen forever. Now the ice is melting.", None,
         [F("cc_radar", texts=[(.2, "STILL DOWN THERE", 400, 100, "w")]), C("icebergs", cam="pull", texts=[(.3, "MELTING", 520, 180, "i")])]),
    ],
)

# ------------------------------------------------------------------ 2. Project Habakkuk
STORIES["habakkuk"] = dict(
    title="Britain Tried to Build an Aircraft Carrier Out of Ice",
    bass=[38, 41, 36, 34], bpm=120,
    clips={"icebergs": dict(src="commons:v_ice", ss=40, mode="full"),
           "icebergs2": dict(src="commons:v_ice", ss=110, mode="full")},
    lines=[
        ("During World War Two, Britain tried to build an aircraft carrier out of ice.", None,
         [C("icebergs", texts=[(.3, "MADE OF ICE", 520, 150, "i")]), F("hb_carrier", texts=[(.2, "AN AIRCRAFT CARRIER", 380, 90, "y")])]),
        ("2,000 feet long. 2 million tons.", "Two thousand feet long. Two million tons.",
         [G("ship", cam="none", texts=[(.1, "2,000 FT", 400, 170, "y")]), N(0, 2000000, label="TONS", bg="ice")]),
        ("The secret was pykrete: frozen water mixed with sawdust.", None,
         [P("hb_sawdust", texts=[(.2, "WATER + SAWDUST", 420, 100, "w")]), T(bg="ice", texts=[(.1, "= PYKRETE", 900, 170, "i")])]),
        ("It's so tough that when an admiral fired a pistol at a block, the bullet bounced off.", None,
         [F("hb_mountbatten", cam="push", texts=[(.2, "THE ADMIRAL", 400, 110, "y")]), G("bullet", cam="shake", texts=[(.1, "BANG", 420, 170, "r")])]),
        ("In 1943, they built a test model on a lake in Canada.", "In nineteen forty-three, they built a test model on a lake in Canada.",
         [M((-140, -50, 40, 75), z0=1.5, hl=["Canada"], pins=[(-118.09, 52.92, "PATRICIA LAKE")]), P("hb_lake", texts=[(.2, "1943", 480, 190, "w")])]),
        ("It worked. It barely melted.", None, [P("hb_iceberg", cam="pull", texts=[(.15, "IT WORKED", 500, 150, "g")])]),
        ("But costs exploded, and longer-range planes made it pointless.", None,
         [N(1, 10, pre="x", label="COST", bg="red", col="r"), F("hb_model1", stamp=(.35, "CANCELLED"))]),
        ("The model was left to melt. It took three summers.", None, [G("melt", texts=[(.1, "3 SUMMERS", 420, 150, "y")])]),
        ("Pieces of it still lie at the bottom of the lake.", None, [P("hb_lake2", cam="pull", texts=[(.3, "STILL THERE", 500, 160, "w")])]),
    ],
)

# ------------------------------------------------------------------ 3. NB-36H nuclear bomber
STORIES["bomber"] = dict(
    title="America Flew a Live Nuclear Reactor Over Texas",
    bass=[33, 33, 36, 31], bpm=122,
    clips={},
    lines=[
        ("In 1955, America flew a live nuclear reactor over Texas.", "In nineteen fifty-five, America flew a live nuclear reactor over Texas.",
         [P("nb_contrails", fx=.5, texts=[(.2, "1955", 500, 200, "w")]), P("nb_rear", fx=.6, texts=[(.3, "LIVE REACTOR", 430, 130, "r")])]),
        ("The plane was a giant bomber, the NB-36H.", "The plane was a giant bomber, the N B thirty-six H.",
         [P("nb_ramp", cam="panR", fx=.5), P("nb_side", texts=[(.2, "NB-36H", 450, 170, "y")])]),
        ("Its crew sat in a cockpit sealed in lead and rubber. Tons of shielding.", None,
         [P("nb_cockpit", fx=.45, texts=[(.3, "LEAD + RUBBER", 420, 120, "y")]), P("nb_front", fx=.3, texts=[(.2, "TONS OF SHIELDING", 430, 100, "w")])]),
        ("Every flight, a second plane followed it...", None, [P("nb_b50", fx=.5, texts=[(.3, "THE CHASE PLANE", 420, 100, "y")])]),
        ("carrying troops ready to parachute in and guard the wreck if it crashed.", None,
         [P("nb_b50", fx=.25, cam="panR", texts=[(.2, "TROOPS ON BOARD", 430, 100, "w")]),
          T(bg="red", texts=[(.1, "IF IT CRASHED...", 820, 120, "w"), (.5, "GUARD THE WRECK", 980, 110, "y")])]),
        ("It flew 47 times.", "It flew forty-seven times.", [N(0, 47, label="FLIGHTS", bg="nb_first")]),
        ("The dream: nuclear bombers that could stay in the air for weeks.", None,
         [P("nb_contrails", fx=.3, cam="panL", texts=[(.3, "WEEKS IN THE AIR", 450, 110, "y")]),
          P("nb_front", fx=.6, cam="push", texts=[(.2, "NON-STOP", 450, 160, "w")])]),
        ("But the reactor never powered the plane. In 1961, the program was cancelled.",
         "But the reactor never powered the plane. In nineteen sixty-one, the program was cancelled.",
         [P("nb_rear", fx=.45, texts=[(.2, "NEVER POWERED IT", 430, 100, "w")]), F("nb_first", stamp=(.3, "CANCELLED 1961"))]),
        ("To this day, no plane has ever flown on nuclear power.", None,
         [P("nb_ramp", fx=.7, cam="pull", texts=[(.2, "TO THIS DAY", 450, 130, "w")]),
          T(bg="dark", texts=[(.1, "NO PLANE HAS EVER", 820, 100, "w"), (.4, "FLOWN ON NUCLEAR", 960, 100, "y")])]),
    ],
)

# ------------------------------------------------------------------ 4. Starfish Prime
STORIES["starfish"] = dict(
    title="The Day America Nuked Space",
    bass=[35, 35, 31, 33], bpm=118,
    clips={"thor": dict(src="raw/sp_johnston.mp4", ss=496), "sky": dict(src="raw/sp_johnston.mp4", ss=552),
           "aurora": dict(src="raw/sp_johnston.mp4", ss=580)},
    lines=[
        ("In 1962, America detonated a nuclear bomb in space.", "In nineteen sixty-two, America detonated a nuclear bomb in space.",
         [C("thor", texts=[(.2, "1962", 420, 190, "w")]), G("space", mode="flash", cam="shake", texts=[(.5, "IN SPACE", 360, 150, "y")])]),
        ("Starfish Prime. 1.4 megatons, 250 miles above the Pacific.", "Starfish Prime. One point four megatons, two hundred fifty miles above the Pacific.",
         [F("sp_plane", texts=[(.2, "STARFISH PRIME", 400, 110, "y")]), N(0, 250, label="MILES UP", bg="space")]),
        ("In Hawaii, 900 miles away, the night sky turned red...", "In Hawaii, nine hundred miles away, the night sky turned red...",
         [M((-178, -150, 8, 32), arc=((-169.53, 16.73), (-157.86, 21.31)), pins=[(-169.53, 16.73, "BLAST"), (-157.86, 21.31, "HAWAII")], texts=[(.4, "900 MILES", 380, 140, "y")]),
          F("sp_aurora1", texts=[(.2, "RED SKY", 400, 150, "r")])]),
        ("Streetlights failed. Burglar alarms went off.", None, [G("lamps", cam="pull", texts=[(.2, "LIGHTS OUT", 420, 150, "w")]), T(bg="space", cam="shake", texts=[(.1, "ALARMS", 900, 190, "r")])]),
        ("The blast filled Earth's magnetic field with radiation.", None, [C("aurora", texts=[(.2, "THE BLAST", 420, 140, "w")]), G("space", mode="belts", texts=[(.2, "RADIATION", 380, 150, "r")])]),
        ("In the months after, it crippled satellites, including Telstar, the first TV satellite.", None,
         [F("sp_telstar_test", texts=[(.2, "TELSTAR", 400, 150, "y")]), F("sp_telstar", stamp=(.3, "DEAD"))]),
        ("A year later, nuclear tests in space were banned.", None, [T(bg="red", stamp=(.25, "BANNED 1963"))]),
        ("Starfish Prime is why.", None, [C("sky", cam="pull", texts=[(.2, "STARFISH PRIME", 400, 120, "y")])]),
    ],
)

# ------------------------------------------------------------------ 5. Lake Peigneur
STORIES["peigneur"] = dict(
    title="An Oil Rig Drilled One Hole and a Whole Lake Vanished",
    bass=[40, 40, 36, 38], bpm=124,
    clips={"whirl": dict(src="commons:v_whirl", ss=718, mode="full"), "rush": dict(src="commons:v_salt", ss=20, mode="full")},
    lines=[
        ("In 1980, an oil rig drilled one small hole, and an entire lake disappeared.",
         "In nineteen eighty, an oil rig drilled one small hole, and an entire lake disappeared.",
         [P("lp_lake", fx=.5, texts=[(.2, "1980", 480, 200, "w")]), G("lake", mode="drill", cam="push", texts=[(.3, "ONE HOLE", 300, 140, "y")])]),
        ("Lake Peigneur, Louisiana. Ten feet deep.", None,
         [M((-94.5, -88.5, 27.5, 35), z0=1.7, pins=[(-91.98, 29.98, "LAKE PEIGNEUR")]), T(bg="ice", texts=[(.1, "10 FT DEEP", 900, 170, "i")])]),
        ("Right below it was a salt mine, and the drill punched straight into it.", None,
         [F("lp_hoist", texts=[(.2, "A SALT MINE", 400, 130, "w")]), G("lake", mode="hit", cam="shake", texts=[(.2, "DIRECT HIT", 300, 130, "r")])]),
        ("Water rushed in, dissolving the salt, making the hole bigger... and bigger.", None,
         [G("lake", mode="drain", texts=[(.3, "BIGGER", 300, 160, "y")]), G("lake", mode="drain", cam="pull", texts=[(.2, "AND BIGGER", 300, 140, "r")])]),
        ("A whirlpool swallowed the drilling rig and eleven barges.", None,
         [C("whirl", texts=[(.3, "WHIRLPOOL", 480, 150, "w")]), N(0, 11, label="BARGES SWALLOWED", bg="dark")]),
        ("The canal flowed backwards, creating a waterfall 150 feet tall.", "The canal flowed backwards, creating a waterfall a hundred and fifty feet tall.",
         [C("rush", texts=[(.2, "BACKWARDS", 480, 160, "w")]), G("waterfall", cam="pull", texts=[(.3, "150 FT WATERFALL", 420, 110, "y")])]),
        ("All the miners escaped. No one died.", None, [T(bg="dark", cam="push", texts=[(.1, "ALL MINERS ESCAPED", 820, 100, "w"), (.45, "0 DEATHS", 990, 190, "g")])]),
        ("Two days later the lake had refilled, with saltwater.", None, [G("lake", mode="refill", cam="pull", texts=[(.3, "REFILLED", 300, 150, "w")]), P("lp_lake", cam="push", texts=[(.2, "SALTWATER", 480, 160, "i")])]),
        ("And parts of it were now 1,300 feet deep.", "And parts of it were now thirteen hundred feet deep.", [N(10, 1300, suf=" FT", label="DEEP", bg="ice")]),
    ],
)
