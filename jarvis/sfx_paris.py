#!/usr/bin/env python3
"""Bruitages de la vidéo Paris, découpés TELS QUELS dans la vidéo d'exemple de l'utilisateur (sons « RISER », « CASH », « GLITCH ») :
  - whoosh  = fin du RISER (montée, coupée net au sommet, comme dans l'exemple) : sommet calé sur la naissance de chaque projection ;
  - cash    = CASH en entier (pièces + « ching ») : quand Lucas valide le site, puis les pubs ;
  - clic    = début en rafale du GLITCH : à chaque post envoyé sur les réseaux.
usage : python sfx_paris.py reference.wav duree_s sortie.wav"""
import subprocess, sys

import numpy as np

ref, dur, out = sys.argv[1], float(sys.argv[2]), sys.argv[3]; SR = 44100
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", ref, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2)


def seg(a, b, fin=0.0, fout=0.0):
    s = x[int(a * SR): int(b * SR)].copy(); s /= max(1e-6, np.abs(s).max())
    if fin > 0: n = int(fin * SR); s[:n] *= (0.5 - 0.5 * np.cos(np.linspace(0, np.pi, n)))[:, None]
    if fout > 0: n = int(fout * SR); s[-n:] *= (0.5 + 0.5 * np.cos(np.linspace(0, np.pi, n)))[:, None]
    return s


WHOOSH = seg(1.93, 2.955, fin=0.12); CASH = seg(3.205, 5.11, fin=0.001); CLICK = seg(5.405, 5.605, fin=0.002, fout=0.012)
G_WHOOSH, G_CASH, G_CLICK = 0.30, 0.25, 0.32          # niveaux sous la voix
from etirement import st, EXTRA
CUTS_T = [(305 / 30.0, 461 / 30.0), (732 / 30.0 + EXTRA, 1028 / 30.0 + EXTRA)]       # parties retirées de la timeline d'origine (T)


def V(t): t = st(t); return t - sum(max(0.0, min(t, e) - s_) for s_, e in CUTS_T)      # temps de la timeline d'origine -> temps de la vidéo finale


# événements en temps T (timeline d'origine) : naissance de chaque projection (le sommet du whoosh tombe 0,30 s après)
PROJ = [V(t) for t in (19.77, 21.07, 39.53, 53.43, 54.43, 55.43, 75.27)]      # photo, carte « produit viral », site, 3 pubs, mot PROTOCOLE
CASH_AT = [V(41.35), V(55.80)]                            # « Ah ouais, le site, il est banger » / « Ok, c'est lourd »
POSTS = [V(67.20), V(67.80), V(68.40)]                    # les trois pubs partent vers Instagram, Facebook, TikTok
y = np.zeros((int(dur * SR), 2), np.float32)


def put(sig, t, g):
    i = int(round(t * SR)); j = min(len(y), i + len(sig))
    if i < 0 or i >= len(y): return
    y[i:j] += sig[:j - i] * g


def drop(f0, dur_=0.30):
    """goutte d'eau : sinusoïde dont la hauteur grimpe vite (bulle), enveloppe courte + petit clic d'impact -> stéréo."""
    t = np.arange(int(dur_ * SR)) / SR; f = f0 * (1.0 + 1.6 * (1.0 - np.exp(-t / 0.045))); ph = 2 * np.pi * np.cumsum(f) / SR
    env = (1.0 - np.exp(-t / 0.002)) * np.exp(-t / 0.075); s_ = (np.sin(ph) + 0.25 * np.sin(2 * ph)) * env
    click = np.random.default_rng(3).standard_normal(len(t)) * np.exp(-t / 0.004) * 0.18
    s_ = s_ + click; s_ *= 1.0 / max(1e-6, np.abs(s_).max()); return np.stack([s_, s_], axis=1).astype(np.float32)


T_ROUL, BOUNCE_D = 7.35 - 2.3333, 0.90                  # la roulette tombe à T = 7,35 - 2,333 s (V = T avant la coupe)
G_DROP = 0.30
for hb, g_, f_ in ((1 / 2.75, 1.0, 700.0), (2 / 2.75, 0.5, 820.0), (2.5 / 2.75, 0.28, 950.0)): put(drop(f_), T_ROUL + hb * BOUNCE_D, G_DROP * g_)
for a0 in PROJ: put(WHOOSH, a0 + 0.30 - len(WHOOSH) / SR, G_WHOOSH)
for t in CASH_AT: put(CASH, t, G_CASH)
for t in POSTS: put(CLICK, t, G_CLICK)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out], input=np.clip(y, -1, 1).tobytes(), check=True)
print("whoosh", round(len(WHOOSH) / SR, 3), "s ; cash", round(len(CASH) / SR, 3), "s ; clic", round(len(CLICK) / SR, 3), "s ->", out)
