"""Cloud 4D – étape 2 : rendu image par image 1080x1920 30 fps (d'après video_v9/render.py, sans détourage).
Plans courts avec zoom lent, plans plein écran (zoom-flou + RVB + glitch + flash), cartes ✓, sous-titres pop,
micro-glitch à chaque coupe, CTA final, grain léger.
usage: python3 -I render.py <clips_dir> <timing.json> <out_noaudio.mp4> [a b pas]   (a b = images de test -> PNG)"""
import sys, os, math, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from multiprocessing import Pool
W, H, FPS = 1080, 1920, 30
CD, TJ, OUT = sys.argv[1:4]
T = json.load(open(TJ)); EV = T["events"]; CH = T["chunks"]; SH = T["shots"]; CUTS = T["cuts"]
NF = int(round(T["total"] * FPS))
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"; FM = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
def _col(n, d): return tuple(int(x) for x in os.environ[n].split(",")) if os.environ.get(n) else d
YEL = _col("KEYC", (255, 222, 0))            # couleur des mots clés (variantes : KEYC="255,92,160")
SUBC = _col("SUBC", (255, 255, 255))         # couleur des sous-titres normaux
STRC = _col("STRC", (0, 0, 0))               # contour des sous-titres
BIGW = int(os.environ.get('BIGW', 960)); CAPW = int(os.environ.get('CAPW', 960)); CAPCX = int(os.environ.get('CAPCX', W // 2))   # TikTok/Reels : CAPW=700 CAPCX=500 (texte hors de la colonne d'icônes à droite)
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
def flash(img, a): return img * (1 - a) + 255 * a if a > 0 else img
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
    lines = text.split("|"); sz = min(fit(l, BIGW, sz) for l in lines); f = font(sz); st = max(8, sz // 11)
    lh = int(sz * 1.12); im = Image.new("RGBA", (W, lh * len(lines) + 80), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        d.text((W // 2, 40 + lh * i + lh // 2), l, font=f, fill=YEL + (255,), anchor="mm", stroke_width=st, stroke_fill=STRC + (255,))
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 170), (0, 0), im.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(10))
    sh.alpha_composite(im); TXT[text] = np.array(sh); return TXT[text]
CAP = {}
def cap_img(ci):
    if ci in CAP: return CAP[ci]
    raw = CH[ci]["words"]; words = [w.lstrip("*") for w in raw]; txt = " ".join(words)
    sz = fit(txt, CAPW, 96, 56); f = font(sz); sp = f.getlength(" "); stroke = max(8, sz // 8)
    ws = [f.getlength(w) for w in words]; tw = int(sum(ws) + sp * (len(words) - 1)); pad = stroke * 3
    im = Image.new("RGBA", (tw + 2 * pad, int(sz * 1.5)), (0, 0, 0, 0)); d = ImageDraw.Draw(im); x = pad
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for w, wl, rw in zip(words, ws, raw):
        col = YEL if (rw.startswith("*") or w.strip(",.?!'") in KEY) else SUBC
        ds.text((x, sz * .2 + 9), w, font=f, fill=(0, 0, 0, 200), stroke_width=stroke)
        d.text((x, sz * .2), w, font=f, fill=col + (255,), stroke_width=stroke, stroke_fill=STRC + (255,)); x += wl + sp
    sh = sh.filter(ImageFilter.GaussianBlur(6)); sh.alpha_composite(im); CAP[ci] = np.array(sh); return CAP[ci]
def draw_caption(img, t):
    for i, c in enumerate(CH):
        if c["t0"] <= t < c["t1"]:
            a = cap_img(i); age = t - c["t0"]
            s = 1.0 if age > .17 else (.82 + .34 * ease_out(age / .1) if age < .1 else 1.16 - .16 * ((age - .1) / .07))
            if abs(s - 1) > .005: a = cv2.resize(a, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
            return paste_rgba(img, a, CAPCX, CAPY)
    return img
CARD = {}
def check_img(label):
    if label in CARD: return CARD[label]
    sz = fit(label, 700, 92); f = font(sz); tw = f.getlength(label); cw = int(tw + 200)
    lay = Image.new("RGBA", (cw + 40, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); mid = 110
    d.rounded_rectangle([20, mid - 82, 20 + cw, mid + 82], 44, fill=(255, 255, 255, 240), outline=(0, 0, 0, 40), width=2)
    ccx = 20 + 92; d.ellipse([ccx - 52, mid - 52, ccx + 52, mid + 52], fill=(32, 190, 120, 255))
    d.line([(ccx - 25, mid + 2), (ccx - 6, mid + 22), (ccx + 28, mid - 20)], fill=(255, 255, 255, 255), width=14, joint="curve")
    d.text((ccx + 82, mid + 2), label, font=f, fill=(20, 20, 20, 255), anchor="lm")
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 90), (0, 8), lay.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(9))
    sh.alpha_composite(lay); CARD[label] = np.array(sh); return CARD[label]
def check_card(img, label, a):
    arr = check_img(label); s = 1 + .22 * (1 - ease_out(a / .22)) if a < .22 else 1.0
    if s != 1.0: arr = cv2.resize(arr, None, fx=s, fy=s, interpolation=cv2.INTER_LINEAR)
    if a < .08: arr = arr.copy(); arr[..., 3] = (arr[..., 3] * (a / .08)).astype(np.uint8)
    return paste_rgba(img, arr, W // 2, CARDY)
LAB = {}
def label_img(text):
    if text in LAB: return LAB[text]
    f = font(78, FM); tw = f.getlength(text); w, h = int(tw + 80), 124
    lay = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 22, fill=(255, 255, 255, 250)); d.text((w // 2, h // 2 + 2), text, font=f, fill=(10, 10, 10, 255), anchor="mm")
    LAB[text] = np.array(lay); return LAB[text]
CTA = None
def cta_img():
    global CTA
    if CTA is not None: return CTA
    lay = Image.new("RGBA", (980, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle([40, 30, 940, 330], 56, fill=(255, 255, 255, 248))
    L1 = os.environ.get("CTA_L1", "-10 % avec BIENVENUE10"); L2 = os.environ.get("CTA_L2", "Pack 3 paires : 10,97 €/paire + livraison offerte")
    f1 = font(fit(L1, 800, 84)); f2 = font(fit(L2, 840, 46, 30, FM), FM)
    d.text((490, 125), L1, font=f1, fill=(15, 15, 15, 255), anchor="mm")
    d.text((490, 235), L2, font=f2, fill=(90, 90, 90, 255), anchor="mm")
    if os.environ.get("CTA_ARROW", "1") == "1": d.polygon([(450, 345), (530, 345), (490, 405)], fill=YEL + (255,), outline=(0, 0, 0, 255))
    sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.paste((0, 0, 0, 110), (0, 12), lay.split()[3]); sh = sh.filter(ImageFilter.GaussianBlur(12))
    sh.alpha_composite(lay); CTA = np.array(sh); return CTA
# ---------------- une image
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
        age = full[2]; bg = cv2.GaussianBlur(img, (0, 0), 6) * .55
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
    img = img + rng.normal(0, 2.2, img.shape[:2])[..., None].astype(np.float32)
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
