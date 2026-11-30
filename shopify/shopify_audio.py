#!/usr/bin/env python3
"""Sound design de l'effet « ventes Shopify » : pop d'ouverture, tintements de commande, whoosh de levée. usage: python shopify_audio.py out.wav"""
import sys, numpy as np, scipy.io.wavfile as w
SR = 44100; DUR = 10.0; ARR = [3.3, 3.95, 4.6, 5.25, 5.9]; T_OPEN = 1.5; T_LIFT = 7.0
out = np.zeros(int(SR * DUR))
def add(t, x, g=1.0):
    i = int(t * SR); n = min(len(x), len(out) - i); out[i:i + n] += g * x[:n]
def tone(f, d, dec, g=1.0):
    t = np.arange(int(SR * d)) / SR; return g * np.sin(2 * np.pi * f * t) * np.exp(-t * dec) * np.minimum(1, t * 800)
def padto(x, n): return np.pad(x, (0, n - len(x)))
def bell(f, g=1.0):
    n = int(SR * 1.2); return padto(tone(f, 1.2, 5.5, g), n) + padto(tone(f * 2.76, 0.6, 11, 0.35 * g), n) + padto(tone(f * 5.4, 0.3, 22, 0.12 * g), n)
def noise(d, f0, f1, dec, g=1.0, seed=1):
    rng = np.random.default_rng(seed); x = rng.standard_normal(int(SR * d)); t = np.arange(len(x)) / SR
    fx = np.fft.rfft(x); fr = np.fft.rfftfreq(len(x), 1 / SR); env = np.exp(-((fr - np.interp(t.mean(), [0, 1], [f0, f1])) / (f1 - f0 + 1)) ** 2)
    y = np.fft.irfft(fx * env, len(x)); y /= np.abs(y).max() + 1e-9; return g * y * np.exp(-t * dec) * np.minimum(1, t * 60)
def whoosh(d, g=1.0, up=True):
    rng = np.random.default_rng(3); x = rng.standard_normal(int(SR * d)); n = len(x); t = np.arange(n) / SR
    y = np.zeros(n); cut = np.linspace(300, 5000, n) if up else np.linspace(5000, 300, n)
    a = np.exp(-2 * np.pi * cut / SR); prev = 0.0
    for i in range(n): prev = (1 - a[i]) * x[i] + a[i] * prev; y[i] = prev
    env = np.sin(np.pi * t / d) ** 2; y = y / (np.abs(y).max() + 1e-9); return g * y * env
add(T_OPEN - 0.05, tone(180, 0.35, 9, 0.5)); add(T_OPEN - 0.05, whoosh(0.5, 0.18)); add(T_OPEN + 0.12, tone(520, 0.4, 12, 0.25))
for k, t in enumerate(ARR): add(t, bell(2093, 0.3)); add(t, noise(0.12, 4000, 8000, 30, 0.07, k)); add(t + 0.11, bell(2794, 0.26))
add(T_LIFT - 0.1, whoosh(1.6, 0.22, True)); add(T_LIFT + 0.4, tone(90, 1.2, 3, 0.25))
out *= 0.9 / (np.abs(out).max() + 1e-9); fade = np.minimum(1, np.minimum(np.arange(len(out)) / (SR * 0.05), (len(out) - np.arange(len(out))) / (SR * 0.5))); out *= fade
w.write(sys.argv[1] if len(sys.argv) > 1 else "shopify_sfx.wav", SR, (out * 32767).astype(np.int16))
