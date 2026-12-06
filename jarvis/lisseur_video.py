#!/usr/bin/env python3
"""Vidéo « lisseur » (Nosleepin) : la vidéo selfie de Lucas + projections futuristes déclenchées par ses gestes.

  6 gestes (suivi des mains mediapipe, hands.json) :
    1. il montre du doigt                     -> carte produit « lisseur boucleur »
    2. doigt levé à droite de l'écran         -> prompt Claude (génère un site qui raconte une histoire)
    3. effet « capture d'écran »              -> sous-titres 3D blancs lumineux qui tournent derrière sa tête + flash blanc + vignette
    4. main levée à gauche                    -> foule de clients avec portefeuilles / billets
    5. main levée à droite                    -> prompt à copier-coller (histoire -> émotions -> logique), « Fais-le avec [..] » style dior.com
    6. effet « capture d'écran » identique
    7. il relève le doigt                     -> pubs TikTok / Instagram virales (compteurs cohérents) qui lévitent en orbite au-dessus de sa tête
    8. fin                                    -> « Commente VISTA et je t'envoie le guide en MP » en sous-titre lumineux

usage : python lisseur_video.py --test 4.8,8.8,...   (images de contrôle)      python lisseur_video.py --out video.mp4
"""
import argparse, json, math, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from scipy.ndimage import gaussian_filter1d

SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"
N2, FD, LG, IMG = SP + "/n2", SP + "/fonts/", SP + "/logos/", SP + "/n2/img/"
W, H, FPS = 1080, 1920, 30
INTER = "/usr/share/fonts/opentype/inter/Inter-"


def RJ(sz, w="SemiBold"): return ImageFont.truetype(f"{FD}Rajdhani-{w}.ttf", int(sz))
def IN(sz, w="Regular"): return ImageFont.truetype(f"{INTER}{w}.otf", int(sz))


def clip01(x): return float(np.clip(x, 0.0, 1.0))
def ease_out(x): x = clip01(x); return 1 - (1 - x) ** 3
def ease_io(x): x = clip01(x); return x * x * (3 - 2 * x)
def back_out(x): x = clip01(x); c1 = 1.70158; c3 = c1 + 1; return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def life(t, t0, t1, fin=0.35, fout=0.30): return clip01((t - t0) / fin) * clip01((t1 - t) / fout)


# ------------------------------------------------------------------------------------------------ calendrier (secondes)
T_LISS = (4.20, 7.45)
T_CLAUDE = (8.00, 12.90)       # le prompt reste à l'écran jusqu'au flash : c'est LUI qu'on capture
T_RING1 = 11.00; FLASH1 = T_RING1 + 1.10        # effet CAPTURE : 1,1 s, flash à la fin
T_CROWD = (13.00, 16.70)
T_PROMPT = (17.00, 23.10)
T_RING2 = 21.20; FLASH2 = T_RING2 + 1.10
T_SOCIAL = (23.20, 29.30)
T_VIRAL = 29.55
T_FINAL = 31.90

# ------------------------------------------------------------------------------------------------ mains
HANDS = json.load(open(N2 + "/hands.json")); NF = len(HANDS)
_tx = np.full(NF, np.nan); _ty = np.full(NF, np.nan); _vis = np.zeros(NF)
for _i, _hs in enumerate(HANDS):
    _b = None
    for _h in _hs:
        _p = _h["pts"][8]
        if _b is None or _p[1] < _b[1]: _b = _p
    if _b is not None: _tx[_i], _ty[_i], _vis[_i] = _b[0] * W, _b[1] * H, 1.0
_ok = ~np.isnan(_tx)
TX = gaussian_filter1d(np.interp(np.arange(NF), np.where(_ok)[0], _tx[_ok]), 2.0)
TY = gaussian_filter1d(np.interp(np.arange(NF), np.where(_ok)[0], _ty[_ok]), 2.0)
VIS = gaussian_filter1d(_vis, 4.0)


def tip(t): i = int(np.clip(round(t * FPS), 0, NF - 1)); return np.float32([TX[i], TY[i]]), float(VIS[i])


# ------------------------------------------------------------------------------------------------ géométrie / composition
def quad3(cx, cy, w, h, yaw=0.0, roll=0.0, f=1400.0, zc=0.0):
    cy_, sy_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); cr, sr = math.cos(math.radians(roll)), math.sin(math.radians(roll)); pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x, y = sx * w / 2, sy * h / 2; x, y = x * cr - y * sr, x * sr + y * cr; z = x * sy_; x = x * cy_
        k = f / (f - (z + zc)); pts.append((cx + x * k, cy + y * k))
    return np.float32(pts)


def pm(img):
    """PIL RGBA -> float32 BGR prémultiplié (0..255) + alpha (0..1) : (h, w, 4)."""
    a = np.asarray(img.convert("RGBA"), np.float32); al = a[..., 3:4] / 255.0
    return np.concatenate([a[..., 2::-1] * al, al], axis=2).astype(np.float32)


def put_tex(canvas, tex, q, alpha=1.0, glow=0.0, gcol=(255, 242, 225)):
    """tex float32 (h,w,4) prémultiplié, warpée dans le quad q, composée sur canvas (float BGR)."""
    if alpha <= 0.004: return
    th, tw = tex.shape[:2]; pad = 70 if glow > 0 else 4
    x0, y0 = int(max(0, q[:, 0].min() - pad)), int(max(0, q[:, 1].min() - pad)); x1, y1 = int(min(W, q[:, 0].max() + pad)), int(min(H, q[:, 1].max() + pad))
    if x1 <= x0 or y1 <= y0: return
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (tw, 0), (tw, th), (0, th)]), (q - np.float32([x0, y0])).astype(np.float32))
    wp = cv2.warpPerspective(tex, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR); a = wp[..., 3:4] * alpha
    roi = canvas[y0:y1, x0:x1]
    if glow > 0: roi += (cv2.GaussianBlur(wp[..., 3], (0, 0), 16) * glow * alpha)[..., None] * np.float32(gcol)
    canvas[y0:y1, x0:x1] = roi * (1 - a) + wp[..., :3] * alpha


def over_axis(canvas, tex, x, y, alpha=1.0):
    """colle (non warpée) une texture prémultipliée au coin (x, y)."""
    th, tw = tex.shape[:2]; xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + tw), min(H, y + th)
    if xb <= xa or yb <= ya or alpha <= 0.003: return
    s = tex[ya - y:yb - y, xa - x:xb - x]; a = s[..., 3:4] * alpha
    canvas[ya:yb, xa:xb] = canvas[ya:yb, xa:xb] * (1 - a) + s[..., :3] * alpha


def add_glow_blob(canvas, cx, cy, r, amp, col=(255, 245, 235)):
    x0, y0, x1, y1 = int(max(0, cx - 3 * r)), int(max(0, cy - 3 * r)), int(min(W, cx + 3 * r)), int(min(H, cy + 3 * r))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); g = np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r)) * amp
    canvas[y0:y1, x0:x1] += g[..., None] * np.float32(col)


# ------------------------------------------------------------------------------------------------ projection « divine » (cône de lumière)
def beam(out, tp, q, cone_a, aura_a, t):
    """cône blanc lisse qui part du bout du doigt tp et enveloppe la carte q ; halo blanc autour de la carte."""
    if cone_a + aura_a <= 0.01: return
    qc = q.mean(axis=0); qe = qc + (q - qc) * np.float32([1.0 + 60.0 / max(1.0, np.ptp(q[:, 0])), 1.0 + 60.0 / max(1.0, np.ptp(q[:, 1]))])
    pts = np.float32([tp] + list(qe))
    x0, y0 = int(max(0, pts[:, 0].min() - 120)), int(max(0, pts[:, 1].min() - 120)); x1, y1 = int(min(W, pts[:, 0].max() + 120)), int(min(H, pts[:, 1].max() + 120))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); o = np.float32([x0, y0])
    br = 1.0 + 0.06 * math.sin(t * 2.6)
    L = np.zeros(yy.shape, np.float32)
    if cone_a > 0.01:
        cone = np.zeros(yy.shape, np.float32); cv2.fillConvexPoly(cone, np.int32(cv2.convexHull(pts) - o), 1.0, cv2.LINE_AA); cone = cv2.GaussianBlur(cone, (0, 0), 14)
        d = np.clip(np.hypot(xx - tp[0], yy - tp[1]) / max(1.0, np.hypot(*(qc - tp))), 0, 1.3)
        lon = 0.55 * np.exp(-d * 3.5) + 0.38 + 0.4 * np.clip(d - 0.7, 0, 1) / 0.3
        acc = cone * np.minimum(lon, 1.0); L += (acc * 0.85 + cv2.GaussianBlur(acc, (0, 0), 36) * 0.5) * cone_a
        d2 = (xx - tp[0]) ** 2 + (yy - tp[1]) ** 2; L += (np.exp(-d2 / (2 * 11.0 ** 2)) * 1.1 + np.exp(-d2 / (2 * 40.0 ** 2)) * 0.5) * cone_a
        rr = np.random.default_rng(3); dust = np.zeros(yy.shape, np.float32)
        for _ in range(26):
            ph = (t * 0.55 + rr.random()) % 1.0; tt = q[3] + (q[2] - q[3]) * rr.random()
            cv2.circle(dust, (int(tp[0] + (tt[0] - tp[0]) * ph + rr.uniform(-8, 8) - x0), int(tp[1] + (tt[1] - tp[1]) * ph - y0)), int(rr.integers(1, 3)), float(math.sin(math.pi * ph) ** 0.6), -1, cv2.LINE_AA)
        L += (dust + 1.4 * cv2.GaussianBlur(dust, (0, 0), 3)) * 0.55 * cone_a
    ring = np.zeros(yy.shape, np.float32); cv2.fillConvexPoly(ring, np.int32(qe - o), 1.0, cv2.LINE_AA)
    L += (cv2.GaussianBlur(ring, (0, 0), 14) * 0.55 + cv2.GaussianBlur(ring, (0, 0), 46) * 0.38) * aura_a * br
    inner = np.zeros(yy.shape, np.float32); cv2.fillConvexPoly(inner, np.int32(q - o), 1.0, cv2.LINE_AA); inner = cv2.GaussianBlur(inner, (0, 0), 5)
    L = L * (1.0 - 0.85 * inner)
    out[y0:y1, x0:x1] += L[..., None] * np.float32([255, 250, 242])


# ------------------------------------------------------------------------------------------------ textures : cartes en verre sombre
def glass(w, h, r=30, accent=(255, 214, 120)):
    S = 2; im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], r * S, fill=(7, 13, 28, 246), outline=(236, 248, 255, 245), width=3 * S)
    d.rounded_rectangle([10 * S, 10 * S, w * S - 11 * S, h * S - 11 * S], (r - 8) * S, outline=(130, 205, 255, 60), width=S)
    return im.resize((w, h), Image.LANCZOS)


CLAUDE_ICON = Image.open(LG + "claude-icon.png").convert("RGBA")


def tile(img, size, r):
    """image (PIL) recadrée « cover » en size, coins arrondis."""
    iw, ih = img.size; k = max(size[0] / iw, size[1] / ih); im = img.convert("RGBA").resize((int(iw * k + 1), int(ih * k + 1)), Image.LANCZOS)
    ox, oy = (im.width - size[0]) // 2, (im.height - size[1]) // 2; im = im.crop((ox, oy, ox + size[0], oy + size[1]))
    m = Image.new("L", size, 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=255); im.putalpha(m); return im


def wrap(text, font, maxw):
    out = []
    for para in text.split("\n"):
        if not para.strip(): out.append(""); continue
        cur = ""
        for wd in para.split(" "):
            tr = (cur + " " + wd).strip()
            if font.getlength(tr) <= maxw: cur = tr
            else: out.append(cur); cur = wd
        out.append(cur)
    return out


def draw_typed(d, lines, n, x, y, font, lh, col=(255, 255, 255, 255), hi=(120, 225, 255, 255), caret=True, t=0.0, ccol=(255, 255, 255, 255)):
    """écrit n caractères des lignes ; les parties entre [crochets] sont colorées."""
    cnt = 0; inb = False; cx = cy = None
    for li, ln in enumerate(lines):
        cx = x; cy = y + li * lh
        for ch in ln:
            if cnt >= n: break
            if ch == "[": inb = True
            c = hi if inb else col; d.text((cx, cy), ch, font=font, fill=c); cx += font.getlength(ch)
            if ch == "]": inb = False
            cnt += 1
        cnt += 1                                       # saut de ligne (espace)
        if cnt > n: break
    if caret and cx is not None and int(t * 2.5) % 2 == 0: d.rectangle([cx + 2, cy + 2, cx + 5, cy + lh - 6], fill=ccol)


# ---------------------------------------------------------- cartes « interface » plates, blanches (même esprit que les captures de la boutique)
BLK, GRY, BLU, BRD = (17, 17, 17, 255), (95, 95, 100, 255), (30, 94, 255, 255), (223, 223, 223, 255)


def wcard(w, h, r=30):
    S = 2; im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * S - 1, h * S - 1], r * S, fill=(255, 255, 255, 255), outline=BRD, width=2 * S)
    return im.resize((w, h), Image.LANCZOS)


def tex_product():
    w, h = 560, 770; im = wcard(w, h); d = ImageDraw.Draw(im)
    d.text((32, 40), "Produit viral", font=IN(30, "Bold"), fill=BLK, anchor="lm")
    ph = tile(Image.open(N2 + "/lisseur.jpg"), (w - 64, w - 64), 22); im.alpha_composite(ph, (32, 80))
    y = 80 + w - 64 + 44
    for k, v, c in (("Produit", "Lisseur boucleur 28 mm", BLK), ("Marge estimée", "64 %", BLU), ("Tendance", "+210 %", BLU)):
        d.text((34, y), k, font=IN(23), fill=GRY, anchor="lm"); d.text((w - 34, y), v, font=IN(24, "SemiBold"), fill=c, anchor="rm"); y += 46
    return pm(im)


P1 = ("Tu es expert en copywriting et en design web.\n"
      "Crée un site web qui raconte l'histoire de mon lisseur boucleur : une cliente qui galère chaque matin, puis qui découvre des boucles parfaites en 10 minutes.\n"
      "Ton chaleureux, phrases courtes, images fortes qui donnent envie d'acheter, et un bouton « Acheter » bien visible.")
_BASE1 = {}


def tex_claude(n, t):
    w, h = 920, 520
    if "b" not in _BASE1:
        im = wcard(w, h); d = ImageDraw.Draw(im); im.alpha_composite(CLAUDE_ICON.resize((54, 54), Image.LANCZOS), (34, 28))
        d.text((104, 56), "Claude", font=IN(38, "SemiBold"), fill=BLK, anchor="lm"); d.rounded_rectangle([262, 38, 456, 76], 19, fill=(243, 242, 238, 255)); d.text((359, 57), "Nouveau chat", font=IN(20, "Medium"), fill=GRY, anchor="mm")
        d.line([(34, 100), (w - 34, 100)], fill=(232, 232, 232, 255), width=2)
        d.rounded_rectangle([34, h - 106, w - 34, h - 34], 36, outline=(205, 203, 196, 255), width=2, fill=(250, 249, 245, 255))
        d.ellipse([w - 108, h - 100, w - 42, h - 40], fill=(217, 119, 87, 255)); d.line([(w - 75, h - 56), (w - 75, h - 84)], fill=(255, 255, 255, 255), width=5); d.line([(w - 88, h - 71), (w - 75, h - 84), (w - 62, h - 71)], fill=(255, 255, 255, 255), width=5, joint="curve")
        _BASE1["b"] = im
    im = _BASE1["b"].copy(); d = ImageDraw.Draw(im)
    if n <= 0: d.text((64, h - 70), "Écris ton prompt…", font=IN(25), fill=(150, 150, 150, 255), anchor="lm")
    f = IN(28, "Medium"); lines = wrap(P1, f, w - 100); draw_typed(d, lines, n, 52, 124, f, 39, col=BLK, hi=BLU, t=t, ccol=(217, 119, 87, 255))
    return pm(im)


# ---------------------------------------------------------- prompt long à copier-coller
P2 = ("Tu es expert en copywriting et en design web. Crée un site e-commerce d'une seule page pour vendre [mon produit] à [mon client idéal].\n"
      "1. HISTOIRE : ouvre sur une scène du quotidien de mon client. Raconte son problème, sa frustration, puis le moment où il découvre le produit.\n"
      "2. ÉMOTIONS : fais ressentir l'envie, la confiance et la fierté avec des mots simples, concrets et des images fortes.\n"
      "3. LOGIQUE : justifie l'achat avec 3 preuves (bénéfices, avis clients, garantie) pour rassurer le cerveau.\n"
      "4. APPEL À L'ACTION : un bouton d'achat clair, répété 3 fois.\n"
      "Fais-le dans le style du site dior.com.")
_BASE2 = {}


def tex_prompt(n, t):
    w, h = 980, 600
    if "b" not in _BASE2:
        im = wcard(w, h); d = ImageDraw.Draw(im); im.alpha_composite(CLAUDE_ICON.resize((50, 50), Image.LANCZOS), (34, 26))
        d.text((98, 51), "Prompt à copier-coller", font=IN(34, "SemiBold"), fill=BLK, anchor="lm"); d.line([(34, 98), (w - 34, 98)], fill=(232, 232, 232, 255), width=2)
        _BASE2["lines"] = wrap(P2, IN(27, "Medium"), w - 84); _BASE2["b"] = im
    im = _BASE2["b"].copy(); d = ImageDraw.Draw(im); draw_typed(d, _BASE2["lines"], n, 42, 116, IN(27, "Medium"), 38, col=BLK, hi=BLU, t=t, ccol=BLU)
    tc = t - T_PROMPT[0]; done = tc > 1.95; bx = [w - 262, 20, w - 30, 82]                      # bouton COPIER -> COPIÉ !
    if 1.95 < tc < 2.6:
        r_ = (tc - 1.95) / 0.65; d.rounded_rectangle([bx[0] - 30 * r_, bx[1] - 20 * r_, bx[2] + 30 * r_, bx[3] + 20 * r_], 41 + 20 * r_, outline=(30, 94, 255, int(255 * (1 - r_))), width=4)
    d.rounded_rectangle(bx, 31, fill=(34, 160, 90, 255) if done else BLU); d.text(((bx[0] + bx[2]) / 2, 51), "COPIÉ !" if done else "COPIER", font=IN(28, "Bold"), fill=(255, 255, 255, 255), anchor="mm")
    return pm(im)


# ---------------------------------------------------------- foule + pages du site généré par Claude
def tex_crowd():
    w, h = 700, 790; im = wcard(w, h); ph = tile(Image.open(IMG + "crowd_sq.png"), (w - 32, w - 32), 22); im.alpha_composite(ph, (16, 16))
    d = ImageDraw.Draw(im); y0 = 16 + w - 32 + 50; d.text((34, y0), "Ils achètent", font=IN(48, "Bold"), fill=BLK, anchor="lm")
    d.rounded_rectangle([w - 232, y0 - 28, w - 28, y0 + 28], 28, fill=BLU); d.text((w - 130, y0), "+ de ventes", font=IN(26, "SemiBold"), fill=(255, 255, 255, 255), anchor="mm")
    return pm(im)


def tex_site(name):
    w, h = 420, 836; im = wcard(w, h, 32); ph = tile(Image.open(IMG + name + ".png"), (w - 24, h - 24), 22); im.alpha_composite(ph, (12, 12)); return pm(im)


def euro_particles(canvas, t, t0, cx, cy, a):
    """petits « € » lumineux qui montent autour de la carte."""
    rr = np.random.default_rng(11); f = RJ(46)
    for k in range(18):
        ph = ((t - t0) * 0.35 + rr.random()) % 1.0; x = cx + rr.uniform(-500, 500); y = cy + 260 - ph * 520; al = math.sin(math.pi * ph) ** 0.8 * a * 0.9
        if al < 0.02: continue
        g = Image.new("RGBA", (70, 70), (0, 0, 0, 0)); ImageDraw.Draw(g).text((35, 35), "€", font=f, fill=(255, 255, 255, 255), anchor="mm")
        tx = pm(g); canvas_blur = tx.copy(); over_axis(canvas, tx, int(x), int(y), al)
        add_glow_blob(canvas, x + 35, y + 35, 14, 0.25 * al)


# ---------------------------------------------------------- pubs réseaux sociaux
CW, CH = 300, 533
SOC = [
    dict(kind="tt", img="ugc1.png", user="@cocoon.cie", cap="Le lisseur boucleur qui change tout", views=3.1e6, likes=312.4e3, com=4.8e3, sav=41.2e3, sha=28.6e3, tb=23.20),
    dict(kind="ig", img="ugc5.png", user="cocoon.cie", cap="Des boucles parfaites en 10 minutes", views=1.9e6, likes=186.0e3, com=2.9e3, sav=27.6e3, sha=19.8e3, tb=23.70),
    dict(kind="tt", img="ugc4.png", user="@cocoon.cie", cap="Tuto boucles sans chaleur excessive", views=1.1e6, likes=108.0e3, com=1.7e3, sav=15.2e3, sha=10.1e3, tb=24.20),
    dict(kind="ig", img="ugc6.png", user="cocoon.cie", cap="Le best-seller du moment", views=2.5e6, likes=251.0e3, com=3.8e3, sav=36.4e3, sha=24.7e3, tb=24.70),
]
LOGO = {"tt": Image.open(LG + "tt_app.png").convert("RGBA").resize((40, 40), Image.LANCZOS), "ig": Image.open(LG + "ig.png").convert("RGBA").resize((40, 40), Image.LANCZOS)}


def blur_box(im, box, r=6):
    x0, y0, x1, y1 = box; im.paste(im.crop(box).filter(ImageFilter.GaussianBlur(r)), (x0, y0))


def fmt(n):
    if n >= 1e6: return f"{n / 1e6:.1f}".replace(".", ",") + " M"
    if n >= 1e4: return f"{n / 1e3:.1f}".replace(".", ",") + "K"
    if n >= 1e3: return f"{n / 1e3:.1f}".replace(".", ",") + "K"
    return str(int(n))


def heart(d, cx, cy, s, fill):
    pts = [(cx + s * 16 * math.sin(a) ** 3 / 16, cy - s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in np.linspace(0, 2 * math.pi, 40)]
    d.polygon(pts, fill=fill)


def icons_column(d, kind, cx, ys, vals, sh=(0, 0, 0, 120)):
    f = IN(15, "SemiBold"); wh = (255, 255, 255, 255)
    for dx, dy, col in ((2, 2, sh), (0, 0, wh)):
        # j'aime
        heart(d, cx + dx, ys[0] + dy, 17, (255, 70, 90, 255) if (dx == 0 and kind == "tt") else col if dx else (255, 255, 255, 255) if kind == "ig" else (255, 70, 90, 255))
        # commentaires
        d.rounded_rectangle([cx - 15 + dx, ys[1] - 14 + dy, cx + 15 + dx, ys[1] + 10 + dy], 9, fill=col); d.polygon([(cx - 6 + dx, ys[1] + 8 + dy), (cx - 12 + dx, ys[1] + 19 + dy), (cx + 2 + dx, ys[1] + 9 + dy)], fill=col)
        # enregistrements
        d.polygon([(cx - 11 + dx, ys[2] - 15 + dy), (cx + 11 + dx, ys[2] - 15 + dy), (cx + 11 + dx, ys[2] + 16 + dy), (cx + dx, ys[2] + 7 + dy), (cx - 11 + dx, ys[2] + 16 + dy)], fill=col)
        # partages
        if kind == "tt": d.polygon([(cx - 15 + dx, ys[3] + dy), (cx + 2 + dx, ys[3] - 15 + dy), (cx + 2 + dx, ys[3] - 6 + dy), (cx + 16 + dx, ys[3] + 1 + dy), (cx + 2 + dx, ys[3] + 11 + dy), (cx + 2 + dx, ys[3] + 17 + dy)], fill=col)
        else: d.polygon([(cx - 16 + dx, ys[3] - 3 + dy), (cx + 16 + dx, ys[3] - 14 + dy), (cx + 4 + dx, ys[3] + 15 + dy), (cx - 1 + dx, ys[3] + 3 + dy)], fill=col)
    for y, v in zip(ys, vals): d.text((cx + 1, y + 32), v, font=f, fill=(0, 0, 0, 110), anchor="mm"); d.text((cx, y + 31), v, font=f, fill=wh, anchor="mm")


_SBASE = {}


def tex_social(i, t):
    c = SOC[i]; w, h = CW, CH
    if i not in _SBASE:
        im = tile(Image.open(IMG + c["img"]), (w, h), 26); ov = Image.new("RGBA", (w, h), (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for y in range(h - 210, h): od.line([(0, y), (w, y)], fill=(0, 0, 0, int(165 * ((y - (h - 210)) / 210) ** 1.3)))
        for y in range(0, 90): od.line([(0, y), (w, y)], fill=(0, 0, 0, int(110 * (1 - y / 90))))
        im = Image.alpha_composite(im, ov); _SBASE[i] = im
    im = _SBASE[i].copy(); d = ImageDraw.Draw(im); kind = c["kind"]; wh = (255, 255, 255, 255)
    p = ease_out((t - c["tb"] - 0.6) / 5.0); grow = 0.025 + 0.975 * p + 0.0035 * max(0.0, t - c["tb"] - 5.6)
    vals = [fmt(c["likes"] * grow), fmt(c["com"] * grow), fmt(c["sav"] * grow), fmt(c["sha"] * grow)]
    ys = [262, 340, 414, 488]
    icons_column(d, kind, w - 36, ys, vals)
    if kind == "tt":
        d.text((w // 2 - 58, 26), "Abonnés", font=IN(17, "Medium"), fill=(255, 255, 255, 170), anchor="mm"); d.text((w // 2 + 38, 26), "Pour toi", font=IN(18, "Bold"), fill=wh, anchor="mm")
        d.line([(w // 2 + 8, 40), (w // 2 + 68, 40)], fill=wh, width=3)
        d.ellipse([w - 60, 170, w - 12, 218], fill=(250, 250, 250, 255)); d.text((w - 36, 194), "C", font=RJ(26), fill=(10, 20, 40, 255), anchor="mm"); d.ellipse([w - 48, 207, w - 24, 231], fill=(255, 40, 80, 255)); d.text((w - 36, 219), "+", font=IN(20, "Bold"), fill=wh, anchor="mm")
        d.text((18, h - 86), c["user"], font=IN(18, "Bold"), fill=wh); d.text((18, h - 62), c["cap"], font=IN(15), fill=wh); d.text((18, h - 40), f"{fmt(c['views'] * grow)} de vues  ·  son original", font=IN(13), fill=(255, 255, 255, 200))
    else:
        d.text((20, 28), "Reels", font=IN(24, "Bold"), fill=wh, anchor="lm")
        d.ellipse([18, h - 106, 58, h - 66], fill=(250, 250, 250, 255)); d.text((38, h - 86), "C", font=RJ(26), fill=(10, 20, 40, 255), anchor="mm")
        d.text((68, h - 94), c["user"], font=IN(17, "Bold"), fill=wh, anchor="lm"); d.rounded_rectangle([172, h - 106, 232, h - 82], 7, outline=wh, width=2); d.text((202, h - 94), "Suivre", font=IN(13, "SemiBold"), fill=wh, anchor="mm")
        d.text((18, h - 56), c["cap"], font=IN(15), fill=wh); d.text((18, h - 34), f"{fmt(c['views'] * grow)} lectures", font=IN(13), fill=(255, 255, 255, 200))
    blur_box(im, (12, h - 92, 215, h - 66) if kind == "tt" else (64, h - 108, 168, h - 80), 6)
    im.alpha_composite(LOGO[kind].resize((34, 34), Image.LANCZOS), (w - 50, 10)) if kind == "tt" else im.alpha_composite(LOGO[kind].resize((34, 34), Image.LANCZOS), (w - 50, 10))
    d.rounded_rectangle([0, 0, w - 1, h - 1], 26, outline=(255, 255, 255, 235), width=3)
    return pm(im)


# ------------------------------------------------------------------------------------------------ sous-titres 3D lumineux
_GL = {}


def glyph(ch, size, depth=9):
    """lettre blanche extrudée (profondeur bleutée) -> texture prémultipliée + largeur d'avance."""
    key = (ch, size, depth)
    if key in _GL: return _GL[key]
    f = RJ(size); adv = f.getlength(ch); pad = depth + 14; tw, th = int(adv + 2 * pad + 2), int(size * 1.45 + 2 * pad)
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(depth, 0, -1):
        u = k / depth; col = (int(70 + 130 * (1 - u)), int(120 + 110 * (1 - u)), int(205 + 45 * (1 - u)), 255); d.text((pad + k * 0.75, th / 2 + k * 1.15), ch, font=f, fill=col, anchor="lm")
    d.text((pad, th / 2), ch, font=f, fill=(255, 255, 255, 255), anchor="lm")
    _GL[key] = (pm(im), adv, pad); return _GL[key]


def shafts(canvas, fx, fy, a, t, n=6):
    """projections divines : faisceaux blancs lisses qui descendent du haut de l'écran vers (fx, fy)."""
    if a <= 0.01: return
    sh = np.zeros((H // 4, W // 4), np.float32)
    for k in range(n):
        xt = (k + 0.5) / n * W + 40 * math.sin(t * 0.9 + k * 1.7); tri = np.float32([(xt - 30, -20), (xt + 30, -20), (fx + (xt - fx) * 0.12 + 90, fy), (fx + (xt - fx) * 0.12 - 90, fy)]) / 4.0
        tmp = np.zeros_like(sh); cv2.fillConvexPoly(tmp, np.int32(tri), 1.0, cv2.LINE_AA); sh += tmp * (0.65 + 0.35 * math.sin(t * 2.1 + k * 2.3))
    sh = cv2.GaussianBlur(sh, (0, 0), 7); yy = np.linspace(0, 1, H // 4, dtype=np.float32)[:, None]; sh *= (1.0 - 0.55 * yy)
    sh = cv2.resize(np.clip(sh, 0, 1.4), (W, H), interpolation=cv2.INTER_LINEAR)
    canvas += (sh * 0.62 * a)[..., None] * np.float32([255, 248, 238]); add_glow_blob(canvas, fx, fy, 230, 0.35 * a, (255, 245, 232))


RING_CY, RING_R, RING_SA = 1335.0, 450.0, 0.22            # centre du collier de lettres (sous le menton), rayon, sin(inclinaison)


def ring_text(canvas, side, text, tau, t):
    """sous-titre 3D lumineux : les lettres sont sur un anneau autour de sa tête / son cou, tournent, passent DERRIÈRE lui (side=-1) puis se posent devant (side=+1)."""
    n = len(text)
    if tau < 0.05: return
    size = 72; gl = [glyph(ch, size, 8) for ch in text]; adv = np.float32([g[1] + 3 for g in gl]); S = adv.sum(); pos = np.cumsum(adv) - adv / 2
    theta_c = 215.0 * (1.0 - ease_io((tau - 0.20) / 1.45)); cosA, sinA = math.sqrt(1 - RING_SA ** 2), RING_SA
    y0, y1 = int(RING_CY - 330), int(RING_CY + 330)
    la = np.zeros((y1 - y0, W), np.float32); lc = np.zeros((y1 - y0, W, 3), np.float32)
    for i in range(n):
        if text[i] == " ": continue
        th = math.radians(theta_c) + (pos[i] - S / 2) / RING_R; d_ = math.cos(th)
        if (d_ >= 0) != (side > 0): continue
        ai = clip01((tau - 0.10 - 0.015 * i) / 0.30)
        if ai <= 0.01: continue
        tex, ad, pad = gl[i]; th_, tw_ = tex.shape[:2]
        P = np.float32([RING_R * math.sin(th), 0.0, RING_R * d_]); ax = np.float32([math.cos(th), 0.0, -math.sin(th)]); pts = []
        for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            X = P[0] + sx * tw_ / 2 * ax[0]; Z = P[2] + sx * tw_ / 2 * ax[2]; Y = sy * th_ / 2
            y2 = Y * cosA + Z * sinA; z2 = Z * cosA - Y * sinA; k = 3200.0 / (3200.0 - z2); pts.append((W / 2 + X * k, RING_CY + y2 * k - y0))
        q = np.float32(pts); bx0, by0, bx1, by1 = int(max(0, q[:, 0].min() - 2)), int(max(0, q[:, 1].min() - 2)), int(min(W, q[:, 0].max() + 2)), int(min(y1 - y0, q[:, 1].max() + 2))
        if bx1 <= bx0 or by1 <= by0: continue
        M = cv2.getPerspectiveTransform(np.float32([(0, 0), (tw_, 0), (tw_, th_), (0, th_)]), q - np.float32([bx0, by0]))
        wp = cv2.warpPerspective(tex, M, (bx1 - bx0, by1 - by0), flags=cv2.INTER_LINEAR); dim = 1.0 if side > 0 else 0.62; aa = wp[..., 3] * ai * dim
        lc[by0:by1, bx0:bx1] = lc[by0:by1, bx0:bx1] * (1 - aa[..., None]) + wp[..., :3] * ai * dim; la[by0:by1, bx0:bx1] = la[by0:by1, bx0:bx1] * (1 - aa) + aa
    if la.max() < 0.01: return
    g = (cv2.GaussianBlur(la, (0, 0), 20) * 1.05 + cv2.GaussianBlur(la, (0, 0), 6) * 0.55)[..., None]
    roi = canvas[y0:y1, :]; roi[:] = roi * (1 - la[..., None]) + lc + g * np.float32([255, 244, 232])


def flash_and_snap(front, t, tf, snap_store):
    """flash blanc de capture d'écran, puis la capture rétrécit en vignette en bas à gauche (comme sur un téléphone)."""
    tau = t - tf
    if tau > 0.14 and tf in snap_store and tau < 1.3:
        s_ = snap_store[tf]; e = ease_io((tau - 0.14) / 0.42); sc = 1.0 - 0.745 * e
        out_t = clip01((tau - 0.95) / 0.35); cx = 540 + (225 - 540) * e - 460 * ease_io(out_t); cy = 960 + (1560 - 960) * e
        sw, sh_ = int(W * sc), int(H * sc); im = cv2.resize(s_, (sw, sh_), interpolation=cv2.INTER_AREA).astype(np.float32)
        r = max(6, int(34 * sc / 0.255)); m = np.zeros((sh_, sw), np.float32); cv2.rectangle(m, (r, 0), (sw - r - 1, sh_ - 1), 1, -1); cv2.rectangle(m, (0, r), (sw - 1, sh_ - r - 1), 1, -1)
        for (ex, ey) in ((r, r), (sw - r - 1, r), (r, sh_ - r - 1), (sw - r - 1, sh_ - r - 1)): cv2.circle(m, (ex, ey), r, 1, -1, cv2.LINE_AA)
        bw = max(2, int(6 * sc / 0.255)); edge = np.clip(m - cv2.erode(m, np.ones((2 * bw + 1, 2 * bw + 1), np.uint8), borderType=cv2.BORDER_CONSTANT, borderValue=0), 0, 1)
        x0, y0 = int(cx - sw / 2), int(cy - sh_ / 2); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + sw), min(H, y0 + sh_)
        if xb > xa and yb > ya:
            # ombre portée douce (seulement quand la vignette est petite)
            if sc < 0.9:
                pad = 40; shp = np.zeros((sh_ + 2 * pad, sw + 2 * pad), np.float32); shp[pad + 14:pad + 14 + sh_, pad:pad + sw] = m; shp = cv2.GaussianBlur(shp, (0, 0), 16) * 0.55 * (1 - out_t)
                sx0, sy0 = x0 - pad, y0 - pad; ax, ay, bx, by = max(0, sx0), max(0, sy0), min(W, sx0 + shp.shape[1]), min(H, sy0 + shp.shape[0])
                if bx > ax and by > ay: front[ay:by, ax:bx] *= (1 - shp[ay - sy0:by - sy0, ax - sx0:bx - sx0])[..., None]
            sm, se, si = m[ya - y0:yb - y0, xa - x0:xb - x0, None], edge[ya - y0:yb - y0, xa - x0:xb - x0, None], im[ya - y0:yb - y0, xa - x0:xb - x0]
            al = (1 - out_t) * sm; roi = front[ya:yb, xa:xb]; roi[:] = roi * (1 - al) + (si * (1 - se) + 255.0 * se) * al
    if -0.03 <= tau <= 0.55:
        f = clip01((tau + 0.03) / 0.03) * math.exp(-max(0.0, tau) / 0.16); front[:] = front * (1 - f) + 255.0 * f


# ------------------------------------------------------------------------------------------------ effet CAPTURE (très rapide)
_WT = {}


def word_tex(text, size=285, depth=26):
    """mot en 3D : face blanche + épaisseur bleutée -> texture prémultipliée (float32, h, w, 4) + masque de la face."""
    key = (text, size, depth)
    if key in _WT: return _WT[key]
    f = RJ(size, "SemiBold"); adv = sum(f.getlength(c) + 6 for c in text); pad = depth + 24; tw, th = int(adv + 2 * pad), int(size * 1.35 + 2 * pad)
    im = Image.new("RGBA", (tw, th), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(depth, 0, -1):
        u = k / depth; col = (int(60 + 120 * (1 - u)), int(110 + 110 * (1 - u)), int(200 + 50 * (1 - u)), 255)
        x = pad
        for c in text: d.text((x + k * 0.8, th / 2 + k * 1.2), c, font=f, fill=col, anchor="lm"); x += f.getlength(c) + 6
    x = pad
    for c in text: d.text((x, th / 2), c, font=f, fill=(255, 255, 255, 255), anchor="lm", stroke_width=5, stroke_fill=(18, 44, 110, 255)); x += f.getlength(c) + 6
    _WT[key] = pm(im); return _WT[key]


def flare(canvas, x, y, r, a):
    """étincelle à 4 branches."""
    if a <= 0.01: return
    R = int(r * 3.2); x0, y0, x1, y1 = int(max(0, x - R)), int(max(0, y - R)), int(min(W, x + R)), int(min(H, y + R))
    if x1 <= x0 or y1 <= y0: return
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); dx, dy = xx - x, yy - y
    g = np.exp(-(dx ** 2 + dy ** 2) / (2 * (r * 0.28) ** 2)) * 1.1 + np.exp(-(dx ** 2) / (2 * (r * 0.06) ** 2) - (dy ** 2) / (2 * (r * 1.4) ** 2)) * 0.9 + np.exp(-(dy ** 2) / (2 * (r * 0.06) ** 2) - (dx ** 2) / (2 * (r * 1.4) ** 2)) * 0.9
    canvas[y0:y1, x0:x1] += (g * a)[..., None] * np.float32([255, 250, 242]) * 0.9


def fan_rays(canvas, cx, cy, a, t):
    """projection lumineuse sur TOUT L'ÉCRAN, derrière sa tête : un seul champ de lumière continu, plus intense autour de la tête, aucun rayon séparé."""
    if a <= 0.01: return
    k = 4; hh, ww = H // k, W // k; yy, xx = np.mgrid[0:hh, 0:ww].astype(np.float32); X, Y = xx * k - cx, yy * k - (cy - 150)
    sh = 0.50 + 0.50 * np.exp(-((X / 850.0) ** 2 + (Y / 1150.0) ** 2)); sh *= (1.0 + 0.03 * math.sin(t * 8.0))
    canvas += (cv2.resize(sh, (W, H), interpolation=cv2.INTER_LINEAR) * 255.0 * a * 0.92)[..., None] * np.float32([1.0, 0.93, 0.80])


CAP_Y = 700.0


def capture_light(canvas, tau, t):
    """projection lumineuse plein écran (dessinée AVANT les cartes)."""
    if tau >= 0: fan_rays(canvas, 540.0, 1010.0, ease_out(tau / 0.22), t)


def capture_fx(canvas, tau, t, seed):
    """mot CAPTURE en 3D scintillant, projeté DERRIÈRE sa tête (dessiné sur la couche arrière) juste avant le flash."""
    if tau < 0: return
    ta = clip01((tau - 0.04) / 0.14)
    if ta <= 0.01: return
    tex = word_tex("CAPTURE").copy(); th_, tw_ = tex.shape[:2]
    # reflet qui balaie les lettres
    sw = (tau - 0.40) / 0.45
    if 0 <= sw <= 1:
        xx = np.arange(tw_, dtype=np.float32)[None, :] - np.arange(th_, dtype=np.float32)[:, None] * 0.6; band = np.exp(-((xx - (-th_ * 0.6 + sw * (tw_ + th_ * 0.6))) / 55.0) ** 2)
        tex[..., :3] += (band * tex[..., 3] * 150.0)[..., None]
    sc = 1.55 - 0.55 * back_out((tau - 0.04) / 0.40); yaw = 62.0 * (1 - ease_out((tau - 0.04) / 0.34)); roll = -3.0 * (1 - ease_out((tau - 0.04) / 0.4))
    q = quad3(540.0, CAP_Y + 6 * math.sin(tau * 9), tw_ * sc * 0.82, th_ * sc * 0.82, yaw, roll)
    put_tex(canvas, tex, q, ta, glow=0.7, gcol=(255, 245, 232))
    rr = np.random.default_rng(seed)                                                  # étincelles scintillantes
    for k in range(26):
        px = 540 + rr.uniform(-440, 440) * sc; py = CAP_Y + rr.uniform(-110, 110) * sc; ph = rr.uniform(0, 6.28); f_ = rr.uniform(9, 16)
        tw = max(0.0, math.sin(t * f_ + ph)) ** 3; flare(canvas, px, py, rr.uniform(22, 55) * sc, tw * ta * (0.6 + 0.4 * clip01((tau - 0.15) / 0.2)))


# ------------------------------------------------------------------------------------------------ légendes : une étape = une phrase très simple
CAPS = [(4.35, 7.35, "1", "UN PRODUIT QUI SE VEND"), (8.10, 10.90, "2", "COLLE CE PROMPT DANS CLAUDE"), (10.90, 12.85, "3", "CAPTURE D'ÉCRAN DU PROMPT"),
        (13.10, 16.60, "4", "ET TES CLIENTS ACHÈTENT"), (17.10, 18.95, "5", "COPIE CE PROMPT"), (18.95, 20.95, "5", "COLLE-LE DANS CLAUDE"),
        (20.95, 23.10, "6", "CAPTURE D'ÉCRAN DU PROMPT"), (23.30, 29.20, "7", "TA VIDÉO DEVIENT VIRALE")]
_CT = {}


def cap_tex(num, text):
    if (num, text) in _CT: return _CT[(num, text)]
    f = IN(46, "Bold"); tw = int(f.getlength(text)); h = 112; w = 130 + tw + 44; m = 40
    sh = Image.new("L", (w + 2 * m, h + 2 * m), 0); ImageDraw.Draw(sh).rounded_rectangle([m, m + 10, m + w, m + h + 10], 56, fill=90); sh = sh.filter(ImageFilter.GaussianBlur(14))
    im = Image.new("RGBA", (w + 2 * m, h + 2 * m), (0, 0, 0, 0)); im.putalpha(sh); d = ImageDraw.Draw(im)
    d.rounded_rectangle([m, m, m + w, m + h], 56, fill=(255, 255, 255, 255), outline=BRD, width=2)
    d.ellipse([m + 14, m + 14, m + 14 + 84, m + 14 + 84], fill=BLU); d.text((m + 56, m + 57), num, font=IN(50, "Bold"), fill=(255, 255, 255, 255), anchor="mm")
    d.text((m + 118, m + h / 2 + 1), text, font=f, fill=BLK, anchor="lm")
    _CT[(num, text)] = pm(im); return _CT[(num, text)]


def draw_caption(front, t):
    for a0, a1, num, text in CAPS:
        if a0 <= t <= a1:
            al = clip01((t - a0) / 0.16) * clip01((a1 - t) / 0.12); tex = cap_tex(num, text); th_, tw_ = tex.shape[:2]
            over_axis(front, tex, int((W - tw_) / 2), int(1590 + 36 * (1 - ease_out((t - a0) / 0.25))), al)


# ------------------------------------------------------------------------------------------------ message final
HERO = [("COMMENTE", 150, 14), ("VISTA", 330, 16), ("et je t'envoie le guide en MP", 70, 5)]


HOOK = [("LE PROMPT CLAUDE", 116, 11), ("QUI FAIT DES VIDÉOS À", 62, 5), ("50 000 J'AIME", 150, 14)]
T_HOOK = (2.70, 4.15)                                                           # le téléphone est stable à partir de 2,7 s : la vidéo finale commence ICI


def heart(size, col=(255, 48, 88, 255)):
    k = 4; im = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0)); tt = np.linspace(0, 2 * math.pi, 240)
    pts = [(size * k * (0.5 + 0.030 * 16 * math.sin(a) ** 3), size * k * (0.46 - 0.030 * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)))) for a in tt]
    ImageDraw.Draw(im).polygon(pts, fill=col); return im.resize((size, size), Image.LANCZOS)


_HK = {}


def hook_tex(val):
    w, h = 940, 330; im = wcard(w, h, 44); d = ImageDraw.Draw(im)
    d.text((48, 62), "Le prompt Claude qui fait", font=IN(42, "SemiBold"), fill=GRY, anchor="lm")
    im.alpha_composite(_HK.setdefault("h", heart(130)), (40, 120)); txt = f"{val:,}".replace(",", " ")
    d.text((190, 214), txt, font=IN(150, "Bold"), fill=BLK, anchor="lm"); x = 190 + d.textlength(txt, font=IN(150, "Bold")) + 18
    d.text((x, 236), "j'aime", font=IN(52, "SemiBold"), fill=GRY, anchor="lm"); return pm(im)


def hook_card(front, t):
    a0, a1 = T_HOOK
    if not (a0 <= t <= a1): return
    al = clip01((t - a0) / 0.10) * clip01((a1 - t) / 0.18); val = int(50000 * ease_out(clip01((t - a0 - 0.12) / 0.80))); tex = hook_tex(val)
    sc = 0.82 + 0.18 * back_out((t - a0) / 0.35); q = quad3(540.0, 260.0, 940 * sc, 330 * sc, 0.0, 0.0)
    put_tex(front, tex, q, al, glow=0.25)


VIRAL = [("il te suffit d'une", 58, 5), ("VIDÉO VIRALE", 132, 12), ("pour des milliers de personnes", 54, 4), ("sur ton site", 54, 4)]


def hero_text(front, back, tau, t, lines=None, y0=70, gain=1.0, stag=0.05):
    if tau < 0 or gain <= 0.01: return
    lines = lines or HERO; y = y0; letters = []
    for li, (txt, size, dep) in enumerate(lines):
        gl = [glyph(c, size, dep) for c in txt]; adv = [g[1] + (6 if size > 100 else 2) for g in gl]; tot = sum(adv); x = (W - tot) / 2
        for ch, g, a_ in zip(txt, gl, adv): letters.append((ch, g, x + a_ / 2, y + size * 0.72, li)); x += a_
        y += int(size * 1.0) + (10 if li < 2 else 0)
    ya, yb = 20, 780; la = np.zeros((yb - ya, W), np.float32); lc = np.zeros((yb - ya, W, 3), np.float32); k = 0
    for ch, g, cx, cy, li in letters:
        if ch == " ": k += 1; continue
        ai = ease_out((tau - stag * k - 0.0) / 0.28); k += 1
        if ai <= 0.01: continue
        tex, ad, pad = g; th_, tw_ = tex.shape[:2]; s = 1.0 + 0.35 * (1 - ai)
        if s != 1.0: tex = cv2.resize(tex, (int(tw_ * s), int(th_ * s)), interpolation=cv2.INTER_LINEAR); th_, tw_ = tex.shape[:2]
        x0, y0 = int(cx - tw_ / 2), int(cy - th_ / 2 - ya); xa, yaa, xb, ybb = max(0, x0), max(0, y0), min(W, x0 + tw_), min(yb - ya, y0 + th_)
        if xb <= xa or ybb <= yaa: continue
        sl = tex[yaa - y0:ybb - y0, xa - x0:xb - x0]; aa = sl[..., 3:4] * ai
        lc[yaa:ybb, xa:xb] = lc[yaa:ybb, xa:xb] * (1 - aa) + sl[..., :3] * ai; la[yaa:ybb, xa:xb] = la[yaa:ybb, xa:xb] * (1 - aa[..., 0]) + aa[..., 0]
    pulse = 1.0 + 0.10 * math.sin(tau * 3.0)
    g = (cv2.GaussianBlur(la, (0, 0), 26) * 0.55 * pulse + cv2.GaussianBlur(la, (0, 0), 7) * 0.22)[..., None]
    la *= gain; lc *= gain; g = g * gain; roi = front[ya:yb, :]; roi[:] = roi * (1 - la[..., None]) + lc + g * np.float32([255, 244, 232])


# ------------------------------------------------------------------------------------------------ pubs en orbite
OC = (540.0, 520.0); ORX, ORY, OZ, OPER = 380.0, 105.0, 200.0, 7.5


def orbit_pose(i, t):
    th = 2 * math.pi * (t - T_SOCIAL[0]) / OPER + i * math.pi / 2; d_ = math.cos(th)
    x = OC[0] + ORX * math.sin(th); y = OC[1] + ORY * d_ + 14 * math.sin(t * 1.7 + i * 1.3); zc = OZ * d_
    return x, y, zc, d_, 34.0 * math.sin(th), 4.0 * math.sin(t * 1.3 + i)


def draw_social(canvas, t, side, back_for_beam=None):
    items = []
    for i, c in enumerate(SOC):
        tb = c["tb"]; a = clip01((t - tb) / 0.25) * clip01((T_SOCIAL[1] + 0.55 - t) / 0.5)
        if a <= 0.005: continue
        x, y, zc, d_, yaw, roll = orbit_pose(i, t); p = ease_io((t - tb) / 1.0); tp, _ = tip(tb + 0.15); ex = clip01((t - T_SOCIAL[1]) / 0.55)
        px = tp[0] + (x - tp[0]) * p; py = tp[1] + (y - tp[1]) * p - 160 * ex * ex; sc = (0.2 + 0.8 * p) * (1 + 0.1 * ex)
        items.append((d_, i, px, py, zc * p, yaw, roll, sc, a, tb))
    for d_, i, px, py, zc, yaw, roll, sc, a, tb in sorted(items, key=lambda z: z[0]):
        if (d_ >= 0) != (side > 0): continue
        q = quad3(px, py, CW * sc, CH * sc, yaw, roll, zc=zc); burst = math.exp(-((t - tb - 0.15) / 0.3) ** 2)
        if back_for_beam is not None and t - tb < 1.1:
            tp, v = tip(t); beam(back_for_beam, tp, q, a * clip01(1.1 - (t - tb)) * (0.5 + 0.6 * burst), 0.0, t)
        put_tex(canvas, tex_social(i, t), q, a * (1.0 if d_ >= 0 else 0.92), glow=0.30 + 0.5 * burst)


def ease_in(x): x = clip01(x); return x * x


def dim_level(t):
    """assombrit le mur pendant les projections pour que la lumière blanche ressorte."""
    d = 0.0
    for (a0, a1, k) in (T_LISS + (0.30,), T_CLAUDE + (0.30,), T_CROWD + (0.30,), T_PROMPT + (0.30,), (T_RING1 - 0.2, FLASH1 + 0.2, 0.75), (T_RING2 - 0.2, FLASH2 + 0.2, 0.75), (T_SOCIAL[0], T_SOCIAL[1] + 0.5, 0.26), (T_VIRAL - 0.1, 99.0, 0.70)):
        d = max(d, k * clip01((t - a0) / 0.5) * clip01((a1 - t) / 0.5))
    return d


# ------------------------------------------------------------------------------------------------ cartes fixes (produit, Claude, foule, prompt)
def draw_card(back, tex, cx, cy, w, h, t, t0, t1, ph=0.0, use_tip=True, yaw0=26.0):
    a = life(t, t0, t1)
    if a <= 0.004: return
    pop = 0.78 + 0.22 * back_out((t - t0) / 0.5); out = clip01((t1 - t) / 0.30); sc = pop * (1 + 0.05 * (1 - out)); yaw = yaw0 * (1 - ease_out((t - t0) / 0.7)) + 2.5 * math.sin(t * 1.4 + ph); roll = 1.2 * math.sin(t * 1.1 + ph)
    cyy = cy + 8 * math.sin(t * 1.6 + ph) - 30 * (1 - out)
    q = quad3(cx, cyy, w * sc, h * sc, yaw, roll)
    tp, v = tip(t); burst = math.exp(-((t - t0 - 0.22) / 0.4) ** 2)
    if use_tip: beam(back, tp, q, a * v * (0.85 + 0.55 * burst), a * (0.30 + 0.9 * burst + 0.35 * v), t)
    else: beam(back, tp, q, 0.0, a * 0.7, t)
    put_tex(back, tex, q, a, glow=0.28 + 0.4 * burst)
    return q


# ------------------------------------------------------------------------------------------------ prise de vue : grade studio
_X, _Y = np.meshgrid(np.linspace(-1, 1, W, dtype=np.float32), np.linspace(-1, 1, H, dtype=np.float32))
VIG = (1.0 - 0.14 * np.clip((_X ** 2 * 0.8 + _Y ** 2 * 0.55) - 0.15, 0, 1.2))[..., None]
KEY = np.exp(-((_X - 0.75) ** 2 + (_Y + 0.95) ** 2) / (2 * 0.55 ** 2))[..., None] * 0.045                      # lumière de studio haut-droite


def grade(img):
    x = np.clip(img / 255.0, 0, 1).astype(np.float32); x = x * 0.6 + (x * x * (3 - 2 * x)) * 0.4
    x[..., 2] *= 1.03; x[..., 0] *= 0.972; g = x.mean(axis=2, keepdims=True); x = g + (x - g) * 1.09; x = x * VIG + KEY * np.float32([0.95, 0.99, 1.0])
    sm = cv2.resize(x, (W // 4, H // 4), interpolation=cv2.INTER_AREA); hi = np.clip(sm - 0.74, 0, 1) * 1.7; bl = cv2.GaussianBlur(hi, (0, 0), 10); x = x + cv2.resize(bl, (W, H), interpolation=cv2.INTER_LINEAR) * 0.30
    return np.clip(x, 0, 1) * 255.0


# ------------------------------------------------------------------------------------------------ image complète
class Renderer:
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mpp
        from mediapipe.tasks.python import vision
        self.mp = mp
        self.seg = vision.ImageSegmenter.create_from_options(vision.ImageSegmenterOptions(base_options=mpp.BaseOptions(model_asset_path=N2 + "/seg.tflite"), running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True, output_category_mask=False))
        self.snap = {}; self.mprev = None; self.tex_cache = {}
        self.T_PRODUCT = tex_product(); self.T_CROWD = tex_crowd(); pass

    def person(self, frame720, ts):
        mp = self.mp; r = self.seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame720, cv2.COLOR_BGR2RGB)), ts)
        m = 1.0 - cv2.resize(r.confidence_masks[0].numpy_view(), (W, H), interpolation=cv2.INTER_LINEAR); m = np.clip((m - 0.32) / 0.36, 0, 1); m = m * m * (3 - 2 * m)
        if self.mprev is not None: m = 0.55 * m + 0.45 * self.mprev
        self.mprev = m; return cv2.GaussianBlur(m, (0, 0), 1.2)[..., None]

    def frame(self, f720, i):
        t = i / FPS; base = grade(cv2.resize(f720, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)); m = self.person(f720, int(i * 1000 / FPS))
        d_ = dim_level(t); tint = np.float32([1 - d_ * 0.62, 1 - d_ * 0.78, 1 - d_ * 0.90]); wall = base * tint; base = base * (1 - (1 - tint) * 0.35)      # le mur s'assombrit : la lumière blanche ressort ; lui un peu moins
        back = wall.copy()
        caps = [(T_RING1, FLASH1), (T_RING2, FLASH2)]
        for T0, FL in caps:                                                             # projection lumineuse plein écran
            if 0 <= t - T0 <= FL - T0 + 0.01: capture_light(back, t - T0, t)
        draw_card(back, self.T_PRODUCT, 330, 395, 560, 700, t, *T_LISS, ph=0.3)                                          # 1 : produit
        n1 = int(len(P1) * ease_io((t - T_CLAUDE[0] - 0.35) / 1.60)); draw_card(back, tex_claude(n1, t), 540, 330, 920, 520, t, *T_CLAUDE, ph=1.1)   # 2 : prompt Claude
        draw_card(back, self.T_CROWD, 540, 400, 640, 722, t, *T_CROWD, ph=2.0)                                            # 4 : foule
        if T_CROWD[0] < t < T_CROWD[1]: euro_particles(back, t, T_CROWD[0], 540, 400, life(t, *T_CROWD))
        n2 = int(len(P2) * ease_io((t - T_PROMPT[0] - 0.30) / 1.55)); draw_card(back, tex_prompt(n2, t), 540, 340, 980, 600, t, *T_PROMPT, ph=3.0)    # 5 : prompt long
        for T0, FL in caps:                                                             # mot CAPTURE en 3D, devant le site, derrière sa tête
            if 0 <= t - T0 <= FL - T0 + 0.01: capture_fx(back, t - T0, t, int(T0 * 10))
        if T_SOCIAL[0] <= t < T_SOCIAL[1] + 0.6: draw_social(back, t, -1, back_for_beam=back)
        out = back * (1 - m) + base * m                                                  # lui par-dessus tout ce qui est derrière
        if T_SOCIAL[0] <= t < T_SOCIAL[1] + 0.6: draw_social(out, t, +1)
        tp, v = tip(t)
        for (a0, a1) in (T_LISS, (T_CLAUDE[0], 10.5), T_CROWD, (T_PROMPT[0], 20.9), (T_SOCIAL[0], T_SOCIAL[0] + 3.5)):
            if a0 <= t <= a1: add_glow_blob(out, tp[0], tp[1], 20, 0.30 * v * life(t, a0, a1), (255, 250, 245))
        hook_card(out, t)                                                                              # 0 : accroche (hook) dès que le téléphone est stable
        hero_text(out, None, t - T_VIRAL, t, VIRAL, 90, clip01((T_FINAL - 0.08 - t) / 0.25), 0.016)   # 7 : « une vidéo virale = des milliers de visiteurs »
        hero_text(out, None, t - T_FINAL, t)                                           # 8 : message final
        draw_caption(out, t)
        for FL in (FLASH1, FLASH2):                                                      # capture d'écran : flash + vignette
            if abs(t - FL) < 0.5 / FPS: self.snap[FL] = np.clip(out, 0, 255).astype(np.uint8).copy()
            flash_and_snap(out, t, FL, self.snap)
        return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--test", default=""); ap.add_argument("--out", default=""); ap.add_argument("--src", default=N2 + "/V.mov"); ap.add_argument("--range", default="", help="image_début,image_fin : ne rend que ces images (recollage d'un passage retouché)"); a = ap.parse_args()
    r0, r1 = (int(x) for x in a.range.split(",")) if a.range else (0, 10 ** 9)
    R = Renderer(); cap = cv2.VideoCapture(a.src); tests = [float(x) for x in a.test.split(",") if x]
    if tests: want = {int(round(t * FPS)): t for t in tests}; frames = {}
    enc = None
    if a.out:
        crf = os.environ.get("QCRF", "14"); pre = os.environ.get("QPRESET", "medium")
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", pre, "-crf", crf, "-pix_fmt", "yuv420p", "-an", a.out], stdin=subprocess.PIPE)
    i = max(0, r0 - 8)
    if i: cap.set(cv2.CAP_PROP_POS_FRAMES, i)
    while True:
        ok, f = cap.read()
        if not ok or i >= r1: break
        if tests:
            # il faut quand même alimenter la segmentation vidéo en continu : on saute vers les images demandées en rendant les précédentes (sans composition)
            if i in want:
                frames[i] = R.frame(f, i)
            else:
                R.person(f, int(i * 1000 / FPS))
            if i > max(want): break
        elif i < r0: R.person(f, int(i * 1000 / FPS))
        else:
            enc.stdin.write(R.frame(f, i).tobytes())
            if i % 60 == 0: print("frame", i, "/", NF, flush=True)
        i += 1
    if tests:
        os.makedirs(SP + "/n2/test", exist_ok=True)
        for k, fr in frames.items(): cv2.imwrite(f"{SP}/n2/test/t_{want[k]:05.2f}.png", fr)
        print("ok", sorted(want.values()))
    if enc: enc.stdin.close(); enc.wait()


if __name__ == "__main__":
    main()
