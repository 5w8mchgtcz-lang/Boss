#!/usr/bin/env python3
"""Retire [a, b[ secondes d'un wav (mêmes bornes que CUT dans continu.py) avec un fondu enchaîné court centré sur la coupe.
usage : python coupe_audio.py in.wav out.wav IMG_DEBUT IMG_FIN   (numéros d'images à 30 i/s)"""
import subprocess, sys

import numpy as np

src, out, f0, f1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); SR = 44100; FPS = 30
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)
a, b = int(round(f0 / FPS * SR)), int(round(f1 / FPS * SR)); h = int(0.015 * SR); f = 2 * h
t = np.linspace(0, np.pi / 2, f, dtype=np.float32)[:, None]                         # fondu à puissance constante
mid = x[a - h:a + h] * np.cos(t) + x[b - h:b + h] * np.sin(t)
y = np.concatenate([x[:a - h], mid, x[b + h:]])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out], input=y.tobytes(), check=True)
print("durée", len(y) / SR, "s (retiré", (b - a) / SR, "s)")
