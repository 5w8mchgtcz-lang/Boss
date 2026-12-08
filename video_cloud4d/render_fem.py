"""Cloud 4D – étape 2 : rendu image par image 1080x1920 30 fps (d'après video_v9/render.py, sans détourage).
Plans courts avec zoom lent, plans plein écran (zoom-flou + RVB + glitch + flash), cartes ✓, sous-titres pop,
micro-glitch à chaque coupe, CTA final, grain léger.
usage: python3 -I render.py <clips_dir> <timing.json> <out_noaudio.mp4> [a b pas]   (a b = images de test -> PNG)"""
import sys, os, math, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"; FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
SERIF_I = "/home/user/Boss/video_cloud4d/charte_nosleepinboy/fonts/instrument-serif-italic.ttf"
FSB = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
STYLES = {
 # blush : serif italique, crème + rose poudré, halo doux
 "blush": dict(f=SERIF_I, size=136, minsz=80, lower=True, track=0, txt=(255, 248, 250), key=(255, 170, 208), stroke=4, strokec=(120, 28, 70),
               shadow=(110, 20, 62, 175), glow=(255, 170, 210, 120), card=(255, 246, 249, 245), accent=(255, 128, 176), ink=(112, 28, 66),
               cardf=SERIF_I, big=SERIF_I, bigc=(255, 232, 242), tint=(255, 196, 220), tintk=.16, lift=14, sat=.9, bloom=.32),
 # rose : sans fine capitales espacées façon lingerie, blanc + rose vif
 "rose": dict(f=SERIF_I, size=136, minsz=80, lower=True, track=0, txt=(255, 226, 238), key=(255, 112, 176), stroke=4, strokec=(130, 20, 78),
              shadow=(120, 16, 70, 170), glow=(255, 105, 175, 95), card=(255, 255, 255, 245), accent=(255, 92, 160), ink=(98, 22, 62),
              cardf=SERIF_I, big=SERIF_I, bigc=(255, 214, 232), tint=(255, 150, 190), tintk=.13, lift=10, sat=.95, bloom=.26),
 # pop : texte rose vif, contour blanc, esprit sticker girly
 "pop": dict(f=SERIF_I, size=140, minsz=84, lower=True, track=0, txt=(255, 84, 156), key=(255, 255, 255), stroke=8, strokec=(255, 255, 255),
             keystroke=(255, 70, 150), shadow=(255, 90, 160, 130), glow=None, card=(255, 255, 255, 250), accent=(255, 84, 156), ink=(160, 20, 90),
             cardf=SERIF_I, big=SERIF_I, bigc=(255, 84, 156), bigs=(255, 255, 255), tint=(255, 180, 210), tintk=.12, lift=8, sat=1.0, bloom=.2),
}
STY = STYLES[os.environ.get("FEM", "blush")]
CD, TJ, OUT = sys.argv[1:4]
T = json.load(open(TJ)); EV = T["events"]; CH = T["chunks"]; SH = T["shots"]; CUTS = T["cuts"]
NF = int(round(T["total"] * FPS))
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"; FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
YEL = (255, 222, 0)
CAPY = int(os.environ.get('CAPY', 1390)); CARDY = int(os.environ.get('CARDY', 300)); CTAY = int(os.environ.get('CTAY', 1020))   # Reels : CAPY=1200 CARDY=420 CTAY=800 (zones sûres)
KEY = {"CARTON", "ZÉRO", "FEU", "NUAGE", "MOUSSE", "MÉMOIRE", "RESPIRE", "35", "46", "BASKETS", "TROIS", "10", "97",
       "OFFERTE", "LIEN", "DESSOUS", "AMORTI", "SOUTIEN"}
def ease_out(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def ease_in(x): x = min(max(x, 0), 1); return x ** 3
def font(sz, f=FB): return ImageFont.truetype(f, int(sz))
def fit(text, maxw, sz, minsz=40, f=FB):
    while sz > minsz and font(sz, f).getlength(text) > maxw: sz -= 2
    return sz
# ---------------- lecture des plans
CAPS = {}
IMGS = {}
CROPB = {"compar": .12, "hero1": .12, "hero2": .12}                 # visuels boutique : bandeau « Livraison offerte · Retours » retiré
def cover(f):
    h, w = f.shape[:2]; s = max(W / w, H / h)
    f = cv2.resize(f, (int(w * s + .5), int(h * s + .5)), interpolation=cv2.INTER_AREA)
    y0, x0 = (f.shape[0] - H) // 2, (f.shape[1] - W) // 2
    return f[y0:y0 + H, x0:x0 + W].astype(np.float32)
def contain(f):
    bg = cv2.GaussianBlur(cover(f), (0, 0), 30) * .75
    h, w = f.shape[:2]; s = min(900 / w, 1130 / h)                     # image entière en haut, sous-titres libres en bas
    g = cv2.resize(f, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA).astype(np.float32)
    y0, x0 = 170, (W - g.shape[1]) // 2; bg[y0:y0 + g.shape[0], x0:x0 + g.shape[1]] = g; return bg
def still(name, fit):
    k = (name, fit)
    if k not in IMGS:
        f = cv2.imread(f"{CD}/{name}.png")
        if name.split("/")[-1] in CROPB: f = f[: int(f.shape[0] * (1 - CROPB[name.split("/")[-1]]))]   # retire le bandeau texte du bas
        IMGS[k] = contain(f) if fit else cover(f)
    return IMGS[k]
def clip_frame(name, tl):
    path = f"{CD}/{name}.mp4"
    if name not in CAPS:
        c = cv2.VideoCapture(path); CAPS[name] = [c, c.get(cv2.CAP_PROP_FPS) or 24, int(c.get(cv2.CAP_PROP_FRAME_COUNT)), -1, None]
    st = CAPS[name]; c, fps, n, last, img = st
    k = int(tl * fps); k = k % (2 * n - 2) if n > 2 else 0; k = k if k < n else 2 * n - 2 - k      # aller-retour si trop court
    if k != last:
        if k != last + 1: c.set(cv2.CAP_PROP_POS_FRAMES, k)
        ok, f = c.read()
        if ok: st[4] = f
        st[3] = k
    f = st[4]; h, w = f.shape[:2]; s = max(W / w, H / h)
    f = cv2.resize(f, (int(w * s + .5), int(h * s + .5)), interpolation=cv2.INTER_CUBIC)
    y0, x0 = (f.shape[0] - H) // 2, (f.shape[1] - W) // 2
    return f[y0:y0 + H, x0:x0 + W].astype(np.float32)
def zoom(img, s):
    if abs(s - 1) < 1e-3: return img
    h, w = int(H / s), int(W / s); y0, x0 = (H - h) // 2, (W - w) // 2
    return cv2.resize(img[y0:y0 + h, x0:x0 + w], (W, H), interpolation=cv2.INTER_LINEAR)
def zoomblur(img, s, amt=.07): return (zoom(img, s) + zoom(img, s * (1 + amt)) + zoom(img, s * (1 - amt * .6))) / 3
def rgb_split(img, px):
    px = int(px)
    if px <= 0: return img
    o = img.copy(); o[..., 0] = np.roll(img[..., 0], px, 1); o[..., 2] = np.roll(img[..., 2], -px, 1); return o
def slices(img, rng, n, mx):
    o = img.copy()
    for _ in range(n):
        y = rng.integers(0, H - 80); h = rng.integers(20, 140); o[y:y + h] = np.roll(img[y:y + h], int(rng.integers(-mx, mx)), 1)
    return o
def _rgb_nop(img, px): return img
def _slices_nop(img, rng, n, mx): return img
rgb_split = _rgb_nop; slices = _slices_nop                                   # pas de glitch : douceur
def flash(img, a): return img * (1 - a * .5) + np.array([245, 232, 238], np.float32)[::-1] * a * .5 if a > 0 else img
def shot_frame(t):
    for s in SH:
        if s["t0"] <= t < s["t1"] or s is SH[-1]:
            u = (t - s["t0"]) / max(1e-3, s["t1"] - s["t0"]); z = s["z0"] + (s["z1"] - s["z0"]) * (u * u * (3 - 2 * u))
            if s["clip"].startswith("il/"): f = still(s["clip"], s.get("fit", 0))
            elif "+" in s["clip"]:                                                  # écran partagé : gauche + droite
                a, b = s["clip"].split("+"); tl = s["cin"] + (t - s["t0"]) * s.get("spd", 1.0)
                fa, fb = clip_frame(a, tl), clip_frame(b, s.get("cin2", s["cin"]) + (t - s["t0"]) * s.get("spd", 1.0))
                f = np.concatenate([fa[:, 270:810], fb[:, 270:810]], 1); f[:, 537:543] = 255
            else: f = clip_frame(s["clip"], s["cin"] + (t - s["t0"]) * s.get("spd", 1.0))
            f = np.clip((f - 128) * 1.06 + 128 + 2, 0, 255)                     # léger punch
            return zoom(f, z)
# ---------------- textes
def paste_rgba(img, arr, cx, cy):
    h, w = arr.shape[:2]; x, y = int(cx - w / 2), int(cy - h / 2)
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, W), min(y + h, H)
    a = arr[y0 - y: y1 - y, x0 - x: x1 - x]; al = a[..., 3:4].astype(np.float32) / 255
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - al) + a[..., 2::-1] * al; return img
TXT = {}
def big_text(text, sz=190):
    if text in TXT: return TXT[text]
    if STY["lower"]: text = text.lower()
    lines = text.split("|"); sz = int(sz * (STY["size"] / 96) * .78) if STY["f"] != FB and STY["big"] != FB else sz
    sz = min(fit(l, 960, sz, 40, STY["big"]) for l in lines); f = font(sz, STY["big"]); st = STY.get("bigs") and max(8, sz // 9) or max(2, sz // 40)
    lh = int(sz * 1.12); im = Image.new("RGBA", (W, lh * len(lines) + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((W // 2, 40 + lh * i + lh // 2), l, font=f, fill=STY["bigc"] + (255,), anchor="mm", stroke_width=st, stroke_fill=(STY.get("bigs") or STY["strokec"]) + (255,))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste(STY["shadow"][:3] + (150,), (0, 0), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(14))
    sh.alpha_composite(im); TXT[text] = np.array(sh); return TXT[text]
CAP = {}
def cap_img(ci):
    if ci in CAP: return CAP[ci]
    raw = CH[ci]["words"]; words = [w.lstrip("*") for w in raw]; keyflag = [(rw.startswith("*") or w.strip(",.?!'") in KEY) for w, rw in zip(words, raw)]
    if STY["lower"]: words = [w.lower() for w in words]
    trk = STY["track"]; fnt = STY["f"]
    def wlen(f, w): return f.getlength(w) + trk * max(0, len(w) - 1)
    sz = STY["size"]
    while sz > STY["minsz"] and (sum(wlen(font(sz, fnt), w) for w in words) + font(sz, fnt).getlength(" ") * (len(words) - 1) + trk * 2) > 940: sz -= 2
    f = font(sz, fnt); sp = f.getlength(" ") + trk * 2; stroke = STY["stroke"]
    ws = [wlen(f, w) for w in words]; tw = int(sum(ws) + sp * (len(words) - 1)); pad = 70
    im = Image.new("RGBA", (tw + 2 * pad, int(sz * 1.7)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = pad
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    gl = Image.new("RGBA", im.size, (0, 0, 0, 0)); dg = ImageDraw.Draw(gl)
    def put(dr, w, x, fill, **kw):
        if trk == 0: dr.text((x, sz * .25), w, font=f, fill=fill, **kw); return
        xx = x
        for ch in w: dr.text((xx, sz * .25), ch, font=f, fill=fill, **kw); xx += f.getlength(ch) + trk
    for w, wl, k in zip(words, ws, keyflag):
        col = STY["key"] if k else STY["txt"]; sc = (STY.get("keystroke") if k and STY.get("keystroke") else STY["strokec"])
        put(ds, w, x, STY["shadow"], stroke_width=stroke + 3)
        if STY["glow"]: put(dg, w, x, STY["glow"], stroke_width=stroke + 9)
        put(d, w, x, col + (255,), stroke_width=stroke, stroke_fill=sc + (255,)); x += wl + sp
    sh = sh.filter(ImageFilter.GaussianBlur(9)); out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    if STY["glow"]: out.alpha_composite(gl.filter(ImageFilter.GaussianBlur(16)))
    out.alpha_composite(sh); out.alpha_composite(im); CAP[ci] = np.array(out); return CAP[ci]
def draw_caption(img, t):
    for i, c in enumerate(CH):
        if c["t0"] <= t < c["t1"]:
            a = cap_img(i); age = t - c["t0"]
            s = 1.0 if age > .17 else (.82 + .34 * ease_out(age / .1) if age < .1 else 1.16 - .16 * ((age - .1) / .07))
            if abs(s - 1) > .005: a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
            return paste_rgba(img, a, W // 2, CAPY)
    return img
CARD = {}
def check_img(label):
    if label in CARD: return CARD[label]
    label = label.lower() if STY["lower"] else label
    sz = fit(label, 700, 82 if STY["cardf"] == SERIF_I else 70, 30, STY["cardf"]); f = font(sz, STY["cardf"]); tw = f.getlength(label); cw = int(tw + 200)
    lay = Image.new("RGBA", (cw + 40, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); mid = 110
    d.rounded_rectangle([20, mid - 82, 20 + cw, mid + 82], 82, fill=STY["card"], outline=STY["accent"] + (110,), width=3)
    ccx = 20 + 92; d.ellipse([ccx - 50, mid - 50, ccx + 50, mid + 50], fill=STY["accent"] + (255,))
    d.line([(ccx - 24, mid + 2), (ccx - 6, mid + 21), (ccx + 27, mid - 19)], fill=(255, 255, 255, 255), width=12, joint="curve")
    d.text((ccx + 80, mid + 2), label, font=f, fill=STY["ink"] + (255,), anchor="lm")
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.paste(STY["shadow"][:3] + (95,), (0, 8), lay.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(11))
    sh.alpha_composite(lay); CARD[label] = np.array(sh); return CARD[label]
def check_card(img, label, a):
    arr = check_img(label); s = 1 + .22 * (1 - ease_out(a / .22)) if a < .22 else 1.0
    if s != 1.0: arr = cv2.resize(arr, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    if a < .08: arr = arr.copy(); arr[..., 3] = (arr[..., 3] * (a / .08)).astype(np.uint8)
    return paste_rgba(img, arr, W // 2, CARDY)
LAB = {}
def label_img(text):
    if text in LAB: return LAB[text]
    text = text.lower() if STY["lower"] else text
    f = font(84 if STY["cardf"] == SERIF_I else 66, STY["cardf"]); tw = f.getlength(text); w, h = int(tw + 90), 124
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 62, fill=STY["card"][:3] + (240,), outline=STY["accent"] + (120,), width=3); d.text((w // 2, h // 2 + 2), text, font=f, fill=STY["ink"] + (255,), anchor="mm")
    LAB[text] = np.array(lay); return LAB[text]
CTA = None
def cta_img():
    global CTA
    if CTA is not None: return CTA
    lay = Image.new("RGBA", (980, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 30, 940, 330], 120, fill=STY["card"][:3] + (248,), outline=STY["accent"] + (130,), width=4)
    L1 = os.environ.get("CTA_L1", "-10 % avec BIENVENUE10"); L2 = os.environ.get("CTA_L2", "Pack 3 paires : 10,97 €/paire + livraison offerte")
    f1 = font(fit(L1, 800, 90 if STY["cardf"] == SERIF_I else 76, 30, STY["cardf"]), STY["cardf"]); f2 = font(fit(L2, 840, 56, 30, SERIF_I), SERIF_I)
    d.text((490, 125), L1, font=f1, fill=STY["ink"] + (255,), anchor="mm")
    d.text((490, 235), L2, font=f2, fill=STY["accent"][:1] and (150, 70, 110, 255), anchor="mm")
    if os.environ.get("CTA_ARROW", "1") == "1": d.polygon([(450, 345), (530, 345), (490, 405)], fill=STY["accent"] + (255,))
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.paste(STY["shadow"][:3] + (110,), (0, 12), lay.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(14))
    sh.alpha_composite(lay); CTA = np.array(sh); return CTA
# ---------------- une image
VIG = None
def grade(img):
    global VIG
    if VIG is None:
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .72)) ** 2); VIG = np.clip(r, 0, 1)[..., None] ** 2.2
    g = img.mean(axis=2, keepdims=True); img = g + (img - g) * STY["sat"]                         # saturation douce
    img = img * (1 - STY["lift"] / 255) + STY["lift"]                                            # noirs relevés (matte)
    tint = np.array(STY["tint"], np.float32)[::-1]; img = img * (1 - STY["tintk"]) + tint * STY["tintk"]   # voile rose chaud
    hi = np.clip(img - 150, 0, 105) * 1.6                                                        # bloom sur les hautes lumières
    img = img + cv2.GaussianBlur(hi, (0, 0), 22) * STY["bloom"]
    img = img * (1 - VIG * .16) + tint * VIG * .08                                              # vignette rose très légère
    return img
def render(fi):
    t = fi / FPS; rng = np.random.default_rng(1000 + fi); fl = 0.0
    img = shot_frame(t)
    full = None
    for e in EV:
        if e["kind"] == "full":
            t0, D = e["t"], e["dur"]
            if t0 - .13 <= t < t0: full = ("pre", e, (t - (t0 - .13)) / .13)
            elif t0 <= t < t0 + D: full = ("card", e, t - t0)
            elif t0 + D <= t < t0 + D + .25: full = ("post", e, t - (t0 + D))
    if full and full[0] == "pre":
        u = full[2]; img = rgb_split(zoomblur(img, 1 + .5 * ease_in(u), .06 + .05 * u), 24 * u)
    elif full and full[0] == "card":
        age = full[2]; bg = cv2.GaussianBlur(img, (0, 0), 8) * .5 + np.array(STY["shadow"][:3][::-1], np.float32) * .32
        bg = paste_rgba(bg, big_text(full[1]["text"]), W // 2, 860)
        img = zoomblur(bg, 1 + .35 * (1 - ease_out(age / .25)), .05 * (1 - ease_out(age / .25)))
        if age < .2: img = rgb_split(slices(img, rng, 4, 90), 18 * (1 - age / .2))
        fl = max(0, .85 * (1 - age / .14))
    elif full and full[0] == "post":
        age = full[2]; img = zoomblur(img, 1 + .25 * (1 - ease_out(age / .25)), .04 * (1 - ease_out(age / .25)))
        if age < .1: img = rgb_split(slices(img, rng, 5, 100), 16)
    else:
        for c in CUTS:                                                          # micro-glitch à chaque coupe
            a = t - c
            if 0 <= a < .1: img = rgb_split(slices(img, rng, 3, 70), 10 * (1 - a / .1)); fl = max(fl, .12 * (1 - a / .1))
        for e in EV:
            a = t - e["t"]
            if e["kind"] == "zoompunch" and 0 <= a < .3: img = zoomblur(img, 1 + .07 * (1 - ease_out(a / .3)), .03)
    for e in EV:
        a = t - e["t"]
        if e["kind"] == "check" and 0 <= a < 1.15: img = check_card(img, e["label"], a)
    for e in EV:
        if e["kind"] == "label" and e["t"] <= t < e["t1"]: img = paste_rgba(img, label_img(e["text"]), W // 2, 330)
        if e["kind"] == "tag" and e["t"] <= t < e["t1"]: img = paste_rgba(img, label_img(e["text"]), e["x"], e["y"])
        if e["kind"] == "clock" and e["t"] <= t < e["t1"]:
            u = (t - e["t"]) / (e["t1"] - e["t"]); m = int((e["h0"] + (e["h1"] - e["h0"]) * u ** 1.4) * 60); img = paste_rgba(img, label_img(f"{m // 60:02d}:{m % 60:02d}"), W // 2, 330)
        if e["kind"] == "big" and e["t"] <= t < e["t1"]:
            age = t - e["t"]; arr = big_text(e["text"], e.get("sz", 190)); s = (.8 + .3 * ease_out(age / .12)) if age < .12 else (1.1 - .1 * min(1, (age - .12) / .1))
            img = paste_rgba(img, cv2.resize(arr, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR), W // 2, e.get("y", 700))
    cta = [e for e in EV if e["kind"] == "cta"]
    if cta and t >= cta[0]["t"]:
        a = t - cta[0]["t"]; arr = cta_img(); s = 1 + .25 * (1 - ease_out(a / .25)) if a < .25 else 1 + .015 * math.sin(a * 7)
        arr = cv2.resize(arr, None, fx=s * 1.12, fy=s * 1.12, interpolation=cv2.INTER_LINEAR); img = paste_rgba(img, arr, W // 2, CTAY)
        if a < .12: fl = max(fl, .5 * (1 - a / .12))
    if not (full and full[0] == "card"): img = draw_caption(img, t)
    img = flash(img, fl)
    img = grade(img)
    img = img + rng.normal(0, 1.2, img.shape[:2])[..., None].astype(np.float32)
    return np.clip(img, 0, 255).astype(np.uint8)
def work(args):
    a, b, path = args
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for fi in range(a, b): p.stdin.write(render(fi).tobytes())
    p.stdin.close(); p.wait(); return path
if __name__ == "__main__":
    if len(sys.argv) > 5:
        a, b, st = int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]) if len(sys.argv) > 6 else 1
        for fi in range(a, b, st): cv2.imwrite(f"{os.path.dirname(OUT)}/test_{fi:04d}.jpg", render(fi), [cv2.IMWRITE_JPEG_QUALITY, 85])
    else:
        nw = 4; cuts = np.linspace(0, NF, nw + 1).astype(int); wd = os.path.dirname(os.path.abspath(OUT))
        jobs = [(int(cuts[i]), int(cuts[i + 1]), f"{wd}/part{i}.mp4") for i in range(nw)]
        with Pool(nw) as pool: parts = pool.map(work, jobs)
        open(f"{wd}/parts.txt", "w").write("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{wd}/parts.txt", "-c", "copy", OUT], check=True)
        print("video ok", OUT)
