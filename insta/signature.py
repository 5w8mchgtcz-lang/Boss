#!/usr/bin/env python3
"""Signature Instagram (style de la vidéo de référence « POV: when you realize the end of social media is near »).

Ce que le script ajoute à n'importe quelle vidéo verticale :
  1. (optionnel) la légende « POV: ... » en haut, police grasse blanche centrée, sur 1 ou 2 lignes ;
  2. le filigrane : petit logo Instagram (contour blanc) + @PSEUDO en majuscules condensées, collé à droite de la légende ;
     à mi-vidéo il saute à gauche, au milieu de l'image (comme dans la référence), avec un éclair aux couleurs Instagram ;
  3. l'écran de fin : la dernière image se fige, se floute et s'assombrit, puis le logo Instagram apparaît en grand au centre
     avec @PSEUDO dessous ; le logo passe du blanc au dégradé Instagram (qui tourne), puis revient au blanc.

usage :
  python signature.py IN.mp4 OUT.mp4 [--handle nosleepinboy] [--pov "POV: ...|deuxième ligne"] [--pov-y 0.26] [--switch 9.5] [--wm-y 0.73] [--outro 3.5]
  python signature.py IN.mp4 planche.jpg --test 1 10 25.2 26 27.5   (planche de contrôle, temps de la vidéo finale)
"""
import argparse, math, os, subprocess, sys

import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
F_HANDLE = f"{HERE}/fonts/Oswald-Medium.woff"      # pseudo : capitales condensées
F_POV = f"{HERE}/fonts/Poppins-Bold.woff"          # légende POV
IG_STOPS = [(0.00, (254, 218, 117)), (0.25, (250, 126, 30)), (0.50, (214, 41, 118)),
            (0.75, (150, 47, 191)), (1.00, (79, 91, 213))]          # jaune, orange, rose, violet, bleu


# ---------------------------------------------------------------- dessin
def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.4 * (u - 1) ** 3 + 1.4 * (u - 1) ** 2


def smooth(u):
    u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def glyph_mask(size):
    """Masque (L) du logo Instagram en contour : carré arrondi, cercle, point. Suréchantillonné x4."""
    k = 4; S = size * k; m = Image.new("L", (S, S), 0); d = ImageDraw.Draw(m)
    sw = max(2, round(0.085 * S)); r = 0.29 * S
    d.rounded_rectangle([sw / 2, sw / 2, S - sw / 2, S - sw / 2], radius=r, outline=255, width=sw)
    c = S / 2; rc = 0.215 * S
    d.ellipse([c - rc - sw / 2, c - rc - sw / 2, c + rc + sw / 2, c + rc + sw / 2], outline=255, width=sw)
    rd = 0.058 * S; dx, dy = 0.755 * S, 0.245 * S
    d.ellipse([dx - rd, dy - rd, dx + rd, dy + rd], fill=255)
    return m.resize((size, size), Image.LANCZOS)


def gradient(size, angle, shift=0.0):
    """Dégradé Instagram (RGB) le long d'une direction qui tourne ; `shift` fait défiler les couleurs."""
    y, x = np.mgrid[0:size, 0:size].astype(np.float32) / max(1, size - 1) - 0.5
    t = (x * math.cos(angle) + y * math.sin(angle)) / 0.72 + 0.5 + shift
    t = np.clip(t, 0, 1)
    out = np.zeros((size, size, 3), np.float32)
    pos = [s[0] for s in IG_STOPS]
    for ch in range(3):
        out[..., ch] = np.interp(t, pos, [s[1][ch] for s in IG_STOPS])
    return out


def logo_rgba(size, mix=0.0, angle=math.radians(-45), shift=0.0, pastel=0.0):
    """Logo RGBA : blanc (mix=0) -> dégradé Instagram (mix=1) ; `pastel` éclaircit le dégradé (retour vers le blanc)."""
    a = np.asarray(glyph_mask(size), np.float32)
    col = np.full((size, size, 3), 255, np.float32)
    if mix > 0:
        g = gradient(size, angle, shift)
        g = g + (255 - g) * pastel
        col = col * (1 - mix) + g * mix
    return np.dstack([col, a]).astype(np.uint8)


def text_rgba(text, font, fill=(255, 255, 255), shadow=0.55, blur=None, stroke=0):
    """Texte blanc avec ombre douce, rendu sur un calque RGBA ajusté au texte."""
    l, t, r, b = font.getbbox(text, stroke_width=stroke)
    pad = int(font.size * 0.5); w, h = r - l + 2 * pad, b - t + 2 * pad
    blur = blur if blur is not None else max(1, font.size * 0.12)
    sh = Image.new("L", (w, h), 0); ImageDraw.Draw(sh).text((pad - l, pad - t + font.size * 0.04), text, font=font, fill=255,
                                                           stroke_width=stroke)
    sh = sh.filter(ImageFilter.GaussianBlur(blur))
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    img.putalpha(sh.point(lambda v: int(v * shadow)))
    ImageDraw.Draw(img).text((pad - l, pad - t), text, font=font, fill=fill + (255,), stroke_width=stroke)
    return np.asarray(img), (pad - l, pad - t)


def paste(canvas, rgba, x, y, alpha=1.0):
    """Colle un calque RGBA (numpy) sur `canvas` (float32 RGB HxWx3), coin haut-gauche (x, y)."""
    x, y = int(round(x)), int(round(y)); h, w = rgba.shape[:2]; H, W = canvas.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    src = rgba[y0 - y:y1 - y, x0 - x:x1 - x].astype(np.float32)
    a = src[..., 3:4] / 255.0 * alpha
    canvas[y0:y1, x0:x1] = canvas[y0:y1, x0:x1] * (1 - a) + src[..., :3] * a


# ---------------------------------------------------------------- calques fixes
class Layers:
    def __init__(self, W, H, handle, pov, wm_y=0.73, pov_y=0.26):
        self.wm_y = wm_y
        self.W, self.H = W, H; s = self.s = W / 720.0
        self.handle = "@" + handle.lstrip("@").upper()
        # légende POV (centres des lignes : y 310 et 354 à 720 px de large)
        self.pov = []; self.anchor = (663 * s, 354 * s)   # fin de la dernière ligne de légende (droite, centre vertical)
        if pov:
            f = ImageFont.truetype(F_POV, round(30 * s))
            lines = pov.split("|")
            y0 = pov_y * H - (len(lines) - 1) * 22 * s   # pov_y = centre vertical du bloc de légende
            for i, ln in enumerate(lines):
                img, (ox, oy) = text_rgba(ln.strip(), f, shadow=0.6)
                th = f.getbbox("Ag")[3] - f.getbbox("Ag")[1]
                tw = f.getbbox(ln.strip())[2] - f.getbbox(ln.strip())[0]
                self.pov.append((img, (W - tw) / 2 - ox, y0 + i * 44 * s - th / 2 - oy))
                self.anchor = ((W + tw) / 2 + 28 * s, y0 + i * 44 * s)
        # filigrane : logo 36 px + pseudo 16 px
        self.small = round(36 * s)
        self.wm_logo = logo_rgba(self.small)
        fh = ImageFont.truetype(F_HANDLE, round(15.5 * s))
        self.wm_text, self.wm_off = text_rgba(self.handle, fh, shadow=0.6)
        self.wm_tw = fh.getbbox(self.handle)[2] - fh.getbbox(self.handle)[0]
        # écran de fin : logo 100 px, pseudo 26 px
        self.big = round(100 * s)
        fb = ImageFont.truetype(F_HANDLE, round(25 * s))
        self.end_text, self.end_off = text_rgba(self.handle, fb, shadow=0.5)
        self.end_tw = fb.getbbox(self.handle)[2] - fb.getbbox(self.handle)[0]

    def draw_pov(self, c, alpha=1.0):
        for img, x, y in self.pov: paste(c, img, x, y, alpha)

    def draw_watermark(self, c, pos, alpha=1.0, flash=0.0):
        s = self.s
        if pos == "A":     # à droite, collé à la fin de la légende (le logo mord légèrement sur le dernier mot)
            ax, ay = self.anchor; ax = min(ax, self.W - 20 * s)
            lx, ly = ax - self.small, ay - 36 * s; tx = ax - self.wm_tw; ty = ay + 27 * s
        else:              # à gauche, vers le bas de l'image (hauteur réglable)
            yc = self.wm_y * self.H
            lx, ly = 17 * s, yc - 18 * s; tx = 18 * s; ty = yc + 17 * s
        logo = self.wm_logo if flash <= 0 else logo_rgba(self.small, mix=flash)
        paste(c, logo, lx, ly, alpha)
        paste(c, self.wm_text, tx - self.wm_off[0], ty - self.wm_off[1], alpha)


# ---------------------------------------------------------------- écran de fin
def end_frame(base, L, u, D):
    """base : dernière image (float32 RGB) avec légende ; u : secondes depuis le début de l'écran de fin."""
    s = L.s; H, W = base.shape[:2]
    k = smooth(u / 0.35)
    if k > 0:
        sig = 7 * s * k
        bl = cv2.GaussianBlur(base, (0, 0), sig) if sig > 0.3 else base
        c = bl * (1 - 0.58 * k)
    else:
        c = base.copy()
    # logo : apparition « pop » blanche, puis dégradé qui tourne, puis retour au blanc
    pop = ease_out_back((u - 0.12) / 0.32)
    if pop > 0:
        mix = smooth((u - 0.55) / 0.35) * (1 - smooth((u - (D - 1.15)) / 0.55))
        pastel = smooth((u - (D - 1.55)) / 0.5) * 0.75
        ang = math.radians(-45) + (u - 0.55) * 1.6
        size = max(4, round(L.big * (0.55 + 0.45 * pop)))
        logo = logo_rgba(size, mix=mix, angle=ang, shift=0.12 * math.sin(u * 2.2), pastel=pastel)
        cx, cy = 360 * s, 612 * s
        paste(c, logo, cx - size / 2, cy - size / 2, min(1.0, (u - 0.12) / 0.12))
    ta = smooth((u - 0.30) / 0.25)
    if ta > 0:
        tx = (W - L.end_tw) / 2; ty = 721 * s + (1 - ta) * 10 * s
        paste(c, L.end_text, tx - L.end_off[0], ty - L.end_off[1], ta)
    return c


# ---------------------------------------------------------------- rendu
def probe(path):
    cap = cv2.VideoCapture(path)
    W, H = int(cap.get(3)), int(cap.get(4)); fps = cap.get(5) or 30; n = int(cap.get(7)); cap.release()
    return W, H, fps, n


def has_audio(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index", "-of", "csv=p=0", path],
                       capture_output=True, text=True)
    return bool(r.stdout.strip())


def compose(frame_rgb, L, t, switch):
    c = frame_rgb.astype(np.float32)
    L.draw_pov(c)
    fl = 0.18  # fondu du saut A -> B
    if t < switch - fl:
        L.draw_watermark(c, "A")
    elif t < switch:
        L.draw_watermark(c, "A", alpha=(switch - t) / fl)
    else:
        a = min(1.0, (t - switch) / fl)
        flash = max(0.0, 1 - (t - switch) / 0.6)
        L.draw_watermark(c, "B", alpha=a, flash=flash)
    return c


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("inp"); ap.add_argument("out")
    ap.add_argument("--handle", default="nosleepinboy")
    ap.add_argument("--pov", default="", help="légende ; '|' sépare les deux lignes")
    ap.add_argument("--pov-y", type=float, default=0.26, help="hauteur (fraction de l'image) du centre de la légende")
    ap.add_argument("--switch", type=float, default=None, help="seconde où le filigrane passe à gauche (défaut : mi-vidéo)")
    ap.add_argument("--wm-y", type=float, default=0.73, help="hauteur (fraction de l'image) du filigrane en 2e position")
    ap.add_argument("--outro", type=float, default=3.5, help="durée de l'écran de fin (s)")
    ap.add_argument("--crf", type=int, default=14)
    ap.add_argument("--test", type=float, nargs="*", help="planche de contrôle aux temps donnés")
    a = ap.parse_args()

    W, H, fps, n = probe(a.inp); dur = n / fps
    switch = a.switch if a.switch is not None else dur * 0.55
    L = Layers(W, H, a.handle, a.pov, a.wm_y, a.pov_y); D = a.outro
    cap = cv2.VideoCapture(a.inp)

    def last_frame():
        cap.set(cv2.CAP_PROP_POS_FRAMES, max(0, n - 2)); last = None
        while True:
            ok, f = cap.read()
            if not ok: break
            last = f
        base = cv2.cvtColor(last, cv2.COLOR_BGR2RGB).astype(np.float32); L.draw_pov(base); return base

    if a.test:
        tiles = []
        base = None
        for t in a.test:
            if t < dur:
                cap.set(cv2.CAP_PROP_POS_FRAMES, int(t * fps)); ok, f = cap.read()
                c = compose(cv2.cvtColor(f, cv2.COLOR_BGR2RGB), L, t, switch)
            else:
                base = base if base is not None else last_frame()
                c = end_frame(base, L, t - dur, D)
            im = Image.fromarray(np.clip(c, 0, 255).astype(np.uint8)).resize((W // 3, H // 3), Image.LANCZOS)
            ImageDraw.Draw(im).text((10, 10), f"{t:.2f}s", fill=(255, 255, 0))
            tiles.append(im)
        sheet = Image.new("RGB", (len(tiles) * (W // 3), H // 3))
        for i, im in enumerate(tiles): sheet.paste(im, (i * (W // 3), 0))
        sheet.save(a.out, quality=90); print("planche :", a.out); return

    tmp = a.out + ".video.mp4"
    enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", f"{fps}",
                            "-i", "-", "-c:v", "libx264", "-preset", "slow", "-crf", str(a.crf), "-pix_fmt", "yuv420p", tmp],
                           stdin=subprocess.PIPE)
    i = 0; last = None
    while True:
        ok, f = cap.read()
        if not ok: break
        rgb = cv2.cvtColor(f, cv2.COLOR_BGR2RGB); last = rgb
        enc.stdin.write(np.clip(compose(rgb, L, i / fps, switch), 0, 255).astype(np.uint8).tobytes()); i += 1
        if i % 60 == 0: print(f"\r{i}/{n}", end="", flush=True)
    base = last.astype(np.float32); L.draw_pov(base)
    for j in range(int(round(D * fps))):
        enc.stdin.write(np.clip(end_frame(base, L, j / fps, D), 0, 255).astype(np.uint8).tobytes())
    enc.stdin.close(); enc.wait(); print()
    total = i / fps + D
    if has_audio(a.inp):
        af = f"apad=whole_dur={total:.3f},afade=t=out:st={i / fps - 0.2:.3f}:d=1.2"
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", a.inp, "-map", "0:v", "-map", "1:a", "-af", af,
               "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-t", f"{total:.3f}", "-movflags", "+faststart", a.out]
    else:
        cmd = ["ffmpeg", "-y", "-v", "error", "-i", tmp, "-c", "copy", "-movflags", "+faststart", a.out]
    subprocess.run(cmd, check=True); os.remove(tmp); print("ok :", a.out, f"({total:.1f}s)")


if __name__ == "__main__":
    main()
