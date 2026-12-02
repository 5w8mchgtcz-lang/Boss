#!/usr/bin/env python3
"""Enregistrement d'écran de démonstration au style iOS 26 (Liquid Glass) : écran verrouillé, notifications Shopify en cascade DENSE, 540x1170 (19,5:9), 30 fps.
usage : python make_screen_content.py out_frames_dir [dur]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 540, 1170, 30
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Medium"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
out = sys.argv[1]; dur = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0; os.makedirs(out, exist_ok=True)
eo = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x))
ARR = [1.0 + 0.27 * i for i in range(30)]
AMT = [450, 450, 370, 450, 520, 450, 380, 450, 610, 450] * 3
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
# fond « iOS 26 » : dégradé doux bleu -> violet -> rose/orangé, très lisse
v = (yy / H)[..., None]
bg = np.float32([70, 110, 235]) * np.clip(1 - v * 2.0, 0, 1) + np.float32([140, 90, 230]) * (1 - np.abs(v - .5) * 2.2).clip(0, 1) + np.float32([250, 150, 160]) * np.clip(v * 2 - 1, 0, 1)
bg += np.clip(1.0 - np.sqrt(((xx - 120) / 380) ** 2 + ((yy - 220) / 420) ** 2), 0, 1)[..., None] * np.float32([40, 50, 30])
bg = np.clip(bg * 0.92, 0, 255).astype(np.uint8)

def squircle(d, x, y, s, fill): d.rounded_rectangle([x, y, x + s, y + s], int(s * 0.28), fill=fill)
def bag(d, x, y, s):
    squircle(d, x, y, s, (255, 255, 255, 235)); k = s * 0.74; x0, y0 = x + s * .13, y + s * .1
    d.polygon([(x0 + .15 * k, y0 + .25 * k), (x0 + .85 * k, y0 + .25 * k), (x0 + .95 * k, y0 + .95 * k), (x0 + .05 * k, y0 + .95 * k)], fill=(150, 191, 71, 255))
    d.arc([x0 + .3 * k, y0 + .02 * k, x0 + .7 * k, y0 + .6 * k], 180, 360, fill=(94, 142, 62, 255), width=max(2, int(.09 * k)))
    d.text((x0 + .5 * k, y0 + .62 * k), "S", font=F(.5 * k, "ExtraBold"), fill=(255, 255, 255, 255), anchor="mm")
def glass(d, box, r, a=44):
    x0, y0, x1, y1 = box; d.rounded_rectangle(box, r, fill=(255, 255, 255, a)); d.rounded_rectangle(box, r, outline=(255, 255, 255, 105), width=1)
    hh = (y1 - y0) * 0.45                                                          # reflet spéculaire du haut (Liquid Glass)
    for i in range(int(hh)):
        al = int(46 * (1 - i / hh) ** 1.8); d.line([(x0 + r * .6, y0 + 2 + i), (x1 - r * .6, y0 + 2 + i)], fill=(255, 255, 255, al))

DAYS = "mardi 13 octobre"
for f in range(int(dur * FPS)):
    t = f / FPS; im = Image.fromarray(bg.copy()).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
    d.rounded_rectangle([W / 2 - 86, 18, W / 2 + 86, 18 + 50], 25, fill=(0, 0, 0, 255))                          # Dynamic Island
    d.text((46, 44), "07:47", font=F(19, "SemiBold"), fill=(255, 255, 255, 235), anchor="lm")                    # barre d'état
    for i in range(4): d.rounded_rectangle([W - 128 + i * 9, 50 - (i + 1) * 4, W - 124 + i * 9, 50], 1, fill=(255, 255, 255, 235))
    d.rounded_rectangle([W - 70, 36, W - 38, 52], 5, outline=(255, 255, 255, 200), width=1); d.rounded_rectangle([W - 68, 38, W - 48, 50], 3, fill=(255, 255, 255, 235))
    d.rounded_rectangle([W / 2 - 9, 100, W / 2 + 9, 118], 4, outline=(255, 255, 255, 220), width=2)               # cadenas
    d.text((W / 2, 152), DAYS, font=F(25, "SemiBold"), fill=(255, 255, 255, 225), anchor="mm")
    d.text((W / 2, 245), "07:47", font=F(142, "ExtraBold"), fill=(255, 255, 255, 120), anchor="mm", stroke_width=2, stroke_fill=(255, 255, 255, 175))
    ch, gap, y0 = 96, 8, 360
    for i, a in enumerate(ARR):
        if t < a: continue
        slot = sum(eo((t - b) / 0.22) for b in ARR[i + 1:]); y = y0 + slot * (ch + gap) - (1 - eo((t - a) / 0.22)) * 44
        al = clamp((t - a) / 0.15) * clamp(1.0 - (slot - 6.4) / 1.4)
        if al <= 0.01 or y > H - 170: continue
        lay = Image.new("RGBA", (W, ch + 6), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay, "RGBA"); glass(ld, [14, 2, W - 14, ch], 30)
        bag(ld, 32, 22, 48); ld.text((96, 20), "Shopify", font=F(21, "Bold"), fill=(255, 255, 255, 255)); ld.text((W - 32, 22), "maintenant", font=F(15, "Medium"), fill=(255, 255, 255, 200), anchor="ra")
        ld.text((96, 47), f"Nouvelle commande · {AMT[i]},00 $", font=F(19, "SemiBold"), fill=(255, 255, 255, 255)); ld.text((96, 71), "2 articles · Nosleepinhub", font=F(17, "Medium"), fill=(255, 255, 255, 215))
        r_, g_, b_, a_ = lay.split(); a_ = a_.point(lambda p: int(p * al)); lay = Image.merge("RGBA", (r_, g_, b_, a_)); im.alpha_composite(lay, (0, int(y)))
    d = ImageDraw.Draw(im, "RGBA")
    for cx in (58, W - 58):                                                                                       # lampe torche / appareil photo
        d.ellipse([cx - 31, H - 130 - 31, cx + 31, H - 130 + 31], fill=(255, 255, 255, 44), outline=(255, 255, 255, 105), width=1)
    d.rectangle([48, H - 150, 66, H - 136], fill=(255, 255, 255, 235)); d.ellipse([W - 69, H - 142, W - 47, H - 120], outline=(255, 255, 255, 235), width=3)
    d.rounded_rectangle([W / 2 - 72, H - 20, W / 2 + 72, H - 15], 3, fill=(255, 255, 255, 230))                   # barre d'accueil
    im.convert("RGB").save(os.path.join(out, f"c_{f:04d}.jpg"), quality=93)
print("done")
