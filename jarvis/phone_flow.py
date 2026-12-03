#!/usr/bin/env python3
"""Suivi précis du mouvement de la caméra autour du téléphone : flux optique LK sur la zone de la table/téléphone (hors main),
médiane des déplacements -> position cumulée ; filtre complémentaire : basses fréquences du blob HSV (pas de dérive) + hautes fréquences du flux (précis).
usage : phone_flow.py clip.mov phone_raw.npy sortie.npy   (même format que phone_blob : i, x, y, aire ; repère 720x1280)"""
import cv2, numpy as np, sys
from scipy.ndimage import gaussian_filter1d, median_filter
clip, blob, out = sys.argv[1:4]; B = np.load(blob); n = len(B)
cap = cv2.VideoCapture(clip); ok, f = cap.read(); prev = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); pos = np.zeros((n, 2), np.float64); k = 1
bx = gaussian_filter1d(median_filter(B[:, 1], 9, mode="nearest"), 4); by = gaussian_filter1d(median_filter(B[:, 2], 9, mode="nearest"), 4)
pos[0] = (bx[0], by[0]); lk = dict(winSize=(31, 31), maxLevel=3, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
while k < n:
    ok, f = cap.read()
    if not ok: pos[k:] = pos[k - 1]; break
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY); cx, cy = int(bx[k - 1]), int(by[k - 1])
    mask = np.zeros_like(g); mask[max(0, cy - 260): cy + 140, max(0, cx - 300): cx + 300] = 255                     # zone table + téléphone
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); mask[hsv[..., 2] < 45] = 0                                          # pas le pull noir
    p0 = cv2.goodFeaturesToTrack(prev, 250, 0.01, 7, mask=mask); d = np.zeros(2)
    if p0 is not None and len(p0) > 8:
        p1, st, _ = cv2.calcOpticalFlowPyrLK(prev, g, p0, None, **lk); back, st2, _ = cv2.calcOpticalFlowPyrLK(g, prev, p1, None, **lk)
        good = (st[:, 0] == 1) & (st2[:, 0] == 1) & (np.abs(back - p0).reshape(-1, 2).max(axis=1) < 0.7)
        if good.sum() > 8:
            v = (p1 - p0).reshape(-1, 2)[good]; med = np.median(v, axis=0); keep = np.abs(v - med).max(axis=1) < 2.5; d = v[keep].mean(axis=0) if keep.sum() > 4 else med
    pos[k] = pos[k - 1] + d; prev = g; k += 1
for c, b in ((0, bx), (1, by)):
    low_b = gaussian_filter1d(b, 25); low_f = gaussian_filter1d(pos[:, c], 25); pos[:, c] = (pos[:, c] - low_f) + low_b          # HF du flux + BF du blob
R = B.copy(); R[:, 1] = pos[:, 0]; R[:, 2] = pos[:, 1]; np.save(out, R.astype(np.float32))
print("ok", out, "écart rms vs blob lissé: %.1f px" % np.sqrt(((pos - np.stack([bx, by], 1)) ** 2).sum(1).mean()))
