#!/usr/bin/env python3
"""Zone sûre TikTok/Instagram : réduit la vidéo (S) et la cale à gauche/en haut pour que Claude et les cartes ne passent plus sous les boutons
(cœur, commentaires, avatar) ni sous la légende ; le reste du cadre est rempli par la même vidéo en flou.
usage : python cadrage_tiktok.py in.mp4 out.mp4 [S=0.88 OX=-18 OY=100]"""
import subprocess, sys, tempfile, os
import cv2, numpy as np

src, out = sys.argv[1:3]; S = float(sys.argv[3]) if len(sys.argv) > 3 else 0.88
OX = int(sys.argv[4]) if len(sys.argv) > 4 else -18; OY = int(sys.argv[5]) if len(sys.argv) > 5 else 100
W, H = 1080, 1920; w, h = int(round(W * S)) // 2 * 2, int(round(H * S)) // 2 * 2
F = 14                                                              # largeur du bord adouci (le côté gauche reste net : il sort du cadre)
x = np.arange(w); y = np.arange(h)
mx = np.clip((w - 1 - x) / F, 0, 1); my = np.clip(np.minimum(y, h - 1 - y) / F, 0, 1)
mask = (np.outer(my, mx) * 255).astype(np.uint8)
p = tempfile.mktemp(suffix=".png"); cv2.imwrite(p, mask)
fc = (f"[0:v]split[a][b];[a]scale={W}:{H},boxblur=45:6,eq=brightness=-0.28:saturation=0.9[bg];"
      f"[b]scale={w}:{h},format=yuva420p[v];[1:v]format=gray[m];[v][m]alphamerge[vm];[bg][vm]overlay={OX}:{OY}:format=auto,format=yuv420p[o]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-loop", "1", "-i", p, "-filter_complex", fc, "-map", "[o]", "-map", "0:a?", "-c:v", "libx264", "-crf", "17",
                "-preset", "medium", "-c:a", "copy", "-shortest", "-movflags", "+faststart", out], check=True)
os.unlink(p); print("ok", out)
