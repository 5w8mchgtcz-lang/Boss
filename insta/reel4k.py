"""Reel Instagram 4K (2160x3840) @nosleepinboy, DA noir / rouge / or (+ vert pour l'argent).

A partir de la vidéo Shopify (rush 576x1024 avec sous-titres incrustés et hologramme) :
  - montage resserré (12 plans) coupé dans les silences de la voix ;
  - sous-titres « un mot à la fois » repris tels quels de jarvis/soustitres2.py (Instrument Serif blanc, ombre douce, pop) ;
  - anciens sous-titres incrustés effacés (inpainting), hologramme sorti du cadre par recadrage ;
  - lumière studio : key light chaude sur le visage, décor qui tombe dans le noir, bloom + reflets anamorphiques sur les lampes ;
  - fenêtres B-roll : le plan Artlist <clips>/<nom>.mp4 s'il existe, sinon un fond bokeh flouté du décor ;
  - hook (titre d'ouverture) et CTA « PROTOCOLE » dans la DA ;
  - transitions (punch-in, whip, flash doré) et bruitages Artlist calés sur l'image ;
  - musique Artlist avec ducking sous la voix, -14 LUFS.

usage : python3 reel4k.py SRC.mp4 WORDS.json SONS_DIR FONTS_DIR OUT.mp4 [--clips DIR] [--test t1 t2 ...] [--half]
  WORDS.json : [[mot, début, fin], ...] (faster-whisper, temps de SRC)
  SONS_DIR   : whoosh1/2/3, boom, hit, ice, cash, riser, typing, pop, ping, shutter (.aac) + music.aac
  --test     : planche contact (jpg) aux temps donnés (temps du Reel) au lieu de la vidéo
  --half     : rendu 1080x1920 (aperçu rapide)
"""
import argparse, json, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS = 30
SW, SH = 576, 1024                      # rush source
PW, PH = 1080, 1920                     # résolution de travail (image)
NOIR, ROUGE, OR, OR_CLAIR, VERT, IVOIRE = (11, 10, 9), (200, 16, 46), (201, 162, 74), (226, 196, 122), (47, 191, 113), (242, 235, 221)

# ------------------------------------------------------------------ montage
# (début, fin) dans le rush, mode d'image, nom du plan B-roll (ou None), zoom, indices des mots
# mode : "full" = plan entier (avant l'hologramme) ; "crop" = recadré à gauche (l'hologramme sort du cadre) ; "broll" = fenêtre B-roll
CROP = (0, 236, 324)                     # x0, y0, largeur (hauteur = largeur * 16/9) dans le rush
SEGS = [
    dict(a=0.00, b=3.50, mode="full", z=1.00, w=(0, 11)),                       # Les gars, je suis à Marseille, j'ai commandé un petit cocktail
    dict(a=3.50, b=7.24, mode="full", z=1.10, w=(12, 22), broll=("roulette", 4.95)),   # on va tenter de rentabiliser ça avec une partie de roulette
    dict(a=7.30, b=10.34, mode="full", z=1.00, w=(23, 36), broll=("terrasse", 9.15)),                     # Non, les gars, je rigole. On va faire un business avec Claude
    dict(a=10.38, b=14.10, mode="broll", clip="terrasse", w=(37, 51)),         # J'aimerais que tu trouves un produit viral...
    dict(a=14.62, b=16.70, mode="broll", clip="semelles", w=(52, 59)),         # Les semelles Cocon, ce produit explose
    dict(a=17.32, b=18.72, mode="broll", clip="semelles", w=(64, 68), money="62 %"),   # 62 % de marge
    dict(a=21.88, b=25.20, mode="broll", clip="laptop", w=(79, 91)),           # fais-moi un site internet qui va donner aux gens envie de payer
    dict(a=26.38, b=28.24, mode="broll", clip="site", w=(92, 95)),             # Voilà ton site. Regarde.
    dict(a=29.54, b=31.02, mode="broll", clip="site", w=(98, 104)),            # le site il est banger les gars
    dict(a=46.50, b=49.04, mode="broll", clip="telephone", w=(145, 150)),      # Maintenant, poste sur tous les réseaux
    dict(a=56.50, b=57.94, mode="broll", clip="telephone", w=(172, 174), check=True),   # C'est envoyé.
    dict(a=58.28, b=60.46, mode="crop", z=1.06, w=(175, 187), kill=[(236, 352, 324, 446)]),  # C'est magnifique les gars, j'aime trop, c'est trop facile
    dict(a=60.98, b=64.50, mode="crop", z=1.00, w=(188, 203), cta=62.28, kill=[(0, 180, 324, 290)]),       # Si tu veux faire la même chose, commente PROTOCOLE et je t'envoie le guide
]
# corrections du texte (transcription automatique -> texte réel) : indice -> mot affiché ("" = fusionné avec le précédent)
FIX = {22: "roulette.", 23: "Non,", 34: "Claude.", 35: "", 36: "", 52: "Les", 53: "semelles", 54: "", 55: "Cocon,", 56: "",
       68: "marge.", 66: "de", 67: "", 196: "", 197: "PROTOCOLE", 203: "guide."}
HOOK = [("UNE BOUTIQUE SHOPIFY", False), ("AVANT LA FIN DE", False), ("MON COCKTAIL", True)]   # (ligne, mot-clé rouge)
HOOK_TAG = "02:14 · MARSEILLE"
CTA_T = 0.0                               # rempli au calcul de la timeline


def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


def ease_out(u): u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


# ------------------------------------------------------------------ timeline du Reel
def build_timeline(words):
    tl, t = [], 0.0
    for s in SEGS:
        n = int(round((s["b"] - s["a"]) * FPS)); seg = dict(s); seg["t0"] = t; seg["n"] = n; seg["t1"] = t + n / FPS
        seg["shift"] = t - s["a"]; tl.append(seg); t += n / FPS
    total = t
    # mots affichés (temps du Reel), apostrophes et tirets recollés au mot précédent
    out = []
    for seg in tl:
        i0, i1 = seg["w"]
        for i in range(i0, i1 + 1):
            w, a, b = words[i]; w = FIX.get(i, w)
            a, b = clamp(a + seg["shift"], seg["t0"], seg["t1"]), clamp(b + seg["shift"], seg["t0"], seg["t1"])
            if w == "" or (w[:1] in "'-" and out):
                if out: out[-1][0] += w; out[-1][2] = b
                continue
            out.append([w, a, b])
    disp = []
    for i, (w, a, b) in enumerate(out):
        nxt = out[i + 1][1] if i + 1 < len(out) else 1e9
        end = nxt if nxt - b <= 0.30 else b + 0.30
        disp.append((w, a, max(end, a + 0.10)))
    return tl, total, disp


# ------------------------------------------------------------------ polices et textes
class Fonts:
    def __init__(self, d):
        self.serif = f"{d}/instrument-serif/package/files/instrument-serif-latin-400-normal.woff"
        self.serif_i = f"{d}/instrument-serif/package/files/instrument-serif-latin-400-italic.woff"
        self.big = f"{d}/big-shoulders-display/package/files/big-shoulders-display-latin-900-normal.woff"
        self.mono = f"{d}/jetbrains-mono/package/files/jetbrains-mono-latin-700-normal.woff"


_lc = {}


def lucas_img(F, w, size):
    """copie exacte du rendu des sous-titres aimés (jarvis/soustitres2.py, lucas_img) ; RGBA float32, RGB non prémultiplié."""
    key = (w, size)
    if key in _lc: return _lc[key]
    f = ImageFont.truetype(F.serif, size); P = int(size * 0.42); tw = int(f.getlength(w)) + 2 * P; th = int(size * 1.6); k = size / 120.0
    org = (P, th // 2)
    sh = Image.new("L", (tw, th), 0); ImageDraw.Draw(sh).text((org[0], org[1] + 5 * k), w, font=f, fill=255, anchor="lm", stroke_width=max(1, round(2 * k)), stroke_fill=255)
    sh = np.array(sh.filter(ImageFilter.GaussianBlur(7 * k)), np.float32) / 255.0 * 0.62
    tx = Image.new("L", (tw, th), 0); ImageDraw.Draw(tx).text(org, w, font=f, fill=255, anchor="lm", stroke_width=max(1, round(k)), stroke_fill=255)
    tx = np.array(tx, np.float32) / 255.0
    a = tx + sh * (1 - tx); rgb = np.zeros((th, tw, 3), np.float32) + 255.0 * tx[..., None] / np.maximum(a, 1e-3)[..., None]
    _lc[key] = np.dstack([np.clip(rgb, 0, 255), a * 255.0]).astype(np.float32); return _lc[key]


def paste(frame, rgba, cx, cy, scale=1.0, alpha=1.0):
    """colle une image RGBA (RGB non prémultiplié, float32) centrée en (cx, cy) sur frame (RGB float32)."""
    if alpha <= 0.01: return
    if abs(scale - 1.0) > 1e-3:
        rgba = cv2.resize(rgba, (max(2, int(rgba.shape[1] * scale)), max(2, int(rgba.shape[0] * scale))), interpolation=cv2.INTER_LINEAR)
    H, W = frame.shape[:2]; h, w = rgba.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0]; al = s[..., 3:4] / 255.0 * alpha
    frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - al) + s[..., :3] * al


def text_layer(lines, W):
    """lines : liste de (texte, police, taille, couleur RGB, fond RGB|None, x_centre|None, y) -> RGBA float32 pleine largeur W, avec ombre."""
    hmax = max(y for *_, y in lines) + 400
    im = Image.new("RGBA", (W, hmax), (0, 0, 0, 0)); d = ImageDraw.Draw(im); boxes = Image.new("RGBA", (W, hmax), (0, 0, 0, 0)); db = ImageDraw.Draw(boxes)
    for txt, font, size, col, bg, cx, y in lines:
        f = ImageFont.truetype(font, size); tw = f.getlength(txt); x = (W - tw) / 2 if cx is None else cx - tw / 2
        if bg is not None:
            asc, desc = f.getmetrics(); pad = size * 0.16
            db.rectangle([x - pad * 1.4, y - asc * 0.80 - pad, x + tw + pad * 1.4, y + desc * 0.15 + pad * 0.9], fill=bg + (255,))
        d.text((x, y), txt, font=f, fill=col + (255,), anchor="ls")
    lay = Image.alpha_composite(boxes, im); a = np.array(lay, np.float32)
    sh = cv2.GaussianBlur(a[..., 3], (0, 0), W / 140.0) * 0.55
    sh = np.roll(sh, int(W / 220), axis=0)
    al = a[..., 3] / 255.0; sha = sh / 255.0 * (1 - al)
    out_a = al + sha; rgb = a[..., :3] * (al / np.maximum(out_a, 1e-4))[..., None]
    return np.dstack([rgb, out_a * 255.0]).astype(np.float32)


# ------------------------------------------------------------------ image : nettoyage du rush
def read_segment(src, a, n):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    k = len(p) // (SW * SH * 3); fr = np.frombuffer(p[: k * SW * SH * 3], np.uint8).reshape(k, SH, SW, 3)
    if k < n: fr = np.concatenate([fr, np.repeat(fr[-1:], n - k, 0)])
    return fr


def clean(fr, src_t, kill=()):
    """efface les anciens sous-titres incrustés (blanc pur, bande horizontale qui dépend du moment) + zones à supprimer."""
    y0, y1 = (int(.44 * SH), int(.61 * SH)) if src_t < 10.36 else (int(.62 * SH), int(.76 * SH))
    band = fr[y0:y1]; mn = band.min(2).astype(np.int16); mx = band.max(2).astype(np.int16)
    g = band.mean(2).astype(np.uint8); th = cv2.morphologyEx(g, cv2.MORPH_TOPHAT, np.ones((11, 11), np.uint8)).astype(np.int16)
    m = (((mn > 150) & (mx - mn < 75)) | ((th > 28) & (mx - mn < 90) & (mn > 95))).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((9, 9), np.uint8)); mask = np.zeros((SH, SW), np.uint8); mask[y0:y1] = m
    for (xa, ya, xb, yb) in kill: mask[ya:yb, xa:xb] = 255
    if 9.3 < src_t < 10.36:                                          # transition de l'ancien montage : petit texte déjà en bas
        b2 = fr[int(.62 * SH):int(.76 * SH)]; mn2 = b2.min(2).astype(np.int16); mx2 = b2.max(2).astype(np.int16)
        m2 = cv2.dilate(((mn2 > 150) & (mx2 - mn2 < 75)).astype(np.uint8) * 255, np.ones((9, 9), np.uint8)); mask[int(.62 * SH):int(.76 * SH)] |= m2
    if mask.any(): fr = cv2.inpaint(np.ascontiguousarray(fr), mask, 6, cv2.INPAINT_TELEA)
    return fr


def frame_view(fr, mode, z, face):
    """recadrage 9:16 dans le rush -> image de travail PW x PH (float32 RGB 0..255)."""
    if mode == "full": x0, y0, w = 0.0, 0.0, float(SW)
    else: x0, y0, w = map(float, CROP)
    h = w * 16 / 9; fx, fy = x0 + face[0] * w, y0 + face[1] * h
    w2, h2 = w / z, h / z; cx = clamp(fx, x0 + w2 / 2, x0 + w - w2 / 2); cy = clamp(fy, y0 + h2 / 2, y0 + h - h2 / 2)
    M = np.float32([[PW / w2, 0, -(cx - w2 / 2) * PW / w2], [0, PH / h2, -(cy - h2 / 2) * PH / h2]])
    return cv2.warpAffine(fr, M, (PW, PH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT).astype(np.float32)


def bokeh_bg(fr):
    """fond de secours d'une fenêtre B-roll : le décor (auvent rouge, lampes) très flou, hologramme cyan éteint."""
    im = cv2.resize(fr, (PW // 4, PH // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    hsv = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    cy = ((hsv[..., 0] > 80) & (hsv[..., 0] < 115) & (hsv[..., 1] > 50)).astype(np.float32)
    wh = ((hsv[..., 1] < 70) & (hsv[..., 2] > 150)).astype(np.float32)          # cartes blanches de l'ancien montage
    cy = cv2.GaussianBlur(np.maximum(cy, wh), (0, 0), 6); im = im * (1 - 0.92 * np.clip(cy * 2, 0, 1))[..., None]
    im = cv2.GaussianBlur(im, (0, 0), 7); im = cv2.resize(im, (PW, PH), interpolation=cv2.INTER_CUBIC)
    return im * 0.72


_caps = {}


def clip_frame(clips, name, tl):
    path = f"{clips}/{name}.mp4" if clips else None
    if not path or not os.path.exists(path): return None
    if name not in _caps: _caps[name] = cv2.VideoCapture(path)
    c = _caps[name]; n = max(1, int(c.get(cv2.CAP_PROP_FRAME_COUNT))); fps = c.get(cv2.CAP_PROP_FPS) or 30
    c.set(cv2.CAP_PROP_POS_FRAMES, int(tl * fps) % n); ok, f = c.read()
    if not ok: return None
    f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); h, w = f.shape[:2]; k = max(PW / w, PH / h)
    f = cv2.resize(f, (int(w * k + .5), int(h * k + .5)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4)
    y0, x0 = (f.shape[0] - PH) // 2, (f.shape[1] - PW) // 2
    return f[y0:y0 + PH, x0:x0 + PW].astype(np.float32)


# ------------------------------------------------------------------ lumière studio + étalonnage
YY, XX = np.mgrid[0:PH, 0:PW].astype(np.float32)


def radial(cx, cy, rx, ry):
    return np.exp(-(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2))


VIG = np.clip(1.0 - 0.55 * (((XX - PW / 2) / (PW * 0.75)) ** 2 + ((YY - PH * 0.45) / (PH * 0.70)) ** 2), 0.35, 1.0)


def studio_light(im, face_px, key=1.0):
    """key light chaude sur le visage, fill doux, décor qui tombe, bloom doré + reflets anamorphiques, noirs « nuit »."""
    x = im / 255.0
    if face_px is not None:
        fx, fy = face_px
        k = radial(fx + PW * 0.05, fy - PH * 0.01, PW * 0.30, PH * 0.17)          # key : légèrement de face-côté, au niveau du visage
        body = radial(fx + PW * 0.10, fy + PH * 0.20, PW * 0.55, PH * 0.30)       # fill sur le buste
        gain = (0.70 + 0.30 * np.maximum(body * 0.85, k)) * (1.0 + 0.32 * key * k)
        x = x * gain[..., None]
        x = x + (k * 0.035 * key)[..., None] * np.array([1.0, 0.78, 0.45], np.float32)   # chaleur de la key (or)
    x = x * VIG[..., None]
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hi = np.clip((lum - 0.62) / 0.38, 0, 1) ** 1.5
    small = cv2.resize(hi, (PW // 4, PH // 4), interpolation=cv2.INTER_AREA)
    bloom = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (PW, PH))
    streak = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigmaX=60, sigmaY=1.2), (PW, PH))
    x = x + bloom[..., None] * np.array([0.55, 0.40, 0.20], np.float32) * 0.55 + streak[..., None] * np.array([0.95, 0.70, 0.35], np.float32) * 0.35
    # courbe en S douce, noirs relevés vers le noir nuit (#0B0A09), hautes lumières ivoire
    x = np.clip(x, 0, 1.4); x = x / (1 + 0.18 * x)
    x = 0.5 + (x - 0.5) * 1.12; x = np.clip(x, 0, 1)
    x = x * x * (3 - 2 * x) * 0.35 + x * 0.65
    lum = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = lum + (x - lum) * 1.08                                                   # un peu plus de rouge / or
    base = np.array(NOIR, np.float32) / 255.0
    x = base + x * (1 - base)
    return np.clip(x * 255.0, 0, 255)


# ------------------------------------------------------------------ incrustations (dessinées en 4K)
class Overlays:
    def __init__(self, F, W, H):
        self.F, self.W, self.H, s = F, W, H, W / 1080.0
        self.s = s
        L = []; y = int(330 * s)
        L.append((HOOK_TAG, F.mono, int(40 * s), OR_CLAIR, NOIR, None, y)); y += int(140 * s)
        for txt, key in HOOK:
            L.append((txt, F.big, int(112 * s), IVOIRE, ROUGE if key else None, None, y)); y += int(116 * s)
        self.hook = text_layer(L, W)
        self.cta = text_layer([("commente", F.serif_i, int(84 * s), IVOIRE, None, None, int(1010 * s)),
                               ("PROTOCOLE", F.big, int(200 * s), OR_CLAIR, None, None, int(1200 * s)),
                               ("je t'envoie le guide", F.serif_i, int(66 * s), IVOIRE, None, None, int(1310 * s))], W)
        self.money = {}
        self.handle = text_layer([("@nosleepinboy", F.mono, int(28 * s), OR, None, None, int(60 * s))], W)

    def money_img(self, txt):
        if txt not in self.money:
            s = self.s
            self.money[txt] = text_layer([(txt, self.F.big, int(330 * s), VERT, None, None, int(380 * s)),
                                          ("de marge", self.F.serif_i, int(84 * s), IVOIRE, None, None, int(500 * s))], self.W)
        return self.money[txt]


def draw_check(fr, cx, cy, r, u, s):
    """coche verte dans un cercle (C'est envoyé)."""
    if u <= 0: return
    ov = np.zeros(fr.shape[:2], np.float32)
    cv2.circle(ov, (int(cx), int(cy)), int(r), 1.0, int(10 * s), cv2.LINE_AA)
    p = [(cx - r * .45, cy + r * .02), (cx - r * .12, cy + r * .34), (cx + r * .48, cy - r * .32)]
    k = clamp(u * 1.6)
    if k > 0:
        a = np.array(p[0]); b = np.array(p[1]); c = np.array(p[2])
        e1 = a + (b - a) * clamp(k * 2); cv2.line(ov, tuple(map(int, a)), tuple(map(int, e1)), 1.0, int(14 * s), cv2.LINE_AA)
        if k > .5: e2 = b + (c - b) * clamp((k - .5) * 2); cv2.line(ov, tuple(map(int, b)), tuple(map(int, e2)), 1.0, int(14 * s), cv2.LINE_AA)
    sc = 0.85 + 0.15 * ease_out_back(u * 3); M = cv2.getRotationMatrix2D((cx, cy), 0, sc); ov = cv2.warpAffine(ov, M, (fr.shape[1], fr.shape[0]))
    glow = cv2.GaussianBlur(ov, (0, 0), 18 * s)
    a = np.clip(ov, 0, 1)[..., None] * clamp(u * 4)
    fr[:] = fr * (1 - a) + np.array(VERT, np.float32) * a + glow[..., None] * np.array(VERT, np.float32) * 0.5 * clamp(u * 4)


# ------------------------------------------------------------------ rendu
def render(args):
    words = json.load(open(args.words)); F = Fonts(args.fonts)
    tl, total, disp = build_timeline(words)
    W, H = (PW, PH) if args.half else (2160, 3840); s = W / 1080.0
    OV = Overlays(F, W, H)
    print(f"durée {total:.2f} s, {len(disp)} mots, {W}x{H}")
    for g in tl: print(f"  {g['t0']:6.2f}-{g['t1']:6.2f}  {g['mode']:5s} {g.get('clip') or (g.get('broll') or ('',))[0]}")
    cuts = [g["t0"] for g in tl[1:]]
    kinds = {}                                       # type de transition à chaque coupe
    for i, g in enumerate(tl[1:], 1):
        p = tl[i - 1]; kinds[round(g["t0"], 3)] = "whip" if (p["mode"] == "broll") != (g["mode"] == "broll") else "punch"
    grain = [np.random.default_rng(i).normal(0, 1, (H // 2, W // 2)).astype(np.float32) for i in range(6)]
    grain = [cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * 4.0 for g in grain]
    FACE = {"full": (0.20, 0.42), "crop": (0.30, 0.30)}

    def frame_at(seg, j, raw, bg_cache):
        t = seg["t0"] + j / FPS; src_t = seg["a"] + j / FPS
        mode = seg["mode"]; br = seg.get("broll"); clipname = seg.get("clip")
        if br and t >= br[1] + seg["shift"]: mode, clipname = "broll", br[0]
        if mode == "broll":
            c = clip_frame(args.clips, clipname, t - seg["t0"])
            if c is None:
                im = bokeh_bg(raw[j]); zz = 1.0 + 0.04 * (j / max(1, seg["n"]))
                M = cv2.getRotationMatrix2D((PW / 2, PH / 2), 0, zz); im = cv2.warpAffine(im, M, (PW, PH), borderMode=cv2.BORDER_REFLECT)
                return studio_light(im, None)
            zz = 1.0 + 0.05 * (j / max(1, seg["n"])); M = cv2.getRotationMatrix2D((PW / 2, PH / 2), 0, zz)
            return studio_light(cv2.warpAffine(c, M, (PW, PH), borderMode=cv2.BORDER_REFLECT), (PW * .5, PH * .45), key=0.3)
        fr = clean(raw[j], src_t, seg.get("kill", ()))
        z = seg.get("z", 1.0) * (1.0 + 0.025 * (j / max(1, seg["n"])))          # léger push-in continu
        face = FACE[mode]; im = frame_view(fr, mode, z, face)
        return studio_light(im, (face[0] * PW, face[1] * PH))

    def transition(im, t):
        """punch : zoom-blur 3 images ; whip : filé horizontal + flash doré 4 images de part et d'autre de la coupe."""
        for c in cuts:
            d = t - c; k = kinds[round(c, 3)]
            if k == "punch" and -2 / FPS <= d < 3 / FPS:
                u = 1 - abs(d) * FPS / 3; sc = 1 + 0.06 * u
                acc = np.zeros_like(im)
                for q in range(5):
                    M = cv2.getRotationMatrix2D((PW / 2, PH * .42), 0, 1 + (sc - 1) * q / 4); acc += cv2.warpAffine(im, M, (PW, PH), borderMode=cv2.BORDER_REFLECT)
                im = acc / 5
            if k == "whip" and -4 / FPS <= d < 4 / FPS:
                u = 1 - abs(d) * FPS / 4.5; sh = int(PW * 0.18 * u * (1 if d < 0 else -1))
                im = np.roll(im, sh, axis=1); kk = int(1 + 90 * u) | 1
                im = cv2.blur(im, (kk, 1))
                leak = radial(PW * (0.5 - d * 6), PH * 0.35, PW * 0.6, PH * 0.5)[..., None] * np.array([255, 190, 110], np.float32) * 0.55 * u
                im = im + leak
        return np.clip(im, 0, 255)

    def overlays(img, t, seg):
        # sous-titres (un mot à la fois, pop) : même rendu que soustitres2.py, à l'échelle
        cy = 1010 * s * (1920 / 1920) if seg["mode"] != "crop" else 1010 * s
        cta_on = seg.get("cta") is not None and t >= seg["cta"] + seg["shift"] - 0.05
        for w, a, b in ([] if cta_on else disp):
            if a <= t < b:
                u = (t - a) / 0.09; sc = 0.80 + 0.20 * ease_out_back(u); al = clamp((t - a) / 0.05) * clamp((b - t) / 0.05)
                paste(img, lucas_img(F, w, int(120 * s)), 560 * s, cy, sc, al); break
        if t < 3.4:                                                        # hook
            u = ease_out(t / 0.35); al = clamp(t / 0.12) * clamp((3.4 - t) / 0.2)
            paste(img, OV.hook, W / 2, OV.hook.shape[0] / 2 - (1 - u) * 40 * s, 1.0, al)
        if seg.get("money") and t >= seg["t0"] + 0.03:                     # 62 % en vert
            u = (t - seg["t0"] - 0.03) / 0.25; m = OV.money_img(seg["money"])
            paste(img, m, W / 2, m.shape[0] / 2, 0.7 + 0.3 * ease_out_back(u), clamp(u * 3))
        if seg.get("check"):
            draw_check(img, W / 2, 560 * s, 120 * s, (t - seg["t0"]) / 0.5, s)
        if seg.get("cta") is not None:
            tc = seg["cta"] + seg["shift"]
            if t >= tc - 0.05:
                u = (t - tc + 0.05) / 0.30
                paste(img, OV.cta, W / 2, OV.cta.shape[0] / 2 + (1 - ease_out(u)) * 30 * s, 0.9 + 0.1 * ease_out_back(u), clamp(u * 2.5))
        paste(img, OV.handle, W / 2, H - 330 * s, 1.0, 0.85)
        return img

    def finish(im, t, fi):
        img = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4) if (W, H) != (PW, PH) else im.copy()
        if W != PW:
            bl = cv2.GaussianBlur(img, (0, 0), 1.6); img = img + (img - bl) * 0.55              # netteté après agrandissement
        seg = next(g for g in tl if g["t0"] - 1e-6 <= t < g["t1"] + 1e-6)
        img = overlays(img, t, seg)
        img = img + grain[fi % 6][..., None]
        return np.clip(img, 0, 255).astype(np.uint8)

    if args.test:
        tiles = []
        for tt in args.test:
            seg = next(g for g in tl if g["t0"] <= tt < g["t1"]); j = int((tt - seg["t0"]) * FPS)
            raw = read_segment(args.src, seg["a"], seg["n"]); im = transition(frame_at(seg, j, raw, {}), tt)
            img = finish(im, tt, j); sm = cv2.resize(img, (540, 960), interpolation=cv2.INTER_AREA)
            cv2.putText(sm, f"{tt:.2f}", (8, 28), 0, 0.8, (255, 255, 0), 2); tiles.append(sm)
        rows = [np.hstack(tiles[i:i + 6] + [np.zeros_like(tiles[0])] * (6 - len(tiles[i:i + 6]))) for i in range(0, len(tiles), 6)]
        cv2.imwrite(args.out, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("planche", args.out); return

    def encode(path, segs):
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
                                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", path], stdin=subprocess.PIPE)
        for seg in segs:
            raw = read_segment(args.src, seg["a"], seg["n"]); cache = {}
            for j in range(seg["n"]):
                t = seg["t0"] + j / FPS; fi = int(round(t * FPS))
                im = transition(frame_at(seg, j, raw, cache), t)
                enc.stdin.write(finish(im, t, fi).tobytes())
                if j % 30 == 0: print(f"  plan {tl.index(seg)} : {j}/{seg['n']} images", flush=True)
        enc.stdin.close(); enc.wait()

    if args.seg is not None:                                     # un seul plan (rendu parallèle)
        encode(f"{args.out}.seg{args.seg:02d}.mp4", [tl[args.seg]]); print("ok plan", args.seg); return
    aud = f"{args.out}.wav"; build_audio(args, tl, total, disp, aud)
    jobs = max(1, args.jobs); procs = []
    for i in range(len(tl)):
        cmd = [sys.executable, os.path.abspath(__file__), args.src, args.words, args.snd, args.fonts, args.out, "--seg", str(i)] + \
              (["--clips", args.clips] if args.clips else []) + (["--half"] if args.half else [])
        procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL))
        while sum(p.poll() is None for p in procs) >= jobs: __import__("time").sleep(1)
    for p in procs: p.wait()
    bad = [i for i, p in enumerate(procs) if p.returncode != 0]
    if bad: sys.exit(f"plans en échec : {bad} (relancer avec --seg N)")
    lst = f"{args.out}.txt"
    with open(lst, "w") as f:
        for i in range(len(tl)): f.write(f"file '{os.path.abspath(args.out)}.seg{i:02d}.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", args.out], check=True)
    for i in range(len(tl)): os.unlink(f"{args.out}.seg{i:02d}.mp4")
    os.unlink(lst); print("ok", args.out)


# ------------------------------------------------------------------ son
SR = 48000


def dec(path, ss=0.0, t=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ss)] + (["-t", str(t)] if t else []) + ["-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()


def build_audio(args, tl, total, disp, out):
    from scipy import signal
    N = int(total * SR) + 1; voice = np.zeros(N, np.float32)
    for g in tl:
        a = dec(args.src, g["a"], g["n"] / FPS)[: int(g["n"] / FPS * SR)]; f = int(0.015 * SR)
        a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); i = int(g["t0"] * SR); voice[i:i + len(a)] += a[: N - i]
    # voix : passe-haut, présence, compression douce
    voice = signal.sosfilt(signal.butter(2, 85, "hp", fs=SR, output="sos"), voice)
    env = np.sqrt(signal.sosfilt(signal.butter(1, 12, "lp", fs=SR, output="sos"), voice ** 2) + 1e-9)
    voice = voice * np.clip((0.10 / (env + 1e-6)) ** 0.4, 0.6, 2.6)
    voice = voice + 0.15 * signal.sosfilt(signal.butter(2, [2500, 6000], "bp", fs=SR, output="sos"), voice)
    voice = np.tanh(voice * 1.2) * 0.85
    snd = lambda n: dec(f"{args.snd}/{n}.aac")
    S = {k: snd(k) for k in ["whoosh1", "whoosh2", "whoosh3", "boom", "hit", "ice", "cash", "riser", "typing", "pop", "ping", "shutter"]}
    for k in S: S[k] = S[k] / (np.abs(S[k]).max() + 1e-9)
    mus = dec(f"{args.snd}/music.aac", 18.95, total + 1)[:N]; music = np.zeros(N, np.float32); music[:len(mus)] = mus; music /= np.abs(music).max() + 1e-9
    venv = np.sqrt(np.convolve(voice ** 2, np.ones(int(.08 * SR)) / int(.08 * SR), "same"))
    duck = signal.sosfilt(signal.butter(1, 5, "lp", fs=SR, output="sos"), 1 - 0.62 * np.clip(venv / 0.06, 0, 1))
    tt = np.arange(N) / SR; fade = np.clip(tt / 0.05, 0, 1) * np.clip((total - tt) / 1.2, 0, 1)
    mix = voice + music * duck * fade * 0.26
    sfx = np.zeros(N, np.float32)

    def put(name, t, g, align="start", maxd=None):
        x = S[name]
        if maxd: x = x[: int(maxd * SR)].copy(); k = int(.08 * SR); x[-k:] *= np.linspace(1, 0, k)
        off = 0
        if align == "peak": sm = np.convolve(np.abs(x), np.ones(480) / 480, "same"); off = int(np.argmax(sm))
        i = int(t * SR) - off
        if i < 0: x = x[-i:]; i = 0
        j = min(N, i + len(x)); sfx[i:j] += x[: j - i] * g

    def word_t(prefix, after=0.0):
        for w, a, b in disp:
            if a >= after and w.lower().startswith(prefix.lower()): return a
        return None

    put("boom", 0.0, 0.55, "peak", 2.5); put("shutter", 0.02, 0.35)
    tc = word_t("cocktail"); put("ice", tc + 0.05, 0.45) if tc else None
    rb = tl[1]; t_r = rb["broll"][1] + rb["shift"]
    put("whoosh2", t_r - 0.10, 0.40, "peak"); put("hit", t_r - 0.20, 0.25, "start", 3.0)  # roulette : la bille, puis l'impact du « je rigole »
    for i, g in enumerate(tl[1:], 1):
        p = tl[i - 1]; whip = (p["mode"] == "broll") != (g["mode"] == "broll")
        if whip: put(["whoosh1", "whoosh3"][i % 2], g["t0"], 0.42, "peak")
        else: put("whoosh2", g["t0"], 0.22, "peak")
    for g in tl:
        if g.get("clip") in ("terrasse", "laptop"): put("typing", g["t0"] + 0.15, 0.16, "start", min(2.6, g["n"] / FPS - 0.3))
        if g.get("money"): put("cash", g["t0"] + 0.02, 0.55); put("boom", g["t0"], 0.30, "peak", 1.5)
        if g.get("clip") == "site": put("ping", g["t0"] + 0.05, 0.40)
        if g.get("check"): put("ping", g["t0"] + 0.05, 0.40); put("cash", g["t0"] + 0.35, 0.35)
        if g.get("clip") == "telephone" and not g.get("check"):
            for q in range(3): put("pop", g["t0"] + 0.9 + 0.32 * q, 0.30)
        if g.get("cta") is not None:
            tc = g["cta"] + g["shift"]; put("riser", tc - 1.4, 0.18, "start", 1.4); put("boom", tc, 0.50, "peak", 2.5); put("shutter", tc, 0.25)
    t_roul = word_t("roulette")
    if t_roul: S["roul"] = dec(f"{args.snd}/roulette.aac"); S["roul"] /= np.abs(S["roul"]).max() + 1e-9; put("roul", t_r, 0.40, "start", 1.6)
    mix = mix + sfx * 0.9
    st = np.stack([mix, mix], 1) * 0.7
    tmp = out + ".pre.wav"
    with wave.open(tmp, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af, "-ar", str(SR), out], check=True); os.unlink(tmp)
    print("son ok", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("src", "words", "snd", "fonts", "out"): ap.add_argument(k)
    ap.add_argument("--clips"); ap.add_argument("--test", type=float, nargs="*"); ap.add_argument("--half", action="store_true")
    ap.add_argument("--seg", type=int); ap.add_argument("--jobs", type=int, default=4)
    render(ap.parse_args())
