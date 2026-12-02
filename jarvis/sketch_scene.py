#!/usr/bin/env python3
"""Scène « croquis de Lucas » v3 : la lumière sort DU TÉLÉPHONE (vers le haut) en spirale -> deux écrans d'iPhone séparés (Claude, notifications) en hologramme :
fond d'écran et côtés de l'iPhone à 20 % d'opacité, interface à 100 % (on devine l'écran sans bord dur) -> montants verts avec étincelles collées. Pas de vagues.
Images fixes d'abord : python sketch_scene.py --orig clip.mp4 --anchor anchor.npy --start 3.0 --t 5.0 --out img.jpg
"""
import argparse, math
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Medium"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
CY = (110, 215, 255); GRN = (110, 255, 150); ORANGE = (222, 128, 90)          # RGB
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x)); lerp = lambda a, b, t: a + (b - a) * t
S = 2                                                                         # supersampling des écrans


# ------------------------------------------------------------------ écrans d'iPhone (appareil à 20 %, interface à 100 %)
def device_layer(w, h, wall_top, wall_bot):
    """côtés de l'iPhone (cadre), fond d'écran et Dynamic Island : TOUT à 20 % d'opacité."""
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); R = int(w * 0.16)
    grad = np.zeros((h, w, 3), np.uint8); v = np.linspace(0, 1, h)[:, None, None]; grad[:] = (np.array(wall_top) * (1 - v) + np.array(wall_bot) * v).astype(np.uint8)
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle([int(w * .035), int(w * .035), w - int(w * .035), h - int(w * .035)], R - int(w * .035), fill=51)       # fond d'écran : 20 %
    wp = Image.fromarray(grad).convert("RGBA"); wp.putalpha(m); im.alpha_composite(wp)
    d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], R, outline=(215, 222, 232, 51), width=int(w * .035))                                                     # côtés : 20 %
    d.rounded_rectangle([w / 2 - w * .17, w * .06, w / 2 + w * .17, w * .06 + w * .085], int(w * .045), fill=(0, 0, 0, 51))                                                    # île : 20 %
    return im


def ui_claude(w, h, t):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = w / 330.0
    for k in range(4):
        a = k * math.pi / 4; d.line([(44 * u - 11 * u * math.cos(a), 118 * u - 11 * u * math.sin(a)), (44 * u + 11 * u * math.cos(a), 118 * u + 11 * u * math.sin(a))], fill=ORANGE + (255,), width=int(2.4 * u))
    d.text((64 * u, 118 * u), "Claude", font=F(19 * u, "SemiBold"), fill=(255, 255, 255, 255), anchor="lm")
    q1, q2 = "Trouve-moi un produit", "gagnant pour ma boutique."; n = int(len(q1 + q2) * clamp((t - 0.6) / 1.0))
    d.rounded_rectangle([56 * u, 142 * u, 306 * u, 212 * u], 18 * u, fill=(255, 255, 255, 60))
    d.text((72 * u, 165 * u), q1[:n], font=F(15 * u), fill=(255, 255, 255, 255), anchor="lm"); d.text((72 * u, 192 * u), q2[: max(0, n - len(q1))], font=F(15 * u), fill=(255, 255, 255, 255), anchor="lm")
    if t > 2.0:
        for k in range(4):
            a = k * math.pi / 4; d.line([(44 * u - 8 * u * math.cos(a), 246 * u - 8 * u * math.sin(a)), (44 * u + 8 * u * math.cos(a), 246 * u + 8 * u * math.sin(a))], fill=ORANGE + (255,), width=int(2 * u))
        txt = "Je te recommande les semelles Cloud 4D :"; d.text((62 * u, 246 * u), txt[: int(len(txt) * clamp((t - 2.0) / 1.0))], font=F(13 * u), fill=(255, 255, 255, 255), anchor="lm")
    for i, (s, t0) in enumerate((("Confort mémoire de forme", 3.2), ("Marge estimée : 62 %", 3.7), ("Livraison offerte · retours 14 j", 4.2))):
        a = clamp((t - t0) / 0.35)
        if a > 0:
            y = 274 * u + i * 44 * u; d.rounded_rectangle([32 * u, y, 298 * u, y + 36 * u], 12 * u, fill=(255, 255, 255, int(50 * a))); d.ellipse([46 * u, y + 12 * u, 58 * u, y + 24 * u], fill=GRN + (int(255 * a),)); d.text((70 * u, y + 18 * u), s, font=F(13 * u), fill=(255, 255, 255, int(255 * a)), anchor="lm")
    d.rounded_rectangle([22 * u, h / u * u - 92 * u, 308 * u, h / u * u - 48 * u], 22 * u, fill=(255, 255, 255, 46)); d.text((44 * u, h - 70 * u), "Répondre à Claude…", font=F(13 * u), fill=(255, 255, 255, 190), anchor="lm")
    d.ellipse([268 * u, h - 86 * u, 298 * u, h - 56 * u], fill=ORANGE + (255,))
    return im


def ui_notifs(w, h, t):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = w / 330.0
    d.text((w / 2, 112 * u), "mardi 13 octobre", font=F(14 * u, "SemiBold"), fill=(255, 255, 255, 255), anchor="mm"); d.text((w / 2, 172 * u), "07:47", font=F(70 * u, "ExtraBold"), fill=(255, 255, 255, 255), anchor="mm")
    items = [("Nouvelle commande · 14,90 €", 0.0), ("Nouvelle commande · 32,90 €", 0.0), ("Nouvelle commande · 49,90 €", 0.0), ("Nouvelle commande · 14,90 €", 0.0), ("Nouvelle commande · 116,00 €", 0.0)]
    for i, (s, _) in enumerate(items):
        y = 236 * u + i * 66 * u; d.rounded_rectangle([14 * u, y, 316 * u, y + 58 * u], 18 * u, fill=(255, 255, 255, 62))
        d.rounded_rectangle([26 * u, y + 11 * u, 62 * u, y + 47 * u], 9 * u, fill=(150, 191, 71, 255)); d.text((44 * u, y + 29 * u), "S", font=F(21 * u, "ExtraBold"), fill=(255, 255, 255, 255), anchor="mm")
        d.text((72 * u, y + 17 * u), "Shopify · maintenant", font=F(11 * u), fill=(255, 255, 255, 230), anchor="lm"); d.text((72 * u, y + 39 * u), s, font=F(14 * u, "SemiBold"), fill=(255, 255, 255, 255), anchor="lm")
    return im


def make_screen(kind, t, pw, ph):
    w, h = pw * S, ph * S
    if kind == "claude": dev = device_layer(w, h, (60, 40, 70), (20, 20, 28)); ui = ui_claude(w, h, t)
    else: dev = device_layer(w, h, (70, 110, 235), (210, 140, 180)); ui = ui_notifs(w, h, t)
    dev.alpha_composite(ui); a = np.array(dev).astype(np.float32); al = a[..., 3:4] / 255.0
    return cv2.resize(np.concatenate([a[..., :3] * al, al], axis=2), (pw, ph), interpolation=cv2.INTER_AREA)         # RGB prémultiplié + alpha


# ------------------------------------------------------------------ lumière : spirale qui sort du téléphone, vers le haut
def helix(c, E, T, t, turns=4):
    E, T = np.float32(E), np.float32(T); d = T - E; L = float(np.linalg.norm(d)); tt = d / L; nn = np.float32([-tt[1], tt[0]]); N = 420; prev = None
    for j in range(N + 1):
        s = j / N; r = 10 + 54 * math.sin(math.pi * s) ** 0.9; phi = 2 * math.pi * turns * s - t * 5.0
        p = E + d * s + nn * r * math.cos(phi) + tt * r * 0.55 * abs(math.sin(phi)) * 0 + tt * r * 0.4 * math.sin(phi); front = math.sin(phi) > 0
        if prev is not None:
            a = (0.95 if front else 0.45) * clamp(s * 12); col = tuple(int(v * a) for v in (CY if front else (70, 150, 200)))
            cv2.line(c, tuple(prev.astype(int)), tuple(p.astype(int)), col, 7 if front else 4, cv2.LINE_AA)
        prev = p
    for k in range(4):                                                                                  # anneaux posés sur l'écran du téléphone, centrés sur la source
        rr = 12 + k * 10; cv2.ellipse(c, (int(E[0]), int(E[1])), (rr * 2, int(rr * 0.8)), -25, 0, 360, tuple(int(v * (1 - k * .17)) for v in CY), 2, cv2.LINE_AA)


def sparkle_box(c, x, y, tw, th, col, n=12, seed=0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-.15, .15); rx, ry = tw / 2 + 10, th / 2 + 8; px, py = x + rx * math.cos(a), y + ry * math.sin(a); L1 = rng.uniform(10, 18)
        cv2.line(c, (int(px), int(py)), (int(px + L1 * math.cos(a)), int(py + L1 * math.sin(a))), col, 2, cv2.LINE_AA)
    for i in range(4): cv2.circle(c, (int(x + rng.uniform(-tw / 2 - 14, tw / 2 + 14)), int(y + rng.uniform(-th / 2 - 12, th / 2 + 12))), 2, col, -1, cv2.LINE_AA)


def quad_of(cx, cy, pw, ph, roll):
    R = np.float32([[math.cos(roll), -math.sin(roll)], [math.sin(roll), math.cos(roll)]]); sq = 0.965
    return np.float32([(-pw / 2 * sq, -ph / 2), (pw / 2 * sq, -ph / 2), (pw / 2, ph / 2), (-pw / 2, ph / 2)]) @ R.T + np.float32([cx, cy])


def build(orig, ex, ey, t):
    base = 255 * (orig.astype(np.float32) / 255.0) ** 2.2 * np.float32([1.12, 1.0, 0.86]) * 0.95                       # étalonnage sombre et froid
    pw, ph = 300, 650
    cA, cB = (ex + 300, ey - 500), (ex + 640, ey - 780)                                                                # deux écrans SÉPARÉS
    qA, qB = quad_of(cA[0], cA[1], pw, ph, math.radians(8)), quad_of(cB[0], cB[1], pw, ph, math.radians(-5))
    C = np.zeros((H, W, 3), np.uint8); BLc = qA[3] + np.float32([8, -4])
    helix(C, (ex, ey - 30), BLc, t)
    # montants verts (étincelles collées)
    im = Image.fromarray(C); d = ImageDraw.Draw(im); PM = Image.new("L", (W, H), 0); pd = ImageDraw.Draw(PM)
    pops = [("+14,90 €", (cA[0] - 300, cA[1] - 190), 0), ("+32,90 €", (cA[0] - 270, cA[1] - 480), 1), ("+49,90 €", (cA[0] - 330, cA[1] + 80), 2), ("+116 €", (cB[0] - 70, cB[1] + 450), 3)]
    boxes = []
    for s, (x, y), sd in pops:
        d.text((x, y), s, font=F(46, "SemiBold"), fill=GRN, anchor="mm"); pd.text((x, y), s, font=F(46, "SemiBold"), fill=255, anchor="mm", stroke_width=6); boxes.append((x, y, d.textlength(s, font=F(46, "SemiBold")), 46, sd))
    C = np.array(im)
    for x, y, tw, th, sd in boxes: sparkle_box(C, x, y, tw, th, GRN, 12, sd)
    for k in range(2): cv2.polylines(C, [np.int32([(cB[0] - 22, cB[1] - 395 + 30 + k * 34), (cB[0], cB[1] - 395 + k * 34), (cB[0] + 22, cB[1] - 395 + 30 + k * 34)])], False, CY, 4, cv2.LINE_AA)   # ↑↑
    Cf = C.astype(np.float32)[..., ::-1]; PMk = np.array(PM).astype(np.float32) / 255.0
    # écrans : RGBA prémultiplié, mis en perspective
    out = base.copy(); hull_pts = np.vstack([qA, qB, [(ex, ey - 60), (cA[0] - 420, cA[1] - 520), (cA[0] - 420, cA[1] + 130)]]).astype(np.float32)
    vm = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(vm, cv2.convexHull(hull_pts).astype(np.int32), 255); vm = cv2.GaussianBlur(vm.astype(np.float32) / 255.0, (0, 0), 70)
    halo = np.clip(np.maximum(vm * 0.62, cv2.GaussianBlur(PMk, (0, 0), 9) * 1.4), 0, 0.85); out = out * (1 - halo[..., None])                                       # voile sombre diffus (lisibilité)
    for kind, quad in (("claude", qA), ("notifs", qB)):
        tex = make_screen(kind, t + 5.0, pw, ph); M = cv2.getPerspectiveTransform(np.float32([(0, 0), (pw, 0), (pw, ph), (0, ph)]), quad.astype(np.float32))
        wp = cv2.warpPerspective(tex, M, (W, H), flags=cv2.INTER_LINEAR); A = wp[..., 3:4]; out = out * (1 - A) + wp[..., :3][..., ::-1]                                    # RGB -> BGR
    lineA = np.clip(Cf.max(axis=2) / 255.0 * 1.25, 0, 1)[..., None]; out = out * (1 - lineA) + Cf
    Cc = Cf * (1 - np.clip((Cf.min(axis=2) - 90) / 100.0, 0, 1)[..., None]); out = out + cv2.GaussianBlur(Cc, (0, 0), 8) * 0.9 + cv2.GaussianBlur(Cc, (0, 0), 22) * 0.45
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--orig", required=True); ap.add_argument("--plate", default=None); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--t", type=float, nargs="+", default=[5.0]); ap.add_argument("--out", required=True); a = ap.parse_args()
    P = np.load(a.anchor).astype(np.float32) * 1.5; k = np.ones(9, np.float32) / 9; Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)
    co = cv2.VideoCapture(a.orig); frames = []
    for t in a.t:
        co.set(cv2.CAP_PROP_POS_FRAMES, int(t * (co.get(cv2.CAP_PROP_FPS) or 30))); ok, fo = co.read(); fo = cv2.resize(fo, (W, H), interpolation=cv2.INTER_CUBIC)
        idx = min(len(Ps) - 1, int((a.start + t) * 30)); ex, ey = float(np.clip(Ps[idx, 0], 120, W - 560)), float(np.clip(Ps[idx, 1] - 20, 1000, H - 150))
        frames.append(build(fo, ex, ey, t))
    if len(frames) == 1: cv2.imwrite(a.out, frames[0], [cv2.IMWRITE_JPEG_QUALITY, 94])
    else: cv2.imwrite(a.out, np.concatenate([cv2.resize(f, (540, 960)) for f in frames], axis=1), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("ok", a.out)


if __name__ == "__main__": main()
