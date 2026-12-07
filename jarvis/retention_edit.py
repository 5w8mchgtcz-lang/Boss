#!/usr/bin/env python3
"""Montage dynamique « rétention » d'une vidéo existante, SANS rien changer d'autre : mêmes images, mêmes sous-titres, mêmes overlays,
même voix/son d'origine, même durée. Seuls ajouts : changements de cadrage (zoom d'impact + dérive lente) calés sur les mots/overlays,
et petits bruitages discrets (volume moyen-faible) posés sur chaque changement de plan.
usage : python retention_edit.py source.mov sortie.mp4"""
import json, subprocess, sys, os
import cv2, numpy as np

SRC, OUT = sys.argv[1], sys.argv[2]
SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"
WK = SP + "/ret"; SR = 44100
W, H = 1080, 1920
cap = cv2.VideoCapture(SRC)
DUR = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=duration", "-of", "csv=p=0", SRC], capture_output=True, text=True).stdout)   # le conteneur annonce une durée fausse : on prend celle du flux vidéo
NF = int(round(DUR * 30)); FPS = NF / DUR
sw, sh = int(cap.get(3)), int(cap.get(4))

words = json.load(open(WK + "/words.json"))                              # instants où un nouveau mot s'affiche
births = [1.93, 6.37, 13.03, 19.63, 20.73, 21.97, 23.10, 24.00, 25.03, 33.10, 34.03, 35.33, 37.03, 39.27, 41.07, 43.83, 44.97, 47.37]  # overlays qui naissent
snap = sorted(set(words + births))
# --- suivi de la tête (cheveux + visage, segmentation) : valeurs aberrantes remplacées par interpolation, puis lissage
_h = json.load(open(WK + "/head.json")); _a = np.array([x if x else [np.nan] * 5 for x in _h]); _ok = ~(np.isnan(_a[:, 4]) | (_a[:, 4] < 0.35 * np.nanmedian(_a[:, 4])))
_ix = np.arange(len(_a)); _k = np.exp(-0.5 * (np.arange(-30, 31) / 10.0) ** 2); _k /= _k.sum()
HEAD = np.stack([np.convolve(np.pad(np.interp(_ix, _ix[_ok], _a[_ok, c]), 30, mode="edge"), _k, "valid") for c in (0, 1)], 1)

# --- plans : coupes toutes les ~2 s, calées sur un mot/overlay proche
cuts = [0.0]
while cuts[-1] < DUR - 2.2:
    lo, hi = cuts[-1] + 1.5, cuts[-1] + 2.7
    c = [x for x in snap if lo <= x <= hi]
    cuts.append(round(min(c, key=lambda x: abs(x - (cuts[-1] + 2.0))) if c else cuts[-1] + 2.1, 2))
cuts.append(DUR)

# --- cadrage de chaque plan : (zoom, position horizontale 0=gauche 1=droite, dérive de zoom pendant le plan)
OVL = [(6.2, 27.0), (32.4, 48.2)]                                          # zones où les overlays occupent l'écran : zoom plus doux, cadre centré
PAT = [(1.65, 1.0, 0.05), (1.35, 0.8, 0.04), (1.55, 1.0, 0.05), (1.15, 0.5, 0.04), (1.45, 0.9, 0.05), (1.30, 0.7, 0.04)]     # (zoom, poids de la tête dans le cadrage 0..1, dérive) : gros plans visage / plans moyens / plans plus larges
shots = []
for k in range(len(cuts) - 1):
    a, b = cuts[k], cuts[k + 1]; z, ax, dr = PAT[k % len(PAT)]
    if any(o0 <= (a + b) / 2 <= o1 for o0, o1 in OVL): z = min(z, 1.2); ax = min(ax, 0.5)
    shots.append((a, b, z, ax, dr))
for k_, (a_, b_, z_, ax_, dr_) in enumerate(shots):                       # titre final « PROTOCOLE » : plan large pour qu'il reste entier
    if (a_ + b_) / 2 >= 53.0: shots[k_] = (a_, b_, 1.02, 0.5, 0.0)
shots[0] = (shots[0][0], shots[0][1], 1.6, 1.0, 0.05)                      # accroche : on démarre serré sur le visage
print(len(shots), "plans :", [round(s[0], 1) for s in shots])


def frame_at(t):
    for a, b, z, ax, dr in shots:
        if a <= t < b + 1e-6: return a, b, z, ax, dr
    return shots[-1]


# --- rendu image (recadrage + mise à l'échelle 1080×1920, léger accent de netteté)
tmp = OUT + ".v.mp4"
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "13", "-pix_fmt", "yuv420p", "-an", tmp], stdin=subprocess.PIPE)
prev_shot = None
for i in range(NF):
    ok, f = cap.read()
    if not ok: break
    t = i / FPS; a, b, z, ax, dr = frame_at(t); u = t - a
    zz = z + dr * u / max(0.5, b - a) + (0.07 * np.exp(-u / 0.04) if a > 0 else 0.0)   # « punch » : le plan arrive un peu trop gros puis se pose en ~0,12 s (0,2 s plus vite qu'avant)
    cw, ch = sw / zz, sh / zz
    hx, hy = HEAD[min(i, len(HEAD) - 1)]; ovl = any(o0 <= (a + b) / 2 <= o1 for o0, o1 in OVL) or (a + b) / 2 >= 53.0
    x0 = float(np.clip((0.5 + (hx - 0.5) * ax) * sw - cw / 2, 0, sw - cw))                                            # le cadre se centre sur la tête (poids ax)
    y0 = float(np.clip((0.02 if ovl else hy - 0.40 / zz) * sh, 0, sh - ch))                                           # overlays à l'écran : haut du cadre conservé ; sinon la tête reste au tiers haut
    M = np.array([[W / cw, 0, -x0 * W / cw], [0, H / ch, -y0 * H / ch]], np.float32)
    g = cv2.warpAffine(f, M, (W, H), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REPLICATE)
    bl = cv2.GaussianBlur(g, (0, 0), 1.6); g = cv2.addWeighted(g, 1.35, bl, -0.35, 0)
    enc.stdin.write(g.tobytes())
enc.stdin.close(); enc.wait()

# --- bruitages : discrets (crête vers -20 dBFS), calés sur les changements de plan et les overlays qui naissent
SFX = SP + "/sfx2"


def load(path):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).copy()


def L(name, thr=0.04):
    a = load(f"{SFX}/{name}.mp3"); m = np.abs(a).max(); i = int(np.argmax(np.abs(a).max(1) > thr * m)); a = a[i:]; return a / max(1e-6, np.abs(a).max())


orig = load(SRC)
y = np.zeros((int(DUR * SR) + SR, 2), np.float32)


def put(S, t, db, cap_s=None):
    s = S[:int(cap_s * SR)].copy() if cap_s else S.copy()
    if cap_s: n = int(0.04 * SR); s[-n:] *= np.linspace(1, 0, n)[:, None]
    i = int(round(max(0, t) * SR)); j = min(len(y), i + len(s)); y[i:j] += s[:j - i] * 10 ** (db / 20)


def peak(S): return int(np.argmax(np.abs(S).max(1))) / SR


WL, W1, W2, WT, BUB, GLS, CLK, BOOM = (L(n) for n in ("whoosh_light", "whoosh_s1", "whoosh_s2", "whoosh_tech", "ui_bubble", "ui_glass", "click", "boom"))
# swish de transition, calé sur une vidéo Instagram à 55 k j'aime : coupe franche, montée ~0,14 s avant la coupe, crête sur la coupe, queue ~0,23 s (0,37 s au total)
pk_ = int(peak(WT) * SR); SW = WT[max(0, pk_ - int(0.14 * SR)):pk_ + int(0.23 * SR)].copy();
n_in, n_out = int(0.012 * SR), int(0.09 * SR); SW[:n_in] *= np.linspace(0, 1, n_in)[:, None]; SW[-n_out:] *= np.linspace(1, 0, n_out)[:, None]
for k, (a, b, z, ax, dr) in enumerate(shots):
    if k == 0: continue
    put(SW, a - 0.14, -18)                                                                   # swish : crête pile sur la coupe
    put(CLK, a, -27, 0.12)
for t0 in births: put(BUB, t0, -25, 0.6)                                                      # petit pop à chaque nouvel overlay
put(BOOM, DUR - 2.6, -26, 0.9)                                                                 # léger impact sur le titre final
y = y[:len(orig)]
sfx_path = OUT + ".sfx.wav"
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", sfx_path], input=np.clip(y, -1, 1).tobytes(), check=True)
# son d'origine inchangé + bruitages
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", SRC, "-i", sfx_path, "-filter_complex", "[1:a][2:a]amix=inputs=2:normalize=0:duration=first,alimiter=limit=0.95:level=disabled[a]", "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", OUT], check=True)
os.remove(tmp); os.remove(sfx_path)
print("->", OUT)
