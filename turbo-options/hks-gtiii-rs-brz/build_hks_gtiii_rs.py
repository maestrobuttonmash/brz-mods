"""Generate the SolidCraft build script for the HKS GTIII-RS turbocharger assembly
supplied in the HKS bolt-on turbo kits for the Subaru BRZ / Toyota 86.

HKS publishes no outline drawing. Sizes marked [P] are published (HKS spec tables
and kit manuals, or the standard T25 flange). [M] are measured from the kit
manual's gasket photos and HKS's CAD renders. [E] are estimates. See README.md.
All units mm.

World frame: shaft = Z, compressor inlet faces +Z, turbine outlet faces -Z, the T25
turbine inlet faces -Y, the compressor outlet leaves toward -X. Z = 0 is the oil drain axis.
Run: python build_hks_gtiii_rs.py  ->  writes hks_gtiii_rs.json
"""
import json
from math import cos, sin, radians, sqrt, tan
from pathlib import Path

# ---- [P] published ----
COMP_IND, COMP_EXD = 55.3, 65.0            # compressor wheel
TURB_IND, TURB_EXD = 56.0, 49.1            # turbine wheel
HOSE_IN, HOSE_OUT = 80.0, 60.0             # kit silicone hose bores
T25_L, T25_W, T25_PL, T25_PW, T25_OL, T25_OW = 91.4, 62.0, 73.0, 40.0, 49.3, 38.0
# ---- [M] measured ----
Z_IN, Z_OUT = 96.0, -111.0                 # compressor inlet face, 5-bolt outlet face
T25_X, T25_Y, T25_Z, T25_T = -42.0, -84.0, -52.0, 12.0
BOLT5 = [(34.7, 22.2), (-19.6, 26.3), (-55.9, 11.1), (25.8, -32.9), (-39.1, -53.3)]
OPENING = [(-49.6, 4.7), (-.7, 22.4), (17, 19.8), (28.6, 7.6), (30.5, -6.1), (26.2, -15.9), (-5.8, -39),
           (-52.4, -43.3), (-57.9, -39.2), (-60.8, -7.3), (-56.7, .7)]
OUTLINE = [(-59.7, 4.8), (-2.2, 28), (19.8, 26), (33.9, 12), (36.6, -6.6), (30.4, -21.3), (-4.1, -44.3),
           (-49.4, -52.4), (-63, -41.7), (-65.9, -7.3)]
WG = (-38.3, -16.8)                        # wastegate port centre
PIPE = [(-53, -3, 47), (-53, 86, 47), (-114, 104, 70), (-164, 113, 112)]   # outlet centreline (Bezier)
PIPE_R, PIPE_N = (23.3, 30.0), 6
ACT = (-48.0, -80.0)                       # actuator axis (X, Y)
ACT_BOLTS = [(-82, -18), (-3, -80)]          # actuator bracket bolts (X, Y)
JOINT_Z, JOINT_R = -21.0, 46.0             # CHRA / turbine V-band
T20 = tan(radians(20))

S = []
n = 0
def cmd(c, **p): S.append({"command": c, "params": p})
def _op(p, op, body, name):
    p["operation"] = op
    if op == "new": p["body_name"] = body
    else: p["targets"] = [body]
    if name: p["name"] = name
    return p
def cyl(d, base, h, axis="Z", op="join", body=None, name=None):
    cmd("solid.cylinder", **_op({"diameter": d, "height": h, "base": list(base), "axis": axis}, op, body, name))
def box(lo, hi, op, body, name=None):
    l, w, h = (b - a for a, b in zip(lo, hi))
    cmd("solid.box", **_op({"length": l, "width": w, "height": h, "corner": list(lo)}, op, body, name))
def sketch(plane):
    global n
    n += 1
    cmd("sketch.create", plane=plane, name=f"Sk{n}")
    return f"Sk{n}"
def poly(plane, pts, dist, op, body, name, **kw):
    s = sketch(plane)
    cmd("sketch.line", points=[list(p) for p in pts], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", **_op({"sketch": s, "distance": dist, **kw}, op, body, name))
def revolve(pts, op, body, name, c=(0, 0, 0), u=(0, 1, 0), ax=(0, 0, 1)):
    """Revolve a closed (radius, axial) polygon about the axis `ax` through `c`."""
    s = sketch({"origin": list(c), "x_dir": list(u), "y_dir": list(ax)})
    cmd("sketch.line", points=[list(p) for p in pts], closed=True)
    cmd("sketch.finish")
    cmd("solid.revolve", **_op({"sketch": s, "axis": {"origin": list(c), "dir": list(ax)}}, op, body, name))
def loft(sections, op, body, name):
    """Loft ellipses given as (origin, x_dir, y_dir, centre_x, rx, ry)."""
    names = []
    for o, x, y, cx, rx, ry in sections:
        names.append(sketch({"origin": list(o), "x_dir": list(x), "y_dir": list(y)}))
        cmd("sketch.ellipse", center=[cx, 0], major=[cx + rx, 0], minor_radius=ry)
        cmd("sketch.finish")
    cmd("solid.loft", **_op({"sections": [{"sketch": s} for s in names]}, op, body, name))
def meridian(phi, z, R, a, b):
    return ((0, 0, z), (cos(radians(phi)), sin(radians(phi)), 0), (0, 0, 1), R, a, b)
def cross(a, b): return (a[1]*b[2] - a[2]*b[1], a[2]*b[0] - a[0]*b[2], a[0]*b[1] - a[1]*b[0])
def unit(a):
    l = sqrt(sum(x*x for x in a)); return tuple(x/l for x in a)
def bezier(P, t):
    """Point and unit tangent on a cubic Bezier."""
    u = 1 - t
    q = tuple(u**3*a + 3*u*u*t*b + 3*u*t*t*c + t**3*d for a, b, c, d in zip(*P))
    return q, unit(tuple(u*u*(b - a) + 2*u*t*(c - b) + t*t*(d - c) for a, b, c, d in zip(*P)))
def tube(P, radii, op, body, name, count, extend=0.0):
    """Loft circles along a cubic Bezier, radius running linearly between `radii`."""
    pts = [bezier(P, i/(count - 1)) for i in range(count)]
    nrm = unit(cross(pts[0][1], pts[-1][1]))
    secs = []
    for i, (q, d) in enumerate(pts):
        if i == count - 1: q = tuple(a + b*extend for a, b in zip(q, d))
        k = sum(a*b for a, b in zip(nrm, d)); x = unit(tuple(a - k*b for a, b in zip(nrm, d)))
        r = radii[0] + (radii[1] - radii[0])*i/(count - 1)
        secs.append((q, x, cross(d, x), 0, r, r))
    loft(secs, op, body, name)
def blades(pts, t, count, body, name, turn=0):
    s = sketch({"origin": [0, 0, 0], "x_dir": [cos(radians(turn)), sin(radians(turn)), 0], "y_dir": [0, 0, 1]})
    cmd("sketch.line", points=[list(p) for p in pts], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", **_op({"sketch": s, "distance": t, "direction": "symmetric"}, "join", body, name))
    cmd("solid.pattern.circular", features=[name], axis="Z", count=count, name=name + "s")

# ==== Compressor housing ====
BD = "Compressor Housing"
ri = HOSE_IN / 2
revolve([(0, 13), (61.5, 13), (61.5, 30), (56, 46), (44, 58), (44, 70), (ri - 1, 70), (ri - 1, Z_IN - 8), (ri, Z_IN - 5),
         (ri - 1, Z_IN - 2), (ri - 1.5, Z_IN), (0, Z_IN)], "new", BD, "Comp core")
def comp_scroll(wall):                     # clockwise seen from the inlet, 150 deg -> -180 deg
    out = []
    for i in range(12):
        k = i / 11
        r = max(23.5 * sqrt(0.07 + 0.93*k) - wall, 2.2)
        out.append(meridian(150 - 330*k, 42 + 5*k, 57 - 4*k, r, r))
    return out
loft(comp_scroll(0), "join", BD, "Comp scroll")
tube(PIPE, PIPE_R, "join", BD, "Comp outlet pipe", PIPE_N)
for i, (x, y) in enumerate(ACT_BOLTS):
    cyl(17, (x, y, 45), 34, body=BD, name=f"Actuator boss {i+1}")
box((-8, -76, 45), (2, -58, 62), "join", BD, "Boss web")
cyl(15, (-25, 60, 34), 38, body=BD, name="Plug boss")
noz_dir = unit((-1, -.35, .35))
cyl(14, (-70, 55, 48), 27, axis=list(noz_dir), body=BD, name="Boost nipple boss")
loft(comp_scroll(4), "cut", BD, "Comp scroll passage")
tube(PIPE, [x - 4 for x in PIPE_R], "cut", BD, "Comp outlet passage", PIPE_N, extend=1.0)
c = COMP_IND/2 + .35; e = COMP_EXD/2 + .4
revolve([(0, 16.9), (e, 16.9), (e, 22.5), (e - 2.6, 24.4), (e - 4, 27.5), (c + .3, 32), (c, 37), (c, 60), (31, 74), (35.5, 90),
         (ri - 3, Z_IN + 1), (0, Z_IN + 1)], "cut", BD, "Comp wheel shroud and bellmouth")
revolve([(e - .1, 16.9), (56.5, 16.9), (56.5, 42), (53, 42), (53, 22), (e - .1, 22)], "cut", BD, "Diffuser")
revolve([(0, 12), (57.7, 12), (57.7, 17), (0, 17)], "cut", BD, "Backplate pocket")

# ==== Center housing (MHI CHRA) ====
BD = "Center Housing"
revolve([(0, 17), (57.4, 17), (57.4, 13.2), (38, 11.5), (30, 10), (30, -11), (38, -14), (42.5, -16.2), (JOINT_R, -17.5),
         (JOINT_R, JOINT_Z), (36, JOINT_Z), (36, -31), (0, -31)], "new", BD, "CHRA body")
box((-26, -31, -10.5), (26, 28, 10.5), "join", BD, "Water port block")
cyl(24, (0, 20, 0), 14, axis="Y", body=BD, name="Oil inlet boss")
box((-26, -44, -10.5), (26, -25, 10.5), "join", BD, "Oil drain pad")
cyl(16, (0, -45, 0), 25, axis="Y", op="cut", body=BD, name="Oil drain bore")
for sx in (-1, 1): cyl(5, (sx*19.5, -45, 0), 13, axis="Y", op="cut", body=BD, name=f"Drain M6 {sx}")
for sx in (-1, 1):
    for y in (16, -15): cyl(12.5, (sx*27, y, 0), 13, axis=[-sx, 0, 0], op="cut", body=BD, name=f"Water port {sx} {y}")
    cyl(23, (sx*32, 16, 0), 6, axis=[-sx, 0, 0], op="cut", body=BD, name=f"Water banjo seat {sx}")
cyl(10.8, (0, 35, 0), 15, axis=[0, -1, 0], op="cut", body=BD, name="Oil inlet port")
cyl(8.4, (0, 0, -32), 50, op="cut", body=BD, name="Shaft bore")

# ==== Turbine housing: T25 inlet, integral wastegate, 5-bolt outlet ====
BD = "Turbine Housing"
revolve([(0, JOINT_Z), (JOINT_R, JOINT_Z), (JOINT_R, -24.5), (42, -26), (42, -30), (45, -32), (45, -78), (34, -86), (0, -86)],
        "new", BD, "Turb core")
def turb_scroll(wall):                     # clockwise seen from the compressor, 180 deg -> -150 deg
    out = []
    for phi, outer, b in ((180, 71, 26), (135, 69, 25.5), (90, 66.5, 26), (45, 63.5, 25.5), (0, 60.5, 25), (-45, 57, 23),
                          (-90, 53, 19), (-150, 48, 15)):
        a = (outer - 28)/2
        out.append(meridian(phi, -56, 28 + a, a - wall, b - wall))
    return out
def runner(w, y):
    f = lambda y, x, z, a, b: ((x, y, z), (-1, 0, 0), (0, 0, 1), 0, a, b)
    return [f(y, T25_X, T25_Z, 23.5 - w, 29 - w), f(-55, T25_X - 1, T25_Z - 1, 23 - w, 27.5 - w),
            f(-28, -47, -55, 22 - w, 26 - w), f(0.0, -49.5, -56, 21.5 - w, 26 - w)]
loft(turb_scroll(0), "join", BD, "Turb scroll")
loft(runner(0, T25_Y + 2), "join", BD, "Turb inlet runner")
hx, hz, ch = T25_W/2, T25_L/2, 8
poly({"origin": [T25_X, T25_Y, T25_Z], "x_dir": [0, 0, 1], "y_dir": [1, 0, 0]},
     [(-hz + ch, -hx), (hz - ch, -hx), (hz, -hx + ch), (hz, hx - ch), (hz - ch, hx), (-hz + ch, hx), (-hz, hx - ch), (-hz, -hx + ch)],
     T25_T, "join", BD, "T25 flange")
poly({"origin": [0, 0, Z_OUT], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, OUTLINE, 36, "join", BD, "Outlet body")
for i, (x, y) in enumerate(BOLT5): cyl(18, (x, y, Z_OUT), 33, body=BD, name=f"Outlet stud boss {i+1}")
loft(turb_scroll(4.5), "cut", BD, "Turb scroll passage")
loft(runner(4.5, T25_Y + 9), "cut", BD, "Turb inlet passage")
poly({"origin": [T25_X, T25_Y - 1, T25_Z], "x_dir": [0, 0, 1], "y_dir": [1, 0, 0]},
     [(-T25_OL/2 + 9, -T25_OW/2), (T25_OL/2 - 9, -T25_OW/2), (T25_OL/2, -T25_OW/2 + 9), (T25_OL/2, T25_OW/2 - 9),
      (T25_OL/2 - 9, T25_OW/2), (-T25_OL/2 + 9, T25_OW/2), (-T25_OL/2, T25_OW/2 - 9), (-T25_OL/2, -T25_OW/2 + 9)],
     14, "cut", BD, "T25 port")
for sx in (-1, 1):
    for sz in (-1, 1):
        cyl(9, (T25_X + sx*T25_PW/2, T25_Y - 1, T25_Z + sz*T25_PL/2), T25_T + 2, axis="Y", op="cut", body=BD, name=f"T25 bolt hole {sx} {sz}")
poly({"origin": [0, 0, Z_OUT - 1], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}, OPENING, 23, "cut", BD, "Outlet cavity")
c = TURB_EXD/2 + .4; e = TURB_IND/2 + .4
revolve([(0, -20.9), (36.3, -20.9), (36.3, -31.3), (e, -31.3), (e, -44), (c + 1.6, -48), (c, -53), (c, -66), (27.5, -90), (0, -90)],
        "cut", BD, "Turb bore")
revolve([(e - .1, -34), (41, -34), (41, -44), (e - .1, -44)], "cut", BD, "Turb nozzle")
cyl(29, (*WG, -90), 32, op="cut", body=BD, name="Wastegate port")
for i, (x, y) in enumerate(BOLT5): cyl(8, (x, y, Z_OUT - 1), 13, op="cut", body=BD, name=f"Outlet stud hole {i+1}")
cyl(8.3, (WG[0], WG[1], -99), 40, axis=[-1, 0, 0], op="cut", body=BD, name="Wastegate shaft bore")

for i, (x, y) in enumerate(BOLT5):         # kit part: M8, 7 in the housing + 10 + 14 exposed [P]
    cyl(8, (x, y, Z_OUT - 24), 31, op="new", body=f"Outlet Stud {i+1}", name=f"Outlet stud {i+1}")

# ==== Wheels (radial blades, simplified) ====
BD = "Compressor Wheel"
r1, r2 = COMP_IND/2, COMP_EXD/2
revolve([(4, 18), (r2, 18), (r2, 18.8), (21, 21.5), (13, 29), (9, 39), (8, 47), (4, 47)], "new", BD, "Comp hub")
blades([(r2, 18.4), (r2, 22.1), (r2 - 2.6, 24), (r2 - 4, 27.2), (r1 + .3, 32), (r1, 37), (r1, 46), (7, 46), (7, 39), (12, 27), (20, 20)],
       .9, 6, BD, "Full blade")
blades([(r2, 18.4), (r2, 22.1), (r2 - 2.6, 24), (r2 - 4, 27.2), (r1 + .3, 32), (r1, 37), (8.5, 37), (12, 27), (20, 20)],
       .9, 6, BD, "Splitter blade", turn=30)
BD = "Turbine Wheel and Shaft"
r1, r2 = TURB_EXD/2, TURB_IND/2
revolve([(0, 55), (4, 55), (4, -32.5), (r2, -32.5), (r2, -33.8), (17, -39), (10.5, -49), (8.5, -62), (8.5, -69), (0, -69)], "new", BD, "Turb hub")
blades([(r2, -33), (r2, -43.6), (r1 + 1.6, -47.8), (r1, -53), (r1, -65), (8, -65), (8, -57), (16, -37.5)], 1.4, 12, BD, "Turb blade")

# ==== Wastegate valve, linkage, actuator ====
BD = "Wastegate Linkage"
sz, bx = -99, -88
cyl(35, (*WG, -93), 4, op="new", body=BD, name="Flapper")
cyl(11, (*WG, sz - 4), 11, body=BD, name="Flapper arm")
cyl(8, (WG[0], WG[1], sz), WG[0] - bx, axis=[-1, 0, 0], body=BD, name="Wastegate shaft")
YZ = lambda x: {"origin": [x, 0, 0], "x_dir": [0, 1, 0], "y_dir": [0, 0, 1]}
poly(YZ(bx), [(WG[1] + 8, sz - 7), (WG[1] + 8, sz + 7), (-52, sz + 13), (-57, sz + 7), (-54, sz - 3)], 4, "join", BD, "Lever")
poly(YZ(bx - 4), [(-42, -96), (-46, -84), (-71, -44), (-72, 14), (-73, 62), (-87, 62), (-84, 14), (-83, -48), (-55, -93)], 4.2, "join", BD, "Rod bar")
cyl(10, (ACT[0] + 3, ACT[1], 56), ACT[0] + 3 - bx + 6, axis=[-1, 0, 0], body=BD, name="Clevis pin")
cyl(12, (ACT[0], ACT[1], 50), 14, body=BD, name="Clevis")
cyl(6, (ACT[0], ACT[1], 60), 21, body=BD, name="Actuator rod")

BD = "Wastegate Actuator"
NIP, nip_dir = (-60, -50, 114), unit((-.35, 1, 0))
revolve([(3.4, 82), (33, 82), (35, 84), (35, 102), (38, 102), (38, 105.5), (34, 105.5), (34, 120), (28, 127), (0, 127), (0, 112), (3.4, 112)],
        "new", BD, "Actuator can", c=(*ACT, 0))
cyl(8, NIP, 14, axis=list(nip_dir), body=BD, name="Actuator nipple")
BD = "Actuator Bracket"
poly({"origin": [0, 0, 79], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]},
     [(-92, -14), (-82, -7), (-72, -12), (-46, -44), (-5, -70), (7, -74), (7, -86), (-8, -91), (-26, -102), (-68, -102), (-88, -80), (-92, -40)], 3, "new", BD, "Bracket plate")
for i, (x, y) in enumerate(ACT_BOLTS): cyl(13, (x, y, 82), 6, body=BD, name=f"Bracket bolt {i+1}")
cyl(9, (*ACT, 78), 5, op="cut", body=BD, name="Rod hole")
p = tuple(a + b*24 for a, b in zip((-70, 55, 48), noz_dir))
q = tuple(a + b*14 for a, b in zip(NIP, nip_dir))
m = lambda a, b, k: tuple(x + y*k for x, y in zip(a, b))
tube([m(p, noz_dir, 7), m(p, noz_dir, 40), m(q, nip_dir, 45), m(q, nip_dir, .6)], (6, 6), "new", "Boost Hose", "Boost hose", 7)

# ==== Kit fittings on the CHRA ====
revolve([(0, -44), (0, -44), (10.4, -44), (10.4, -50), (8.5, -50), (8.5, -106), (9.3, -108), (8.5, -110), (8.5, -114), (6.8, -114), (6.8, -44)][2:],
        "new", "Oil Outlet Pipe", "Oil outlet pipe", u=(1, 0, 0), ax=(0, 1, 0))
box((-26, -50, -10.5), (26, -44, 10.5), "join", "Oil Outlet Pipe", "Oil outlet flange")
cyl(13.6, (0, -52, 0), 9, axis="Y", op="cut", body="Oil Outlet Pipe", name="Oil outlet bore")
for sx in (-1, 1): cyl(10, (sx*19.5, -54, 0), 4, axis="Y", body="Oil Outlet Pipe", name=f"Oil outlet bolt {sx}")
BD = "Oil Inlet Banjo"
cyl(20, (0, 34, 0), 13, axis="Y", op="new", body=BD, name="Oil banjo eye")
cyl(17, (0, 47, 0), 7, axis="Y", body=BD, name="Oil banjo bolt")
cyl(11, (0, 40.5, 0), 30, axis=list(unit((-1, 0, .2))), body=BD, name="Oil banjo -4AN")
for sx, y in ((1, 16), (-1, 16)):
    BD = f"Water Banjo {'+X' if sx > 0 else '-X'}"
    cyl(21, (sx*26, y, 0), 14, axis=[sx, 0, 0], op="new", body=BD, name=BD + " eye")
    cyl(20, (sx*40, y, 0), 8, axis=[sx, 0, 0], body=BD, name=BD + " bolt")

# ==== CHRA / turbine V-band clamp ====
def clamp(body, z, R, t):
    hw = lambda r: t + (R - r)*T20 + .3
    ri, rg, ro = R - 3, R + .3, R + 3.2
    w = hw(ri) + 1.5
    revolve([(ri, w), (ro, w), (ro, -w), (ri, -w), (ri, -hw(ri)), (rg, -hw(rg)), (rg, hw(rg)), (ri, hw(ri))], "new", body, "Clamp band", c=(0, 0, z))
    box((-5, ri - 6, z - w - 1), (5, ro + 14, z + w + 1), "cut", body, "Clamp split")
    for i, (a, b) in enumerate(((4.5, 13), (-13, -4.5))): box((a, R + .8, z - w + 1), (b, ro + 11, z + w - 1), "join", body, f"Clamp lug {i+1}")
    cyl(6.35, (-16, ro + 6, z), 48, axis="X", body=body, name="Clamp T-bolt")
    cyl(11, (12.5, ro + 6, z), 8.5, axis="X", body=body, name="Clamp nut")
clamp("V-band Clamp CHRA-Turbine", JOINT_Z, JOINT_R, 3.5)

looks = {"#c3c7cb": ["Compressor Housing", "Compressor Wheel"], "#4b4f55": ["Center Housing"], "#7a6a5c": ["Turbine Housing"],
         "#5a5550": ["Turbine Wheel and Shaft"], "#1c1c1e": ["Boost Hose"], "#c9a24a": ["Oil Inlet Banjo"],
         "#d9d9d9": ["V-band Clamp CHRA-Turbine", "Wastegate Actuator", "Oil Outlet Pipe", "Water Banjo +X", "Water Banjo -X"],
         "#9fb4c8": ["Actuator Bracket"], "#8f959c": ["Wastegate Linkage"] + [f"Outlet Stud {i}" for i in range(1, 6)]}
for c, bodies in looks.items(): cmd("appearance.assign", bodies=bodies, color=c)

Path(__file__).with_name("hks_gtiii_rs.json").write_text(json.dumps(S, indent=1))
print(len(S), "steps")
