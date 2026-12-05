#!/usr/bin/env python3
"""Zone sûre TikTok/Instagram + sortie 4K : la vidéo (1080x1920) est réduite (S) et calée à gauche/en haut pour que Claude et les cartes ne passent plus
sous les boutons (cœur, commentaires, avatar) ni sous la légende ; le reste du cadre est rempli par une image floue (fond généré) ; sortie 2160x3840.
usage : python cadrage_tiktok.py in.mp4 out.mp4 fond_flou.png [S=0.88 OX=-18 OY=100 FEATHER=14 CRF=16 K=2 MIX=0.65 BRIGHT=0.10]   (OX, OY en pixels du cadre 1080x1920)"""
import subprocess, sys, tempfile, os
import cv2, numpy as np

src, out, bg = sys.argv[1:4]; S = float(sys.argv[4]) if len(sys.argv) > 4 else 0.88
OX = int(sys.argv[5]) if len(sys.argv) > 5 else -18; OY = int(sys.argv[6]) if len(sys.argv) > 6 else 100
MIX = float(sys.argv[10]) if len(sys.argv) > 10 else 0.65                # part de la vidéo floutée dans le fond (reste : image générée)
BRIGHT = float(sys.argv[11]) if len(sys.argv) > 11 else 0.10                 # éclaircissement du fond flou
K = int(sys.argv[9]) if len(sys.argv) > 9 else 2; CRF = sys.argv[8] if len(sys.argv) > 8 else "16"; W, H = 1080 * K, 1920 * K                                   # 4K vertical
w, h = int(round(W * S)) // 2 * 2, int(round(H * S)) // 2 * 2; OX, OY = OX * K, OY * K
F = (int(sys.argv[7]) if len(sys.argv) > 7 else 14) * K                                                          # bord adouci (le côté gauche reste net : il sort du cadre)
x = np.arange(w); y = np.arange(h)
mx = np.clip((w - 1 - x) / F, 0, 1); my = np.clip(np.minimum(y, h - 1 - y) / F, 0, 1)
mask = (np.outer(my, mx) * 255).astype(np.uint8)
p = tempfile.mktemp(suffix=".png"); cv2.imwrite(p, mask)
fc = (f"[0:v]split[a][b];"
      f"[a]scale={W // 8}:{H // 8}:force_original_aspect_ratio=increase,crop={W // 8}:{H // 8},gblur=sigma=7,scale={W}:{H}:flags=bicubic,format=gbrp[bv];"                # la vidéo elle-même, très floue : mêmes couleurs que la scène
      f"[2:v]scale={W // 8}:{H // 8}:force_original_aspect_ratio=increase,crop={W // 8}:{H // 8},gblur=sigma=3,scale={W}:{H}:flags=bicubic,eq=saturation=0.8,format=gbrp[bi];"   # l'image floue générée : texture de terrasse
      f"[bv][bi]blend=all_mode=normal:all_opacity={1 - MIX:.3f},eq=brightness={BRIGHT}:gamma=1.12[bg];"
      f"[b]scale={w}:{h}:flags=lanczos,unsharp=5:5:0.5:5:5:0.0,format=yuva420p[v];[1:v]format=gray[m];[v][m]alphamerge[vm];"
      f"[bg]format=yuv420p[bgf];[bgf][vm]overlay={OX}:{OY}:format=auto,format=yuv420p[o]")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-loop", "1", "-i", p, "-loop", "1", "-i", bg, "-filter_complex", fc, "-map", "[o]", "-map", "0:a?",
                "-c:v", "libx264", "-crf", CRF, "-maxrate", f"{14 * K * K // 4 + 2}M" if CRF != "16" else "400M", "-bufsize", "60M", "-preset", "medium", "-profile:v", "high", "-level", "5.1", "-r", "30", "-c:a", "copy", "-shortest",
                "-movflags", "+faststart", out], check=True)
os.unlink(p); print("ok", out)
