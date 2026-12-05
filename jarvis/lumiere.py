#!/usr/bin/env python3
"""Lumière de studio derrière le téléphone : contre-jour blanc-bleuté qui monte de derrière le téléphone, derrière Claude.
Mélange « écran » (jamais de saturation brutale) pondéré par la clarté de l'image : ce qui est sombre (téléphone, silhouettes) reste sombre -> vrai contre-jour.
Éléments : halo large, faisceau vertical doux, reflet sur la plateau de la table, fine traînée horizontale de lentille ; léger souffle d'intensité.
usage : python lumiere.py in.mp4 out.mp4            |   python lumiere.py in.mp4 planche.jpg --test t1 t2 ..."""
import subprocess, sys, os
import cv2, numpy as np

W, H, FPS = 1080, 1920, 30
PX, PY = 926.0, 1441.0                       # centre du téléphone (comme PHONE_C de nouveau.py)
GAIN = 1.6
T_ON, T_FULL = 9.3, 10.3                     # s : la lumière monte quand Claude apparaît
COL = np.array((255, 238, 205), np.float32)  # BGR : blanc très légèrement bleuté


def gauss(cx, cy, rx, ry, p=1.0):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r2 = ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2
    return np.exp(-(r2 ** p) * 1.0)


def make_layers():
    halo = gauss(PX - 10, PY - 70, 330, 300, 0.85) * 0.30                       # halo derrière Claude / le téléphone
    core = gauss(PX - 10, PY - 40, 150, 60) * 0.34                              # noyau chaud juste derrière le téléphone
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    shaft = np.exp(-((x - (PX - 10)) / 85.0) ** 2) * np.clip((PY - 60 - y) / 700.0, 0, 1) ** 0.6 * np.clip((PY - 40 - y) / 120.0 + 0.0, 0, 1)
    shaft *= np.exp(-np.clip(PY - 60 - y, 0, None) / 520.0) * 0.26               # faisceau vertical doux qui s'éteint en montant
    table = gauss(PX - 40, PY + 30, 330, 55) * 0.20                             # reflet sur le plateau de la table
    streak = gauss(PX - 10, PY - 55, 520, 6) * 0.14                             # fine traînée horizontale (reflet de lentille)
    L = halo + core + shaft + table + streak
    return np.clip(L, 0, 1.2).astype(np.float32)


LAYER = make_layers()


def amount(t):
    u = np.clip((t - T_ON) / (T_FULL - T_ON), 0, 1); u = u * u * (3 - 2 * u)
    return u * GAIN * (1.0 + 0.04 * np.sin(2 * np.pi * 0.37 * t) + 0.02 * np.sin(2 * np.pi * 1.3 * t))


def light(fr, t):
    a = amount(t)
    if a <= 0: return fr
    f = fr.astype(np.float32) / 255.0
    lum = (f[..., 0] * 0.114 + f[..., 1] * 0.587 + f[..., 2] * 0.299)
    sm = np.clip((lum - 0.04) / 0.40, 0, 1); sm = sm * sm * (3 - 2 * sm)         # sombre = reste sombre (contre-jour)
    w = (0.10 + 0.90 * sm)[..., None]
    g = np.clip(LAYER * a, 0, 1.0)[..., None] * (COL / 255.0) * w
    o = 1.0 - (1.0 - f) * (1.0 - np.clip(g, 0, 1))                              # écran
    return np.clip(o * 255.0, 0, 255).astype(np.uint8)


def main():
    src, out = sys.argv[1:3]
    if "--test" in sys.argv:
        ts = [float(v) for v in sys.argv[sys.argv.index("--test") + 1:]]; tiles = []
        for t in ts:
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True)
            fr = np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3); a, b = fr[600:1700, 280:1080], light(fr, t)[600:1700, 280:1080]
            tiles.append(np.vstack([a, b]))
        cv2.imwrite(out, cv2.resize(np.hstack(tiles), None, fx=0.6, fy=0.6, interpolation=cv2.INTER_AREA)); return
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", src,
                            "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", os.environ.get("QCRF", "17"), "-preset", os.environ.get("QPRESET", "slow"), "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest",
                            "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    n = 0
    while True:
        b = dec.stdout.read(W * H * 3)
        if len(b) < W * H * 3: break
        enc.stdin.write(light(np.frombuffer(b, np.uint8).reshape(H, W, 3), n / FPS).tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print("images", n)


if __name__ == "__main__":
    main()
