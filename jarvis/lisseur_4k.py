#!/usr/bin/env python3
"""Export 4K (2160x3840) de la vidéo « lisseur » : Lanczos + netteté en deux échelles, H.264 High ~45 Mb/s, AAC 320k.
usage : python lisseur_4k.py video_1080.mp4 audio.wav sortie_4k.mp4"""
import subprocess, sys
import cv2, numpy as np

src, aud, out = sys.argv[1:4]; W, H, K, FPS = 1080, 1920, 2, 30; W4, H4 = W * K, H * K


def sharpen(img, a1=0.9, s1=1.7, a2=0.45, s2=0.8):
    f = img.astype(np.float32); g1 = cv2.GaussianBlur(f, (0, 0), s1); g2 = cv2.GaussianBlur(f, (0, 0), s2)
    return np.clip(f + a1 * (f - g1) + a2 * (f - g2), 0, 255).astype(np.uint8)


enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W4}x{H4}", "-r", str(FPS), "-i", "-", "-i", aud,
                        "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "13", "-maxrate", "45M", "-bufsize", "90M", "-preset", "medium", "-profile:v", "high", "-level", "5.1",
                        "-pix_fmt", "yuv420p", "-tag:v", "avc1", "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-shortest", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE); n = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    fr = np.frombuffer(b, np.uint8).reshape(H, W, 3); enc.stdin.write(sharpen(cv2.resize(fr, (W4, H4), interpolation=cv2.INTER_LANCZOS4)).tobytes()); n += 1
enc.stdin.close(); enc.wait(); print("images", n)
