"""The set outside: a steep city street. Your house sits at the top, at the head of the hill street, on a flat
cross street ("the top street"); the hill street drops 15 degrees for half a block to a second cross street
("the bottom street"), where the neighbours' house faces straight back up the hill. Row houses line both sides
of the hill (garages at street level on the low end, steps up to the door on the high end, box bays,
cornices), with lamps, power poles and wires, parked cars under covers, a hydrant and stop signs. Beyond the
bottom the city keeps falling away to a bay and hills across the water (hazed with distance).

World (metres): the hill street runs along Y, downhill is -Y; its roadway is |x| < RW. The top street is
y in [Y_CREST, 0] at z = 0 (its north sidewalk y in [0, SW]); the bottom street is y in [Y_BOTS, Y_BOT] at
z = Z_BOT. zg(y) is the road height on the hill street (rounded over the crest and at the bottom).
"""
import math, os, random
import bmesh
import bpy
from mathutils import Vector, Matrix

import sets as S
import geo as G
from geo import V
import yard as YD

A = os.path.join(os.environ["QS_SCRATCH"], "assets")
THETA = math.radians(15.0)
TAN = math.tan(THETA)
CURB = 0.15
RW = 5.0                  # half width of the hill street's roadway
SW = 2.4                  # sidewalk width
Y_CREST = -7.0            # south curb of the top street: the top of the hill street
Y_BOT = -63.0             # north curb of the bottom street
Y_BOTS = Y_BOT - 8.0      # its south curb
B = 3.0                   # the crest and the sag are rounded over 2B
Z_BOT = (Y_BOT - Y_CREST + 2 * B) * TAN       # the bottom street (negative)
HOUSE_C = V(0.0, 9.1, CURB)                    # your house: footprint centre on its lot (front wall at y = 3.6)
NEXT_C = V(0.0, Y_BOTS - SW - 0.6 - 5.5, Z_BOT + CURB)   # the neighbours' house (faces +Y, front wall at y = NEXT_C.y + 5.5)


def zg(y):
    """Road height on the hill street at y (flat on both cross streets)."""
    if y >= Y_CREST:
        return 0.0
    if y >= Y_CREST - 2 * B:
        return -TAN * (Y_CREST - y) ** 2 / (4 * B)
    if y > Y_BOT + 2 * B:
        return (y - (Y_CREST - B)) * TAN
    if y > Y_BOT:
        return Z_BOT + TAN * (y - Y_BOT) ** 2 / (4 * B)
    return Z_BOT


def slope_at(y, h=0.05):
    return (zg(y + h) - zg(y - h)) / (2 * h)


def ys(y0, y1, step=0.5):
    """Sample rows from y0 up to y1, denser where the road bends."""
    out, y = [], y0
    while y < y1 - 1e-6:
        out.append(y)
        bend = (Y_CREST - 2 * B - 0.5 <= y <= Y_CREST + 0.5) or (Y_BOT - 0.5 <= y <= Y_BOT + 2 * B + 0.5)
        y += step * (0.5 if bend else 2.0)
    out.append(y1)
    return out


# ============================================================================= materials
def haze(m, col=(0.42, 0.5, 0.6), d0=80.0, d1=2200.0, kmax=0.72, strength=0.7):
    """Atmospheric perspective: mix the surface towards a glowing haze colour with distance from the camera."""
    nt = m.node_tree
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    cd = nt.nodes.new("ShaderNodeCameraData")
    k = S._math(nt, "DIVIDE", S._math(nt, "SUBTRACT", cd.outputs["View Distance"], d0), d1 - d0, clamp=True)
    k = S._math(nt, "MULTIPLY", S._math(nt, "POWER", k, 0.6), kmax)
    em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1); em.inputs["Strength"].default_value = strength
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(k, mix.inputs[0]); nt.links.new(src, mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def far_facade(name, tint):
    """Distant house fronts: a pastel wall with a procedural grid of dark windows, hazed."""
    m, nt, b = S._new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    t = S._math(nt, "ADD", sep.outputs[0], sep.outputs[1])
    wx = S._math(nt, "GREATER_THAN", S._math(nt, "FRACT", S._math(nt, "DIVIDE", t, 1.9)), 0.45)
    wz = S._math(nt, "GREATER_THAN", S._math(nt, "FRACT", S._math(nt, "DIVIDE", sep.outputs[2], 3.0)), 0.42)
    win = S._math(nt, "MULTIPLY", wx, wz)
    nt.links.new(S._mix(nt, win, tint, (0.05, 0.06, 0.07)), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.7
    return haze(m)


PASTELS = [(0.62, 0.75, 0.86), (0.86, 0.78, 0.56), (0.74, 0.84, 0.7), (0.88, 0.68, 0.66), (0.78, 0.72, 0.86),
           (0.9, 0.87, 0.78), (0.6, 0.78, 0.76), (0.92, 0.8, 0.68)]


def materials():
    M = {}
    M["asphalt"] = S.pbr("Asphalt", "asphalt_02", 4.0, (0.85, 0.85, 0.88))
    M["walk"] = S.pbr("Sidewalk", "concrete_pavement", 2.2, (1.05, 1.03, 1.0))
    M["curb"] = S.pbr("Curb", "rough_concrete", 1.0, (0.95, 0.94, 0.92))
    M["concrete"] = S.pbr("Concrete", "rough_concrete", 1.4, (0.8, 0.79, 0.77))
    M["yellow"] = S.flat("LineYellow", (0.85, 0.62, 0.08), 0.6)
    M["white"] = S.flat("LineWhite", (0.86, 0.86, 0.84), 0.6)
    M["trim"] = G.paint("Trim", (0.9, 0.9, 0.88), 0.4, 0.1)
    M["glass"] = YD.glass_material()
    M["dark"] = S.flat("Dark", (0.02, 0.02, 0.022), 0.7)
    M["roofflat"] = S.pbr("RoofFlat", "rough_concrete", 2.0, (0.42, 0.41, 0.4))
    M["roof"] = S.pbr("RoofShingles", "grey_roof_tiles", 2.4, (0.5, 0.48, 0.47))
    M["garage"] = G.paint("GarageDoor", (0.8, 0.8, 0.78), 0.45, 0.1)
    M["pole"] = S.pbr("PoleWood", "fine_grained_wood", 1.0, (0.45, 0.36, 0.28))
    M["wire"] = S.flat("Wire", (0.02, 0.02, 0.02), 0.5)
    M["steel"] = S.flat("Steel", (0.55, 0.56, 0.58), 0.35, 1.0)
    M["sign_red"] = S.flat("SignRed", (0.6, 0.04, 0.03), 0.4)
    M["bark"] = S.flat("Bark", (0.12, 0.1, 0.08), 0.85)
    M["leaf"] = YD.tree_leaf_material()
    M["water"] = haze(S.flat("Bay", (0.08, 0.16, 0.22), 0.08, coat=1.0), d1=2500.0, kmax=0.8)
    M["farhill"] = haze(S.flat("FarHill", (0.12, 0.16, 0.1), 0.9), col=(0.36, 0.44, 0.52), d1=6000.0, kmax=0.62, strength=0.55)
    M["farground"] = haze(S.flat("FarGround", (0.4, 0.4, 0.38), 0.9))
    M["far"] = [far_facade(f"FarFacade{i}", c) for i, c in enumerate(PASTELS)]
    M["far_roof"] = haze(S.flat("FarRoof", (0.3, 0.3, 0.31), 0.8))
    # house fronts: painted siding, stucco and brick in a pastel range
    M["siding"] = [S.pbr(f"Siding{i}", "exterior_wall_cladding", 2.2, tuple(c * 1.9 for c in PASTELS[i])) for i in range(4)]
    M["stucco"] = [S.pbr(f"Stucco{i}", "white_stucco", 2.5, tuple(c * 1.15 for c in PASTELS[4 + i])) for i in range(4)]
    M["brick"] = [S.pbr("Brick", "red_brick", 1.6, (0.95, 0.9, 0.88))]
    M["doors"] = [G.paint(f"Door{i}", c, 0.35, 0.12) for i, c in enumerate(((0.1, 0.2, 0.32), (0.42, 0.08, 0.07), (0.08, 0.24, 0.16),
                                                                            (0.3, 0.2, 0.12), (0.15, 0.15, 0.16)))]
    return M


# ============================================================================= streets
def _grid_mesh(name, xs_, ys_, zfun, mat, coll):
    verts = [(x, y, zfun(x, y)) for y in ys_ for x in xs_]
    nx = len(xs_)
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(len(ys_) - 1) for i in range(nx - 1)]
    return G.mesh_from(name, verts, faces, [mat], coll=coll)


def _strip(name, pts_lo, pts_hi, mat, coll, flip=False):
    """A vertical band between two polylines of the same length (a curb face)."""
    verts = list(pts_lo) + list(pts_hi)
    n = len(pts_lo)
    faces = [(i, i + 1, n + i + 1, n + i) if not flip else (i, n + i, n + i + 1, i + 1) for i in range(n - 1)]
    return G.mesh_from(name, verts, faces, [mat], coll=coll)


def streets(M, coll):
    out = {}
    Y = ys(Y_BOT, Y_CREST, 0.5)
    out["hill_road"] = _grid_mesh("HillRoad", [-RW, -RW / 2, 0, RW / 2, RW], Y, lambda x, y: zg(y), M["asphalt"], coll)
    out["top_road"] = _grid_mesh("TopStreet", [-90, -RW, RW, 90], [Y_CREST, 0.0], lambda x, y: 0.0, M["asphalt"], coll)
    out["bot_road"] = _grid_mesh("BottomStreet", [-90, -RW, RW, 90], [Y_BOTS, Y_BOT], lambda x, y: Z_BOT, M["asphalt"], coll)
    # the hill's sidewalks run back under the houses (one sloped ground each side), with curb faces
    for sg, nm in ((1, "R"), (-1, "L")):
        xs_ = [RW, RW + SW, 30.0, 90.0] if sg > 0 else [-90.0, -30.0, -RW - SW, -RW]
        out["side" + nm] = _grid_mesh("SideGround" + nm, xs_, Y, lambda x, y: zg(y) + CURB, M["walk"], coll)
        lo = [V(sg * RW, y, zg(y) - 0.02) for y in Y]
        hi = [V(sg * RW, y, zg(y) + CURB) for y in Y]
        _strip("HillCurb" + nm, lo, hi, M["curb"], coll, flip=sg > 0)
        # curb faces where the sloped ground meets the top and bottom streets
        x0, x1 = (RW, 90.0) if sg > 0 else (-90.0, -RW)
        G.boxes("TopCurbS" + nm, [((x0, Y_CREST - 0.02, -0.3), (x1, Y_CREST, CURB), 0)], [M["curb"]], coll)
        G.boxes("BotCurbN" + nm, [((x0, Y_BOT, Z_BOT - 0.3), (x1, Y_BOT + 0.02, Z_BOT + CURB), 0)], [M["curb"]], coll)
    # the top street's north sidewalk and the lots behind it; the bottom street's south sidewalk and lots
    G.boxes("TopWalkN", [((-90, 0.0, -0.5), (90, SW, CURB), 0)], [M["walk"]], coll)
    G.boxes("TopLots", [((-90, SW, -0.5), (90, 80.0, CURB - 0.001), 0)], [M["concrete"]], coll)
    G.boxes("BotWalkS", [((-90, Y_BOTS - SW, Z_BOT - 0.5), (90, Y_BOTS, Z_BOT + CURB), 0)], [M["walk"]], coll)
    G.boxes("BotLots", [((-90, Y_BOTS - 60.0, Z_BOT - 0.5), (90, Y_BOTS - SW, Z_BOT + CURB - 0.001), 0)], [M["concrete"]], coll)
    # paint: a double yellow line down the hill, crosswalks and stop lines at both ends
    lines = []
    for dx in (-0.16, 0.06):
        verts, faces = [], []
        for i, y in enumerate(Y):
            if y > Y_CREST - 3.6 or y < Y_BOT + 3.6:
                continue
            k = len(verts)
            verts += [(dx, y, zg(y) + 0.006), (dx + 0.1, y, zg(y) + 0.006)]
            if k >= 2:
                faces.append((k - 2, k - 1, k + 1, k))
        lines.append(G.mesh_from("CentreLine", verts, faces, [M["yellow"]], coll=coll))
    bx = []
    for yc, z in ((Y_CREST + 1.8, 0.006), (Y_BOT - 1.8, Z_BOT + 0.006)):
        for i in range(9):
            x = -RW + 0.35 + i * 1.15
            bx.append(((x, yc - 1.4, z - 0.004), (x + 0.6, yc + 1.4, z), 0))
    for x in (-RW - SW - 1.6, RW + SW + 1.6):          # across the top and bottom streets, beside the hill
        for z, y0 in ((0.006, Y_CREST), (Z_BOT + 0.006, Y_BOTS)):
            for i in range(6):
                y = y0 + 0.35 + i * 1.2
                bx.append(((x - 1.4, y, z - 0.004), (x + 1.4, y + 0.6, z), 0))
    out["paint"] = G.boxes("Crosswalks", bx, [M["white"]], coll)
    return out


# ============================================================================= row houses
def row_house(name, M, coll, origin, yaw, W, gfun, floors, style, tint, door, seed, D=12.0, bay_side=None):
    """A narrow city house built in its own frame: the facade runs along local +X from 0 to W at local y = 0,
    facing -Y, depth D; gfun(x) is the sidewalk height (local z) along the facade. Garage at the low end,
    steps up to the door at the high end, a box bay on the upper floors, a cornice."""
    r = random.Random(seed)
    g0, g1 = gfun(0.0), gfun(W)
    low_at_end = g1 < g0                          # the street falls towards +X
    g_hi, g_lo = max(g0, g1), min(g0, g1)
    zb = max(g_hi + 0.35, g_lo + 2.45)            # first living floor
    FH = 3.0
    zt = zb + floors * FH + 0.4
    mats = [M[style][tint % len(M[style])], M["trim"], M["glass"], M["doors"][door % len(M["doors"])], M["garage"], M["dark"], M["roofflat"]]
    FAC, TRIM, GLASS, DOOR, GAR, DARK, ROOF = range(7)
    bx = [((0, 0, g_lo - 3.0), (W, D, zt), FAC)]
    # cornice and frieze
    bx += [((-0.12, -0.42, zt - 0.05), (W + 0.12, 0.0, zt + 0.28), TRIM), ((0.0, -0.14, zt - 0.62), (W, 0.0, zt - 0.05), TRIM)]
    for k in range(int(W / 0.9) + 1):
        x = 0.25 + k * 0.9
        if x < W - 0.2:
            bx.append(((x - 0.06, -0.38, zt - 0.5), (x + 0.06, -0.14, zt - 0.05), TRIM))
    # garage (low end) and entry (high end)
    gx0 = W - 3.0 if low_at_end else 0.4
    gx1 = gx0 + 2.6
    ggz = min(gfun(gx0), gfun(gx1))
    if zb - ggz > 2.25:
        bx += [((gx0, -0.05, ggz - 0.3), (gx1, 0.02, ggz + 2.15), GAR),
               ((gx0 - 0.1, -0.1, ggz + 2.15), (gx1 + 0.1, 0.02, ggz + 2.3), TRIM)]
        for k in range(1, 5):
            bx.append(((gx0, -0.07, ggz + k * 0.43 - 0.015), (gx1, -0.05, ggz + k * 0.43 + 0.015), TRIM))
    dx0 = 0.5 if low_at_end else W - 1.6
    dx1 = dx0 + 1.1
    gd = gfun((dx0 + dx1) / 2)
    bx += [((dx0, -0.02, zb), (dx1, 0.01, zb + 2.35), DARK), ((dx0 + 0.08, -0.04, zb), (dx1 - 0.08, -0.02, zb + 2.25), DOOR),
           ((dx0 - 0.14, -0.12, zb), (dx0, 0.02, zb + 2.5), TRIM), ((dx1, -0.12, zb), (dx1 + 0.14, 0.02, zb + 2.5), TRIM),
           ((dx0 - 0.2, -0.3, zb + 2.5), (dx1 + 0.2, 0.02, zb + 2.68), TRIM)]
    if zb - gd > 0.2:
        n = max(1, int((zb - gd) / 0.18))
        tread = min(0.3, 1.9 / n)
        for k in range(n):
            z1 = gd + (zb - gd) * (k + 1) / n
            bx.append(((dx0 - 0.1, -tread * (n - k), gd - 0.4), (dx1 + 0.1, 0.0, z1), TRIM if k == n - 1 else FAC))
    # windows: a bay over the garage side on the upper floors, plain windows elsewhere
    bay_left = (not low_at_end) if bay_side is None else bay_side == "left"
    bw0 = 0.5 if bay_left else W - 3.4
    bw1 = bw0 + 2.9
    has_bay = floors >= 2
    for fl in range(floors):
        z0 = zb + fl * FH + 0.85
        z1 = z0 + 1.65
        if has_bay and fl >= 1:
            pass
        elif not (fl == 0 and bw0 < dx1 and dx0 < bw1):
            for (a0, a1) in ((bw0 + 0.25, bw0 + 1.35), (bw0 + 1.55, bw0 + 2.65)):
                bx += _window(a0, a1, z0, z1, 0.0, GLASS, TRIM)
        # the other half of the facade
        ox0 = bw1 + 0.35 if bay_left else 0.4
        ox1 = W - 0.4 if bay_left else bw0 - 0.35
        if fl == 0:
            ox0, ox1 = (ox0, ox1) if not (ox0 < dx1 and dx0 < ox1) else ((dx1 + 0.3, ox1) if bay_left else (ox0, dx0 - 0.3))
        if ox1 - ox0 > 0.9:
            a0 = (ox0 + ox1) / 2 - 0.55
            bx += _window(a0, a0 + 1.1, z0, z1, 0.0, GLASS, TRIM)
    if has_bay:
        bz0, bz1 = zb + FH - 0.25, zt - 0.7
        bx.append(((bw0, -0.78, bz0), (bw1, 0.0, bz1), FAC))
        bx.append(((bw0 - 0.08, -0.9, bz1), (bw1 + 0.08, 0.0, bz1 + 0.16), TRIM))
        bx.append(((bw0 - 0.05, -0.85, bz0 - 0.14), (bw1 + 0.05, 0.0, bz0), TRIM))
        for fl in range(1, floors):
            z0 = zb + fl * FH + 0.75
            z1 = z0 + 1.75
            bx += _window(bw0 + 0.3, bw1 - 0.3, z0, z1, -0.78, GLASS, TRIM)
            for xs_ in ((bw0, bw0 + 0.04), (bw1 - 0.04, bw1)):       # narrow side lights
                bx.append(((xs_[0] - 0.01, -0.62, z0), (xs_[1] + 0.01, -0.16, z1), GLASS))
    o = G.boxes(name, bx, mats, coll, face_mat=lambda n, b: ROOF if (n.z > 0.5 and b[2] == FAC and b[1][2] >= zt - 1e-6) else b[2])
    o.location = origin
    o.rotation_euler = (0, 0, math.radians(yaw))
    return o


def _window(a0, a1, z0, z1, y, GLASS, TRIM):
    """A sash window on a facade at depth y (boxes in the house frame)."""
    out = [((a0, y - 0.01, z0), (a1, y + 0.02, z1), GLASS)]
    out += [((a0 - 0.1, y - 0.07, z0 - 0.12), (a1 + 0.1, y, z0)), ((a0 - 0.08, y - 0.06, z1), (a1 + 0.08, y, z1 + 0.14)),
            ((a0 - 0.08, y - 0.05, z0), (a0, y, z1)), ((a1, y - 0.05, z0), (a1 + 0.08, y, z1)),
            ((a0, y - 0.04, (z0 + z1) / 2 - 0.025), (a1, y - 0.0, (z0 + z1) / 2 + 0.025))]
    return [out[0]] + [(b[0], b[1], TRIM) for b in out[1:]]


def rows(M, coll):
    """The row houses down both sides of the hill, along both cross streets, and a back row above the top."""
    out = []
    r = random.Random(7)
    k = 0

    def pick():
        nonlocal k
        k += 1
        style = r.choice(["siding", "siding", "stucco", "stucco", "brick"])
        return style, r.randrange(8), r.randrange(5), k
    # down the hill: 7 lots a side
    y_hi, y_lo = Y_CREST - SW, Y_BOT + SW
    n = 7
    L = (y_hi - y_lo) / n
    for i in range(n):
        a, b = y_lo + i * L, y_lo + (i + 1) * L
        st, t, d, sd = pick()
        out.append(row_house(f"RowL{i}", M, coll, V(-RW - SW, a, 0.0), 90.0, L - 0.04,
                             lambda x, a=a: zg(a + x) + CURB, r.choice((2, 3, 3)), st, t, d, sd))
        st, t, d, sd = pick()
        out.append(row_house(f"RowR{i}", M, coll, V(RW + SW, b, 0.0), -90.0, L - 0.04,
                             lambda x, b=b: zg(b - x) + CURB, r.choice((2, 3, 3)), st, t, d, sd))
    # along the top street, beside your house (facing -Y), and along the bottom street (facing +Y)
    for sg in (1, -1):
        for j in range(4):
            x0 = 6.0 + j * 7.7
            st, t, d, sd = pick()
            if sg > 0:
                out.append(row_house(f"TopR{j}", M, coll, V(x0, 3.0, 0.0), 0.0, 7.6, lambda x: CURB, r.choice((2, 3)), st, t, d, sd))
            else:
                out.append(row_house(f"TopL{j}", M, coll, V(-x0 - 7.6, 3.0, 0.0), 0.0, 7.6, lambda x: CURB, r.choice((2, 3)), st, t, d, sd))
            st, t, d, sd = pick()
            yb = Y_BOTS - SW - 0.4
            if sg > 0:
                out.append(row_house(f"BotR{j}", M, coll, V(x0 + 7.6, yb, Z_BOT), 180.0, 7.6, lambda x: CURB, r.choice((2, 3)), st, t, d, sd))
            else:
                out.append(row_house(f"BotL{j}", M, coll, V(-x0, yb, Z_BOT), 180.0, 7.6, lambda x: CURB, r.choice((2, 3)), st, t, d, sd))
    # a back row higher up, behind the top street (seen from the bottom of the hill)
    for j in range(-5, 5):
        st, t, d, sd = pick()
        out.append(row_house(f"Back{j}", M, coll, V(j * 7.8 + 0.1, 24.0, 2.6), 0.0, 7.6, lambda x: CURB, r.choice((2, 3)), st, t, d, sd))
    G.boxes("BackTerrace", [((-90, 15.5, -0.5), (90, 80, 2.6 + CURB), 0)], [M["concrete"]], coll)
    return out


# ============================================================================= further away
def city(M, coll):
    """Blocks beyond the side houses, the city falling away below the bottom street, the bay, hills."""
    r = random.Random(11)
    bxs = [[] for _ in M["far"]]
    roofs = []

    def block(x0, x1, y0, y1, gz):
        h = r.uniform(6.5, 11.0)
        i = r.randrange(len(bxs))
        bxs[i].append(((x0, y0, gz - 4.0), (x1, y1, gz + h), 0))
        roofs.append(((x0 - 0.1, y0 - 0.1, gz + h), (x1 + 0.1, y1 + 0.1, gz + h + 0.3), 0))
    # beside the hill: more rows stepping down, behind the side houses
    for sg in (1, -1):
        for xc in (26.0, 44.0, 62.0):
            y = Y_CREST - 4.0
            while y > Y_BOT - 4.0:
                w = r.uniform(6.5, 8.5)
                x0 = sg * xc - 6.0
                if y - w < Y_BOT + 0.5:
                    break
                block(min(x0, x0 + 12.0), max(x0, x0 + 12.0), y - w, y - 0.1, zg(y - w / 2) + CURB)
                y -= w
    # below the bottom street: the city falls away to the water
    yy = Y_BOTS - 30.0
    while yy > -900.0:
        gz = Z_BOT - (Y_BOTS - 30.0 - yy) * 0.055
        step = 9.0 + (Y_BOTS - yy) * 0.04
        xx = -700.0
        while xx < 700.0:
            w = step * r.uniform(0.7, 1.3)
            if r.random() < 0.85:
                block(xx, xx + w * 0.9, yy - step * 0.85, yy, gz)
            xx += w
        yy -= step
    for i, b in enumerate(bxs):
        if b:
            G.boxes(f"FarBlocks{i}", b, [M["far"][i]], coll)
    G.boxes("FarRoofs", roofs, [M["far_roof"]], coll)
    # the falling ground under them, the bay, a ridge across the water
    verts = [(-900, Y_BOTS - 20.0, Z_BOT), (900, Y_BOTS - 20.0, Z_BOT), (900, -905.0, Z_BOT - 47.0), (-900, -905.0, Z_BOT - 47.0)]
    G.mesh_from("FarGround", verts, [(0, 1, 2, 3)], [M["farground"]], coll=coll)
    G.mesh_from("Bay", [(-9000, -880, Z_BOT - 46.0), (9000, -880, Z_BOT - 46.0), (9000, -9000, Z_BOT - 46.0), (-9000, -9000, Z_BOT - 46.0)],
                [(0, 3, 2, 1)], [M["water"]], coll=coll)
    verts, faces = [], []
    n = 140
    for i in range(n + 1):
        x = -12000 + 24000 * i / n
        h = 70 + 45 * math.sin(i * 0.37) + 22 * math.sin(i * 1.13 + 1.0) + 8 * math.sin(i * 2.9)
        verts += [(x, -5200.0, Z_BOT - 47.0), (x, -5600.0 - 300 * math.sin(i * 0.5), Z_BOT - 46.0 + h)]
        if i:
            faces.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    G.mesh_from("FarRidge", verts, faces, [M["farhill"]], coll=coll)
    # up behind the top: the hill keeps rising, with trees
    for j in range(8):
        x = -60 + j * 17 + r.uniform(-3, 3)
        YD.leafy_tree(f"BackTree{j}", coll, V(x, 33.0 + r.uniform(0, 8), 2.6), r.uniform(8.0, 11.0), 100 + j, M, 1.1)


# ============================================================================= street furniture
def _pitch_to(o, y_mid, along_y=True):
    """Tilt an object standing on the hill's sidewalk to the slope (for things longer than a lamp)."""
    a = math.atan(slope_at(y_mid))
    o.rotation_euler = (Matrix.Rotation(a, 4, "X") @ Matrix.Rotation(o.rotation_euler.z, 4, "Z")).to_euler()


def furniture(M, coll):
    out = {}
    r = random.Random(5)
    # lamps on both hill sidewalks and along the top street
    for sg in (1, -1):
        for y in (-14.0, -32.0, -50.0):
            yy = y + (4.0 if sg > 0 else 0.0)
            G.model("street_lamp_01", coll, V(sg * (RW + 0.45), yy, zg(yy) + CURB), 90.0 if sg > 0 else -90.0)
    for x in (-14.0, 14.0):
        G.model("street_lamp_01", coll, V(x, 0.45, CURB), 0.0)
    # wooden power poles down the right side, wires sagging between them and across the top street
    poles = [V(RW + 0.3, y, zg(y) + CURB) for y in (-3.0 + Y_CREST, -24.0, -45.0, Y_BOT + 2.0)] + [V(RW + 0.3, 1.2, CURB)]
    bm = bmesh.new()
    tops = []
    for p in poles:
        G.add_cyl(bm, p - V(0, 0, 0.4), p + V(0, 0, 9.5), 0.14, 0.11, 10, 0)
        G.add_box(bm, p + V(-0.35, -0.07, 8.6), p + V(1.4, 0.07, 8.78), 0)
        tops.append([p + V(dx, 0, 8.86) for dx in (-0.2, 0.55, 1.25)])
    out["poles"] = G.mesh_obj("PowerPoles", bm, [M["pole"]], coll)
    pts_sets = []
    order = sorted(range(len(poles)), key=lambda i: -poles[i].y)
    for a, b in zip(order, order[1:]):
        for w in range(3):
            pts_sets.append((tops[a][w], tops[b][w]))
    # a service drop from the top pole to the house next door on the right
    pts_sets.append((tops[order[0]][2], V(9.0, 3.6, 7.8)))
    cu = bpy.data.curves.new("Wires", "CURVE"); cu.dimensions = "3D"; cu.bevel_depth = 0.012; cu.bevel_resolution = 1
    for a, b in pts_sets:
        sp = cu.splines.new("POLY"); n = 12; sp.points.add(n)
        for i in range(n + 1):
            u = i / n
            p = a.lerp(b, u) - V(0, 0, 0.9 * (b - a).length / 20.0 * 4 * u * (1 - u))
            sp.points[i].co = (*p, 1)
    wo = bpy.data.objects.new("Wires", cu); wo.data.materials.append(M["wire"]); S.link(wo, coll)
    out["wires"] = wo
    # hydrant by your house, a utility box, bins
    hy = G.model("fire_hydrant", coll, V(5.6, 0.75, CURB), 90.0)
    for o in list(hy.children_recursive):
        if "_aged" in o.name:
            bpy.data.objects.remove(o, do_unlink=True)
    G.model("utility_box_01", coll, V(-RW - 0.5, -20.0, zg(-20.0) + CURB), -90.0)
    # parked cars under covers: on the hill (nose downhill, pitched), and on the top street
    for x, y in ((RW - 1.2, -19.0), (-RW + 1.2, -36.0), (RW - 1.2, -48.0)):
        c = G.model("covered_car", coll, V(x, y, zg(y)), 180.0)
        _pitch_to(c, y)
    G.model("covered_car", coll, V(-17.0, -1.3, 0.0), 90.0)
    G.model("covered_car", coll, V(22.0, -1.3, 0.0), -90.0)
    # stop signs facing up the hill at the bottom and at the top street corners
    for p, yaw in ((V(RW + 0.5, Y_BOT + 1.0, Z_BOT + CURB), 180.0), (V(-RW - 0.5, Y_CREST - 0.9, zg(Y_CREST - 0.9) + CURB), 0.0)):
        out.setdefault("stops", []).append(stop_sign(M, coll, p, yaw))
    # street trees on the hill sidewalks
    for i, (sg, y) in enumerate(((-1, -26.0), (1, -40.0), (-1, -55.0))):
        YD.leafy_tree(f"StreetTree{i}", coll, V(sg * (RW + 1.3), y, zg(y) + CURB), 6.5, 40 + i, M, 0.8)
    return out


def stop_sign(M, coll, p, yaw):
    import screens
    img = screens.stop_image()
    bm = bmesh.new()
    G.add_cyl(bm, V(0, 0, 0), V(0, 0, 2.6), 0.03, None, 8, 0)
    pole = G.mesh_obj("StopPole", bm, [M["steel"]], coll)
    verts = []
    for k in range(8):
        a = math.radians(22.5 + 45 * k)
        verts.append((0.38 * math.cos(a), -0.035, 2.35 + 0.38 * math.sin(a)))
    face = G.mesh_from("StopFace", verts, [tuple(range(8))], [G.image_mat("StopImg", img, 0.4)], coll=coll)
    back = G.mesh_from("StopBack", [(x, 0.0, z) for x, _, z in verts], [tuple(range(8))[::-1]], [M["steel"]], coll=coll)
    back.parent = None
    me = face.data
    uv = me.uv_layers.new()
    for li, l in enumerate(me.loops):
        x, _, z = verts[l.vertex_index]
        uv.data[li].uv = (x / 0.76 + 0.5, (z - 2.35) / 0.76 + 0.5)
    root = bpy.data.objects.new("StopSign", None); S.link(root, coll)
    pole.parent = root; face.parent = root; back.parent = root
    root.location = p; root.rotation_euler = (0, 0, math.radians(yaw))
    return root


def build_all():
    coll = S.collection("Hill")
    M = materials()
    out = {"M": M}
    out["streets"] = streets(M, coll)
    out["rows"] = rows(M, coll)
    city(M, coll)
    out["furniture"] = furniture(M, coll)
    return out
