"""Generate the SolidCraft build script for a Garrett G30-725 (G-Series II,
standard rotation) with the 740902-0088 turbine housing (1.01 A/R, V-band in /
V-band out, external wastegate) and V-band clamps.

Sizes marked [D] are dimensions printed on Garrett's G30 flange diagram (G30-660
compressor column, 1.01 V-band turbine column). [S] are scaled off its side view.
[E] are estimates from product photos. See README.md. All units mm.

World frame: shaft = Z, compressor inlet faces +Z, compressor outlet faces +X,
turbine inlet faces -Y, turbine outlet faces -Z. Z = 0 is the oil drain axis.
Run: python build_g30_725.py            ->  writes g30_725.json
     python build_g30_725.py --reverse  ->  writes g30_725_reverse.json: the reverse-rotation
     turbo (compressor outlet -X, turbine inlet toward +X), with the 740902-0098 turbine housing
     python build_g30_725.py --iwg      ->  writes g30_725_iwg.json: the internal-wastegate turbo
     934118-5002S (turbine housing 740902-0095, 1.01 A/R, V-band in and out, 0.5 bar actuator)
"""
import json
import sys
from math import atan2, cos, degrees, exp, hypot, radians, sin, sqrt, tan
from pathlib import Path

REVERSE, IWG = "--reverse" in sys.argv[1:], "--iwg" in sys.argv[1:]
if REVERSE and IWG: sys.exit("Garrett lists no reverse-rotation internal-wastegate G30-725")

# ---- [D] Garrett flange diagram ----
A, B, C, D = 169.0, 94.5, 46.0, 97.8       # compressor column "G30-660" (54/67 wheel)
E, G, H = 156.3, 100.5, 70.0               # turbine column "1.01 (VBAND)"
if IWG: E, G, H = 156.2, 136.3, 70.0       # turbine column "1.01 (VBAND) WG"
WATER_DZ = 4.1                             # water ports from oil inlet
INLET_OD, INLET_L = 76.2, 26.6             # compressor inlet hose
OUTLET_OD, OUTLET_L = 51.15, 29.05         # compressor outlet hose
TI_OD, TI_NECK, TI_REC, TI_T, TI_REC_D = 76.2, 67.2, 60.0, 3.75, 1.45
TO_OD, TO_REC, TO_T, TO_REC_D = 90.16, 82.0, 4.23, 2.5
T20 = tan(radians(20))                     # V-band back angle
# ---- [S] scaled from the side view ----
COLLAR_R = 28.85                           # compressor outlet collar, top of A
LOBE_BOTTOM = 82.15                        # lowest bolt lobe, bottom of A
JOINT_Z, JOINT_R = -21.3, 47.25            # CHRA / turbine V-band
SCROLL_T_Z = -55.5                         # turbine inlet axis
# ---- [E] photo estimates ----
COMP_OUT_X = 98.0                          # compressor outlet face from the shaft
TURB_IN_X = -56.0                          # turbine inlet axis from the shaft

# internal wastegate version, from photos of the assembled turbo and of the housing
COMP_TURN = 90                             # turn_90: compressor housing from the drawing's clocking: outlet straight up
ACT_XY = (-130.0, 24.0)                    # actuator axis (as shipped the compressor housing sits at 50, not 90)
WG_END, WG_Z = (-82.0, -27.0), -114.0      # outer end of the wastegate shaft boss
WG_DIR = (-cos(radians(13)), sin(radians(13)), 0)   # wastegate shaft, pointing outward
VALVE = (-46.0, -16.8)                     # wastegate port

Z_IN = B
Z_COUT = B - C
Y_COUT = A - LOBE_BOTTOM - COLLAR_R
Z_OIL = B - D
Z_WATER = Z_OIL + WATER_DZ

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
    cmd("solid.cylinder", **_op({"diameter": d, "height": h, "base": base, "axis": axis}, op, body, name))
def box(lo, hi, op, body, name=None):
    l, w, h = (b - a for a, b in zip(lo, hi))
    cmd("solid.box", **_op({"length": l, "width": w, "height": h, "corner": lo}, op, body, name))
def sketch(plane):
    global n
    n += 1
    cmd("sketch.create", plane=plane, name=f"Sk{n}")
    return f"Sk{n}"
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
def blades(pts, t, count, body, name):
    s = sketch("YZ")
    cmd("sketch.line", points=[list(p) for p in pts], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", **_op({"sketch": s, "distance": t, "direction": "symmetric"}, "join", body, name))
    cmd("solid.pattern.circular", features=[name], axis="Z", count=count, name=name + "s")

# ==== Compressor housing (0.70 A/R, ported inlet) ====
BD = "Compressor Housing"
BOLTS = [(75.5, a) for a in (144, 84, 5, -48.5, -105, -160)]   # [S], spread [E]
LOBE_R = LOBE_BOTTOM - 75.5 * sin(radians(75))
z0 = Z_IN - INLET_L
revolve([(0, 15.7), (70, 15.7), (70, 32), (60, 50), (42, 60), (42, z0), (INLET_OD/2, z0),
         (INLET_OD/2, Z_IN - 8), (INLET_OD/2 + 1, Z_IN - 5.5), (INLET_OD/2, Z_IN - 3),
         (INLET_OD/2 - .6, Z_IN), (0, Z_IN)], "new", BD, "Comp core")
def comp_scroll(wall):
    out = []
    for i in range(12):                    # clockwise seen from the inlet, 60 deg -> -270 deg
        k = i / 11
        r = max(26.0 * sqrt(0.07 + 0.93 * k) - wall, 2.4)
        out.append(meridian(60 - 330 * k, 40 + (Z_COUT - 40) * k, 57.5 + (Y_COUT - 57.5) * k, r, r))
    return out
loft(comp_scroll(0), "join", BD, "Comp scroll")
cyl(52, [-.5, Y_COUT, Z_COUT], COMP_OUT_X - OUTLET_L - 4 + .5, axis="X", body=BD, name="Comp outlet runner")
cyl(2*COLLAR_R, [COMP_OUT_X - OUTLET_L - 4.5, Y_COUT, Z_COUT], 4.5, axis="X", body=BD, name="Comp outlet collar")
revolve([(0, -OUTLET_L - 1), (OUTLET_OD/2, -OUTLET_L - 1), (OUTLET_OD/2, -8), (OUTLET_OD/2 + 1, -5.5),
         (OUTLET_OD/2, -3), (OUTLET_OD/2 - .6, 0), (0, 0)], "join", BD, "Comp outlet hose",
        c=(COMP_OUT_X, Y_COUT, Z_COUT), u=(0, 1, 0), ax=(1, 0, 0))
for i, (r, a) in enumerate(BOLTS):
    cyl(2*LOBE_R, [r*cos(radians(a)), r*sin(radians(a)), 15.7], 21.6, body=BD, name=f"Comp bolt lobe {i+1}")
box([40, -42.5, 30], [68, -12.7, 52], "join", BD, "Speed sensor boss")
loft(comp_scroll(4.5), "cut", BD, "Comp scroll passage")
cyl(43, [-.5, Y_COUT, Z_COUT], COMP_OUT_X - 20 + .5, axis="X", op="cut", body=BD, name="Comp outlet passage")
cyl(45.5, [COMP_OUT_X - 20, Y_COUT, Z_COUT], 21, axis="X", op="cut", body=BD, name="Comp outlet bore")
revolve([(0, 17.9), (33.9, 17.9), (33.9, 23.5), (31, 25.5), (28.8, 29), (27.6, 33), (27.3, 38),
         (27.3, 78.7), (0, 78.7)], "cut", BD, "Comp wheel shroud")
revolve([(33.8, 17.9), (58.5, 17.9), (58.5, 40), (54.5, 40), (54.5, 23.5), (33.8, 23.5)], "cut", BD, "Diffuser")
revolve([(0, 15), (64.2, 15), (64.2, 18), (0, 18)], "cut", BD, "Backplate pocket")
revolve([(0, 78.6), (29.5, 78.6), (29.5, 66), (33.45, 66), (33.45, 95), (0, 95)], "cut", BD, "Comp inlet bore")

BD = "Speed Sensor Cover"
box([57, -39.5, 52], [66, -13.5, 66], "new", BD, "Sensor cover")
cyl(9, [66, -35, 61.5], 4, axis="X", body=BD, name="Sensor cover bolt")
cmd("solid.combine", target=BD, tools=["Compressor Housing"], operation="cut", keep_tools=True, name="Sensor cover seat")

BD = "Compressor Clamp Plate"
revolve([(64.3, 13.8), (71, 13.8), (71, 15.7), (64.3, 15.7)], "new", BD, "Plate ring")
for i, (r, a) in enumerate(BOLTS):
    c = [r*cos(radians(a)), r*sin(radians(a))]
    cyl(2*LOBE_R - .6, c + [13.8], 1.9, body=BD, name=f"Plate tab {i+1}")
    cyl(14.6, c + [8.4], 5.4, body=BD, name=f"Bolt head {i+1}")
cyl(128.6, [0, 0, 13], 3.5, op="cut", body=BD, name="Plate bore")

# ==== Center housing ====
BD = "Center Housing"
revolve([(0, 18), (64, 18), (64, 13), (40, 11), (34, 9), (34, -11), (41, -14), (44, -16.72), (JOINT_R, -17.9),
         (JOINT_R, JOINT_Z), (39, JOINT_Z), (39, -33), (0, -33)], "new", BD, "CHRA body")
box([-38, -25.6, -10.6], [38, 31.5, 11.6], "join", BD, "Water port pads")
for sx in (-1, 1):                         # drain flange, 51 x 24, M8 at 38 [D]
    s = sketch({"origin": [0, -41, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, -1]})
    # common outer tangents of the R12 centre and the R6.5 ear
    q = 5.5 / 19; w = sqrt(1 - q*q)
    cmd("sketch.line", points=[[0, -12*w], [sx*12*q, -12*w], [sx*(19 + 6.5*q), -6.5*w],
                              [sx*(19 + 6.5*q), 6.5*w], [sx*12*q, 12*w], [0, 12*w]], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", sketch=s, distance=16, operation="join", targets=[BD], name=f"Drain web {sx}")
    cyl(13, [sx*19, -41, 0], 16, axis="Y", body=BD, name=f"Drain ear {sx}")
cyl(18, [0, 25, Z_OIL], 9, axis="Y", body=BD, name="Oil inlet pad")
cyl(24, [0, -41, 0], 16, axis="Y", body=BD, name="Drain boss")
cyl(13.5, [0, -42, 0], 30, axis="Y", op="cut", body=BD, name="Oil drain bore")
for sx in (-1, 1):
    cyl(6.8, [sx*19, -42, 0], 13, axis="Y", op="cut", body=BD, name=f"Drain M8 {sx}")
cyl(8.4, [0, 0, -34], 53, op="cut", body=BD, name="Shaft bore")

BD = "Oil and Water Fittings"
revolve([(0, 34), (6.45, 34), (6.45, 43.4), (5.55, 43.4), (5.55, 54), (3.4, 57.9), (0, 57.9)],
        "new", BD, "Oil inlet -4AN", c=(0, 0, Z_OIL), u=(1, 0, 0), ax=(0, 1, 0))
for sx in (-1, 1):                         # -6AN fitting and plug swap places on the far side
    for y, plug in ((18*sx, True) if sx > 0 else (-12, True), (-12, False) if sx > 0 else (18, False)):
        pts = ([(0, 0), (10, 0), (10, 5), (0, 5)] if plug else
               [(0, 0), (9.6, 0), (9.6, 9), (7.1, 9), (7.1, 21), (5, 24), (0, 24)])
        revolve(pts, "join" , BD, f"Water {'plug' if plug else '-6AN'} {sx}",
                c=(sx*38, y, Z_WATER), u=(0, 1, 0), ax=(sx, 0, 0))
        S[-1]["params"].update(operation="new", body_name=f"Water {'Plug' if plug else 'Fitting'} {'+X' if sx > 0 else '-X'}")
        S[-1]["params"].pop("targets")
S_FITTINGS = ["Oil Inlet Fitting", "Water Plug +X", "Water Fitting +X", "Water Plug -X", "Water Fitting -X"]
for s in S:
    if s["params"].get("body_name") == BD: s["params"]["body_name"] = S_FITTINGS[0]

# ==== Turbine housing ====
BD = "Turbine Housing"
ZO = -G
revolve([(0, JOINT_Z), (JOINT_R, JOINT_Z), (JOINT_R, -24.9), (43.6, -26.2), (43.6, -30.8), (48, -33),
         *([(48, -56), (40, -64), (40, -128)] if IWG else [(48, -78), (41, -86)]), (41, ZO + TO_T + (TO_OD/2 - 41)*T20), (TO_OD/2, ZO + TO_T), (TO_OD/2, ZO), (0, ZO)],
        "new", BD, "Turb core")
def turb_scroll(wall):                     # clockwise seen from the compressor, 180 deg -> -150 deg
    top = E - H                            # housing top above the shaft
    out = []
    for phi, outer, b in ((180, 88, 27), (135, 87.6, 26), (90, top, 25), (45, 82.6, 24), (0, 78, 23), (-45, 71.5, 21),
                          (-90, 64.5, 18), (-150, 56, 14)):
        a = (outer - 36) / 2
        out.append(meridian(phi, SCROLL_T_Z, 36 + a, a - wall, b - wall))
    return out
def runner(r_in, wall, y_end):
    f = lambda y, x, a, b: ((x, y, SCROLL_T_Z), (-1, 0, 0), (0, 0, 1), 0, a, b)
    return [f(y_end, TURB_IN_X, r_in, r_in), f(-52, TURB_IN_X, r_in, r_in), f(-26, -59, r_in - 3.5, r_in - 3), f(0.0, -62, 26 - wall, 27 - wall)]
loft(turb_scroll(0), "join", BD, "Turb scroll")
loft(runner(TI_NECK/2, 0, -H + 2), "join", BD, "Turb inlet runner")
TI = (TURB_IN_X, -H, SCROLL_T_Z)
revolve([(0, 0), (TI_OD/2, 0), (TI_OD/2, TI_T), (TI_NECK/2, TI_T + (TI_OD - TI_NECK)/2*T20), (0, TI_T + (TI_OD - TI_NECK)/2*T20)],
        "join", BD, "Turb inlet V-band", c=TI, u=(1, 0, 0), ax=(0, 1, 0))
def rod(p, q, dia, op, body, name):
    v = [b - a for a, b in zip(p, q)]; L = sqrt(sum(i*i for i in v))
    cyl(dia, list(p), L, axis=[i/L for i in v], op=op, body=body, name=name)
def blend_section(z, R, D=0, rb=0, hug=0, phi0=205):
    """Outlet housing outline at height z: the hull of a circle R on the shaft and a circle rb at D toward
    the wastegate, widened toward the scroll's centreline by `hug` (0-1), smoothed all round."""
    scroll = [(-150, 46), (-90, 50), (-45, 53.7), (0, 57), (45, 59), (90, 61), (135, 61.8), (180, 62), (210, 46)]
    def hull(a):                           # support-function hull, as a radius at angle a
        best = 1e9
        for k in range(-85, 86):           # nearest tangent line in direction a
            n = radians(a + k)
            h = max(R, D*cos(n - radians(phi0)) + rb)
            best = min(best, h/cos(radians(k)))
        return best
    def rs(a):
        a = (a + 150) % 360 - 150
        for (a0, r0), (a1, r1) in zip(scroll, scroll[1:]):
            if a0 <= a <= a1: return r0 + (r1 - r0)*(a - a0)/(a1 - a0)
    raw = [max(hull(a), R + (rs(a) - R)*hug) for a in range(0, 360, 3)]
    w = [exp(-(k*3/9)**2/2) for k in range(-8, 9)]
    smooth = [sum(raw[(i + k) % 120]*w[k + 8] for k in range(-8, 9))/sum(w) for i in range(120)]
    return z, [(smooth[(a//3) % 120]*cos(radians(a)), smooth[(a//3) % 120]*sin(radians(a))) for a in range(24, 384, 12)]
if IWG:                                    # one smooth surface from the scroll to the outlet, with the wastegate bulge
    d = WG_DIR
    on = lambda s: (WG_END[0] + s*d[0], WG_END[1] + s*d[1], WG_Z)      # point on the wastegate shaft
    def blend(sections, op, name):
        names = []
        for z, pts in sections:
            names.append(sketch({"origin": [0, 0, z], "x_dir": [1, 0, 0], "y_dir": [0, 1, 0]}))
            cmd("sketch.spline.fit_point", points=[list(q) for q in pts], periodic=True)
            cmd("sketch.finish")
        cmd("solid.loft", **_op({"sections": [{"sketch": s} for s in names]}, op, BD, name))
    blend((blend_section(-60, 50, hug=1), blend_section(-85, 48.8, 46, 17, .3), blend_section(-108, 44.4, 57, 24),
                   blend_section(-119.5, 42.2, 48, 17),
                   blend_section(-127.5, 41), blend_section(-131.4, 41)), "join", "Outlet and wastegate blend")
    s = sketch({"origin": [*WG_END, WG_Z], "x_dir": [0, 0, 1], "y_dir": list(d)})      # flared boss
    cmd("sketch.line", points=[[12.6, 0], [0, 0], [0, -46], [5, -46]])
    cmd("sketch.spline.fit_point", points=[[5, -46], [12.5, -35], [14.8, -23], [13.7, -11], [12.6, 0]])
    cmd("sketch.finish")
    cmd("solid.revolve", **_op({"sketch": s, "axis": {"origin": [*WG_END, WG_Z], "dir": list(d)}}, "join", BD, "Wastegate boss"))
    # points on the two joints: re-read them from the model if the shapes above change
    cmd("solid.fillet", body=BD, edges=[[-11.69, 53.85, -80.02], [33.99, -40.41, -76.2], [-54.38, -30.74, -86.55]], radius=7, name="Outlet to scroll fillet")
    cmd("solid.fillet", body=BD, edges=[[-41.19, -32.03, -121.95]], radius=5, name="Wastegate boss fillet")
    cyl(20, [WG_END[i] - 4*d[i] for i in (0, 1)] + [WG_Z], 8, axis=list(d), body=BD, name="Wastegate bushing")
loft(turb_scroll(4.5), "cut", BD, "Turb scroll passage")
loft(runner(27.85, 4.5, -H - 1), "cut", BD, "Turb inlet passage")
cyl(TI_REC, [TI[0], -H - 1, TI[2]], TI_REC_D + 1, axis="Y", op="cut", body=BD, name="Turb inlet recess")
zc = ZO + TO_REC_D
exducer = [(0, -21), (39.2, -21), (39.2, -33.2), (30.4, -33.2), (30.4, -48), (28.9, -52), (28, -58)]
if IWG:                                    # flared cavity following the outer skin, then the valve seat pad
    blend((blend_section(-64, 27), blend_section(-73, 29.6), blend_section(-81, 31.6), blend_section(-86, 33.3, 23, 13, phi0=205),
           blend_section(-89, 34.5, 34, 13.5, phi0=205), blend_section(-92, 35.7, 46.5, 18.5, phi0=204),
           blend_section(-95.5, 37, 48, 19.5, phi0=206), blend_section(-102, 38.2, 47, 20, phi0=208),
           blend_section(-111, 38.6, 47, 20, phi0=209), blend_section(-122, 37.8, 30, 14, phi0=209),
           blend_section(-129, 37.2), blend_section(zc - .7, 37.2)),
          "cut", "Wastegate and outlet cavity")
    cyl(30, [*VALVE, -92], 9, body=BD, name="Wastegate seat pad")
    revolve(exducer + [(28, -70), (0, -70)], "cut", BD, "Turb bore")
    cyl(TO_REC, [0, 0, ZO - 1], TO_REC_D + 1, op="cut", body=BD, name="Turb outlet recess")
else:
    revolve(exducer + [(27.9, zc + (37.2 - 27.9)/T20), (37.2, zc), (TO_REC/2, zc), (TO_REC/2, ZO - 1), (0, ZO - 1)], "cut", BD, "Turb bore")
revolve([(30, -37), (44, -37), (44, -48), (30, -48)], "cut", BD, "Turb nozzle")
if IWG:
    out = lambda R: (R*VALVE[0]/hypot(*VALVE), R*VALVE[1]/hypot(*VALVE))
    loft([((*out(R), z), (1, 0, 0), (0, 1, 0), 0, a, a) for z, a, R in ((-93, 10.8, 49), (-85, 11.1, 49.5), (-78, 13.3, 52), (-70, 17, 57), (-61, 18.5, 61))],
         "cut", BD, "Wastegate port bellmouth")
    cyl(9.6, [WG_END[i] - 40*d[i] for i in (0, 1)] + [WG_Z], 55, axis=list(d), op="cut", body=BD, name="Wastegate shaft bore")
    # points on the inner joints: re-read them from the model if the shapes above change
    cmd("solid.fillet", body=BD, edges=[[-61.07, -15.67, -79.07]], radius=3, name="Wastegate port lip")
    cmd("solid.fillet", body=BD, edges=[[20.6, 18.96, -66.85], [-20.62, -18.94, -68.47]], radius=4, name="Turbine bore blend")
    cmd("solid.fillet", body=BD, edges=[[-36.08, -28.05, -89.37], [-42.92, -2.12, -89.56], [-58.69, -15.55, -92.0]], radius=1.5, name="Valve seat pad blend")

# ==== Wheels (radial blades, simplified) ====
BD = "Compressor Wheel"                    # 54 / 67 [D]
revolve([(4, 19), (33.5, 19), (33.5, 19.8), (22, 22.5), (13, 30), (9, 40), (8, 48), (4, 48)], "new", BD, "Comp hub")
blades([(33.5, 19.4), (33.5, 23.1), (30.7, 25.1), (28.4, 28.8), (27.2, 33), (27, 38), (27, 47), (7, 47), (7, 40), (12, 28), (21, 21)],
       .9, 11, BD, "Comp blade")
BD = "Turbine Wheel and Shaft"             # 60 / 55 [D]
revolve([(0, 56), (4, 56), (4, -35), (30, -35), (30, -36.4), (18, -42), (11, -52), (8.5, -66), (8.5, -74), (0, -74)],
        "new", BD, "Turb hub")
blades([(30, -35.6), (30, -47.6), (28.5, -52), (27.5, -58), (27.5, -70), (8, -70), (8, -60), (17, -40)], 1.4, 9, BD, "Turb blade")

# ==== Mating stubs for the clamps to close on (not Garrett parts) ====
def stub(body, c, u, ax, od, t, tube_od, tube_id):
    r, k = od/2, tube_od/2
    revolve([(tube_id/2, 0), (r, 0), (r, t), (k, t + (r - k)*T20), (k, 40), (tube_id/2, 40)], "new", body, body, c, u, ax)
stub("Manifold V-band Flange", TI, (1, 0, 0), (0, -1, 0), TI_OD, TI_T, 60.3, 55.7)
stub("Downpipe V-band Flange", (0, 0, ZO), (1, 0, 0), (0, 0, -1), TO_OD, TO_T, 76.2, 72.9)

# ==== V-band clamps: V-section band, split, two trunnion lugs, T-bolt, nut ====
def clamp(body, c, ax_i, R, t, lug, bolt_i):
    """ax_i / bolt_i: world axis index of the joint / T-bolt; lug: signed axis index +1 of the split."""
    ax = [0, 0, 0]; ax[ax_i] = 1
    li, ls = abs(lug) - 1, (1 if lug > 0 else -1)
    u = [0, 0, 0]; u[li] = 1
    hw = lambda r: t + (R - r)*T20 + .3
    ri, rg, ro = R - 3, R + .3, R + 3.2
    w = hw(ri) + 1.5
    revolve([(ri, w), (ro, w), (ro, -w), (ri, -w), (ri, -hw(ri)), (rg, -hw(rg)), (rg, hw(rg)), (ri, hw(ri))],
            "new", body, body + " band", c, u, ax)
    def b(r0, r1, a0, a1, b0, b1, op, nm):
        lo, hi = [0]*3, [0]*3
        for i, (p, q) in ((li, sorted((ls*r0, ls*r1))), (ax_i, (a0, a1)), (bolt_i, (b0, b1))):
            lo[i], hi[i] = c[i] + p, c[i] + q
        box(lo, hi, op, body, f"{body} {nm}")
    b(ri - 6, ro + 14, -w - 1, w + 1, -5, 5, "cut", "split")
    b(R + .8, ro + 11, -w + 1, w - 1, 4.5, 13, "join", "lug A")
    b(R + .8, ro + 11, -w + 1, w - 1, -13, -4.5, "join", "lug B")
    def pin(d, s, e, nm):
        base = list(c); base[li] += ls*(ro + 6); base[bolt_i] += s
        cyl(d, base, e - s, axis="XYZ"[bolt_i], body=body, name=f"{body} {nm}")
    pin(6.35, -16, 32, "T-bolt")
    pin(11, 12.5, 21, "nut")
clamp("V-band Clamp Turbine Inlet", TI, 1, TI_OD/2, TI_T, -1, 2)
clamp("V-band Clamp Turbine Outlet", (0, 0, ZO), 2, TO_OD/2, TO_T, 1, 1)
clamp("V-band Clamp CHRA-Turbine", (0, 0, JOINT_Z), 2, JOINT_R, 3.6, 1, 1)

# ==== Internal wastegate: valve, lever, rod, actuator, bracket ====
def plate(origin, x, y, pts, dist, op, body, name, **kw):
    s = sketch({"origin": list(origin), "x_dir": list(x), "y_dir": list(y)})
    cmd("sketch.line", points=[list(q) for q in pts], closed=True)
    cmd("sketch.finish")
    cmd("solid.extrude", **_op({"sketch": s, "distance": dist, **kw}, op, body, name))
if IWG:
    d = WG_DIR
    BD = "Wastegate Valve and Lever"
    rod(on(-39), on(10), 9, "new", BD, "WG shaft")
    cyl(24.6, [*VALVE, -97.5], 5, body=BD, name="WG valve")
    rod((*VALVE, -97), on(-36), 8, "join", BD, "WG arm")
    v = (d[1]*.93, -d[0]*.93, -sqrt(1 - .93**2)); L = 34               # lever direction and length
    w = (d[1]*v[2], -d[0]*v[2], d[0]*v[1] - d[1]*v[0])                  # d x v
    plate(on(4.5), v, w, [(-9, -5), (-5, -9), (5, -9), (L, -7), (L + 7, -4), (L + 7, 4), (L, 7), (5, 9), (-5, 9), (-9, 5)],
          5, "join", BD, "WG lever")
    pin = [on(4.5)[i] + L*v[i] for i in range(3)]
    at = lambda s: [pin[i] + s*d[i] for i in range(3)]
    rod(at(1), at(18), 6, "join", BD, "WG lever pin")

    BD = "Actuator Bracket"                # flat on two compressor bolts, stepped back behind the actuator
    R0 = sqrt(ACT_XY[0]**2 + ACT_XY[1]**2)
    er = (ACT_XY[0]/R0, ACT_XY[1]/R0, 0); et = (-er[1], er[0], 0)
    arc = lambda q, a0, a1: [(q*cos(radians(a)), q*sin(radians(a))) for a in range(a0, a1 + 1, 5)]
    plate((0, 0, 9.8), (1, 0, 0), (0, 1, 0), arc(88, 150, 245) + arc(62, 150, 245)[::-1], 4, "new", BD, "Bracket flat")
    plate((0, 0, 0), er, (0, 0, 1), [(84, 13.8), (90, 13.8), (105.5, -2), (R0, -2), (R0, -6), (103.5, -6), (88, 9.8), (84, 9.8)],
          60, "join", BD, "Bracket step", direction="symmetric")
    cyl(64, [*ACT_XY, -6], 4, body=BD, name="Bracket actuator seat")
    cyl(131, [0, 0, 5], 10, op="cut", body=BD, name="Bracket bore")
    for i in (0, 1):
        q, a = BOLTS[i][0], BOLTS[i][1] + COMP_TURN
        cyl(15.2, [q*cos(radians(a)), q*sin(radians(a)), 5], 10, op="cut", body=BD, name=f"Bracket bolt {i+1}")
    cyl(11, [*ACT_XY, -8], 8, op="cut", body=BD, name="Bracket rod hole")
    BD = "Wastegate Actuator"
    revolve([(0, -2), (25, -2), (25, 22), (28.5, 22), (28.5, 26), (24, 26), (24, 50), (20, 54), (0, 54)],
            "new", BD, "Actuator can", c=(*ACT_XY, 0), u=(1, 0, 0))
    a = radians(279)
    cyl(6, [ACT_XY[0] + 22*cos(a), ACT_XY[1] + 22*sin(a), 39], 20, axis=[cos(a), sin(a), 0], body=BD, name="Actuator nipple")
    rod((*ACT_XY, 0), (*ACT_XY, -22), 8, "join", BD, "Actuator rod upper")
    rod((*ACT_XY, -19), at(11), 8, "join", BD, "Actuator rod lower")
    rod(at(8.5), at(13.5), 14, "join", BD, "Actuator rod eye")
    rod(at(5.5), at(16.5), 6.6, "cut", BD, "Actuator rod eye hole")

# ==== Appearance ====
looks = {"#c3c7cb": ["Compressor Housing", "Compressor Wheel"], "#4b4f55": ["Center Housing"],
         "#7d766f": ["Turbine Housing"], "#5a5550": ["Turbine Wheel and Shaft"], "#1c1c1e": ["Speed Sensor Cover"],
         "#d9d9d9": ["Compressor Clamp Plate", "V-band Clamp Turbine Inlet", "V-band Clamp Turbine Outlet",
                     "V-band Clamp CHRA-Turbine", "Water Plug +X", "Water Plug -X"],
         "#c9a24a": ["Oil Inlet Fitting", "Water Fitting +X", "Water Fitting -X"],
         "#6b6b6b": ["Manifold V-band Flange", "Downpipe V-band Flange"]}
if IWG:
    looks["#d9d9d9"] += ["Wastegate Actuator"]
    looks["#6b6b6b"] += ["Actuator Bracket", "Wastegate Valve and Lever"]
for c, bodies in looks.items():
    cmd("appearance.assign", bodies=bodies, color=c)

# ==== Reverse rotation: mirror everything that depends on it across the YZ plane ====
def owned(steps):
    """(solid step, body it builds, planes of the sketches it uses) for every solid step."""
    waiting = []
    for s in steps:
        c, q = s["command"], s["params"]
        if c == "sketch.create": waiting.append(q)
        if c.startswith("solid."):
            yield c, q, q.get("body_name") or q.get("target") or (q.get("targets") or [None])[0], waiting
            waiting = []
def flip_vectors(c, q, planes, f):
    for k in planes:
        if isinstance(k["plane"], dict): k["plane"] = {i: f(v) for i, v in k["plane"].items()}
    if c == "solid.revolve": q["axis"] = {i: f(v) for i, v in q["axis"].items()}
def mirror_x(steps, keep):
    """Negate X in the steps that build any body not in `keep`."""
    flip = lambda v: [-v[0], *v[1:]]
    for c, q, body, planes in owned(steps):
        if body is None or body in keep: continue
        flip_vectors(c, q, planes, flip)
        if c == "solid.cylinder": q["base"] = [-q["base"][0] - (q["height"] if q["axis"] == "X" else 0), *q["base"][1:]]
        if c == "solid.box": q["corner"] = [-q["corner"][0] - q["length"], *q["corner"][1:]]
def turn_90(steps, bodies):
    """Turn the steps that build `bodies` 90 deg counterclockwise about the shaft, seen from the compressor inlet."""
    turn = lambda v: [-v[1], v[0], *v[2:]]
    for c, q, body, planes in owned(steps):
        if body not in bodies: continue
        flip_vectors(c, q, planes, turn)
        if c == "solid.cylinder":
            q["base"] = turn(q["base"])
            if q["axis"] == "Y": q["base"][0] -= q["height"]
            q["axis"] = {"X": "Y", "Y": "X", "Z": "Z"}[q["axis"]]
        if c == "solid.box":
            x, y, z = q["corner"]
            q["corner"], q["length"], q["width"] = [-y - q["width"], x, z], q["width"], q["length"]

if IWG: turn_90(S, ["Compressor Housing", "Speed Sensor Cover", "Compressor Clamp Plate"])
if REVERSE: mirror_x(S, ["Center Housing"] + S_FITTINGS)
Path(__file__).with_name("g30_725_reverse.json" if REVERSE else "g30_725_iwg.json" if IWG else "g30_725.json").write_text(json.dumps(S, indent=1))
print(len(S), "steps")
