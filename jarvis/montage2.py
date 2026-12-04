#!/usr/bin/env python3
"""Montage de la 2e vidéo (plans C, A, D) : on garde les morceaux listés dans CUTS (les blancs sont coupés), petit zoom d'impact
à chaque coupe, cadrage alterné, puis son ramené à -14 LUFS (crête max -1,5 dB).
usage : python montage2.py DOSSIER_IMAGES sortie.mp4      (DOSSIER_IMAGES contient rC/ rA/ rD/ et aC.wav aA.wav aD.wav)"""
import json, os, subprocess, sys

import cv2, numpy as np

from montage import W, H, FPS, SR, ZOOM_BASE, PUNCH, PUNCH_F, audio_of, zoom

PLANS = ["C", "A", "D"]
CUTS = {                                      # secondes de chaque plan qu'on GARDE
    "C": [(2.35, 15.95), (16.3, 26.15), (26.75, 29.05)],
    "A": [(0.0, 4.55), (6.55, 17.55), (19.35, 29.66)],
    "D": [(0.0, 14.15), (14.2, 16.75), (17.2, 21.5)],
}


def to_montage(plan, t):
    """temps d'un plan source -> temps dans le montage (None si coupé)."""
    off = 0.0
    for p in PLANS:
        for s, e in CUTS[p]:
            if p == plan and s <= t <= e: return off + (t - s)
            off += (round(e * FPS) - round(s * FPS)) / FPS
    return None


def main():
    d, out = sys.argv[1], sys.argv[2]; tmp_v, tmp_a = f"{d}/_v.mp4", f"{d}/_a.wav"
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", tmp_v], stdin=subprocess.PIPE)
    audio = []; k = 0; fade = int(0.012 * SR)
    for p in PLANS:
        au = audio_of(f"{d}/a{p}.wav")
        for s, e in CUTS[p]:
            f0, f1 = int(round(s * FPS)), int(round(e * FPS)); base = ZOOM_BASE[k % 2]
            for i in range(f0, f1):
                img = cv2.imread(f"{d}/r{p}/k_{i:04d}.jpg")
                if img is None: img = last
                last = img; j = i - f0; z = base + (PUNCH * (1 - j / PUNCH_F) if j < PUNCH_F else 0.0)
                enc.stdin.write(zoom(img, z).tobytes())
            seg = au[int(f0 / FPS * SR): int(f1 / FPS * SR)].copy()
            if len(seg) < int((f1 - f0) / FPS * SR): seg = np.concatenate([seg, np.zeros((int((f1 - f0) / FPS * SR) - len(seg), 2), np.float32)])
            seg[:fade] *= np.linspace(0, 1, fade)[:, None]; seg[-fade:] *= np.linspace(1, 0, fade)[:, None]; audio.append(seg); k += 1
    enc.stdin.close(); enc.wait()
    full = np.concatenate(audio)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", tmp_a], input=full.tobytes(), check=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp_a, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1]); gain = -14.0 - float(m["input_i"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp_v, "-i", tmp_a, "-af", f"volume={gain:.2f}dB,alimiter=limit=0.84:attack=3:release=60:level=0",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], check=True)
    print("ok", out, "durée", len(full) / SR, "gain", round(gain, 2))


if __name__ == "__main__":
    main()
