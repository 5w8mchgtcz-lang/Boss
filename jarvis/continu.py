#!/usr/bin/env python3
"""2e vidéo, version « d'une traite » : les plans C, A et D sont trois morceaux d'un seul tournage qui se recouvrent
(A[j] = C[878+j] sur 13 images, D[k] = A[887+k] sur 3 images). On les recolle sans aucune coupe ni zoom :
une fondue de quelques images à l'intérieur du recouvrement, la même pour l'image et pour le son.
  python continu.py video DOSSIER_IMAGES sortie.mp4     (DOSSIER_IMAGES contient rC/ rA/ rD/)
  python continu.py audio DOSSIER_NEW sortie.wav        (son brut continu, sans traitement, stéréo 48 kHz)
Temps de la timeline T : T(C,t) = t - T0 ; T(A,t) = t + 878/30 + AUDIO_LAG - T0 ; T(D,t) = t + 1765/30 - T0."""
import os, subprocess, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from etirement import F0, F1, FX

W, H, FPS, SR = 1080, 1920, 30, 48000
C0, C1 = 70, 878            # image de départ dans C ; C[878..883] = A[0..5]
NCA, NAD = 6, 3             # nombre d'images fondues
A_END = 887                 # A[887..889] = D[0..2]
D_END = 645                 # dernière image de D gardée (exclue) = 21.5 s
T0 = C0 / FPS
CUT2 = (732 + FX, 1028 + FX)          # 2e coupe : la demande « boutique » et la réponse de Claude (24,40 s -> 34,27 s) ; on garde « Maintenant, fais-moi un site internet »
CUT = (305, 461)            # images de la timeline continue retirées : « Bonjour Claude ! », la réponse de Claude, « Salut, ça va ? » (10,17 s -> 15,37 s)
OFF_A = C1 / FPS            # A(t) se pose à C(t + OFF_A)
OFF_D = (C1 + A_END) / FPS  # D(t) se pose à C(t + OFF_D)


def T(plan, t): return t + {"C": 0.0, "A": OFF_A, "D": OFF_D}[plan] - T0


def frames(cut=True):
    """liste de (plan, i, plan2, j, w) : image i du plan, éventuellement fondue avec l'image j du plan2 (poids w)."""
    out = [("C", i, None, 0, 0.0) for i in range(C0, C1)]
    for k in range(NCA): out.append(("C", C1 + k, "A", k, (k + 1) / (NCA + 1)))
    out += [("A", i, None, 0, 0.0) for i in range(NCA, A_END)]
    for k in range(NAD): out.append(("A", A_END + k, "D", k, (k + 1) / (NAD + 1)))
    out += [("D", i, None, 0, 0.0) for i in range(NAD, D_END)]
    n_ = F1 - F0; m_ = n_ + FX                                      # ralenti du moment calme : n_ images -> m_ images, fondues deux à deux
    slow = []
    for k in range(m_):
        u = k * n_ / m_; i = F0 + int(u); w = u - int(u); p_, a_, _, _, _ = out[i]
        slow.append((p_, a_, p_, a_ + 1, w) if w > 1e-6 else (p_, a_, None, 0, 0.0))
    out = out[:F0] + slow + out[F1:]
    if not cut: return out
    out = out[:CUT2[0]] + out[CUT2[1]:]                           # la coupe la plus tardive d'abord : les numéros de la 1re restent valables
    return out[:CUT[0]] + out[CUT[1]:]


def video(d, out):
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", os.environ.get("QCRF", "17"), "-preset", os.environ.get("QPRESET", "slow"), "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
    n = 0
    for p, i, p2, j, w in frames():
        a = cv2.imread(f"{d}/r{p}/k_{i:04d}.jpg")
        if p2:
            b = cv2.imread(f"{d}/r{p2}/k_{j:04d}.jpg"); a = cv2.addWeighted(a, 1 - w, b, w, 0)
        enc.stdin.write(a.tobytes()); n += 1
    enc.stdin.close(); enc.wait(); print("images", n, "durée", n / FPS)


def load(path):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32).reshape(-1, 2)


def audio(n, out, lag_a=0.013):
    C, A, D = (load(f"{n}/{p}.mov") for p in "CAD")
    s = lambda t: int(round(t * SR))
    # fondues au milieu des recouvrements (en secondes de leur plan)
    ca0, ca1 = C1 / FPS, (C1 + NCA) / FPS                       # fenêtre dans C
    da0, da1 = A_END / FPS, min((A_END + NAD) / FPS, len(A) / SR - 0.003 - lag_a)   # fenêtre dans A
    # A se pose à C(t + OFF_A + lag_a)
    seg_c = C[s(T0): s(ca0)]
    nf = s(ca1) - s(ca0)
    a_start = s(0 + 0.0)                                         # A(t=0) <-> C(ca0 - ... )
    # A(t) <-> C(t + OFF_A + lag_a) : la fenêtre ca0..ca1 de C correspond à A(t = -lag_a .. NCA/FPS - lag_a)
    ta0 = ca0 - OFF_A - lag_a
    ia0 = s(ta0)
    if ia0 < 0:
        pad = np.zeros((-ia0, 2), np.float32); Ax = np.concatenate([pad, A]); ia0 = 0
    else: Ax = A
    fade = np.linspace(0, 1, nf)[:, None].astype(np.float32)
    mix1 = C[s(ca0): s(ca0) + nf] * (1 - fade) + Ax[ia0: ia0 + nf] * fade
    # A jusqu'à la fenêtre A->D
    ia1 = ia0 + nf; ib0 = s(da0 + 0.0 - 0.0)
    ib0 = s(da0 - 0.0) - (0)                                     # indices dans Ax (même origine que A + pad éventuel)
    nad = s(da1) - s(da0)
    seg_a = Ax[ia1: ib0]
    fade2 = np.linspace(0, 1, nad)[:, None].astype(np.float32)
    # D(t) <-> A(t + A_END/FPS) : D(0) tombe à A(da0)
    mix2 = Ax[ib0: ib0 + nad] * (1 - fade2) + D[0: nad] * fade2
    seg_d = D[nad: s(D_END / FPS)]
    full = np.concatenate([seg_c, mix1, seg_a, mix2, seg_d])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", out], input=full.tobytes(), check=True)
    print("audio", len(full) / SR, "s ; vidéo", len(frames()) / FPS, "s")


if __name__ == "__main__":
    if sys.argv[1] == "video": video(sys.argv[2], sys.argv[3])
    else: audio(sys.argv[2], sys.argv[3])
