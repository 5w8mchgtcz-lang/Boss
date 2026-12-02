#!/usr/bin/env python3
"""Scène « croquis de Lucas » : téléphone -> spirale de lumière -> overlay CLAUDE (écran incrusté, sans fond ni bords durs) -> ligne d'énergie qui entoure l'écran
-> pile de notifications qui montent -> montants (€) qui jaillissent avec des étincelles. Images fixes d'abord : python sketch_scene.py --orig clip.mp4 --plate plan_ia.mp4 --anchor anchor.npy --start 3.0 --t 5.0 --out img.jpg
"""
import argparse, math, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Medium"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
CY = (110, 215, 255); ICE = (210, 245, 255); WHITE = (255, 255, 255); ORANGE = (222, 128, 90)         # RGB
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x)); lerp = lambda a, b, t: a + (b - a) * t
eo = lambda x: 1 - (1 - clamp(x)) ** 3


# ------------------------------------------------------------------ contenu de l'overlay : conversation Claude (thème sombre) 540x675
def claude_content(t):
    w, h = 540, 675; im = Image.new("RGB", (w, h), (24, 24, 26)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w, 64], fill=(24, 24, 26))
    for k in range(4):                                                              # étoile Claude
        a = k * math.pi / 4; d.line([(40 - 14 * math.cos(a), 34 - 14 * math.sin(a)), (40 + 14 * math.cos(a), 34 + 14 * math.sin(a))], fill=ORANGE, width=3)
    d.text((70, 34), "Claude", font=F(24, "SemiBold"), fill=(240, 238, 232), anchor="lm"); d.text((w - 30, 34), "Nouvelle conversation", font=F(14), fill=(150, 150, 145), anchor="rm")
    d.line([(0, 64), (w, 64)], fill=(60, 60, 58), width=1)
    q = "Trouve-moi un produit gagnant pour ma boutique."; n = int(len(q) * clamp((t - 0.6) / 1.0))
    d.rounded_rectangle([110, 86, w - 26, 176], 22, fill=(52, 52, 50));
    k1 = 29; l1, l2 = q[:k1].rstrip(), q[k1:]; d.text((132, 110), q[:min(n, k1)].rstrip(), font=F(21, "Medium"), fill=(240, 238, 232), anchor="lm"); d.text((132, 148), l2[: max(0, n - k1)], font=F(21, "Medium"), fill=(240, 238, 232), anchor="lm")
    if t > 2.0:
        for k in range(4):
            a = k * math.pi / 4; d.line([(44 - 11 * math.cos(a), 220 - 11 * math.sin(a)), (44 + 11 * math.cos(a), 220 + 11 * math.sin(a))], fill=ORANGE, width=3)
        txt = "Je te recommande les semelles Cloud 4D :"; d.text((72, 220), txt[: int(len(txt) * clamp((t - 2.0) / 1.0))], font=F(20, "Medium"), fill=(240, 238, 232), anchor="lm")
    items = [("Confort mémoire de forme", 3.2), ("Marge estimée : 62 %", 3.7), ("Livraison offerte · retours 14 j", 4.2)]
    for i, (s, t0) in enumerate(items):
        a = clamp((t - t0) / 0.35)
        if a > 0:
            y = 268 + i * 66; d.rounded_rectangle([36, y, w - 36, y + 54], 16, fill=(44, 44, 42), outline=(90, 90, 86), width=1)
            d.ellipse([54, y + 19, 70, y + 35], fill=(int(120 * a + 30), int(215 * a + 30), int(140 * a + 30))); d.text((88, y + 27), s, font=F(19, "Medium"), fill=(int(240 * a), int(238 * a), int(232 * a)), anchor="lm")
    if t > 4.8: d.text((40, 490), "Je prépare ta fiche produit Shopify…", font=F(19), fill=(190, 188, 182))
    d.rounded_rectangle([26, h - 92, w - 26, h - 30], 28, fill=(40, 40, 38), outline=(84, 84, 80), width=1); d.text((56, h - 61), "Répondre à Claude…", font=F(19), fill=(150, 150, 145), anchor="lm")
    d.ellipse([w - 84, h - 82, w - 40, h - 40], fill=ORANGE)
    return np.array(im)[..., ::-1].copy()                                           # BGR


# ------------------------------------------------------------------ dessin de la lumière (canevas RGB)
def wavy(c, p0, p1, amp, freq, kind, col, th, alpha=1.0, phase=0.0):
    """ligne d'énergie le long d'une arête : 'loop' = boucles (croquis, côté gauche), 'zig' = zigzag (côté droit)."""
    p0, p1 = np.float32(p0), np.float32(p1); dd = p1 - p0; L = float(np.linalg.norm(dd)); tt = dd / L; nn = np.float32([-tt[1], tt[0]]); pts = []
    for i in range(int(L / 2)):
        u = i / (L / 2); ph = 2 * math.pi * freq * u + phase; env = math.sin(math.pi * clamp(u)) ** 0.35
        if kind == "loop": off = nn * amp * math.sin(ph) * env; al = tt * amp * 0.95 * (math.cos(ph) - 1) * env
        else: off = nn * amp * (2 / math.pi) * math.asin(math.sin(ph)) * env; al = np.float32([0, 0])
        pts.append(tuple((p0 + dd * u + off + al).astype(int)))
    cv2.polylines(c, [np.array(pts, np.int32)], False, tuple(int(v * alpha) for v in col), th, cv2.LINE_AA)


def helix(c, E, T, t, turns=4):
    d = np.float32(T) - np.float32(E); L = float(np.linalg.norm(d)); tt = d / L; nn = np.float32([-tt[1], tt[0]]); N = 420; prev = None
    for j in range(N + 1):
        s = j / N; r = lerp(92, 22, s ** 0.7); phi = 2 * math.pi * turns * s - t * 5.0
        p = np.float32(E) + d * s + nn * r * math.cos(phi) + tt * r * 0.55 * math.sin(phi); front = math.sin(phi) > 0
        if prev is not None:
            a = (0.95 if front else 0.42) * (0.55 + 0.45 * s) * clamp(s * 10); col = tuple(int(v * a) for v in (CY if front else (70, 150, 200)))
            cv2.line(c, tuple(prev.astype(int)), tuple(p.astype(int)), col, 8 if front else 4, cv2.LINE_AA)
        prev = p
    for k in range(5):                                                               # boucles concentriques sur l'écran du téléphone
        rr = 14 + k * 11; cv2.ellipse(c, (int(E[0]), int(E[1])), (rr * 2, rr), -20, 0, 360, tuple(int(v * (1 - k * .16)) for v in CY), 2, cv2.LINE_AA)


def sparkle(c, x, y, r, col, n=7, seed=0):
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi); r0, r1 = r * rng.uniform(.9, 1.2), r * rng.uniform(1.5, 2.1); cv2.line(c, (int(x + r0 * math.cos(a)), int(y + r0 * math.sin(a))), (int(x + r1 * math.cos(a)), int(y + r1 * math.sin(a))), col, 2, cv2.LINE_AA)


def sparkle_box(c, x, y, tw, th, col, n=12, seed=0):
    """étincelles COLLÉES au chiffre : petits traits qui rayonnent juste autour du texte."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-.15, .15); rx, ry = tw / 2 + 10, th / 2 + 8; px, py = x + rx * math.cos(a), y + ry * math.sin(a); L1 = rng.uniform(10, 18)
        cv2.line(c, (int(px), int(py)), (int(px + L1 * math.cos(a)), int(py + L1 * math.sin(a))), col, 2, cv2.LINE_AA)
    for i in range(4): cv2.circle(c, (int(x + rng.uniform(-tw / 2 - 14, tw / 2 + 14)), int(y + rng.uniform(-th / 2 - 12, th / 2 + 12))), 2, col, -1, cv2.LINE_AA)


def build(orig, ai, ex, ey, t, anim=1.0):
    base = orig.astype(np.float32)
    base = 255 * (base / 255.0) ** 2.2 * np.float32([1.12, 1.0, 0.86]) * 0.95                                           # étalonnage : image plus sombre et froide pour que la lumière ressorte
    if ai is not None:                                                               # un peu de lumière IA seulement autour du téléphone (reflets réalistes)
        m = np.zeros((H, W), np.float32); cv2.ellipse(m, (int(ex), int(ey)), (230, 170), -25, 0, 360, 1.0, -1); m = cv2.GaussianBlur(m, (0, 0), 55)[..., None] * 0.9
        base = base * (1 - m) + (255 * (ai.astype(np.float32) / 255.0) ** 1.3) * m
    # géométrie : panneau (4:5) incliné, au-dessus-droite du téléphone
    pw, ph = 500, 625; cx, cy = ex + 350, ey - 600; roll = math.radians(8)
    R = np.float32([[math.cos(roll), -math.sin(roll)], [math.sin(roll), math.cos(roll)]]); sq = 0.96
    quad = (np.float32([(-pw / 2 * sq, -ph / 2), (pw / 2 * sq, -ph / 2), (pw / 2, ph / 2), (-pw / 2, ph / 2)]) @ R.T + np.float32([cx, cy]))
    TL, TR, BR, BL = quad
    C = np.zeros((H, W, 3), np.uint8)
    helix(C, (ex, ey - 10), BL + np.float32([6, -2]), t);
    wavy(C, BL, TL, 15, 7, "loop", CY, 3, 0.95, t * 1.5); wavy(C, BR, TR, 13, 12, "zig", CY, 3, 0.95, -t * 2)
    # pile de notifications (au-dessus de l'écran) : cartes en verre qui s'estompent en montant
    im = Image.fromarray(C); d = ImageDraw.Draw(im, "RGBA"); upv = np.float32([TR - BR]) / np.linalg.norm(TR - BR); up = (TL - BL) / np.linalg.norm(TL - BL); ctop = (TL + TR) / 2
    notifs = [("Nouvelle commande · 14,90 €", 1.0), ("Nouvelle commande · 32,90 €", 0.72), ("Nouvelle commande · 14,90 €", 0.48), ("Nouvelle commande · 49,90 €", 0.28)]
    for k, (s, al) in enumerate(notifs):
        wd = 470 - k * 34; hh = 70 - k * 4; cc = ctop + up * (150 + k * 92) + np.float32([-8 * k, 0]); x0, y0 = cc[0] - wd / 2, cc[1] - hh / 2
        d.rounded_rectangle([x0, y0, x0 + wd, y0 + hh], 24, fill=(225, 240, 250, int(64 * al)))
        d.rounded_rectangle([x0 + 16, y0 + hh / 2 - 19, x0 + 54, y0 + hh / 2 + 19], 10, fill=(150, 191, 71, int(255 * al))); d.text((x0 + 35, y0 + hh / 2), "S", font=F(24, "ExtraBold"), fill=(255, 255, 255, int(255 * al)), anchor="mm")
        d.text((x0 + 72, y0 + hh / 2 - 12), "Shopify · maintenant", font=F(15 - k, "Medium"), fill=(210, 235, 245, int(230 * al)), anchor="lm"); d.text((x0 + 72, y0 + hh / 2 + 12), s, font=F(21 - k, "SemiBold"), fill=(255, 255, 255, int(255 * al)), anchor="lm")
    C = np.array(im)
    top = ctop + up * (150 + 3 * 92 + 70)
    for k in range(2): cv2.polylines(C, [np.int32([(top[0] + 280 + k * 0 - 22, top[1] + 90 + k * 34), (top[0] + 280, top[1] + 66 + k * 34), (top[0] + 280 + 22, top[1] + 90 + k * 34)])], False, CY, 4, cv2.LINE_AA)  # ↑↑
    wavy(C, TL + up * 120, TL + up * 560 + np.float32([-30, 0]), 10, 9, "loop", CY, 2, 0.8, t); wavy(C, TR + up * 120, TR + up * 560 + np.float32([30, 0]), 10, 10, "zig", CY, 2, 0.8, -t)
    # montants (€) qui jaillissent, avec étincelles
    im = Image.fromarray(C); d = ImageDraw.Draw(im)
    pops = [("+14,90 €", (cx - 340, cy - 250), 0), ("+32,90 €", (cx - 330, cy - 560), 1), ("+49,90 €", (cx - 350, cy + 90), 2), ("+116 €", (cx + 385, cy - 300), 3)]
    GRN = (110, 255, 150); boxes = []; PM = Image.new('L', (W, H), 0); pd = ImageDraw.Draw(PM)
    for s, (x, y), sd in pops: d.text((x, y), s, font=F(46, "SemiBold"), fill=GRN, anchor="mm"); pd.text((x, y), s, font=F(46, "SemiBold"), fill=255, anchor="mm", stroke_width=6); boxes.append((x, y, d.textlength(s, font=F(46, "SemiBold")), 46, sd))
    PMk = np.array(PM).astype(np.float32) / 255.0
    C = np.array(im)
    for x, y, tw, th, sd in boxes: sparkle_box(C, x, y, tw, th, GRN, 12, sd)
    # panneau : conversation Claude, thème sombre, clé de luminance -> seule l'interface apparaît (pas de fond ni de bords)
    cont = claude_content(t * anim + 5.0); lum = (cont.astype(np.float32) / 255) @ np.float32([0.114, 0.587, 0.299]); kk = np.clip((lum - 0.17) / 0.30, 0, 1); kk = kk * kk * (3 - 2 * kk)
    yv = np.linspace(0, 1, ph, dtype=np.float32)[:, None]; xv = np.arange(pw, dtype=np.float32)[None, :]
    feather = np.clip(np.minimum(xv, pw - 1 - xv) / 52.0, 0, 1) * np.clip(yv * ph / 52.0, 0, 1) * np.clip((1 - yv) / 0.28, 0, 1) ** 1.2                         # bords flous, fondu en bas : pas de bord
    scan = 0.86 + 0.14 * np.sin(np.arange(ph, dtype=np.float32)[:, None] * 1.1)
    pm = cv2.resize(kk.astype(np.float32), (pw, ph)) * feather; ui = cv2.resize(cont.astype(np.float32), (pw, ph)) * pm[..., None]
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (pw, 0), (pw, ph), (0, ph)]), quad.astype(np.float32))
    uw = cv2.warpPerspective(ui, M, (W, H), flags=cv2.INTER_LINEAR); kw = cv2.warpPerspective(pm.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
    Cf = C.astype(np.float32)[..., ::-1]                                              # RGB -> BGR
    hull_pts = np.vstack([quad, [(cx - 440, cy - 380), (cx + 400, cy - 470), (cx - 440, cy + 120), (ex + 20, ey - 80), (cx - 90, cy - 720), (cx + 330, cy - 700)]]).astype(np.float32)
    vm = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(vm, cv2.convexHull(hull_pts).astype(np.int32), 255); vm = cv2.GaussianBlur(vm.astype(np.float32) / 255.0, (0, 0), 70)      # voile sombre très diffus derrière toute la composition
    halo = np.clip(np.maximum(cv2.GaussianBlur(np.maximum(kw, Cf.max(axis=2) / 255.0 * 0.9), (0, 0), 22) * 1.2, vm * 0.72), 0, 0.82)
    fw = cv2.warpPerspective((feather * scan).astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)[..., None]
    halo = np.clip(np.maximum(halo, cv2.GaussianBlur(PMk, (0, 0), 9) * 1.4), 0, 0.85)                                                 # voile sombre local derrière les montants verts
    out = base * (1 - halo[..., None]); out = out * (1 - 0.18 * fw) + fw * np.float32([255, 215, 110]) * 0.10                                 # voile bleuté translucide (verre holographique)
    A = np.clip(kw * 0.97, 0, 1)[..., None]; out = out * (1 - A) + uw
    lineA = np.clip(Cf.max(axis=2) / 255.0 * 1.25, 0, 1)[..., None]
    out = out * (1 - lineA) + Cf * 1.0                                                                           # les lignes et textes sont posés « par-dessus » (visibles aussi sur fond clair)
    wm_ = np.clip((Cf.min(axis=2) - 90) / 100.0, 0, 1)[..., None]                                                  # texte / cartes blanches : pas de halo (restent nets)
    Cc = Cf * (1 - wm_)
    glow = cv2.GaussianBlur(Cc, (0, 0), 8) * 0.9 + cv2.GaussianBlur(Cc, (0, 0), 22) * 0.45                       # halo lumineux autour des lignes bleues
    out = out + glow
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--orig", required=True); ap.add_argument("--plate", default=None); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--t", type=float, nargs="+", default=[5.0]); ap.add_argument("--out", required=True); a = ap.parse_args()
    P = np.load(a.anchor).astype(np.float32) * 1.5; k = np.ones(9, np.float32) / 9; Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)
    co = cv2.VideoCapture(a.orig); cp = cv2.VideoCapture(a.plate) if a.plate else None; frames = []
    for t in a.t:
        co.set(cv2.CAP_PROP_POS_FRAMES, int(t * (co.get(cv2.CAP_PROP_FPS) or 30))); ok, fo = co.read(); fo = cv2.resize(fo, (W, H), interpolation=cv2.INTER_CUBIC)
        fa = None
        if cp is not None: cp.set(cv2.CAP_PROP_POS_FRAMES, int(t * (cp.get(cv2.CAP_PROP_FPS) or 30))); ok, fa = cp.read(); fa = cv2.resize(fa, (W, H), interpolation=cv2.INTER_CUBIC)
        idx = min(len(Ps) - 1, int((a.start + t) * 30)); ex, ey = float(np.clip(Ps[idx, 0], 120, W - 300)), float(np.clip(Ps[idx, 1] - 20, 900, H - 150))
        frames.append(build(fo, fa, ex, ey, t))
    if len(frames) == 1: cv2.imwrite(a.out, frames[0], [cv2.IMWRITE_JPEG_QUALITY, 94])
    else:
        g = np.concatenate([cv2.resize(f, (540, 960)) for f in frames], axis=1); cv2.imwrite(a.out, g, [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("ok", a.out)


if __name__ == "__main__": main()
