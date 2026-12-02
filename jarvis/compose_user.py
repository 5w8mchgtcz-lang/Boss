#!/usr/bin/env python3
"""Hologramme Jarvis incrusté sur la vraie vidéo de Lucas (téléphone en main) : le faisceau naît du téléphone suivi image par image (flux optique),
puis le panneau Shopify « Nosleepinhub » et les commandes flottent dans le cadre. usage :
  python compose_user.py --video user.mov --anchor anchor.npy --start 3.0 --dur 10 --out frames_dir [--frames a,b]
"""
import argparse, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import holo

ap = argparse.ArgumentParser(); ap.add_argument("--video", required=True); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
ap.add_argument("--dur", type=float, default=10.0); ap.add_argument("--out", required=True); ap.add_argument("--frames", default=""); ap.add_argument("--store", default="Nosleepinhub"); ap.add_argument("--scene", default="shopify"); ap.add_argument("--look", default="A"); ap.add_argument("--grade", type=int, default=1)
ap.add_argument("--plate-start", type=float, default=None); ap.add_argument("--glass", type=float, default=0.86); ap.add_argument("--gain", type=float, default=1.6); ap.add_argument("--scan", type=float, default=0.0)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
P = np.load(a.anchor).astype(np.float32) * 1.5                                  # pixels de la vidéo 720x1280 -> repère 1080x1920
k = np.ones(9, np.float32) / 9; Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)   # lissage du suivi
sc = holo.Scene(a.video, a.store, a.dur, look=a.look, scene=a.scene); sc.vstart = a.start if a.plate_start is None else a.plate_start; sc.grade = bool(a.grade); sc.glass = a.glass; sc.gain = a.gain; sc.scan = a.scan
sc.bs = 0.7; sc.psc = 0.78; sc.csc = 0.86; sc.pdest = np.float32([500, 700]); sc.cdest = np.float32([560, 1290])
orig_base = sc.base
fr = [int(x) for x in a.frames.split(",")] if a.frames else range(int(a.dur * holo.FPS))
for i in fr:
    t = i / holo.FPS; idx = min(len(Ps) - 1, int((a.start + t) * 30))
    sc.emit = np.float32([np.clip(Ps[idx, 0], 60, holo.W - 60), np.clip(Ps[idx, 1] - 30, 200, holo.H - 80)])
    cv2.imwrite(os.path.join(a.out, f"u_{i:04d}.jpg"), sc.frame(t), [cv2.IMWRITE_JPEG_QUALITY, 94])
print("done")
