#!/usr/bin/env python3
"""Montage dynamique : coupe les blancs (pauses) des deux plans, ajoute un petit « punch » de zoom à chaque coupe, mixe son d'origine + voix.
usage : python montage.py r1_dir audio1.wav r2_dir audio2.wav sortie.mp4   (les audio = mixage voix + son d'origine de mix_voix.py, même durée que les images)"""
import subprocess, sys, numpy as np, cv2
W, H, FPS, SR = 1080, 1920, 30, 44100
# (début, fin) en secondes de chaque plan : ce qu'on GARDE (les blancs entre les deux sont coupés)
CUTS = {
    1: [(0.0, 7.4), (8.15, 26.1), (26.75, 30.7), (31.0, 34.6)],
    2: [(0.0, 8.1), (9.05, 25.6), (27.5, 31.7), (32.5, 40.27)],
}
ZOOM_BASE = [1.0, 1.06]          # on alterne le cadrage d'une coupe à l'autre (cache les raccords)
PUNCH, PUNCH_F = 0.05, 6         # petit zoom d'impact au début de chaque coupe (6 images)

def audio_of(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2)

def zoom(img, z):
    if z <= 1.0001: return img
    cw, ch = W / z, H / z; x0 = (W - cw) * 0.7; y0 = (H - ch) * 0.3                      # on recadre vers le bas-droite (là où est la petite fille)
    M = np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]); return cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR)

def main():
    r1, a1, r2, a2, out = sys.argv[1:6]
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "21", "-preset", "medium", "-pix_fmt", "yuv420p", "/tmp/_m_video.mp4"], stdin=subprocess.PIPE)
    audio = []; k = 0; fade = int(0.012 * SR)
    for plan, d, ap in ((1, r1, a1), (2, r2, a2)):
        au = audio_of(ap)
        for (s, e) in CUTS[plan]:
            f0, f1 = int(round(s * FPS)), int(round(e * FPS)); base = ZOOM_BASE[k % 2]
            for i in range(f0, f1):
                img = cv2.imread(f"{d}/k_{i:04d}.jpg")
                if img is None: continue
                j = i - f0; z = base + (PUNCH * (1 - j / PUNCH_F) if j < PUNCH_F else 0.0)
                enc.stdin.write(zoom(img, z).tobytes())
            seg = au[int(f0 / FPS * SR): int(f1 / FPS * SR)].copy(); seg[:fade] *= np.linspace(0, 1, fade)[:, None]; seg[-fade:] *= np.linspace(1, 0, fade)[:, None]; audio.append(seg); k += 1
    enc.stdin.close(); enc.wait()
    full = np.concatenate(audio); np.save("/tmp/_m_audio.npy", full)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "/tmp/_m_audio.wav"], input=full.tobytes(), check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/_m_video.mp4", "-i", "/tmp/_m_audio.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    print("ok", out, "durée", len(full) / SR)

if __name__ == "__main__": main()
