#!/usr/bin/env python3
"""Hologramme de petite fille (Claude) projeté depuis le téléphone posé sur la table du restaurant, avec les requêtes qu'elle traite (produit, boutique Shopify).
Suivi du téléphone par détection de son écran bleu, apparition en projection (balayage bas->haut + barre lumineuse), mouvement doux, panneaux hologramme.
Images fixes d'abord : python girl_scene.py --clip clip1.mov --sprite girl_A_verre.jpg --phone phone_raw.npy --t 4.6 7 16 29 --out planche.jpg
Vidéo : ajouter --video --range 0,300 (images k_XXXX.jpg dans --out).
"""
import argparse, math, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d, median_filter

W, H = 1080, 1920
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Medium"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x)); lerp = lambda a, b, t: a + (b - a) * t
sm = lambda x: clamp(x) * clamp(x) * (3 - 2 * clamp(x))
T_APPEAR = 4.0                      # l'hologramme se projette à 4 s (après l'intro), puis écoute, répond, traite
S = 2


def load_sprite(path, height):
    im = cv2.imread(path); mx = im.max(axis=2); ys, xs = np.where(mx > 35); y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
    im = im[max(0, y0 - 14): y1 + 14, max(0, x0 - 60): x1 + 60]; k = height / im.shape[0]
    return cv2.resize(im, (int(im.shape[1] * k), height), interpolation=cv2.INTER_AREA).astype(np.float32)


def panel(w, h, title, rows, t_local, bar=None, steps=None):
    """panneau hologramme : verre cyan translucide, lignes de balayage, texte net. Retourne RGBA (PIL) à l'échelle S."""
    im = Image.new("RGBA", (w * S, h * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); u = S
    d.rounded_rectangle([0, 0, w * u - 1, h * u - 1], 18 * u, fill=(40, 120, 180, 70))
    for y in range(4 * u, h * u - 4 * u, 4 * u): d.line([(10 * u, y), (w * u - 10 * u, y)], fill=(160, 230, 255, 26), width=1)
    d.rounded_rectangle([0, 0, w * u - 1, h * u - 1], 18 * u, outline=(150, 230, 255, 120), width=int(1.4 * u))
    d.text((18 * u, 22 * u), title, font=F(15 * u, "Bold"), fill=(150, 240, 255, 255), anchor="lm"); d.line([(18 * u, 38 * u), ((w - 18) * u, 38 * u)], fill=(150, 230, 255, 90), width=1)
    y = 62
    for i, (k, v, t0) in enumerate(rows):
        a = clamp((t_local - t0) / 0.3)
        if a <= 0: continue
        d.text((18 * u, y * u), k, font=F(15 * u), fill=(215, 240, 255, int(235 * a)), anchor="lm"); d.text(((w - 18) * u, y * u), v, font=F(18 * u, "SemiBold"), fill=(255, 255, 255, int(255 * a)), anchor="rm"); y += 30
    if bar is not None:
        by = h - 30; d.rounded_rectangle([18 * u, by * u, (w - 18) * u, (by + 10) * u], 5 * u, fill=(255, 255, 255, 40)); d.rounded_rectangle([18 * u, by * u, (18 + (w - 36) * clamp(bar)) * u, (by + 10) * u], 5 * u, fill=(120, 235, 255, 255))
    if steps:
        for i, (s_, t0) in enumerate(steps):
            if t_local >= t0: d.text((18 * u, (62 + 28 * i) * u), "✓ " + s_ if False else "• " + s_, font=F(15 * u), fill=(200, 255, 220, 255), anchor="lm")
    return im


def build(frame, t, anchor, sprite, rng_seed=0):
    base = frame.astype(np.float32); ax, ay = anchor
    ap = sm((t - T_APPEAR + 0.5) / 0.8)                                                                                      # allumage du faisceau juste avant l'image
    u = clamp((t - T_APPEAR) / 1.3)                                                                                          # révélation de la petite fille (balayage bas -> haut)
    gh, gw = sprite.shape[:2]; bob = 5 * math.sin(2 * math.pi * 0.55 * t); swx = 3 * math.sin(2 * math.pi * 0.31 * t + 1.0)
    cx, by = ax - 40 + swx, ay - 24 + bob                                                                                     # elle se tient sur le téléphone
    x0, y0 = int(cx - gw / 2), int(by - gh)
    out = base
    # --- lueur sur la table + faisceau du téléphone jusqu'à sa poitrine
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - ax) / 170) ** 2 + ((yy - ay) / 70) ** 2)) * ap
    cone = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(cone, np.int32([(ax - 60, ay - 10), (ax + 60, ay - 10), (cx + 110, by - gh * 0.55), (cx - 110, by - gh * 0.55)]), 255)
    cone = cv2.GaussianBlur(cone.astype(np.float32) / 255.0, (0, 0), 22) * ap * 0.55
    out = out + (glow[..., None] * np.float32([255, 215, 110]) * 0.70) + (cone[..., None] * np.float32([255, 200, 90]) * 0.40)
    # --- la petite fille (clé : fond noir = transparent, mélange « écran »)
    if u > 0:
        spr = sprite.copy(); yv = np.linspace(0, 1, gh, dtype=np.float32); front = 1.0 - u ** 0.8
        vis = np.clip((yv - front) / 0.05, 0, 1); bar = np.exp(-((yv - front) / 0.010) ** 2) * (1.0 if u < 1 else 0.0)
        spr = spr * vis[:, None, None] + bar[:, None, None] * np.float32([255, 240, 160])
        r = np.random.default_rng(int(t * 30) + 11); flick = 1.0 - (0.35 * (1 - u) * float(r.random() > 0.5)) - 0.04 * math.sin(t * 41)
        if (u < 0.9 or r.random() < 0.05) and r.random() < 0.3:                                                              # petits décalages numériques
            for _ in range(2): gy_ = int(r.uniform(0, gh - 50)); gh_ = int(r.uniform(8, 36)); spr[gy_:gy_ + gh_] = np.roll(spr[gy_:gy_ + gh_], int(r.choice([-1, 1]) * r.uniform(6, 18)), axis=1)
        speak = 1.0 + (0.10 * (0.5 + 0.5 * math.sin(t * 9.0)) if (14.0 < t < 24.0 or 26.0 < t < 33.0) else 0.0)                     # elle « parle » : pulsation de lumière
        G = np.zeros((H, W, 3), np.float32); ys0, ye0 = max(0, y0), min(H, y0 + gh); xs0, xe0 = max(0, x0), min(W, x0 + gw)
        G[ys0:ye0, xs0:xe0] = spr[ys0 - y0: ye0 - y0, xs0 - x0: xe0 - x0] * flick * speak
        veil = np.clip(cv2.GaussianBlur(G.max(axis=2) / 255.0, (0, 0), 25) * 0.9, 0, 0.5)                                    # voile sombre diffus = lisibilité sur les murs rouges
        out = out * (1 - veil[..., None])
        out = 255.0 - (255.0 - np.clip(out, 0, 255)) * (255.0 - np.clip(G * 1.15, 0, 255)) / 255.0
    # --- panneaux de requêtes (apparaissent quand elle traite)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    PS = 1.32                                                                                                              # taille des panneaux (lisibles sur un écran de téléphone)
    def put(p, x, y, t0, dur=99.0):
        a = clamp((t - t0) / 0.35) * clamp((t0 + dur - t) / 0.35)
        if a <= 0: return
        s_ = lerp(0.92, 1.0, sm((t - t0) / 0.35)); img = p.resize((int(p.width / S * s_ * PS), int(p.height / S * s_ * PS)), Image.LANCZOS); r_, g_, b_, a_ = img.split(); a_ = a_.point(lambda q: int(q * a * (0.93 + 0.07 * math.sin(t * 37)))); lay.alpha_composite(Image.merge("RGBA", (r_, g_, b_, a_)), (int(x), int(y)))
    if t > 5.5: put(panel(270, 74, "CLAUDE  ·  EN LIGNE", [("Statut", "J'écoute…" if t < 14.0 else ("Je traite…" if t < 25.0 else "Création…"), 0.0)], 99), 690, 250, 5.5, 99)
    put(panel(330, 170, "PRODUIT VIRAL", [("Produit", "Semelles Cloud 4D", 0.2), ("Marge estimée", "62 %", 0.8), ("Tendance", "+180 %", 1.4)], t - 15.0), 560, 372, 15.0, 6.2)
    put(panel(330, 126, "AUDIENCE", [("Public", "18 – 45 ans", 0.2), ("Livraison", "Offerte", 0.8)], t - 21.4), 560, 372, 21.4, 4.0)
    put(panel(340, 176, "BOUTIQUE SHOPIFY", [], t - 26.2, bar=(t - 26.4) / 4.6, steps=[("Thème « Cocoon & Cie »", 0.4), ("Produit + photos", 1.6), ("Paiement sécurisé", 2.8), ("Mise en ligne", 4.0)]), 550, 372, 26.2, 8.0)
    L = np.array(lay).astype(np.float32); la = L[..., 3:4] / 255.0
    out = out * (1 - 0.30 * la) + L[..., :3][..., ::-1] * la
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--clip", required=True); ap.add_argument("--sprite", required=True); ap.add_argument("--phone", required=True)
    ap.add_argument("--t", type=float, nargs="+", default=[4.6, 7.0, 16.0, 29.0]); ap.add_argument("--out", required=True); ap.add_argument("--video", action="store_true"); ap.add_argument("--range", default="0,300"); ap.add_argument("--height", type=int, default=820)
    a = ap.parse_args(); sprite = load_sprite(a.sprite, a.height)
    P = np.load(a.phone); n = len(P); xs, ys = P[:, 1].copy(), P[:, 2].copy()
    xs = gaussian_filter1d(median_filter(xs, 9, mode="nearest"), 6) * 1.5; ys = gaussian_filter1d(median_filter(ys, 9, mode="nearest"), 6) * 1.5        # repère 720p -> 1080x1920
    cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    def frame_at(i):
        cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read(); return cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
    if a.video:
        os.makedirs(a.out, exist_ok=True); f0, f1 = [int(v) for v in a.range.split(",")]
        for i in range(f0, f1): cv2.imwrite(os.path.join(a.out, f"k_{i:04d}.jpg"), build(frame_at(i), i / fps, (xs[min(i, n - 1)], ys[min(i, n - 1)]), sprite), [cv2.IMWRITE_JPEG_QUALITY, 94])
        print("done"); return
    tiles = []
    for t in a.t: i = min(n - 1, int(t * fps)); tiles.append(cv2.resize(build(frame_at(i), t, (xs[i], ys[i]), sprite), (540, 960)))
    cv2.imwrite(a.out, np.concatenate(tiles, axis=1), [cv2.IMWRITE_JPEG_QUALITY, 92]); print("ok", a.out)


if __name__ == "__main__": main()
