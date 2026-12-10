#!/usr/bin/env python3
"""Stories verticales 1080x1920 interactives (pas un extrait de Reel) : fond doux + titre serif + pastilles.
Usage: python3 -I organique/tools/story.py specs/story_xx.json <dossier_sortie>
Spec : {"stories":[{"name","bg":"nuages.jpg","veil":0.34,"title":"...","title_size":118,"title_y":260,
        "sub":"...","pills":[{"text","x":0.5,"y":0.78,"size":54,"cta":false}],"hint":"ajoute le sondage ici ↓","hint_y":1620}]}
Les autocollants (sondage, question) sont ajoutés par Lucas dans l'appli : la story laisse la place."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
ORG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ORG, "stat_src")
SER = os.path.join(os.path.dirname(ORG), "charte_nosleepinboy/fonts/instrument-serif-italic.ttf")
INT = os.path.join(ORG, "fonts/Poppins-SemiBold.ttf")
W, H = 1080, 1920
ROSE, PLUM = (194, 77, 127), (59, 32, 53)
def cover(p):
    im = Image.open(os.path.join(SRC, p)).convert("RGB"); s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)); x = (im.width - W) // 2; y = (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))
def title(d, txt, y, size, maxw=900):
    f = ImageFont.truetype(SER, size); lines = []
    for para in txt.split("\n"):
        cur = ""
        for w in para.split():
            t = (cur + " " + w).strip()
            if d.textlength(t, font=f) > maxw: lines.append(cur); cur = w
            else: cur = t
        lines.append(cur)
    for l in lines:
        d.text((W // 2, y), l, font=f, fill=PLUM, anchor="ma"); y += int(size * 1.12)
    return y
def pill(d, txt, cx, cy, fs, cta=False):
    f = ImageFont.truetype(INT, fs); w = d.textlength(txt, font=f) + 108; h = fs + 60
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h / 2, fill=ROSE if cta else (255, 255, 255))
    d.text((cx, cy), txt, font=f, fill=(255, 255, 255) if cta else ROSE, anchor="mm")
spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
for st in spec["stories"]:
    im = Image.blend(cover(st["bg"]), Image.new("RGB", (W, H), (255, 236, 244)), st.get("veil", .34)); d = ImageDraw.Draw(im)
    y = title(d, st["title"], st.get("title_y", 260), st.get("title_size", 118))
    if st.get("sub"): d.text((W // 2, y + 40), st["sub"], font=ImageFont.truetype(INT, 50), fill=PLUM, anchor="ma")
    for p in st.get("pills", []): pill(d, p["text"], int(p["x"] * W), int(p["y"] * H), p.get("size", 54), p.get("cta", False))
    if st.get("hint"): d.text((W // 2, st.get("hint_y", 1620)), st["hint"], font=ImageFont.truetype(INT, 40), fill=PLUM, anchor="ma")
    im.save(os.path.join(out, st["name"] + ".jpg"), quality=92); print(st["name"])
