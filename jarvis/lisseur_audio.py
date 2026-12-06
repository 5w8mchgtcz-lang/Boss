#!/usr/bin/env python3
"""Sound design de la vidéo « lisseur » : nappe de studio, whooshs à chaque projection, frappe de clavier, obturateur + impact sur les
captures d'écran, « cash » sur la foule, petits « pop » pour chaque pub sociale, accord final. L'audio d'origine (bruit de pièce, -45 LUFS) n'est pas utilisé.
usage : python lisseur_audio.py sortie.wav"""
import subprocess, sys
import numpy as np

SR = 44100; DUR = 36.25
SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"
rng = np.random.default_rng(7)
y = np.zeros((int(DUR * SR), 2), np.float32)


def load(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def put(sig, t, g=1.0, pan=0.0):
    if sig.ndim == 1: sig = np.stack([sig, sig], 1)
    i = int(round(t * SR)); j = min(len(y), i + len(sig))
    if i < 0 or i >= len(y): return
    l, r = (1 - max(0, pan)), (1 + min(0, pan)); s = sig[:j - i] * g; y[i:j, 0] += s[:, 0] * l; y[i:j, 1] += s[:, 1] * r


W1, W2, IMP, POP, GLI = (load(f"{SP}/sfx/{n}.aac") for n in ("whoosh1", "whoosh2", "impact1", "pop1", "glitch1"))
SHUT = load(f"{SP}/ref6/shut/crispy.aac"); SHUT /= np.abs(SHUT).max()
CASH = load(f"{SP}/sons/shopify_chaching_seul.wav")
for a in (W1, W2, IMP, POP, GLI, CASH): a /= max(1e-6, np.abs(a).max())


def tick(f=2600.0, d=0.012, g=1.0):
    t = np.arange(int(d * SR)) / SR; s = (np.sin(2 * np.pi * f * t) * 0.6 + rng.standard_normal(len(t)) * 0.5) * np.exp(-t / (d / 4)); return (s * g).astype(np.float32)


def shutter():
    a = tick(3400, 0.020, 1.0); b = tick(1900, 0.030, 0.8); s = np.zeros(int(0.12 * SR), np.float32); s[:len(a)] += a; s[int(0.07 * SR):int(0.07 * SR) + len(b)] += b; return s


def chime(freqs=(1568.0, 2093.0, 2637.0), d=1.6):
    t = np.arange(int(d * SR)) / SR; s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t / (0.5 + 0.1 * k)) for k, f in enumerate(freqs)) / len(freqs); s *= (1 - np.exp(-t / 0.004)); return s.astype(np.float32)


def pad():
    """nappe de studio : accords Am9 / Fmaj7 / C / G, très douce + pouls grave."""
    n = len(y); t = np.arange(n) / SR; out = np.zeros(n, np.float32)
    ch = [(110.0, 164.8, 220.0, 261.6, 329.6, 392.0), (87.3, 130.8, 174.6, 220.0, 261.6, 329.6), (65.4, 130.8, 196.0, 261.6, 329.6, 392.0), (98.0, 146.8, 196.0, 246.9, 293.7, 392.0)]
    for k in range(int(DUR // 9) + 1):
        t0, t1 = k * 9.0, (k + 1) * 9.0; env = np.clip((t - t0) / 2.5, 0, 1) * np.clip((t1 + 1.5 - t) / 2.5, 0, 1) * ((t >= t0 - 0.01) & (t < t1 + 1.5))
        for f in ch[k % 4]:
            for det in (-0.6, 0.0, 0.7):
                out += (np.sin(2 * np.pi * (f + det) * t) + 0.3 * np.sin(4 * np.pi * (f + det) * t)) * env * (1 + 0.25 * np.sin(2 * np.pi * 0.11 * t + f)) * 0.012
    for tb in np.arange(0.5, DUR, 1.0):                                              # pouls grave (60 bpm)
        i = int(tb * SR); d = int(0.35 * SR); tt = np.arange(min(d, n - i)) / SR; out[i:i + len(tt)] += np.sin(2 * np.pi * (52 + 30 * np.exp(-tt / 0.05)) * tt) * np.exp(-tt / 0.10) * 0.08
    return np.stack([out, out], 1)


y += pad() * 1.0
# --- whooshs à la naissance de chaque projection
for t0 in (4.2, 8.0, 13.0, 17.0): put(W2, t0 - 0.35, 0.55)
put(W1, 23.2 - 0.9, 0.6); put(W1, 31.9 - 0.9, 0.6)
for t0 in (23.7, 24.2, 24.7): put(W2, t0 - 0.35, 0.40, pan=-0.3 if t0 < 24.4 else 0.3)
for t0 in (23.2, 23.7, 24.2, 24.7): put(POP, t0 + 0.1, 0.65)
# --- frappe du prompt (clics doux)
for a, b, dt in ((8.40, 10.35, 0.04), (17.3, 18.85, 0.033)):
    for t0 in np.arange(a, b, dt): put(tick(rng.uniform(1800, 3200), 0.010, 1.0), t0 + rng.uniform(-0.004, 0.004), 0.16 * rng.uniform(0.6, 1.0))
# --- captures d'écran : montée -> impact + obturateur
for T0, FL in ((11.0, 12.1), (21.2, 22.3)):
    put(W1, T0 - 0.05, 0.45); put(W1[::-1].copy(), FL - 0.75, 0.30)
    put(SHUT, FL - 0.082, 1.0)                      # déclic d'obturateur type capture d'écran iPhone, 1er transitoire pile sur le flash
# --- foule : « cash »
put(CASH, 13.15, 0.55)
# --- pubs sociales : petits tics de compteur
for t0 in np.arange(24.9, 29.2, 0.42): put(tick(1700 + 600 * rng.random(), 0.022, 1.0), t0, 0.10, pan=rng.uniform(-0.5, 0.5))
# --- légendes pédagogiques : petit « pop » à chaque nouvelle étape, clic sur COPIER, projection « vidéo virale »
for t0 in (4.35, 8.10, 13.10, 17.10, 18.95, 23.30): put(POP, t0, 0.30)
put(tick(2400, 0.03, 1.0), 18.95, 0.45); put(tick(1500, 0.05, 1.0), 18.98, 0.30)
put(W2, 29.55 - 0.35, 0.5); put(POP, 29.6, 0.5)
# --- message final
put(IMP, 31.9 - 0.05, 0.8)
for t0 in np.arange(31.95, 33.6, 0.05): put(tick(rng.uniform(2200, 3600), 0.010, 1.0), t0, 0.14)
put(chime(), 33.4, 0.40); put(GLI, 31.9, 0.25)
y *= 0.9
tmp = sys.argv[1] + ".raw.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", tmp], input=np.clip(y, -1, 1).tobytes(), check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "highpass=f=30,loudnorm=I=-13.2:TP=-1.5:LRA=9,aresample=48000,alimiter=limit=0.84:level=disabled", "-ar", "48000", sys.argv[1]], check=True)
print("->", sys.argv[1])
