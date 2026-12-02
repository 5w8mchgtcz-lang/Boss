#!/usr/bin/env python3
"""Sound design de l'hologramme : montée d'énergie, allumage du faisceau, ouverture du panneau, bips numériques à chaque commande. usage: python holo_audio.py out.wav [durée]"""
import sys, numpy as np, scipy.io.wavfile as w
SR = 44100; DUR = float(sys.argv[2]) if len(sys.argv) > 2 else 8.0; DENSE = len(sys.argv) > 3 and sys.argv[3] == 'dense'; CLEAN = len(sys.argv) > 3 and sys.argv[3] == 'clean'
ARR = [] if CLEAN else ([1.0 + 0.27 * i for i in range(30)] if DENSE else [2.6 + 0.62 * i for i in range(6)])
out = np.zeros(int(SR * DUR)); rng = np.random.default_rng(5)
def add(t, x, g=1.0):
    i = int(t * SR); n = min(len(x), len(out) - i)
    if n > 0: out[i:i + n] += g * x[:n]
def tone(f, d, dec, g=1.0, f1=None):
    t = np.arange(int(SR * d)) / SR; ff = f if f1 is None else f + (f1 - f) * t / d
    return g * np.sin(2 * np.pi * np.cumsum(ff) / SR) * np.exp(-t * dec) * np.minimum(1, t * 600)
def sweep(d, f0, f1, g=1.0):
    t = np.arange(int(SR * d)) / SR; x = rng.standard_normal(len(t)); ph = np.cumsum(np.linspace(f0, f1, len(t))) / SR
    y = x * (0.5 + 0.5 * np.sin(2 * np.pi * ph)) ; y = np.convolve(y, np.ones(12) / 12, "same"); y /= np.abs(y).max() + 1e-9
    return g * y * np.sin(np.pi * t / d) ** 2
add(0.2, tone(70, 1.4, 1.5, 0.35, 140)); add(0.3, sweep(1.2, 200, 3000, 0.28))                         # montée d'énergie
add(0.75, tone(60, 1.0, 3, 0.55)); add(0.8, sweep(0.9, 600, 5000, 0.3))                                 # allumage du faisceau
add(1.3, sweep(0.9, 300, 4500, 0.35)); add(1.35, tone(880, 0.5, 6, 0.18, 1760))                         # ouverture du panneau
for k, t in enumerate(ARR):
    g = 0.35 if DENSE else 1.0; f0 = 1568 * (1 + 0.06 * (k % 4)) if DENSE else 1568
    add(t, tone(f0, 0.25, 14, 0.22 * g)); add(t + 0.07, tone(f0 * 1.5, 0.30, 12, 0.2 * g)); add(t, sweep(0.18, 2000, 7000, 0.1 * g))
t = np.arange(int(SR * DUR)) / SR; out += 0.035 * np.sin(2 * np.pi * 55 * t) * np.clip((t - 0.8) / 1, 0, 1) * np.clip((DUR - t) / 1.2, 0, 1)   # nappe grave
out *= 0.85 / (np.abs(out).max() + 1e-9); w.write(sys.argv[1], SR, (np.clip(out, -1, 1) * 32767).astype(np.int16))
