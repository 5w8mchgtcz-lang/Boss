#!/usr/bin/env python3
"""Hologramme « Jarvis » qui sort d'un téléphone : panneaux de verre translucide (flou du décor derrière, liseré lumineux, coins HUD),
faisceau + particules, bloom multi-échelle, aberration chromatique, grain. Rendu 1080x1920 à 30 fps, image par image (numpy/OpenCV/PIL).
usage : python holo.py --plate plate.jpg|plate_holo.mp4 --out frames_dir [--scene shopify] [--dur 8] [--store Nosleepinhub] [--frames a,b]
"""
import argparse, math, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/"
def F(sz, w="ExtraBold"): return ImageFont.truetype(f"{FD}Inter-{w}.otf", int(sz))
CYAN, ICE, GREEN, ORANGE = (90, 210, 255), (200, 240, 255), (130, 220, 90), (255, 160, 90)
eo = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
ei = lambda x: min(1, max(0, x)) ** 2
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x))
lerp = lambda a, b, t: a + (b - a) * t

# ------------------------------------------------------------------ décor : le téléphone (position de l'écran dans le plan 1080x1920)
SCREEN_Q = np.float32([(310, 359), (802, 365), (872, 1215), (214, 1229)])     # coins de l'écran (valeurs calées sur la photo de Lucas)
EMIT = np.float32([540, 770])                                                   # centre de l'émission lumineuse (au-dessus de l'écran)

# ------------------------------------------------------------------ primitives de dessin (supersample x2)
S = 2
def new(w, h): return Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0))
def rr(d, box, r, **k): d.rounded_rectangle([int(v * S) for v in box], int(r * S), **k)
def tx(d, xy, s, font, fill, anchor="la"): d.text((xy[0] * S, xy[1] * S), s, font=font, fill=fill, anchor=anchor)
def glass_base(w, h, r=34, tint=(20, 70, 120)):
    """corps du verre (non lumineux) : sert de masque de flou + assombrissement. alpha = forme."""
    im = new(w, h); d = ImageDraw.Draw(im); rr(d, (0, 0, w, h), r, fill=tint + (255,)); return im
def glass_light(w, h, r=34):
    """liseré, reflets et coins HUD (lumineux)."""
    im = new(w, h); d = ImageDraw.Draw(im)
    g = Image.new("L", (w * S, h * S), 0); gd = ImageDraw.Draw(g)
    rr(gd, (0, 0, w, h), r, outline=255, width=int(3 * S))
    grad = np.linspace(1.0, 0.25, w * S, dtype=np.float32)[None, :] * np.linspace(1.0, 0.45, h * S, dtype=np.float32)[:, None]
    a = (np.array(g, np.float32) * grad).astype(np.uint8)
    rim = np.zeros((h * S, w * S, 4), np.uint8); rim[..., :3] = ICE; rim[..., 3] = a
    im = Image.alpha_composite(im, Image.fromarray(rim))
    d = ImageDraw.Draw(im)
    sheen = np.zeros((h * S, w * S, 4), np.uint8); yy = np.linspace(0, 1, h * S)[:, None]
    sheen[..., :3] = (200, 235, 255); sheen[..., 3] = (np.clip(1 - yy / 0.35, 0, 1) * 34).astype(np.uint8) * np.ones((1, w * S), np.uint8)
    m = Image.new("L", (w * S, h * S), 0); rr(ImageDraw.Draw(m), (3, 3, w - 3, h - 3), r - 2, fill=255)
    sh = Image.fromarray(sheen); sh.putalpha(Image.fromarray((np.array(sh)[..., 3].astype(np.float32) * np.array(m, np.float32) / 255).astype(np.uint8)))
    im = Image.alpha_composite(im, sh); d = ImageDraw.Draw(im)
    L = 34
    for (cx, cy, sx, sy) in ((12, 12, 1, 1), (w - 12, 12, -1, 1), (12, h - 12, 1, -1), (w - 12, h - 12, -1, -1)):     # coins HUD
        d.line([(cx * S, (cy + sy * L) * S), (cx * S, cy * S), ((cx + sx * L) * S, cy * S)], fill=ICE + (255,), width=int(4 * S), joint="curve")
    return im
def spark(vals, w, h, prog=1.0):
    """courbe lissée : retourne (ligne, remplissage) en RGBA à l'échelle S."""
    n = max(2, int(len(vals) * prog)); xs = np.linspace(0, w, len(vals)); pts = [(xs[i] * S, (h - vals[i] * h) * S) for i in range(n)]
    line = new(w, h); d = ImageDraw.Draw(line); d.line(pts, fill=CYAN + (255,), width=int(4 * S), joint="curve")
    fill = new(w, h); fd = ImageDraw.Draw(fill); fd.polygon(pts + [(pts[-1][0], h * S), (0, h * S)], fill=CYAN + (60,))
    return line, fill

# ------------------------------------------------------------------ contenu : tableau de bord Shopify (boutique)
SERIES = np.clip(np.cumsum(np.random.default_rng(4).normal(0.012, 0.07, 48)) * 0.5 + 0.30, 0.08, 0.95)
ARR = [2.6 + 0.62 * i for i in range(6)]                       # arrivées des commandes (cascade serrée)
AMT = [450, 450, 370, 450, 450, 520]
VAL = [329, 534, 736, 980, 1176, 1244, 1396]
def counter(t):
    v = VAL[0]
    for i, a in enumerate(ARR):
        if t >= a: v = lerp(VAL[i], VAL[i + 1], eo((t - a) / 0.55))
    return v
def bag(d, x, y, s, fill=GREEN):
    pts = [(x + .15 * s, y + .25 * s), (x + .85 * s, y + .25 * s), (x + .95 * s, y + .95 * s), (x + .05 * s, y + .95 * s)]
    d.polygon([(a * S, b * S) for a, b in pts], fill=fill + (255,))
    d.arc([(x + .3 * s) * S, (y + .02 * s) * S, (x + .7 * s) * S, (y + .6 * s) * S], 180, 360, fill=fill + (255,), width=int(.09 * s * S))
    tx(d, (x + .5 * s, y + .62 * s), "S", F(.5 * s), (8, 30, 20, 255), "mm")
def shopify_panel(t, store):
    w, h = 740, 640; im = new(w, h); d = ImageDraw.Draw(im)
    bag(d, 34, 30, 54); tx(d, (100, 42), store, F(34), ICE + (255,)); tx(d, (100, 82), "Tableau de bord · en direct", F(22, "Medium"), (150, 205, 235, 255))
    rr(d, (w - 150, 38, w - 34, 78), 20, outline=GREEN + (255,), width=int(2.5 * S)); d.ellipse([(w - 134) * S, 52 * S, (w - 118) * S, 66 * S], fill=GREEN + (255,))
    tx(d, (w - 104, 58), "LIVE", F(20), GREEN + (255,), "lm")
    tx(d, (34, 150), "Ventes aujourd'hui", F(24, "Medium"), (150, 205, 235, 255))
    tx(d, (34, 190), "$" + f"{int(round(counter(t))):,}", F(120), (255, 255, 255, 255))
    rr(d, (34, 330, 230, 372), 21, fill=GREEN + (50,), outline=GREEN + (255,), width=int(2 * S)); tx(d, (132, 351), "+30% vs semaine", F(20), GREEN + (255,), "mm")
    line, fill = spark(SERIES, 330, 190, clamp(0.35 + 0.65 * (counter(t) - 300) / 1000))
    im.alpha_composite(fill, (370 * S, 150 * S)); im.alpha_composite(line, (370 * S, 150 * S)); d = ImageDraw.Draw(im)
    for i, (k, v) in enumerate((("Commandes", f"{int(27 + 3.2 * sum(1 for a in ARR if t >= a))}"), ("Conversion", "3,4 %"), ("Panier moyen", "$46"))):
        x = 34 + i * 226; rr(d, (x, 410, x + 206, 500), 18, fill=(255, 255, 255, 22), outline=(200, 240, 255, 110), width=int(1.5 * S))
        tx(d, (x + 18, 424), k, F(19, "Medium"), (150, 205, 235, 255)); tx(d, (x + 18, 452), v, F(34), (255, 255, 255, 255))
    tx(d, (34, 530), "Dernières commandes", F(20, "Medium"), (150, 205, 235, 255))
    n = sum(1 for a in ARR if t >= a)
    for r in range(min(n, 2)):
        i = n - 1 - r; y = 562 + r * 40; a = clamp((t - ARR[i]) / 0.25)
        tx(d, (34, y), f"#10{40 + i}", F(21), (255, 255, 255, int(255 * a))); tx(d, (130, y), "2 articles", F(21, "Medium"), (190, 225, 245, int(255 * a)))
        tx(d, (w - 34, y), f"${AMT[i]}", F(21), GREEN + (int(255 * a),), "ra")
    return im
def notif_card(i, store):
    w, h = 520, 118; im = new(w, h); d = ImageDraw.Draw(im)
    bag(d, 22, 24, 56); tx(d, (96, 24), "Shopify", F(23), ICE + (255,)); tx(d, (w - 22, 28), "maintenant", F(17, "Medium"), (150, 205, 235, 255), "ra")
    tx(d, (96, 56), f"Nouvelle commande · ${AMT[i]}", F(23, "SemiBold"), (255, 255, 255, 255)); tx(d, (96, 86), f"2 articles · {store}", F(19, "Medium"), (170, 215, 240, 255))
    return im

# ------------------------------------------------------------------ scène « Claude » : on demande un produit
def star(d, cx, cy, r, fill, n=8, w=3):
    for k in range(n):
        a = k * math.pi / n
        d.line([((cx - r * math.cos(a)) * S, (cy - r * math.sin(a)) * S), ((cx + r * math.cos(a)) * S, (cy + r * math.sin(a)) * S)], fill=fill, width=int(w * S))
def typed(txt, t, t0, t1): return txt[: int(len(txt) * clamp((t - t0) / (t1 - t0)))]
PRODUITS = ["Lampe LED rechargeable", "Organiseur de câbles", "Masque de sommeil 3D", "Bouteille isotherme", "Support téléphone voiture", "Tapis de yoga antidérapant"]
MARGE = [62, 58, 71, 55, 66, 60]; TREND = [180, 95, 140, 70, 110, 85]
ORANGE_C = (232, 140, 100)
def claude_panel(t, store):
    w, h = 740, 640; im = new(w, h); d = ImageDraw.Draw(im)
    star(d, 52, 54, 22, ORANGE_C + (255,), 8, 4); tx(d, (92, 32), "Claude", F(32), ICE + (255,)); tx(d, (92, 72), "Assistant · e-commerce", F(20, "Medium"), (150, 205, 235, 255))
    d.ellipse([(w - 150) * S, 50 * S, (w - 134) * S, 66 * S], fill=GREEN + (255,)); tx(d, (w - 34, 58), "En ligne", F(20), GREEN + (255,), "rm")
    d.line([(34 * S, 112 * S), ((w - 34) * S, 112 * S)], fill=(255, 255, 255, 50), width=int(2 * S))
    u1, u2 = "Trouve-moi un produit gagnant", "pour lancer ma boutique."; full = u1 + u2; n = int(len(full) * clamp((t - 1.45) / 1.0)); a1, a2 = u1[:n], u2[: max(0, n - len(u1))]
    a = clamp((t - 1.35) / 0.2); rr(d, (150, 134, w - 34, 244), 26, fill=(70, 150, 230, int(70 * a)), outline=(130, 205, 255, int(170 * a)), width=int(2 * S))
    tx(d, (176, 156), a1 + ("|" if n < len(full) and int(t * 4) % 2 == 0 else ""), F(25, "SemiBold"), (255, 255, 255, int(255 * a))); tx(d, (176, 196), a2, F(25, "SemiBold"), (255, 255, 255, int(255 * a)))
    if 2.5 < t < 2.85:
        for k in range(3): d.ellipse([(96 + k * 26) * S, 276 * S, (110 + k * 26) * S, 290 * S], fill=ICE + (int(255 * (0.4 + 0.6 * abs(math.sin(t * 9 + k)))),))
    if t >= 2.7:
        star(d, 52, 282, 15, ORANGE_C + (255,), 8, 3); tx(d, (84, 264), typed("Voici 3 produits à fort potentiel :", t, 2.7, 3.3), F(24, "SemiBold"), (255, 255, 255, 255))
        for i, t0 in enumerate((3.4, 3.9, 4.4)):
            a = clamp((t - t0) / 0.25); y = 322 + i * 62
            if a <= 0: continue
            rr(d, (50, y, w - 34, y + 50), 16, fill=(255, 255, 255, int(24 * a)), outline=(200, 240, 255, int(110 * a)), width=int(1.5 * S))
            tx(d, (72, y + 25), str(i + 1), F(24), ORANGE_C + (int(255 * a),), "lm"); tx(d, (106, y + 25), PRODUITS[i], F(23, "SemiBold"), (255, 255, 255, int(255 * a)), "lm")
            rr(d, (w - 150, y + 9, w - 50, y + 41), 16, fill=GREEN + (int(55 * a),), outline=GREEN + (int(255 * a),), width=int(2 * S)); tx(d, (w - 100, y + 25), f"{MARGE[i]} %", F(20), GREEN + (int(255 * a),), "mm")
        if t >= 5.0: tx(d, (50, 524), typed("Je te prépare les fiches produit…", t, 5.0, 5.9), F(22, "Medium"), (170, 215, 240, 255))
    rr(d, (34, 566, w - 34, 620), 27, fill=(255, 255, 255, 20), outline=(200, 240, 255, 100), width=int(1.5 * S)); tx(d, (62, 593), "Écris ton message…", F(21, "Medium"), (150, 190, 215, 200), "lm")
    d.ellipse([(w - 92) * S, 574 * S, (w - 46) * S, 612 * S], fill=CYAN + (255,)); d.line([((w - 79) * S, 593 * S), ((w - 59) * S, 593 * S)], fill=(8, 30, 40, 255), width=int(4 * S)); d.line([((w - 68) * S, 584 * S), ((w - 59) * S, 593 * S), ((w - 68) * S, 602 * S)], fill=(8, 30, 40, 255), width=int(4 * S))
    return im
def claude_card(i, store):
    w, h = 520, 118; im = new(w, h); d = ImageDraw.Draw(im)
    rr(d, (22, 24, 78, 80), 16, fill=ORANGE_C + (60,), outline=ORANGE_C + (255,), width=int(2 * S)); star(d, 50, 52, 14, ORANGE_C + (255,), 8, 3)
    tx(d, (96, 22), f"Produit #{i + 1}", F(19, "Medium"), (150, 205, 235, 255)); tx(d, (w - 22, 26), "Claude", F(17, "Medium"), ORANGE_C + (255,), "ra")
    tx(d, (96, 50), PRODUITS[i % 6], F(24, "SemiBold"), (255, 255, 255, 255)); tx(d, (96, 86), f"Marge est. {MARGE[i % 6]} % · Tendance +{TREND[i % 6]} %", F(18, "Medium"), GREEN + (255,))
    return im

# ------------------------------------------------------------------ scène « Meta Ads » : on publie une campagne
BLUE_C = (80, 150, 255)
def fr(n): return f"{int(n):,}".replace(",", " ")
def meta_panel(t, store):
    w, h = 740, 640; im = new(w, h); d = ImageDraw.Draw(im)
    rr(d, (34, 28, 88, 82), 16, fill=BLUE_C + (255,)); tx(d, (61, 55), "Ads", F(22), (255, 255, 255, 255), "mm")
    tx(d, (104, 30), "Gestionnaire de publicités", F(28), ICE + (255,)); tx(d, (104, 68), f"Campagne · {store}", F(20, "Medium"), (150, 205, 235, 255))
    if t < 2.0: lab, col = "Brouillon", (170, 185, 200)
    elif t < 2.6: lab, col = "En révision", (255, 190, 90)
    else: lab, col = "Active", GREEN
    rr(d, (w - 190, 36, w - 34, 78), 21, fill=col + (50,), outline=col + (255,), width=int(2.5 * S)); d.ellipse([(w - 176) * S, 51 * S, (w - 160) * S, 65 * S], fill=col + (255,)); tx(d, (w - 148, 57), lab, F(20), col + (255,), "lm")
    for i, (hue, t0) in enumerate((((255, 120, 90), 1.2), ((120, 210, 255), 1.5), ((170, 130, 255), 1.8))):
        a = clamp((t - t0) / 0.25); x = 34 + i * 226; y = 118 + (1 - eo(a)) * 14
        if a <= 0: continue
        rr(d, (x, y, x + 206, y + 132), 18, fill=hue + (int(70 * a),), outline=hue + (int(230 * a),), width=int(2 * S))
        d.polygon([((x + 88) * S, (y + 40) * S), ((x + 88) * S, (y + 80) * S), ((x + 124) * S, (y + 60) * S)], fill=(255, 255, 255, int(235 * a)))
        tx(d, (x + 14, y + 104), f"Créative {i + 1}", F(19, "SemiBold"), (255, 255, 255, int(255 * a)), "lm")
        if t > t0 + 0.7: d.ellipse([(x + 168) * S, (y + 10) * S, (x + 196) * S, (y + 38) * S], fill=GREEN + (255,)); d.line([((x + 175) * S, (y + 24) * S), ((x + 181) * S, (y + 30) * S), ((x + 190) * S, (y + 17) * S)], fill=(8, 30, 20, 255), width=int(3 * S))
    for i, txt in enumerate(("Objectif : Ventes", "France · 18-45 ans", "20 € / jour")):
        a = clamp((t - 1.7 - i * 0.12) / 0.25)
        if a > 0: rr(d, (34 + i * 226, 276, 34 + i * 226 + 206, 316), 20, fill=(255, 255, 255, int(22 * a)), outline=(200, 240, 255, int(110 * a)), width=int(1.5 * S)); tx(d, (34 + i * 226 + 103, 296), txt, F(19, "SemiBold"), (255, 255, 255, int(255 * a)), "mm")
    if t < 2.7:
        a = clamp((t - 1.6) / 0.3); pr = clamp((t - 1.95) / 0.5); press = 1 - 0.05 * math.sin(clamp((t - 1.9) / 0.2) * math.pi)
        bx0, by0, bx1, by1 = 34, 560, w - 34, 618
        rr(d, (bx0 + (1 - press) * 300, by0, bx1 - (1 - press) * 300, by1), 29, fill=BLUE_C + (int(255 * a),)); tx(d, (w / 2, 589), "Publier la campagne" if t < 1.95 else "Envoi…", F(25), (255, 255, 255, int(255 * a)), "mm")
    else:
        rr(d, (34, 560, w - 34, 618), 29, fill=GREEN + (60,), outline=GREEN + (255,), width=int(2.5 * S)); tx(d, (w / 2, 589), "Campagne publiée  ✓", F(25), GREEN + (255,), "mm")
        for i, (k, v, fmt) in enumerate((("Portée", 48920, fr), ("Clics", 1240, fr), ("ROAS", 3.2, lambda x: f"{x:.1f}x".replace(".", ",")))):
            p = eo((t - 2.8) / 4.5); x = 34 + i * 226; rr(d, (x, 346, x + 206, 440), 18, fill=(255, 255, 255, 22), outline=(200, 240, 255, 110), width=int(1.5 * S))
            tx(d, (x + 18, 360), k, F(19, "Medium"), (150, 205, 235, 255)); tx(d, (x + 18, 390), fmt(v * p if i < 2 else 1.0 + (v - 1.0) * p), F(36), (255, 255, 255, 255))
        line, fill = spark(SERIES, 672, 90, clamp(0.2 + 0.8 * eo((t - 2.8) / 4.5))); im.alpha_composite(fill, (34 * S, 456 * S)); im.alpha_composite(line, (34 * S, 456 * S))
    return im
META_CARDS = [("Publicité approuvée", "Campagne active · Nosleepinhub"), ("Nouvelle vente · 38,90 €", "Meta Ads · Nosleepinhub"), ("Nouvelle vente · 38,90 €", "Meta Ads · Nosleepinhub"),
              ("Nouvelle vente · 54,90 €", "Meta Ads · Nosleepinhub"), ("Nouvelle vente · 38,90 €", "Meta Ads · Nosleepinhub"), ("Budget utilisé à 80 %", "Meta Ads · Nosleepinhub")]
def meta_card(i, store):
    w, h = 520, 118; im = new(w, h); d = ImageDraw.Draw(im)
    rr(d, (22, 24, 78, 80), 16, fill=BLUE_C + (255,)); tx(d, (50, 52), "Ads", F(19), (255, 255, 255, 255), "mm")
    tx(d, (96, 22), "Meta Ads", F(19, "Medium"), (150, 205, 235, 255)); tx(d, (w - 22, 26), "maintenant", F(17, "Medium"), (150, 205, 235, 255), "ra")
    tx(d, (96, 50), META_CARDS[i % 6][0], F(24, "SemiBold"), (255, 255, 255, 255)); tx(d, (96, 86), META_CARDS[i % 6][1], F(18, "Medium"), (170, 215, 240, 255))
    return im
SCENES = {"shopify": (None, None), "claude": (claude_panel, claude_card), "meta": (meta_panel, meta_card)}

# ------------------------------------------------------------------ géométrie des panneaux (image -> quad en perspective)
def quad(cx, cy, w, h, yaw=0.0, roll=0.0, sc=1.0):
    k = 1 + 0.10 * yaw; hl, hr = h / 2 * sc * (1 / k if yaw > 0 else 1 * (1 - yaw * 0.1)), h / 2 * sc * (k if yaw > 0 else 1)
    if yaw <= 0: hl, hr = h / 2 * sc * (1 - 0.10 * yaw), h / 2 * sc
    pts = np.float32([(-w / 2 * sc, -hl), (w / 2 * sc, -hr), (w / 2 * sc, hr), (-w / 2 * sc, hl)])
    c, s = math.cos(roll), math.sin(roll); R = np.float32([[c, -s], [s, c]]); return pts @ R.T + np.float32([cx, cy])
def warp(img_rgba, w, h, q, out=(W, H)):
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (img_rgba.shape[1], 0), (img_rgba.shape[1], img_rgba.shape[0]), (0, img_rgba.shape[0])]), q.astype(np.float32))
    return cv2.warpPerspective(img_rgba, M, out, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
def pil2np(im): return np.array(im).astype(np.float32) / 255.0

# ------------------------------------------------------------------ rendu de scène
class Scene:
    def __init__(self, plate, store, dur, look='A', scene='shopify'):
        self.scene = scene
        self.look = look; self.emit = EMIT.copy(); self.bs = 1.0; self.pdest = np.float32([540, 500]); self.cdest = np.float32([540, 1170]); self.psc = 1.0; self.csc = 1.0
        self.vstart = 0.0; self.grade = False; self.anchor = None; self.glass = 0.86; self.gain = 1.6; self.scan = 0.0
        self.store, self.dur = store, dur; self.rng = np.random.default_rng(11)
        self.plate_vid = None; self.plate_img = None
        if plate.lower().endswith((".mp4", ".mov")): self.plate_vid = cv2.VideoCapture(plate); self.plate_n = int(self.plate_vid.get(cv2.CAP_PROP_FRAME_COUNT)); self.plate_fps = self.plate_vid.get(cv2.CAP_PROP_FPS) or 24
        else:
            im = cv2.imread(plate).astype(np.float32); self.plate_img = cv2.resize(im, (W, H), interpolation=cv2.INTER_CUBIC)
        self.cache = {}
        # particules : (x0, y0 sur l'écran, vitesse, dérive, taille, phase, début)
        n = 420; self.P = np.stack([self.rng.uniform(270, 800, n), self.rng.uniform(560, 1050, n), self.rng.uniform(120, 420, n), self.rng.uniform(-40, 40, n),
                                    self.rng.uniform(1.0, 3.4, n), self.rng.uniform(0, 6.28, n), self.rng.uniform(0.7, 7.5, n)], 1)
        # rayons du faisceau (bruit 1D)
        self.rays = cv2.GaussianBlur(self.rng.random((1, 512)).astype(np.float32), (0, 0), 3)[0]
    def base(self, t):
        if self.plate_vid is not None:
            self.plate_vid.set(cv2.CAP_PROP_POS_FRAMES, min(self.plate_n - 1, int((self.vstart + t) * self.plate_fps))); ok, f = self.plate_vid.read()
            f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
            b = cv2.GaussianBlur(f, (0, 0), 2.0); f = np.clip(f + 0.9 * (f - b), 0, 255)
            if self.grade:
                f = 255 * (f / 255.0) ** 1.55 * np.float32([1.12, 1.0, 0.86]) * 0.95                  # étalonnage : plus sombre, plus froid, pour que la lumière ressorte
            return f
        f = self.plate_img.copy()
        # photo d'origine : écran blanc éteint -> écran sombre qui s'allume en bleu
        m = np.zeros((H, W), np.float32); cv2.fillConvexPoly(m, SCREEN_Q.astype(np.int32), 1.0); m = cv2.GaussianBlur(cv2.erode(m, np.ones((9, 9), np.uint8)), (0, 0), 5)
        glow = 0.55 + 0.45 * eo(t / 1.2)
        scr = np.zeros((H, W, 3), np.float32); yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        r = np.sqrt(((xx - 540) / 330) ** 2 + ((yy - 790) / 520) ** 2); scr[:] = (np.float32((255, 170, 40)) * np.clip(1.2 - r, 0, 1)[..., None] ** 1.3) * glow * (0.75 + 0.25 * math.sin(t * 3)) + 10
        f = f * (1 - m[..., None]) + scr * m[..., None]
        f = f * 0.62 * np.float32([1.10, 1.0, 0.86])                           # ambiance plus sombre et froide pour que la lumière ressorte
        return f
    def beam(self, t, L):
        a = clamp((t - 0.8) / 0.5) * (1 - 0.35 * clamp((t - 6.6) / 1.4))
        if a <= 0: return
        ex, ey = float(self.emit[0]), float(self.emit[1]); bs = self.bs
        cone = np.zeros((H, W), np.float32); top = int(lerp(ey + 400 * bs, max(40, ey - 1250 * bs), eo((t - 0.8) / 1.2)))
        poly = np.int32([[ex - 210 * bs, ey + 50 * bs], [ex + 210 * bs, ey + 50 * bs], [ex + 500 * bs, top], [ex - 500 * bs, top]]); cv2.fillConvexPoly(cone, poly, 1.0)
        yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]; fall = np.clip(1 - (ey + 30 * bs - yy * H) / (780 * bs), 0, 1) ** 1.4 * (yy * H < ey + 60 * bs)
        xs = (np.arange(W, dtype=np.float32) / W * 3 + t * 0.35) % 1.0
        rays = np.interp(xs * 511, np.arange(512), self.rays)[None, :]
        cone = cv2.GaussianBlur(cone, (0, 0), 40 * max(bs, 0.5)) * fall * (0.35 + 0.9 * rays)
        L += cone[..., None] * np.float32([255, 190, 70]) * 0.55 * a                  # BGR : cyan
        ring = np.zeros((H, W), np.float32)
        for k in range(3):
            u = ((t - 0.8) * 0.9 + k / 3) % 1.0
            if t > 0.8: cv2.ellipse(ring, (int(ex), int(ey + 30 * bs)), (int((60 + 420 * u) * bs), int((30 + 190 * u) * bs)), 0, 0, 360, 1.0, 3, cv2.LINE_AA)
        L += cv2.GaussianBlur(ring, (0, 0), 2)[..., None] * np.float32([255, 220, 120]) * 0.16 * a
    def particles(self, t, L):
        for x0, y0, v, dr, sz, ph, st in self.P:
            if t < st: continue
            x0 = self.emit[0] + (x0 - 540) * self.bs; y0 = self.emit[1] + (y0 - 800) * self.bs; v = v * max(self.bs, 0.6)
            age = t - st; y = y0 - v * age * (0.6 + 0.4 * math.sin(ph)); x = x0 + dr * age + 14 * math.sin(age * 2 + ph)
            if y < 20 or y > H or x < 0 or x > W: continue
            a = clamp(age / 0.3) * clamp((y - 20) / 300) * (0.55 + 0.45 * math.sin(t * 9 + ph)) * clamp(1 - (t - 6.5) / 1.5 if t > 6.5 else 1)
            cv2.circle(L, (int(x), int(y)), max(1, int(sz)), (a * 255, a * 230, a * 115), -1, cv2.LINE_AA)
    def panel_layers(self, t):
        """retourne la liste de (corps RGBA flou/teinte, lumière RGBA) déjà en perspective sur l'image."""
        out = []
        def add(base_im, light_im, q, alpha, flick=0.0):
            B = warp(pil2np(base_im), 0, 0, q); Lm = warp(pil2np(light_im), 0, 0, q)
            if flick: alpha *= 0.55 + 0.45 * (1 if self.rng.random() > flick else 0.2)
            out.append((B, Lm, alpha))
        # panneau principal
        u = (t - 1.35) / 1.0
        if u > 0:
            sw, sh = 860, 740; body = glass_base(sw, sh); lig = glass_light(sw, sh); content = (SCENES[self.scene][0] or shopify_panel)(t, self.store).resize((sw * S, sh * S), Image.LANCZOS)
            e = eo(u); cx, cy = lerp(self.emit[0], self.pdest[0], e), lerp(self.emit[1], self.pdest[1], e) + 8 * math.sin(t * 1.3)
            sc = lerp(0.18, self.psc, e); q = quad(cx, cy, sw, sh, yaw=-0.25, sc=sc)
            L = Image.alpha_composite(lig, content); add(body, L, q, clamp(u * 2), flick=0.35 if u < 0.7 else 0.0)
            # balayage lumineux de l'apparition (haut -> bas)
        # cartes de notification : cascade serrée qui sort du téléphone
        for i, a in enumerate(ARR):
            u = (t - a) / 0.42
            if u <= 0: continue
            n_after = sum(1 for b in ARR[i + 1:] if t >= b)
            e = eo(u); slot = n_after + (1 - eo((t - ARR[i + 1]) / 0.35) if i + 1 < len(ARR) and t >= ARR[i + 1] else 0)
            slot = sum(eo((t - b) / 0.35) for b in ARR[i + 1:])
            cx, cy = lerp(self.emit[0], self.cdest[0], e), lerp(self.emit[1] + 80, self.cdest[1] - slot * 152 * self.csc, e)
            fade = clamp(1.45 - slot * 0.5)
            if fade <= 0.02: continue
            cw_, ch_ = 600, 136; body = glass_base(cw_, ch_, 30); lig = Image.alpha_composite(glass_light(cw_, ch_, 30), (SCENES[self.scene][1] or notif_card)(i, self.store).resize((cw_ * S, ch_ * S), Image.LANCZOS)); q = quad(cx, cy, cw_, ch_, yaw=0.2, sc=lerp(0.3, self.csc, e))
            add(body, lig, q, clamp(u * 2.5) * fade)
        return out
    def frame(self, t):
        f = self.base(t); small = cv2.resize(f, (W // 6, H // 6), interpolation=cv2.INTER_AREA); blur = cv2.resize(cv2.GaussianBlur(small, (0, 0), 3.2), (W, H), interpolation=cv2.INTER_CUBIC)
        L = np.zeros((H, W, 3), np.float32)
        if self.look == 'A': self.beam(t, L); self.particles(t, L)
        for B, Lm, alpha in self.panel_layers(t):
            m = B[..., 3:4] * alpha
            f = f * (1 - self.glass * m) + (blur * 0.22 + np.float32([44, 24, 8])) * self.glass * m          # verre : décor flouté + teinte froide, assez transparent
            la = Lm[..., 3:4]; L += Lm[..., 2::-1] * 255.0 * la * alpha * self.gain * (1.0 if not self.scan else (1 - self.scan + self.scan * (0.5 + 0.5 * np.sin(np.arange(H, dtype=np.float32)[:, None, None] * 0.9 - t * 18))) * (0.92 + 0.08 * math.sin(t * 40)))                 # lumière (RGB -> BGR)
        Lq = cv2.resize(L, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
        bloom = cv2.resize(cv2.GaussianBlur(Lq, (0, 0), 3), (W, H)) * 0.8 + cv2.resize(cv2.GaussianBlur(Lq, (0, 0), 11), (W, H)) * 0.9 + cv2.resize(cv2.GaussianBlur(Lq, (0, 0), 30), (W, H)) * 0.8
        ca = 2; Lc = L.copy(); Lc[..., 0] = np.roll(L[..., 0], ca, 1); Lc[..., 2] = np.roll(L[..., 2], -ca, 1)            # aberration chromatique
        add = Lc + bloom
        out = 255.0 - (255.0 - np.clip(f, 0, 255)) * (255.0 - np.clip(add, 0, 255)) / 255.0                 # écran (screen)
        v = np.hypot((np.mgrid[0:H, 0:W][1] - W / 2) / (W * .75), (np.mgrid[0:H, 0:W][0] - H / 2) / (H * .75)); out *= (1 - 0.35 * np.clip(v, 0, 1) ** 2)[..., None]
        out += self.rng.normal(0, 2.2, (H, W, 1)).astype(np.float32)                                         # grain
        return np.clip(out, 0, 255).astype(np.uint8)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plate", required=True); ap.add_argument("--out", required=True); ap.add_argument("--dur", type=float, default=8.0)
    ap.add_argument("--store", default="Nosleepinhub"); ap.add_argument("--frames", default=""); ap.add_argument("--look", default="A")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); sc = Scene(a.plate, a.store, a.dur, a.look)
    fr = [int(x) for x in a.frames.split(",")] if a.frames else range(int(a.dur * FPS))
    for i in fr: cv2.imwrite(os.path.join(a.out, f"h_{i:04d}.jpg"), sc.frame(i / FPS), [cv2.IMWRITE_JPEG_QUALITY, 94])
    print("done", len(list(fr)))

if __name__ == "__main__": main()
