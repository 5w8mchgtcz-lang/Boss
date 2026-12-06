#!/usr/bin/env python3
"""Sound design de la vidéo « lisseur » : nappe de studio, whooshs à chaque projection, frappe de clavier, obturateur + impact sur les
captures d'écran, « cash » sur la foule, petits « pop » pour chaque pub sociale, accord final. L'audio d'origine (bruit de pièce, -45 LUFS) n'est pas utilisé.
usage : python lisseur_audio.py sortie.wav"""
import subprocess, sys
import numpy as np

SR = 44100; SPEED, T_START = 0.75, 2.70; DUR = (36.25 - T_START) / SPEED + 0.3   # temps source -> temps de sortie : M(t)
def M(t): return (t - T_START) / SPEED
SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"
rng = np.random.default_rng(7)
y = np.zeros((int(DUR * SR), 2), np.float32)


def load(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def put(sig, t, g=1.0, pan=0.0): praw(sig, M(t), g, pan)          # t en secondes SOURCE


def praw(sig, t, g=1.0, pan=0.0):                                  # t en secondes de SORTIE
    if sig.ndim == 1: sig = np.stack([sig, sig], 1)
    i = int(round(t * SR)); j = min(len(y), i + len(sig))
    if i < 0 or i >= len(y): return
    l, r = (1 - max(0, pan)), (1 + min(0, pan)); s = sig[:j - i] * g; y[i:j, 0] += s[:, 0] * l; y[i:j, 1] += s[:, 1] * r


SFX2 = SP + "/sfx2"


def L(name, dur=None, thr=0.04):
    """son de la bibliothèque Epidemic Sound : silence de tête retiré, crête normalisée."""
    a = load(f"{SFX2}/{name}.mp3"); m = np.abs(a).max(); i = int(np.argmax(np.abs(a).max(1) > thr * m)); a = a[i:]
    if dur: a = a[:int(dur * SR)].copy(); n = int(0.03 * SR); a[-n:] *= np.linspace(1, 0, n)[:, None]
    return a / max(1e-6, np.abs(a).max())


def peak_at(a): return int(np.argmax(np.abs(a).max(1))) / SR


W1, W2, IMP, POP, GLI = (load(f"{SP}/sfx/{n}.aac") for n in ("whoosh1", "whoosh2", "impact1", "pop1", "glitch1"))
for a in (W1, W2, IMP, POP, GLI): a /= max(1e-6, np.abs(a).max())
S_WL, S_W2, S_W1, S_WT = L("whoosh_light"), L("whoosh_s2"), L("whoosh_s1"), L("whoosh_tech")
S_BUB, S_NOT, S_GLS, S_CASH, S_BOOM, S_CLK = L("ui_bubble"), L("ui_notif"), L("ui_glass"), L("cash"), L("boom"), L("click")
S_TYPE = L("type_vfast", 12.0, 0.1)
SHUT = load(f"{SP}/ref6/shut/crispy.aac"); SHUT /= np.abs(SHUT).max()


def whoosh(S, t_peak, g=0.6, pan=0.0):
    """pose le whoosh pour que sa crête tombe sur t_peak (l'instant où la carte apparaît)."""
    praw(S, M(t_peak) - peak_at(S), g, pan)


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


y += pad() * 0.8
# --- accroche (hook) : impact + montée dès la première image
put(S_BOOM, 2.74, 0.5); whoosh(S_WT, 2.78, 0.55)
for t0 in np.arange(2.86, 3.55, 0.07): put(S_GLS, t0, 0.14)                       # compteur de j'aime qui monte
put(S_NOT, 3.62, 0.42)                                                                   # 50 000 atteint
# --- chaque carte qui apparaît : un whoosh (crête sur l'apparition) + un pop d'interface ; chacun avec son propre son
for t0, S, g in ((4.20, S_WL, 0.50), (8.00, S_W2, 0.50), (13.00, S_WT, 0.55), (17.00, S_W1, 0.45)):
    whoosh(S, t0, g); put(S_BUB, t0 + 0.04, 0.34)
# --- frappe réelle de clavier pendant que le prompt s'écrit (Claude 8.40 -> 10.35, prompt long 17.30 -> 18.85)
for a_, b_, g_ in ((8.40, 10.35, 0.42), (17.30, 18.85, 0.42)):
    seg = S_TYPE[int(0.35 * SR):int((0.35 + (b_ - a_) / SPEED) * SR)].copy(); n = int(0.05 * SR); seg[-n:] *= np.linspace(1, 0, n)[:, None]; put(seg, a_, g_)
put(S_CLK, 10.40, 0.40)                                               # « envoyer » : clic du bouton
# --- légendes pédagogiques : petit son de verre à chaque nouvelle étape
for t0 in (4.35, 8.10, 13.10, 17.10, 18.95, 23.30): put(S_GLS, t0, 0.30)
put(S_CLK, 18.95, 0.55); put(S_NOT, 19.00, 0.34)                       # COPIER -> COPIÉ !
# --- captures d'écran : montée qui monte vite jusqu'au flash, puis déclic d'obturateur iPhone seul
for T0, FL in ((11.0, 12.1), (21.2, 22.3)):
    pk = int(peak_at(S_W2) * SR); rs = S_W2[max(0, pk - int(1.15 * SR)):pk].copy(); praw(rs, M(FL) - len(rs) / SR, 0.5); whoosh(S_WT, T0 + 0.05, 0.40)
    praw(SHUT, M(FL) - 0.082, 1.0)
# --- foule : tiroir-caisse
put(S_CASH, 13.15, 0.55)
# --- pubs sociales : pop à la naissance de chaque pub, petites notifications d'interface pendant que les compteurs montent
whoosh(S_W1, 23.2, 0.55)
for t0, S in ((23.2, S_NOT), (23.7, S_BUB), (24.2, S_NOT), (24.7, S_BUB)): put(S, t0 + 0.05, 0.40)
for t0 in np.arange(25.4, 29.0, 0.52): put(S_GLS, t0, 0.20, pan=rng.uniform(-0.5, 0.5))
# --- « vidéo virale » puis message final
whoosh(S_WT, 29.55, 0.55); put(S_BOOM, 29.55, 0.40)
whoosh(S_W1, 31.9, 0.60); put(S_BOOM, 31.9, 0.55); put(GLI, 31.9, 0.15)
put(S_NOT, 33.3, 0.45)
y *= 0.9
tmp = sys.argv[1] + ".raw.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", tmp], input=np.clip(y, -1, 1).tobytes(), check=True)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", "highpass=f=30,loudnorm=I=-13.2:TP=-1.5:LRA=9,aresample=48000,alimiter=limit=0.84:level=disabled", "-ar", "48000", sys.argv[1]], check=True)
print("->", sys.argv[1])
