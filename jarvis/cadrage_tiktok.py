#!/usr/bin/env python3
"""Zone sûre TikTok/Instagram + sortie 4K : la vidéo (1080x1920) est réduite (S) et calée à gauche/en haut pour que Claude et les cartes ne passent plus
sous les boutons (cœur, commentaires, avatar) ni sous la légende ; le reste du cadre est rempli par une image floue (fond généré) ; sortie 2160x3840.
usage : python cadrage_tiktok.py in.mp4 out.mp4 fond_flou.png [S=0.88 OX=-18 OY=100 FEATHER=14 CRF=16 K=2]   (OX, OY en pixels du cadre 1080x1920)"""
import subprocess, sys, tempfile, os
import cv2, numpy as np

src, out, bg = sys.argv[1:4]; S = float(sys.argv[4]) if len(sys.argv) > 4 else 0.88
OX = int(sys.argv[5]) if len(sys.argv) > 5 else -18; OY = int(sys.argv[6]) if len(sys.argv) > 6 else 100
K = int(sys.argv[9]) if len(sys.argv) > 9 else 2; CRF = sys.argv[8] if len(sys.argv) > 8 else "16"; W, H = 1080 * K, 1920 * K                                   # 4K vertical
w, h = int(round(W * S)) // 2 * 2, int(round(H * S)) // 2 * 2; OX, OY = OX * K, OY * K
F = (int(sys.argv[7]) if len(sys.argv) > 7 else 14) * K                                                          # bord adouci (le côté gauche reste net : il sort du cadre)
x = np.arange(w); y = np.arange(h)
mx = np.clip((w - 1 - x) / F, 0, 1); my = np.clip(np.minimum(y, h - 1 - y) / F, 0, 1)
mask = (np.outer(my, mx) * 255).astype(np.uint8)
p = tempfile.mktemp(suffix=".png"); cv2.imwrite(p, mask)
fc = (f"[2:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=14,eq=brightness=-0.12:saturation=1.05,format=yuv420p[bg];"
      f"[0:v]scale={w}:{h}:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,format=yuva420p[v];[1:v]format=gray[m];[v][m]alphamerge[vm];"
      f"[bg][vm]overlay={OX}:{OY}:format=auto,format=yuv420p[o]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-loop", "1", "-i", p, "-loop", "1", "-i", bg, "-filter_complex", fc, "-map", "[o]", "-map", "0:a?",
                "-c:v", "libx264", "-crf", CRF, "-maxrate", f"{14 * K * K // 4 + 2}M" if CRF != "16" else "400M", "-bufsize", "60M", "-preset", "medium", "-profile:v", "high", "-level", "5.1", "-r", "30", "-c:a", "copy", "-shortest",
                "-movflags", "+faststart", out], check=True)
os.unlink(p); print("ok", out)
