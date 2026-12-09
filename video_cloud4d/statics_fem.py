"""Créatives statiques « Cloud 4D » — énergie féminine (serif italique, rose / ciel), 4:5 (feed) et 9:16 (stories/reels).
Zones sûres 9:16 : haut 270 px et bas 340 px libres. Zéro crédit : images extraites des footages existants.
usage: python3 -I statics_fem.py <dossier_sources> <dossier_sortie>"""
import sys, os, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter
SRC, OUT = sys.argv[1:3]; os.makedirs(OUT, exist_ok=True)
SERIF = "/home/user/Boss/video_cloud4d/charte_nosleepinboy/fonts/instrument-serif-italic.ttf"
def font(s): return ImageFont.truetype(SERIF, int(s))
THEMES = {
 "rose": dict(txt=(255, 248, 250), key=(255, 176, 212), veil=(92, 26, 64), shadow=(110, 20, 62), card=(255, 246, 249), accent=(255, 128, 176), ink=(112, 28, 66), tint=(255, 196, 220)),
 "ciel": dict(txt=(255, 255, 255), key=(176, 214, 255), veil=(30, 56, 112), shadow=(30, 60, 120), card=(255, 255, 255), accent=(96, 160, 245), ink=(36, 66, 120), tint=(190, 220, 255)),
}
# (source, point focal x, y, titre, sous-titre, pastille, position verticale relative du bloc texte)
ADS = {
 "A_nuage":   ("nuages",  .55, .5, ["Marche sur", "un nuage."], "Cloud 4D · mousse à mémoire de forme", "Dès 14,90 €"),
 "B_debout":  ("dos",     .50, .5, ["Après 10 h debout,", "tes pieds méritent mieux."], "Des semelles douces, à découper du 35 au 46", "Découvrir Cloud 4D"),
 "C_douceur": ("mousse",  .50, .55, ["Douceur", "à chaque pas."], "Mousse à mémoire de forme · dessus respirant", "À découper à ta pointure"),
 "D_relance": ("nuages2", .45, .5, ["Tu les avais", "repérées ?"], "-10 % avec le code BIENVENUE10", "Pack 3 paires · 32,90 € · livraison offerte"),
 "E_pause":   ("mer",     .50, .5, ["Offre-toi", "une pause."], "La douceur d'un nuage sous chaque pas", "Découvrir Cloud 4D"),
 "F_trois":   ("pied",    .50, .6, ["Trois paires,", "10,97 € la paire."], "Livraison offerte dès le pack 3 paires", "-10 % avec BIENVENUE10"),
}
def cover(img, W, H, fx, fy):
    h, w = img.shape[:2]; s = max(W / w, H / h); img = cv2.resize(img, (int(w * s + .5), int(h * s + .5)), interpolation=cv2.INTER_CUBIC)
    x0 = int(np.clip(fx * img.shape[1] - W / 2, 0, img.shape[1] - W)); y0 = int(np.clip(fy * img.shape[0] - H / 2, 0, img.shape[0] - H)); return img[y0:y0 + H, x0:x0 + W].astype(np.float32)
def grade(img, th):
    g = img.mean(axis=2, keepdims=True); img = g + (img - g) * .92; img = img * (1 - 12 / 255) + 12
    tint = np.array(th["tint"], np.float32)[::-1]; img = img * .86 + tint * .14
    hi = np.clip(img - 150, 0, 105) * 1.6; img = img + cv2.GaussianBlur(hi, (0, 0), 22) * .30
    H, W = img.shape[:2]; yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); r = np.clip(np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H / 2) / (H * .72)) ** 2), 0, 1)[..., None] ** 2.2
    return img * (1 - r * .16) + tint * r * .08
def veil(img, th, y0, y1):
    H, W = img.shape[:2]; a = np.zeros((H, 1, 1), np.float32); ys = np.arange(H)
    ramp = np.clip((ys - y0) / max(1, (y1 - y0)), 0, 1); a[:, 0, 0] = ramp ** 1.4 * .62
    top = np.clip(1 - ys / (H * .16), 0, 1) ** 1.6 * .30; a[:, 0, 0] += top
    return img * (1 - a) + np.array(th["veil"], np.float32)[::-1] * a
def draw_text(im, th, text, cx, cy, sz, color, shadow=True):
    f = font(sz); lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    if shadow:
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((cx, cy + 4), text, font=f, fill=th["shadow"] + (190,), anchor="mm", stroke_width=3)
        im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)))
    d.text((cx, cy), text, font=f, fill=color + (255,), anchor="mm", stroke_width=2, stroke_fill=th["shadow"] + (255,)); im.alpha_composite(lay)
def fit(text, maxw, sz, f=font):
    while sz > 40 and f(sz).getlength(text) > maxw: sz -= 2
    return sz
def pill(im, th, text, cx, cy):
    sz = fit(text, 800, 46); f = font(sz); tw = f.getlength(text); w, h = int(tw + 110), 104
    lay = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle([cx - w // 2, cy - h // 2 + 8, cx + w // 2, cy + h // 2 + 8], 52, fill=th["shadow"] + (110,)); im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(12)))
    d.rounded_rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], 52, fill=th["card"] + (245,), outline=th["accent"] + (150,), width=3)
    d.text((cx, cy + 2), text, font=f, fill=th["ink"] + (255,), anchor="mm"); im.alpha_composite(lay)
def build(key, theme, fmt):
    src, fx, fy, lines, sub, pl = ADS[key]; th = THEMES[theme]; W, H = (1080, 1350) if fmt == "4x5" else (1080, 1920)
    img = cv2.imread(f"{SRC}/{src}.png") if os.path.exists(f"{SRC}/{src}.png") else cv2.imread(f"{SRC}/{src}.jpg"); img = cover(img, W, H, fx, fy); img = grade(img, th)
    story = fmt == "9x16"; top_safe, bot_safe = (270, 340) if story else (70, 70)
    block_bot = H - bot_safe - 20; img = veil(img, th, H * (.38 if story else .40), H * .86)
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)[..., ::-1]).convert("RGBA")
    y = block_bot - 52; pill(im, th, pl, W // 2, y)                                           # pastille tout en bas du bloc
    y -= 112; ssz = fit(sub, 900, 44); draw_text(im, th, sub, W // 2, y, ssz, th["txt"])        # sous-titre
    szs = [fit(l, 940, 124) for l in lines]; sz = min(szs); lh = int(sz * 1.02); y -= 78 + lh * (len(lines) - 1) + lh // 2 - 30
    for i, l in enumerate(lines): draw_text(im, th, l, W // 2, y + i * lh, sz, th["txt"] if i == 0 else th["key"])
    draw_text(im, th, "Cocoon & Cie", W // 2, top_safe + 40, 46, th["txt"])                     # signature de marque
    p = f"{OUT}/{theme}_{fmt}"; os.makedirs(p, exist_ok=True); im.convert("RGB").save(f"{p}/{key}.jpg", quality=93)
if os.environ.get("ADS_JSON"):                                  # nouveaux visuels : {"clé": [source, fx, fy, [titre lignes], sous-titre, pastille]}
    import json; ADS = json.load(open(os.environ["ADS_JSON"]))
THEME_ONLY = os.environ.get("THEME", "")                         # ex. THEME=rose
for k in ADS:
    for t in THEMES:
        if THEME_ONLY and t != THEME_ONLY: continue
        for f in ("4x5", "9x16"): build(k, t, f)
print("ok")
