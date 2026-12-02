#!/usr/bin/env python3
"""Génère un « enregistrement d'écran » de démonstration (écran verrouillé, commandes Shopify en cascade DENSE) en 540x960, 30 fps. usage : python make_screen_content.py out_frames_dir [dur]"""
import sys, os, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 540, 960, 30
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Medium"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
out = sys.argv[1]; dur = float(sys.argv[2]) if len(sys.argv) > 2 else 10.0; os.makedirs(out, exist_ok=True)
eo = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x))
ARR = [1.0 + 0.27 * i for i in range(30)]                       # une commande toutes les 0,27 s
AMT = [450, 450, 370, 450, 520, 450, 380, 450, 610, 450] * 3
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
bg = np.zeros((H, W, 3), np.float32)
t0 = np.clip(yy / H, 0, 1)[..., None]; bg[:] = np.float32([18, 46, 110]) * (1 - t0) + np.float32([50, 150, 170]) * t0
r = np.sqrt(((xx - 430) / 300) ** 2 + ((yy - 300) / 360) ** 2); bg += (np.clip(1.1 - r, 0, 1)[..., None] ** 1.5) * np.float32([90, 120, 90])
bg = np.clip(bg, 0, 255).astype(np.uint8)

def bag(d, x, y, s):
    d.polygon([(x + .15 * s, y + .25 * s), (x + .85 * s, y + .25 * s), (x + .95 * s, y + .95 * s), (x + .05 * s, y + .95 * s)], fill=(150, 191, 71))
    d.arc([x + .3 * s, y + .02 * s, x + .7 * s, y + .6 * s], 180, 360, fill=(94, 142, 62), width=max(2, int(.09 * s)))
    d.text((x + .5 * s, y + .62 * s), "S", font=F(.5 * s, "ExtraBold"), fill=(255, 255, 255), anchor="mm")

for f in range(int(dur * FPS)):
    t = f / FPS; im = Image.fromarray(bg.copy()); d = ImageDraw.Draw(im, "RGBA")
    d.text((W / 2, 150), "Tue 13 Oct", font=F(26, "SemiBold"), fill=(255, 255, 255, 215), anchor="mm"); d.text((W / 2, 235), "07:47", font=F(150, "ExtraBold"), fill=(215, 235, 255, 120), anchor="mm", stroke_width=2, stroke_fill=(255, 255, 255, 190))
    n = sum(1 for a in ARR if t >= a); total = 329 + int(sum(AMT[:n]) * 0.075)
    pw = 250 + 60 * eo((t - 0.4) / 0.6); d.rounded_rectangle([W / 2 - pw / 2, 20, W / 2 + pw / 2, 20 + 56], 28, fill=(0, 0, 0, 255))
    d.text((W / 2, 48), "$" + f"{total:,}", font=F(30, "ExtraBold"), fill=(255, 255, 255, int(255 * clamp((t - 0.7) / 0.4))), anchor="mm")
    ch, gap, y0 = 96, 10, 300
    for i, a in enumerate(ARR):
        if t < a: continue
        k = sum(1 for b in ARR[i + 1:] if t >= b)                          # nombre de commandes arrivées après celle-ci
        slot = sum(eo((t - b) / 0.22) for b in ARR[i + 1:]); y = y0 + slot * (ch + gap) - (1 - eo((t - a) / 0.22)) * 50
        al = clamp((t - a) / 0.15) * clamp(1.0 - (slot - 6.2) / 1.5)
        if al <= 0.01 or y > H: continue
        d.rounded_rectangle([20, y, W - 20, y + ch], 24, fill=(235, 245, 250, int(70 * al)), outline=(255, 255, 255, int(110 * al)), width=1)
        bag(d, 36, y + 18, 56); d.text((108, y + 18), "Shopify", font=F(21, "Bold"), fill=(255, 255, 255, int(255 * al))); d.text((W - 36, y + 20), "maintenant", font=F(15, "Medium"), fill=(220, 235, 245, int(210 * al)), anchor="ra")
        d.text((108, y + 44), f"Nouvelle commande · ${AMT[i]}", font=F(20, "SemiBold"), fill=(255, 255, 255, int(255 * al))); d.text((108, y + 70), "2 articles · Nosleepinhub", font=F(16, "Medium"), fill=(220, 235, 245, int(225 * al)))
    im.save(os.path.join(out, f"c_{f:04d}.jpg"), quality=93)
print("done")
