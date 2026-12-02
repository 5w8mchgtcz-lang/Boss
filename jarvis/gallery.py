#!/usr/bin/env python3
"""Galerie de styles d'overlay (8 styles) sur la même image du plan IA, pour choisir. usage : python gallery.py plan_ia.mp4 anchor.npy out.jpg"""
import sys, math, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import ironman as IM, holo

W, H = 1080, 1920
CY, ICE, WHITE, GREEN = IM.CY, IM.ICE, (255, 255, 255), (120, 235, 140)
F = IM.F
plate_path, anchor_path, out = sys.argv[1:4]
T = 4.8; START = 3.0
cap = cv2.VideoCapture(plate_path); fps = cap.get(cv2.CAP_PROP_FPS) or 30; cap.set(cv2.CAP_PROP_POS_FRAMES, int(T * fps)); ok, plate = cap.read(); plate = cv2.resize(plate, (W, H), interpolation=cv2.INTER_CUBIC)
P = np.load(anchor_path).astype(np.float32) * 1.5; idx = int((START + T) * 30); ex, ey = float(np.clip(P[idx, 0], 60, W - 60)), float(np.clip(P[idx, 1] - 20, 300, H - 120))
ax = lambda d: (ex + IM.LEAN * d, ey - d)
glow = lambda col, a=1.0: tuple(int(v * a) for v in col)


def canvas(): return np.zeros((H, W, 3), np.uint8)
def to_layer(c): return c[..., ::-1].copy() if False else c


def text(c, xy, s, size, col, weight="Light", anchor="mm"):
    im = Image.fromarray(c); ImageDraw.Draw(im).text(xy, s, font=F(size, weight), fill=col, anchor=anchor); c[:] = np.array(im)


def rot(v, ay, ax_):                                                     # rotation 3D
    ca, sa, cb, sb = math.cos(ay), math.sin(ay), math.cos(ax_), math.sin(ax_)
    x, y, z = v; x, z = x * ca + z * sa, -x * sa + z * ca; y, z = y * cb - z * sb, y * sb + z * cb; return x, y, z
def proj(v, c, s, f=3.0):
    x, y, z = v; k = f / (f + z * 0.6); return int(c[0] + x * s * k), int(c[1] - y * s * k)


def style_hud():
    return IM.comp(plate, IM.IronMan("shopify").layer(T, ex, ey)[..., ::-1].copy() if False else IM.IronMan("shopify").layer(T, ex, ey))


def style_glass(glass, gain, scan):
    sc = holo.Scene(plate_path, "Nosleepinhub", 10.0, look="B"); sc.vstart = 0.0; sc.grade = False; sc.glass = glass; sc.gain = gain; sc.scan = scan
    sc.bs = 0.7; sc.psc = 0.78; sc.csc = 0.86; sc.pdest = np.float32([500, 700]); sc.cdest = np.float32([560, 1290]); sc.emit = np.float32([ex, ey]); return sc.frame(T)


def style_wire3d():
    c = canvas(); cc = ax(820); a = T * 0.9
    bag = [(-1, 0, -.5), (1, 0, -.5), (1, 0, .5), (-1, 0, .5), (-.8, 1.7, -.4), (.8, 1.7, -.4), (.8, 1.7, .4), (-.8, 1.7, .4)]
    E = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    pts = [proj(rot((x, y - .85, z), a, 0.35), cc, 120) for x, y, z in bag]
    for i, j in E: cv2.line(c, pts[i], pts[j], CY, 3, cv2.LINE_AA)
    for t_ in np.linspace(0, math.pi, 18):                                    # anse
        pass
    h = [proj(rot((.45 * math.cos(t_), .85 + .8 * math.sin(t_), 0.0), a, 0.35), cc, 120) for t_ in np.linspace(0, math.pi, 24)]
    cv2.polylines(c, [np.array(h, np.int32)], False, CY, 3, cv2.LINE_AA)
    text(c, rot_text(cc, a), "S", 110, GREEN, "SemiBold")
    for i, hh in enumerate((.5, .9, .7, 1.3, 1.7)):                           # barres 3D
        bx = -2.2 + i * 1.0; cb = ax(430); verts = [(bx + dx, dy * hh, dz) for dx in (-.3, .3) for dy in (0, 1) for dz in (-.3, .3)]
        pp = [proj(rot((x, y - .6, z), a * .5, 0.45), cb, 105) for x, y, z in verts]
        for i1, j1 in ((0, 1), (0, 2), (1, 3), (2, 3), (4, 5), (4, 6), (5, 7), (6, 7), (0, 4), (1, 5), (2, 6), (3, 7)): cv2.line(c, pp[i1], pp[j1], glow(CY, .9), 2, cv2.LINE_AA)
    text(c, (int(ax(1150)[0]), int(ax(1150)[1])), "$1 244", 110, WHITE, "Light"); return IM.comp(plate, c[..., ::-1].copy())
def rot_text(cc, a): return (int(cc[0] + 0), int(cc[1] - 20))


def style_globe():
    c = canvas(); cc = ax(820); R = 190; a = T * 0.5
    for lat in range(-60, 90, 30):
        p = math.radians(lat); cv2.ellipse(c, (int(cc[0]), int(cc[1] - R * math.sin(p) * math.cos(.35))), (int(R * math.cos(p)), max(2, int(R * math.cos(p) * math.sin(.35)))), 0, 0, 360, glow(CY, .55), 1, cv2.LINE_AA)
    for lon in range(0, 180, 30):
        l = math.radians(lon) + a; cv2.ellipse(c, (int(cc[0]), int(cc[1])), (max(2, int(abs(math.sin(l)) * R)), R), 0, 0, 360, glow(CY, .55), 1, cv2.LINE_AA)
    cv2.circle(c, (int(cc[0]), int(cc[1])), R, CY, 2, cv2.LINE_AA)
    rng = np.random.default_rng(5); pts = []
    for i in range(14):
        la, lo = math.radians(rng.uniform(-50, 70)), rng.uniform(0, 2 * math.pi) + a; x, y, z = math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)
        if z > -0.1: pts.append((int(cc[0] + x * R), int(cc[1] - (y * math.cos(.35) - z * math.sin(.35) * 0) * R)))
    for i, p in enumerate(pts):
        r = 5 + int(4 * abs(math.sin(T * 4 + i))); cv2.circle(c, p, r, WHITE, -1, cv2.LINE_AA); cv2.circle(c, p, r + 8, glow(GREEN, .7), 2, cv2.LINE_AA)
        if i + 1 < len(pts):
            q = pts[i + 1]; mid = ((p[0] + q[0]) // 2, min(p[1], q[1]) - 70); cv2.polylines(c, [np.array([p, mid, q], np.int32)], False, glow(CY, .8), 2, cv2.LINE_AA)
    text(c, (int(cc[0]), int(cc[1] - R - 60)), "C O M M A N D E S   ·   M O N D E", 24, glow(CY, 1), "Medium"); text(c, (int(cc[0]), int(cc[1] + R + 70)), "27 pays · +1 244 $", 36, WHITE, "Light"); return IM.comp(plate, c[..., ::-1].copy())


def style_rain():
    c = canvas(); im = Image.fromarray(c); d = ImageDraw.Draw(im); rng = np.random.default_rng(9)
    for k in range(26):
        off = (k - 13) * 34 + rng.uniform(-10, 10); sp = rng.uniform(.6, 1.4); L = rng.integers(7, 16)
        for j in range(L):
            u = (rng.uniform(0, 1) + T * 0.28 * sp - j * 0.018) % 1.0; dd = 80 + u * 1250; cx, cy = ax(dd); x, y = cx + off * (1 + .6 * u), cy
            ch = rng.choice(list("0123456789$€%+")); al = (1 - j / L) ** 1.6
            if 0 < x < W and 0 < y < H: d.text((x, y), ch, font=F(26, "Medium"), fill=(int(255 * al) if j == 0 else int(80 * al), int(255 * al) if j == 0 else int(220 * al), int(255 * al)), anchor="mm")
    c[:] = np.array(im); cc = ax(1100); text(c, (int(np.clip(cc[0], 330, 750)), int(cc[1])), "+ $1 244", 120, WHITE, "Light"); return IM.comp(plate, c[..., ::-1].copy())


def style_icons():
    c = canvas(); cc = ax(650); R = 230; names = [("claude", (232, 140, 100)), ("shopify", (150, 200, 80)), ("ads", (80, 150, 255)), ("$", (120, 235, 140)), ("€", (110, 215, 255))]
    cv2.ellipse(c, (int(cc[0]), int(cc[1])), (R, int(R * .3)), IM.TILT, 0, 360, glow(CY, .5), 2, cv2.LINE_AA)
    ca, sa = math.cos(math.radians(IM.TILT)), math.sin(math.radians(IM.TILT))
    for i, (n, col) in enumerate(names):
        th = T * 0.9 + i * 2 * math.pi / len(names); x, y = R * math.cos(th), R * .3 * math.sin(th); px, py = cc[0] + x * ca - y * sa, cc[1] + x * sa + y * ca; sc = 1.0 if math.sin(th) > 0 else .72
        r = int(58 * sc); cv2.circle(c, (int(px), int(py)), r, glow(col, 1.0), 3, cv2.LINE_AA); cv2.circle(c, (int(px), int(py)), r - 10, glow(col, .25), -1, cv2.LINE_AA)
        if n == "claude":
            for k in range(4): an = k * math.pi / 4; cv2.line(c, (int(px - 24 * sc * math.cos(an)), int(py - 24 * sc * math.sin(an))), (int(px + 24 * sc * math.cos(an)), int(py + 24 * sc * math.sin(an))), col, 4, cv2.LINE_AA)
        else: text(c, (int(px), int(py)), {"shopify": "S", "ads": "Ads"}.get(n, n), int(46 * sc), col, "SemiBold")
    cv2.line(c, (int(ex), int(ey)), (int(cc[0]), int(cc[1])), glow(CY, .4), 1, cv2.LINE_AA)
    cd = ax(1050); text(c, (int(np.clip(cd[0], 330, 750)), int(cd[1])), "TON BUSINESS EN UN SEUL ENDROIT", 26, glow(CY, 1), "Medium"); return IM.comp(plate, c[..., ::-1].copy())


def style_minimal():
    c = canvas(); cd = ax(900); x, y = int(np.clip(cd[0], 330, 750)), int(cd[1])
    cv2.line(c, (int(ex), int(ey - 40)), (x, y + 95), glow(CY, .7), 1, cv2.LINE_AA); cv2.circle(c, (x, y + 95), 7, WHITE, -1, cv2.LINE_AA); cv2.circle(c, (int(ex), int(ey - 40)), 9, CY, 2, cv2.LINE_AA)
    cv2.line(c, (x - 270, y + 95), (x + 270, y + 95), glow(CY, .8), 2, cv2.LINE_AA)
    text(c, (x, y - 20), "$1 244", 190, WHITE, "ExtraLight"); text(c, (x - 250, y + 150), "VENTES · AUJOURD'HUI", 22, glow(CY, 1), "Medium", "lm"); text(c, (x + 250, y + 150), "+30 %", 30, GREEN, "SemiBold", "rm"); return IM.comp(plate, c[..., ::-1].copy())


STYLES = [("1. Anneaux HUD (Iron Man)", style_hud), ("2. Panneau verre sombre", lambda: style_glass(0.86, 1.6, 0.0)), ("3. Panneau verre transparent", lambda: style_glass(0.10, 2.6, 0.35)),
          ("4. Objets 3D fil de fer", style_wire3d), ("5. Globe des commandes", style_globe), ("6. Pluie de données", style_rain), ("7. Icônes en orbite", style_icons), ("8. Minimal : un chiffre", style_minimal)]
tiles = []
for name, fn in STYLES:
    im = Image.fromarray(fn()[..., ::-1]).resize((405, 720)); d = ImageDraw.Draw(im); d.rectangle([0, 0, 405, 40], fill=(0, 0, 0)); d.text((10, 20), name, font=F(22, "SemiBold"), fill=(255, 255, 255), anchor="lm"); tiles.append(im)
g = Image.new("RGB", (405 * 4, 720 * 2))
for i, im in enumerate(tiles): g.paste(im, ((i % 4) * 405, (i // 4) * 720))
g.save(out, quality=92); print("ok", out)
