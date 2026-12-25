"""Overlay the two turbo models from four sides, with major dimensions.

Both models share one frame (shaft = Z, oil drain axis at Z = 0), so no fitting is done.
Needs solidcraft-cli, numpy and pillow.  
python make_overlay.py            -> turbo_overlay.png (Garrett as in its catalogue drawing)
python make_overlay.py --rotated  -> turbo_overlay_rotated.png (Garrett compressor housing turned
                                     90 deg counterclockwise, seen from the compressor inlet)
python make_overlay.py --reverse  -> turbo_overlay_reverse.png (reverse-rotation Garrett)
python make_overlay.py --iwg      -> turbo_overlay_iwg.png (internal-wastegate Garrett, compressor outlet up)
"""
import json, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ROTATED, REVERSE = ("--rotated" in sys.argv[1:]), ("--reverse" in sys.argv[1:])
IWG = "--iwg" in sys.argv[1:]
if ROTATED + REVERSE + IWG > 1: sys.exit("choose one of --rotated, --reverse, --iwg")
S = 4.0                                    # px per mm
# view: (horizontal window, vertical window, picture-right axis, picture-up axis, direction to the eye)
VIEWS = {"side": ((-160, 160), (-165, 170), (0, 0, 1), (0, 1, 0), (-1, 0, 0)),
         "front": ((-205, 125), (-165, 170), (1, 0, 0), (0, 1, 0), (0, 0, 1)),
         "bottom": ((-160, 160), (-130, 205), (0, 0, 1), (-1, 0, 0), (0, -1, 0)),
         "back": ((-165, 165), (-165, 170), (0, 0, -1), (0, 1, 0), (1, 0, 0))}
if IWG:                                    # longer turbine housing: more room for dimensions at the outlet end
    for v, w in (("side", (-180, 160)), ("bottom", (-180, 160)), ("back", (-145, 185))): VIEWS[v] = (w, *VIEWS[v][1:])
L = 136.3 if IWG else 100.5                # Garrett oil drain to turbine outlet face
G, H = (20, 90, 190), (215, 85, 0)         # Garrett blue, HKS orange
INK, GREY = (30, 30, 30), (120, 120, 120)
# generic mating parts in the Garrett model, not part of the turbo
HIDE = ["Manifold V-band Flange", "Downpipe V-band Flange", "V-band Clamp Turbine Inlet", "V-band Clamp Turbine Outlet"]
TURN = {"command": "solid.move", "params": {"bodies": ["Compressor Housing", "Speed Sensor Cover", "Compressor Clamp Plate"],
                                            "origin": [0, 0, 0], "axis": [0, 0, 1], "angle": 90}}
# model: (design, steps applied to a temporary copy before drawing)
MODELS = {"g": (HERE / "../garrett-g30-725" / ("g30_725_reverse.sc" if REVERSE else "g30_725_iwg.sc" if IWG else "g30_725.sc"),
                [TURN] * ROTATED + [{"command": "browser.visibility", "params": {"visible": False, "items": HIDE}}]),
          "h": (HERE / "../hks-gtiii-rs-brz/hks_gtiii_rs.sc", [])}

def font(px, bold=False):
    return ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", px)

def render(tmp, model, view):
    path, steps = MODELS[model]
    (a, b), (v0, v1), right, up, to_eye = VIEWS[view]
    tgt = (a + b) / 2 * np.array(right) + (v0 + v1) / 2 * np.array(up)
    eye = tgt + (v1 - v0) / 0.7966 * np.array(to_eye)   # orthographic: visible height = 0.7966 x distance
    script, out = Path(tmp, f"{model}{view}.json"), Path(tmp, f"{model}{view}.png")
    script.write_text(json.dumps(steps))
    subprocess.run(["solidcraft-cli", "snapshot", str(script), "--in", str(path), "--out", str(out), "--transparent",
                    "--no-grid", "--no-axes", "--width", str(int((b - a) * S)), "--height", str(int((v1 - v0) * S)),
                    "--camera", json.dumps({"eye": eye.tolist(), "target": tgt.tolist(), "up": up, "fov": 0})],
                   check=True, capture_output=True)
    return Image.open(out).convert("RGBA")

def tint(im, color, strength):
    """Shaded image recoloured, see-through, with a solid silhouette outline."""
    a = np.asarray(im).astype(float)
    lum = a[..., :3].mean(-1, keepdims=True) / 255
    rgb = np.array(color) * (.35 + .65 * lum) + 255 * .45 * lum
    alpha = im.getchannel("A")
    edge = np.asarray(alpha.filter(ImageFilter.MaxFilter(5))).astype(int) - np.asarray(alpha.filter(ImageFilter.MinFilter(3)))
    A = a[..., 3] * strength
    rgb[edge > 100] = color
    A[edge > 100] = 255
    return Image.fromarray(np.dstack([rgb.clip(0, 255), A]).astype("uint8"))

def extents(im, view):
    x0, y0, x1, y1 = im.getchannel("A").point(lambda v: 255 * (v > 127)).getbbox()
    a, top = VIEWS[view][0][0], VIEWS[view][1][1]
    return [round(v, 1) for v in (a + x0 / S, a + x1 / S, top - y1 / S, top - y0 / S)]

class Panel:
    def __init__(self, view, ims):
        (self.a, b), (v0, self.top) = VIEWS[view][:2]
        self.im = Image.new("RGBA", ims["g"].size, "white")
        for m, col, k in (("h", H, .5), ("g", G, .5)):
            self.im.alpha_composite(tint(ims[m], col, k))
        self.d = ImageDraw.Draw(self.im)
        for p, q in (((self.a, 0), (b, 0)), ((0, v0), (0, self.top))):     # shaft / oil drain axes
            self.dash(p, q)
    def px(self, p): return ((p[0] - self.a) * S, (self.top - p[1]) * S)
    def dash(self, p, q):
        (x0, y0), (x1, y1) = self.px(p), self.px(q)
        n = int(max(abs(x1 - x0), abs(y1 - y0)) / 14)
        for i in range(0, n, 2):
            f, g = i / n, (i + 1) / n
            self.d.line([x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, x0 + (x1 - x0) * g, y0 + (y1 - y0) * g], fill=GREY, width=2)
    def text(self, p, s, col, anchor="mm"):
        q = self.px(p)
        f = font(27, True)
        x0, y0, x1, y1 = self.d.textbbox(q, s, font=f, anchor=anchor)
        self.d.rectangle([x0 - 5, y0 - 3, x1 + 5, y1 + 3], fill="white")
        self.d.text(q, s, font=f, fill=col, anchor=anchor)
    def dim(self, p, q, s, col, from_=None, to=None, at=.5):
        """Dimension line p-q; from_/to are the model points its extension lines start at."""
        P, Q = np.array(self.px(p)), np.array(self.px(q))
        for e, o in ((P, from_), (Q, to)):
            if o is not None: self.d.line([*self.px(o), *e], fill=col, width=2)
        self.d.line([*P, *Q], fill=col, width=3)
        u = (Q - P) / np.linalg.norm(Q - P); v = np.array([-u[1], u[0]])
        for e, k in ((P, 1), (Q, -1)):
            self.d.polygon([tuple(e), tuple(e + k * 16 * u + 6 * v), tuple(e + k * 16 * u - 6 * v)], fill=col)
        self.text((p[0] + (q[0] - p[0]) * at, p[1] + (q[1] - p[1]) * at), s, col)

with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(2) as ex:
    jobs = {(m, v): ex.submit(render, tmp, m, v) for v in VIEWS for m in MODELS}
    R = {k: j.result() for k, j in jobs.items()}
for k, im in R.items(): print(*k, "extents (left, right, bottom, top) mm:", extents(im, k[1]))

s = Panel("side", {m: R[m, "side"] for m in MODELS})
s.dim((-L, 122), (94.5, 122), "230.8" if IWG else "195", G, (-L, 45), (94.5, 38), at=.42)
s.dim((-111, 145), (96, 145), "~207", H, (-111, 26), (96, 40), at=.42)
v = -148 if IWG else -128
s.dim((v, 0), (v, -70), "70", G, None, (-94, -70))
s.dim((v - 20, 0), (v - 20, -84), "~84", H, None, (-98, -84))
s.dim((-55.5, -128), (0, -128), "~55.5", G, (-55.5, -70))
s.dim((-52, -148), (0, -148), "~52", H, (-52, -84))

f = Panel("front", {m: R[m, "front"] for m in MODELS})
if ROTATED:
    f.dim((-58, 135), (0, 135), "58", G, (-58, 98), None)
    f.dim((112, 0), (112, 98), "~98", G, None, (-58, 98))
elif REVERSE:
    f.dim((-98, 135), (0, 135), "~98", G, (-98, 86), None)
    f.dim((-176, 0), (-176, 58), "58", G, None, (-98, 58))
elif IWG:
    f.dim((-58, 135), (0, 135), "58", G, (-58, 98), None)
    f.dim((112, 0), (112, 98), "~98", G, None, (-58, 98))
    f.dim((-130, -148), (0, -148), "~130", G, (-130, 24), None, at=.3)
else:
    f.dim((0, 135), (98, 135), "~98", G, None, (98, 86))
    f.dim((112, 0), (112, 58), "58", G, None, (98, 58))
f.dim((-164, 158), (0, 158), "~164", H, (-164, 113), None)
f.dim((-194, 0), (-194, 113), "~113", H, None, (-164, 113))
if REVERSE: f.dim((0, -128), (56, -128), "~56", G, None, (56, -70))
else: f.dim((-56, -128), (0, -128), "~56", G, (-56, -70))
if IWG: f.dim((-42, -108), (0, -108), "~42", H, (-42, -84))
else: f.dim((-42, -148), (0, -148), "~42", H, (-42, -84))

u = Panel("bottom", {m: R[m, "bottom"] for m in MODELS})      # right = +Z, up = -X
if ROTATED: u.dim((0, 170), (48.5, 170), "48.5", G, None, (48.5, 58))
elif REVERSE: u.dim((0, 170), (48.5, 170), "48.5", G, None, (48.5, 98))
elif IWG: u.dim((0, 178), (48.5, 178), "48.5", G, None, (48.5, 58))
else: u.dim((0, -115), (48.5, -115), "48.5", G, None, (48.5, -98))
u.dim((0, 193), (112, 193), "~112", H, None, (112, 164))
if REVERSE: u.dim((-93.6, -115), (-17.4, -115), "Ø76.2", G, (-93.6, -56), (-17.4, -56))
else: u.dim((-93.6, 118), (-17.4, 118), "Ø76.2", G, (-93.6, 56), (-17.4, 56))
u.dim((-97.7, 140), (-6.3, 140), "91.4", H, (-97.7, 73), (-6.3, 73))
v = -160 if IWG else -148
u.dim((v, 11), (v, 73), "62", H, (-97.7, 11), (-97.7, 73))

k = Panel("back", {m: R[m, "back"] for m in MODELS})          # right = -Z
k.dim((-94.5, -128), (0, -128), "94.5", G, (-94.5, -38), None)
k.dim((0, -128), (L, -128), f"{L}", G, None, (L, -45))
k.dim((-96, -148), (0, -148), "~96", H, (-96, -40), None)
k.dim((0, -148), (111, -148), "~111", H, None, (111, -53))

ROWS = [("", "Garrett G30-725", "HKS GTIII-RS (BRZ kit)"),
        ("Compressor wheel, inducer / exducer", "54 / 67", "55.3 / 65"),
        ("Turbine wheel, inducer / exducer", "60 / 55", "56 / 49.1"),
        ("Compressor inlet face to turbine outlet face", "230.8" if IWG else "195", "~207"),
        ("Oil drain to compressor inlet face / turbine outlet face", f"94.5 / {L}", "~96 / ~111"),
        ("Shaft down to turbine inlet face", "70", "~84"),
        ("Turbine inlet, sideways from shaft", "~56 right" if REVERSE else "~56", "~42 left" if REVERSE else "~42"),
        ("Compressor outlet centre: sideways / up / forward", "58 left / ~98 / 48.5" if ROTATED else "~98 left / 58 / 48.5" if REVERSE else "58 left / ~98 / 48.5" if IWG else "~98 right / 58 / 48.5", "~164 left / ~113 / ~112"),
        ("Compressor inlet / outlet hose", "76 / 51", "80 / 60"),
        ("Turbine inlet flange", "V-band, 76.2", "T25, 91.4 x 62"),
        ("Turbine outlet flange", "V-band, 90.2", "5-bolt, M8 studs"),
        ("Wastegate", "internal, with actuator" if IWG else "external (not included)", "internal, with actuator")]
gap, top, rh = 40, 190, 46
row2 = top + s.im.height + 70                # top of the second row of views
W = s.im.width + max(f.im.width, k.im.width) + 3 * gap
out = Image.new("RGB", (W, row2 + u.im.height + 40 + rh * len(ROWS) + 90), "white")
d = ImageDraw.Draw(out)
d.text((gap, 28), "Garrett G30-725 vs HKS GTIII-RS (Subaru BRZ kit)" + ", compressor housing rotated" * ROTATED
       + ", reverse rotation" * REVERSE + ", internal wastegate" * IWG, font=font(50, True), fill=INK)
for x, c, t in ((gap, G, "Garrett G30-725"), (gap + 340, H, "HKS GTIII-RS")):
    d.rectangle([x, 104, x + 30, 134], fill=c); d.text((x + 42, 119), t, font=font(30), fill=INK, anchor="lm")
d.text((gap + 650, 119), "Lined up on the shaft and the oil drain axis (dashed). All sizes in mm."
       + " Garrett compressor housing turned 90° counterclockwise, seen from the front." * ROTATED
       + " Garrett is the reverse-rotation version (mirrored housings)." * REVERSE
       + " Garrett compressor housing turned so its outlet points up." * IWG, font=font(28), fill=INK, anchor="lm")
x2 = 2 * gap + s.im.width
for x, y, p, name in ((gap, top, s, "Side view (compressor on the right)"),
                      (x2, top, f, "Front view (looking into the compressor inlet)"),
                      (gap, row2, u, "Bottom view (looking up at the turbine inlet, compressor on the right)"),
                      (x2, row2, k, "Opposite side view (compressor on the left)")):
    out.paste(p.im.convert("RGB"), (x, y))
    d.text((x, y - 14), name, font=font(30, True), fill=INK, anchor="ls")
y = row2 + u.im.height + 40
cols = (gap, 1080, 1720)
for i, r in enumerate(ROWS):
    for x, t, c in zip(cols, r, (INK, G, H)):
        d.text((x, y + rh / 2), t, font=font(29, i == 0), fill=c if i == 0 else INK, anchor="lm")
    y += rh
    d.line([gap, y, W - gap, y], fill=(205, 205, 205), width=2)
d.text((gap, y + 40), "~ = estimated or measured from pictures (roughly ±5; HKS outlet ±10" + "; Garrett actuator ±20" * IWG + "). Garrett's generic clamps and pipe stubs are hidden.",
       font=font(26), fill=GREY, anchor="lm")
out.save(HERE / ("turbo_overlay_rotated.png" if ROTATED else "turbo_overlay_reverse.png" if REVERSE else "turbo_overlay_iwg.png" if IWG else "turbo_overlay.png"))
