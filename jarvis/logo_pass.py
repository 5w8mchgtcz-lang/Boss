#!/usr/bin/env python3
"""Ajoute le logo Claude (étoile officielle) à côté de la petite fille, sur les images déjà rendues (s1, s2, s3).
La position reprend exactement le calcul de girl_scene2.build_one / girl_final (ancre du téléphone, lissage, recadrage final),
le logo suit donc la fille sans re-rendre l'hologramme.

usage : python logo_pass.py 1|2|3 IN_DIR OUT_DIR [--test t1 t2 ... --out planche.jpg]
"""
import argparse, math, os, sys

import cv2, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, median_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import girl_scene2 as g2
from girl_scene import clamp, lerp, sm

G = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/girl"
LOGO = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/logos/claude-icon.png"
W, H = 1080, 1920
SPRITE = f"{G}/girl_T3_presente.jpg"; REST = f"{G}/newarms/r1.png"
OFF = (70.0, -60.0)         # position du logo par rapport au repère tête (px à l échelle 820) : juste au-dessus de sa tête
SIZE = 105.0               # taille du logo (px à l échelle 820)


def logo_rgba(size):
    """icône d'app Claude : étoile officielle orange sur tuile crème arrondie (comme l'icône de l'application)."""
    from PIL import ImageDraw
    k = 4; S = size * k; tile = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(tile).rounded_rectangle([0, 0, S - 1, S - 1], int(S * 0.23), fill=(250, 249, 245, 255))
    st = Image.open(LOGO).convert("RGBA"); m = int(S * 0.66); st = st.resize((m, m), Image.LANCZOS); tile.alpha_composite(st, ((S - m) // 2, (S - m) // 2))
    return np.array(tile.resize((size, size), Image.LANCZOS)).astype(np.float32)


def paste(img, rgba, cx, cy, alpha):
    h, w = rgba.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya or alpha <= 0: return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0]; a = s[..., 3:4] / 255.0 * alpha
    sh = cv2.GaussianBlur(a[..., 0], (0, 0), 3)[..., None] * 0.35                                   # petite ombre, pas de halo
    roi = img[ya:yb, xa:xb].astype(np.float32) * (1 - sh); img[ya:yb, xa:xb] = np.clip(roi * (1 - a) + s[..., 2::-1] * a, 0, 255).astype(np.uint8)


def head_pos(rig, ax, ay, t):
    """repère tête de la fille, comme dans build_one."""
    cx = ax - 60 + 0.8 * math.sin(2 * math.pi * 0.31 * t + 1.0); by = ay + 10 + 1.2 * math.sin(2 * math.pi * 0.55 * t)
    x0, y0 = rig.place(cx, by); k = rig.k; gr = rig.h0 * k / 820.0
    return x0 + (rig.PAD + 330.0) * k, y0, gr


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("scene", type=int); ap.add_argument("src"); ap.add_argument("dst")
    ap.add_argument("--test", type=float, nargs="*"); ap.add_argument("--out")
    a = ap.parse_args(); fps = 30.0
    if a.scene in (1, 2):
        cfg = g2.SCN[a.scene]; rig = g2.Rig(SPRITE, 600, cfg, rest=REST)
        P = np.load(f"{G}/phone_lk.npy" if a.scene == 1 else f"{G}/phone2_lk.npy")
        xs = gaussian_filter1d(median_filter(P[:, 1], 5, mode="nearest"), 2.0) * 1.5; ys = gaussian_filter1d(median_filter(P[:, 2], 5, mode="nearest"), 2.0) * 1.5; n = len(P)

        def anchor(i):
            t = i / fps; an = (xs[min(i, n - 1)], ys[min(i, n - 1)])
            if a.scene == 1 and 4.0 <= t <= 7.2:                                                       # plan prolongé par IA (--gen_t 4.0 7.2 0.2)
                gi = int(round(4.0 * fps)); w = sm((t - 4.0) / 0.2) * (1.0 - sm((t - 7.0) / 0.2)); an = (lerp(an[0], xs[gi], w), lerp(an[1], ys[gi], w))
            return an

        def vis(t):
            if a.scene == 1: return sm((t - (cfg["appear"] + 1.4)) / 0.5)
            return 1.0
        crop = None
    else:
        import girl_final as gf
        rig = gf.TurnRig([SPRITE, f"{G}/girl_T1_trois_quarts.jpg", f"{G}/girl_A_verre.jpg"], 600, rest=REST)
        P = np.load(f"{G}/phone3_raw.npy"); xs = gaussian_filter1d(median_filter(P[:, 1], 9, mode="nearest"), 6) * 1.5; ys = gaussian_filter1d(median_filter(P[:, 2], 9, mode="nearest"), 6) * 1.5
        fi = int(round(gf.LIVE[1] * fps))

        def anchor(j):
            t = j / fps; i = int(round((gf.LIVE[0] + t) * fps)); live_end = gf.LIVE[1] - gf.LIVE[0]
            if t <= live_end - 0.25: return xs[i], ys[i]
            i = min(i, fi); w = sm((t - (live_end - 0.25)) / 0.25); return lerp(xs[i], xs[fi], w), lerp(ys[i], ys[fi], w)

        def vis(t): return 1.0

        def crop(px, py, t):
            z = 1.0 + 0.05 * clamp(t / gf.DUR); cw, ch = int(W / z), int(H / z); x0, y0 = int((W - cw) * 0.75), int((H - ch) * 0.6)
            return (px - x0) * W / cw, (py - y0) * H / ch, W / cw
    cache = {}

    def draw(img, i):
        t = i / fps; ax, ay = anchor(i); hx, hy, gr = head_pos(rig, ax, ay, t)
        px, py, s = hx + OFF[0] * gr, hy + OFF[1] * gr, SIZE * gr
        if crop: px, py, z = crop(px, py, t); s *= z
        al = vis(t)
        if a.scene == 2:                                                                               # les logos des réseaux arrivent au-dessus d'elle
            c = cfg["creas_s"]; al *= 1.0 - clamp((t - c["send"] + 0.6) / 0.3)
        sz = max(8, int(round(s)))
        if sz not in cache: cache[sz] = logo_rgba(sz)
        paste(img, cache[sz], px, py, al)
        return img

    if a.test:
        tiles = []
        for t in a.test:
            i = int(round(t * fps)); im = cv2.imread(f"{a.src}/k_{i:04d}.jpg"); draw(im, i)
            im = cv2.resize(im, (360, 640)); cv2.putText(im, f"{t:.1f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2); tiles.append(im)
        cv2.imwrite(a.out, np.concatenate(tiles, axis=1)); print("ok", a.out); return
    os.makedirs(a.dst, exist_ok=True); files = sorted(f for f in os.listdir(a.src) if f.startswith("k_"))
    for f in files:
        i = int(f[2:6]); im = cv2.imread(f"{a.src}/{f}"); cv2.imwrite(f"{a.dst}/{f}", draw(im, i), [cv2.IMWRITE_JPEG_QUALITY, 97])
    print("ok", a.dst, len(files))


if __name__ == "__main__":
    main()
