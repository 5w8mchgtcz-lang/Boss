#!/usr/bin/env python3
"""Scène « croquis de Lucas » v3 : la lumière sort DU TÉLÉPHONE (vers le haut) en spirale -> deux écrans d'iPhone séparés (Claude, notifications) en hologramme :
fond d'écran et côtés de l'iPhone à 20 % d'opacité, interface à 100 % (on devine l'écran sans bord dur) -> montants verts avec étincelles collées. Pas de vagues.
Images fixes d'abord : python sketch_scene.py --orig clip.mp4 --anchor anchor.npy --start 3.0 --t 5.0 --out img.jpg
"""
import argparse, math, os
SCREEN_YAW = float(os.environ.get('YAW', '-30'))                                                                      # l'écran se tourne vers Lucas (à droite de l'image) : yaw négatif = le côté droit s'éloigne
SCREEN_PITCH = float(os.environ.get('PITCH', '8'))                                                                  # léger penché vers le bas (Lucas est plus bas)
RELIGHT = float(os.environ.get('RELIGHT', '1.0'))                                                                   # intensité de la lumière bleue qui éclaire la pièce (0 = désactivée)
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
    d = ImageDraw.Draw(im); d.rounded_rectangle([0, 0, w - 1, h - 1], R, outline=(170, 230, 255, 51), width=int(w * .035))                                                     # côtés : 20 %
    d.rounded_rectangle([w / 2 - w * .17, w * .06, w / 2 + w * .17, w * .06 + w * .085], int(w * .045), fill=(0, 0, 0, 51))                                                    # île : 20 %
    return im


def ui_claude(w, h, t):
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = w / 330.0
    for k in range(4):
        a = k * math.pi / 4; d.line([(44 * u - 11 * u * math.cos(a), 118 * u - 11 * u * math.sin(a)), (44 * u + 11 * u * math.cos(a), 118 * u + 11 * u * math.sin(a))], fill=ORANGE + (255,), width=int(2.4 * u))
    d.text((64 * u, 118 * u), "Claude", font=F(19 * u, "SemiBold"), fill=(215, 235, 255, 255), anchor="lm")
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
    if kind == "claude": dev = device_layer(w, h, (30, 70, 120), (14, 24, 48)); ui = ui_claude(w, h, t)
    else: dev = device_layer(w, h, (70, 110, 235), (210, 140, 180)); ui = ui_notifs(w, h, t)
    dev.alpha_composite(ui); a = np.array(dev).astype(np.float32); al = a[..., 3:4] / 255.0
    return cv2.resize(np.concatenate([a[..., :3] * al, al], axis=2), (pw, ph), interpolation=cv2.INTER_AREA)         # RGB prémultiplié + alpha


# ------------------------------------------------------------------ lumière : projection depuis le téléphone (pas de spirale), étoiles en croix
def cross_star(c, x, y, r, col, th=2):
    """étoile en croix à 4 branches (✦) : branches fines et longues + petit cœur lumineux."""
    pts = [(x, y - r), (x + r * .16, y - r * .16), (x + r, y), (x + r * .16, y + r * .16), (x, y + r), (x - r * .16, y + r * .16), (x - r, y), (x - r * .16, y - r * .16)]
    cv2.fillPoly(c, [np.int32(pts)], col, cv2.LINE_AA); cv2.circle(c, (int(x), int(y)), max(1, int(r * .16)), (255, 255, 255), -1, cv2.LINE_AA)


def sparkle_box(c, x, y, tw, th, col, n=10, seed=0):
    """étincelles collées au chiffre : petits traits + étoiles en croix."""
    rng = np.random.default_rng(seed)
    for i in range(n):
        a = 2 * math.pi * i / n + rng.uniform(-.15, .15); rx, ry = tw / 2 + 10, th / 2 + 8; px, py = x + rx * math.cos(a), y + ry * math.sin(a); L1 = rng.uniform(8, 14)
        cv2.line(c, (int(px), int(py)), (int(px + L1 * math.cos(a)), int(py + L1 * math.sin(a))), col, 2, cv2.LINE_AA)
    for r, (dx, dy) in zip((15, 11, 9, 13, 8), ((-tw / 2 - 18, -th / 2 - 4), (tw / 2 + 20, -th / 2 - 8), (tw / 2 + 8, th / 2 + 12), (-tw / 2 + 24, th / 2 + 18), (tw / 4, -th / 2 - 22))): cross_star(c, x + dx, y + dy, r, col)


def quad_of(cx, cy, pw, ph, roll, sc=1.0, sq=1.0):
    R = np.float32([[math.cos(roll), -math.sin(roll)], [math.sin(roll), math.cos(roll)]])                                # sq = 1 : rectangle PARFAITEMENT de face (pas de trapèze)
    return np.float32([(-pw / 2 * sq * sc, -ph / 2 * sc), (pw / 2 * sq * sc, -ph / 2 * sc), (pw / 2 * sc, ph / 2 * sc), (-pw / 2 * sc, ph / 2 * sc)]) @ R.T + np.float32([cx, cy])


def eo(x): return 1 - (1 - clamp(x)) ** 3

def shopify_icon(d, x, y, s):
    """icône Shopify : carré arrondi clair + sac vert (poignée, pli sombre, S blanc)."""
    d.rounded_rectangle([x, y, x + s, y + s], s * .24, fill=(244, 247, 238, 255))
    bx, by, bw = x + s * .17, y + s * .13, s * .66
    body = [(bx + bw * .14, by + bw * .30), (bx + bw * .86, by + bw * .30), (bx + bw * .94, by + bw * .98), (bx + bw * .06, by + bw * .98)]
    d.polygon(body, fill=(149, 191, 71, 255)); d.polygon([(bx + bw * .62, by + bw * .30), (bx + bw * .86, by + bw * .30), (bx + bw * .94, by + bw * .98), (bx + bw * .74, by + bw * .98)], fill=(112, 156, 52, 255))
    d.arc([bx + bw * .30, by + bw * .02, bx + bw * .70, by + bw * .62], 180, 360, fill=(94, 142, 62, 255), width=max(2, int(bw * .09)))
    d.text((bx + bw * .46, by + bw * .66), "S", font=F(bw * .50, "ExtraBold"), fill=(255, 255, 255, 255), anchor="mm")


def card_texture(i, wd, hh):
    """carte de notification Shopify (format iPhone) en verre bleu : texture RGB prémultiplié + alpha."""
    w, h = wd * S, hh * S; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = S
    d.rounded_rectangle([0, 0, w - 1, h - 1], 22 * u, fill=(0, 0, 0, 5))
    for r in range(int(h * .5)):
        d.line([(10 * u, 2 + r), (w - 10 * u, 2 + r)], fill=(255, 255, 255, int(16 * (1 - r / (h * .5)) ** 1.6)))                       # reflet du haut
    d.rounded_rectangle([0, 0, w - 1, h - 1], 22 * u, outline=(225, 232, 245, 120), width=int(1.5 * u))
    shopify_icon(d, 14 * u, 16 * u, 46 * u)
    d.text((72 * u, 16 * u), f"Commande #{2161 + i}", font=F(17 * u, "Bold"), fill=(255, 255, 255, 255), anchor="lm"); d.text((w - 18 * u, 16 * u), "maintenant", font=F(12 * u), fill=(200, 205, 215, 230), anchor="rm")
    amt = [40.89, 77.88, 43.95, 40.89, 116.00, 32.90, 49.90, 14.90, 40.89][i % 9]; d.text((72 * u, 39 * u), f"€{amt:.2f}".replace(".", ",") + ", 1 article de Online Store", font=F(14 * u, "SemiBold"), fill=(255, 255, 255, 255), anchor="lm")
    d.text((72 * u, 60 * u), "• Cocoon & Cie", font=F(13 * u), fill=(205, 210, 220, 235), anchor="lm")
    a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255.0
    return cv2.resize(np.concatenate([a[..., :3] * al, al], axis=2), (wd, hh), interpolation=cv2.INTER_AREA)


def card_geom(cx, cy, wd, hh, ax=32.0, ay=-16.0, T=15.0, f=760.0, z0=0.0):
    """dalle de verre en 3D : 4 coins de la face avant et de la face arrière (épaisseur T), tournées puis projetées en perspective."""
    a, b = math.radians(ax), math.radians(ay); out = []
    for Z in (0.0, T):
        pts = []
        for X, Y in ((-wd / 2, -hh / 2), (wd / 2, -hh / 2), (wd / 2, hh / 2), (-wd / 2, hh / 2)):
            y1, z1 = Y * math.cos(a) - Z * math.sin(a), Y * math.sin(a) + Z * math.cos(a); x2, z2 = X * math.cos(b) + z1 * math.sin(b), -X * math.sin(b) + z1 * math.cos(b); k = f / (f + z2 + z0)
            pts.append((cx + x2 * k, cy + y1 * k))
        out.append(np.float32(pts))
    return out[0], out[1]


def card_quad(cx, cy, wd, hh, ax=-30.0, ay=14.0, f=950.0):
    """4 coins d'une carte tournée en 3D (haut qui s'éloigne, léger pivot) puis projetée."""
    a, b = math.radians(ax), math.radians(ay); pts = []
    for X, Y in ((-wd / 2, -hh / 2), (wd / 2, -hh / 2), (wd / 2, hh / 2), (-wd / 2, hh / 2)):
        y1, z1 = Y * math.cos(a), Y * math.sin(a); x2, z2 = X * math.cos(b) + z1 * math.sin(b), -X * math.sin(b) + z1 * math.cos(b); k = f / (f + z2); pts.append((cx + x2 * k, cy + y1 * k))
    return np.float32(pts)



def build(orig, ex, ey, t):
    sm_ = lambda x: clamp(x) * clamp(x) * (3 - 2 * clamp(x))
    graded = 255 * (orig.astype(np.float32) / 255.0) ** 2.2 * np.float32([1.12, 1.0, 0.86]) * 0.95                      # étalonnage sombre et froid
    gk = sm_((t - 1.6) / 1.6); base = orig.astype(np.float32) * (1 - gk) + graded * gk                                  # 0 -> 1,6 s : image d'origine intacte ; l'étalonnage arrive ensuite en fondu
    rg = sm_((t - 1.6) / 0.9)                                                                                          # la lueur sur le téléphone s'allume à 1,6 s
    pw, ph = 330, 715; E = np.float32([ex, ey - 20])
    u_ = clamp((t - 2.2) / 1.2); sc_scr = 1.0; e = 1.0; el = sm_(u_ * 1.6); elb = sm_((t - 1.9) / 0.7)                  # PROJECTION : l'écran apparaît EN PLACE (ni sortie du téléphone, ni croissance) ; le faisceau s'allume AVANT
    cA = np.float32([ex + 170, ey - 640])
    def plane_pt(X, Y, ax_=SCREEN_PITCH, ay_=SCREEN_YAW, f_=900.0):                                                      # point (X, Y) DANS LE PLAN DE L'ÉCRAN (origine = centre de l'écran), même rotation et même perspective que l'écran
        a_, b_ = math.radians(ax_), math.radians(ay_); y1_, z1_ = Y * math.cos(a_), Y * math.sin(a_); x2_, z2_ = X * math.cos(b_) + z1_ * math.sin(b_), -X * math.sin(b_) + z1_ * math.cos(b_); k_ = f_ / (f_ + z2_)
        return (cA[0] + x2_ * k_, cA[1] + y1_ * k_)
    r0 = 0.0; roll_ = r0 * min(1.0, e * 2.0)
    Bf = cA + np.float32([-math.sin(r0) * ph / 2, math.cos(r0) * ph / 2]); Bp = E + (Bf - E) * e                         # le BAS de l'écran reste attaché au téléphone (point d'émission) et monte avec la taille
    cc = Bp - np.float32([-math.sin(roll_) * ph * sc_scr / 2, math.cos(roll_) * ph * sc_scr / 2])
    turn = sm_((u_ - 0.15) / 0.85); yaw_ = SCREEN_YAW * (1.0 + 0.55 * (1.0 - turn)); pit_ = SCREEN_PITCH * (1.0 + 0.55 * (1.0 - turn))                                  # l'écran se TOURNE vers Lucas pendant qu'il grossit
    qA, _ = card_geom(cc[0], cc[1], pw * sc_scr, ph * sc_scr, ax=pit_, ay=yaw_, T=0.0, f=900.0)
    C = np.zeros((H, W, 3), np.uint8)
    # projection : source lumineuse sur l'écran du téléphone + cône très doux jusqu'au bas de l'hologramme
    cone = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(cone, np.int32([E + [-55, 25], E + [55, -5], qA[2], qA[3]]), 255); cone = cv2.GaussianBlur(cone.astype(np.float32) / 255.0, (0, 0), 18)
    yy = np.arange(H, dtype=np.float32)[:, None]; k = np.clip((E[1] + 40 - yy) / max(1.0, E[1] - qA[3][1] + 40), 0, 1); cone = cone * (1.0 - 0.45 * k) * elb
    glow = np.zeros((H, W), np.float32); cv2.ellipse(glow, (int(E[0]), int(E[1])), (95, 52), -25, 0, 360, 1.0, -1); glow = cv2.GaussianBlur(glow, (0, 0), 26) * rg * (0.55 + 0.45 * elb)
    Cf0 = (cone[..., None] * np.float32([255, 215, 110]) * 0.55 + glow[..., None] * np.float32([255, 225, 140]) * 0.75)                                          # BGR
    # montants verts (étincelles + étoiles en croix)
    GRN_ = GRN; im = Image.fromarray(C); d = ImageDraw.Draw(im); PM = Image.new("L", (W, H), 0); pd = ImageDraw.Draw(PM)
    pops = []                                                                                                            # les montants verts sont SUPPRIMÉS (ça faisait irréaliste)
    boxes = []; pa = clamp((t - 2.0) / 0.5)
    for s_, (x, y), sd in pops:
        if pa > 0: d.text((x, y), s_, font=F(46, "SemiBold"), fill=tuple(int(v * pa) for v in GRN_), anchor="mm"); pd.text((x, y), s_, font=F(46, "SemiBold"), fill=int(255 * pa), anchor="mm", stroke_width=6); boxes.append((x, y, d.textlength(s_, font=F(46, "SemiBold")), 46, sd))
    C = np.array(im)
    for x, y, tw, th, sd in boxes: sparkle_box(C, x, y, tw, th, tuple(int(v * pa) for v in GRN_), 10, sd)
    PMk = np.array(PM).astype(np.float32) / 255.0
    # notifications : pile SERRÉE de cartes de verre en 3D (perspective, épaisseur, ombre) qui défile vers le haut, façon iPhone (format Shopify réel)
    qF, _ = card_geom(cA[0], cA[1], pw, ph, ax=SCREEN_PITCH, ay=SCREEN_YAW, T=0.0, f=900.0); topc = (qF[0] + qF[1]) / 2; cards3d = []                              # les cartes partent du haut de l'écran FINAL (indépendant de la croissance)
    spacing, v = 84.0, 236.0; dt = spacing / v                                                                         # espacement serré (cartes de 78 px, 6 px d'écart)
    for kcard in range(18):
        t0 = 3.4 + dt * kcard; age = t - t0
        if age < 0: continue
        yl = -ph / 2 - 55 - age * v; yc = plane_pt(0.0, yl)[1]; fade = clamp(age / 0.2) * clamp((yc + 40) / 260.0)                # les cartes montent DANS LE PLAN de l'écran
        if fade <= 0.03: continue
        cards3d.append((kcard, yl, yc, fade))
    nA = np.zeros((H, W, 1), np.float32); nC = np.zeros((H, W, 3), np.float32); wd, hh = 470, 78
    for kcard, yl, yc, fade in sorted(cards3d, key=lambda c: c[2]):                                                           # du plus lointain (haut) au plus proche
        tex = card_texture(kcard, wd, hh)                                                                                 # carte NORMALE, orientée comme l'écran (tournée vers Lucas), sans épaisseur
        q = np.float32([plane_pt(-wd / 2, yl - hh / 2), plane_pt(wd / 2, yl - hh / 2), plane_pt(wd / 2, yl + hh / 2), plane_pt(-wd / 2, yl + hh / 2)])
        M3 = cv2.getPerspectiveTransform(np.float32([(0, 0), (wd, 0), (wd, hh), (0, hh)]), q); wp3 = cv2.warpPerspective(tex, M3, (W, H), flags=cv2.INTER_LINEAR)
        wa = wp3[..., 3:4] * fade; nC = nC * (1 - wa) + wp3[..., :3][..., ::-1] * fade; nA = nA * (1 - wa) + wa
    for kk in range(2): cv2.polylines(C, [np.int32([(topc[0] + 250 - 20, topc[1] - 330 + 30 + kk * 32), (topc[0] + 250, topc[1] - 330 + kk * 32), (topc[0] + 250 + 20, topc[1] - 330 + 30 + kk * 32)])], False, tuple(int(v * clamp((t - 4.0) / 0.6)) for v in CY), 4, cv2.LINE_AA)
    if 0 < u_ < 1: cv2.polylines(C, [qA.astype(np.int32)], True, tuple(int(v * 0.6 * (1 - u_) ** 2.2) for v in (120, 225, 255)), 2, cv2.LINE_AA)
    Cf = np.maximum(C.astype(np.float32)[..., ::-1], 0)
    # voile sombre diffus derrière l'ensemble (lisibilité), puis écran d'iPhone (fond/côtés 20 %, interface 100 %)
    far = np.float32([(cA[0] - 440, cA[1] - 500), (cA[0] - 440, cA[1] + 200), (topc[0] - 250, topc[1] - 520), (topc[0] + 250, topc[1] - 520)]); far = E + (far - E) * sc_scr             # le voile grandit EXACTEMENT avec la taille de l'écran (exponentiel)
    hull_pts = np.vstack([qA, [(ex - 20, ey - 60)], far]).astype(np.float32)
    vm = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(vm, cv2.convexHull(hull_pts).astype(np.int32), 255); vm = cv2.GaussianBlur(vm.astype(np.float32) / 255.0, (0, 0), 70) * el * clamp(sc_scr * 1.6)
    halo = np.clip(np.maximum(vm * 0.5, np.maximum(cv2.GaussianBlur(PMk, (0, 0), 9) * 1.4, cv2.GaussianBlur(nA[..., 0], (0, 0), 14) * 0.30)), 0, 0.85)
    if RELIGHT > 0:                                                                                                  # LUMIÈRE BLEUE DE L'HOLOGRAMME : elle éclaire la main, le visage, le mur et la fenêtre
        yy_, xx_ = np.mgrid[0:H, 0:W].astype(np.float32)
        def rad(cx_, cy_, rx_, ry_): return np.exp(-(((xx_ - cx_) / rx_) ** 2 + ((yy_ - cy_) / ry_) ** 2))
        ra = el; Lf = 1.15 * rg * rad(E[0], E[1], 250, 190) + 0.85 * ra * rad(cc[0], cc[1], 430, 560) + 0.55 * ra * rad(cc[0] + 170, cc[1] + 330, 950, 900)
        Lf = Lf * (0.93 + 0.07 * math.sin(t * 23.0)) * RELIGHT; Lf3 = Lf[..., None]
        base = np.clip(base * (1 + Lf3 * np.float32([1.5, 0.95, 0.20])) + Lf3 * np.float32([70, 44, 10]), 0, 255)   # BGR : le bleu éclaire, le rouge s'éteint
    out = base * (1 - halo[..., None])
    tex = make_screen("claude", max(0.0, t - 2.6), pw, ph); ramp = np.clip((1 - np.linspace(0, 1, ph)) / 0.26, 0, 1)[:, None, None] ** 1.1                           # bas de l'écran fondu dans le téléphone
    scan = (0.84 + 0.16 * np.sin(np.arange(ph, dtype=np.float32) * 1.7 - t * 14))[:, None, None]; flick = 0.94 + 0.06 * math.sin(t * 37)                     # lignes de balayage + léger scintillement
    tex = tex * ramp * scan * flick; bootf = 1.0 - 0.5 * (1 - u_) * float(np.random.default_rng(int(t * 30) + 31).random() > 0.5)                                  # scintillement pendant l'allumage
    tex = tex * sm_(u_ * 3.0) * bootf; tex[..., :3] *= np.float32([0.78, 0.93, 1.0])
    yv_ = np.linspace(0, 1, ph, dtype=np.float32); front_ = 1.0 - u_ ** 0.8                                              # front de projection qui MONTE depuis le bas (comme un projecteur qui balaie)
    vis_ = np.clip((yv_ - front_) / 0.04, 0, 1); bar_ = np.exp(-((yv_ - front_) / 0.012) ** 2) * (1.0 if 0 < u_ < 1 else 0.0)
    tex = tex * vis_[:, None, None]; tex[..., :3] += bar_[:, None, None] * np.float32([150, 235, 255]); tex[..., 3:4] = np.maximum(tex[..., 3:4], bar_[:, None, None])       # barre lumineuse sur le front
    gr2 = np.random.default_rng(int(t * 30) + 53)
    if 0 < u_ < 0.85 and gr2.random() < 0.3:                                                                          # brefs décalages horizontaux pendant l'allumage
        for _ in range(2): gy_ = int(gr2.uniform(0, ph - 40)); gh_ = int(gr2.uniform(10, 40)); tex[gy_:gy_ + gh_] = np.roll(tex[gy_:gy_ + gh_], int(gr2.choice([-1, 1]) * gr2.uniform(8, 22)), axis=1)                                  # hologramme bleu
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (pw, 0), (pw, ph), (0, ph)]), qA.astype(np.float32)); wp = cv2.warpPerspective(tex, M, (W, H), flags=cv2.INTER_LINEAR)
    for k_, (sk_, ak_) in enumerate(((0.955, 0.34), (0.91, 0.20), (0.865, 0.11))):                                     # couches de PROFONDEUR derrière l'écran (volume holographique, l'écran reste de face)
        qk, _ = card_geom(cc[0], cc[1], pw * sc_scr, ph * sc_scr, ax=pit_, ay=yaw_, T=0.0, f=900.0, z0=70.0 * (k_ + 1))
        Mk = cv2.getPerspectiveTransform(np.float32([(0, 0), (pw, 0), (pw, ph), (0, ph)]), qk.astype(np.float32)); ga = cv2.warpPerspective(np.ascontiguousarray(tex[..., 3]), Mk, (W, H), flags=cv2.INTER_LINEAR)
        out = out + ga[..., None] * np.float32([255, 215, 110]) * ak_ * 0.55
    out = out * (1 - wp[..., 3:4]) + wp[..., :3][..., ::-1]
    out = out * (1 - nA) + nC                                                                                                                                  # cartes de notification
    out = out + Cf0                                                                                                                                            # lumière de projection (additive)
    lineA = np.clip(Cf.max(axis=2) / 255.0 * 1.25, 0, 1)[..., None]; out = out * (1 - lineA) + Cf
    Cc = Cf * (1 - np.clip((Cf.min(axis=2) - 90) / 100.0, 0, 1)[..., None]); out = out + cv2.GaussianBlur(Cc, (0, 0), 8) * 0.9 + cv2.GaussianBlur(Cc, (0, 0), 22) * 0.45
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--orig", required=True); ap.add_argument("--plate", default=None); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--t", type=float, nargs="+", default=[5.0]); ap.add_argument("--out", required=True); ap.add_argument("--video", action="store_true", help="écrit une suite d'images dans le dossier --out"); ap.add_argument("--range", default="0,300"); a = ap.parse_args()
    P = np.load(a.anchor).astype(np.float32) * 1.5; k = np.ones(9, np.float32) / 9; Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)
    co = cv2.VideoCapture(a.orig); frames = []
    if a.video:
        import os; os.makedirs(a.out, exist_ok=True); f0, f1 = [int(v) for v in a.range.split(',')]
        for i in range(f0, f1):
            t = i / 30.0; co.set(cv2.CAP_PROP_POS_FRAMES, i); ok, fo = co.read(); fo = cv2.resize(fo, (W, H), interpolation=cv2.INTER_CUBIC); idx = min(len(Ps) - 1, int((a.start + t) * 30))
            ex, ey = float(np.clip(Ps[idx, 0], 120, W - 560)), float(np.clip(Ps[idx, 1] - 20, 1000, H - 150)); cv2.imwrite(os.path.join(a.out, f'k_{i:04d}.jpg'), build(fo, ex, ey, t), [cv2.IMWRITE_JPEG_QUALITY, 94])
        print('done'); return
    for t in a.t:
        co.set(cv2.CAP_PROP_POS_FRAMES, int(t * (co.get(cv2.CAP_PROP_FPS) or 30))); ok, fo = co.read(); fo = cv2.resize(fo, (W, H), interpolation=cv2.INTER_CUBIC)
        idx = min(len(Ps) - 1, int((a.start + t) * 30)); ex, ey = float(np.clip(Ps[idx, 0], 120, W - 560)), float(np.clip(Ps[idx, 1] - 20, 1000, H - 150))
        frames.append(build(fo, ex, ey, t))
    if len(frames) == 1: cv2.imwrite(a.out, frames[0], [cv2.IMWRITE_JPEG_QUALITY, 94])
    else: cv2.imwrite(a.out, np.concatenate([cv2.resize(f, (540, 960)) for f in frames], axis=1), [cv2.IMWRITE_JPEG_QUALITY, 92])
    print("ok", a.out)


if __name__ == "__main__": main()
