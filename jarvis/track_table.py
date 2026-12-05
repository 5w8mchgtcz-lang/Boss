#!/usr/bin/env python3
"""Suit la table du fond (coin droit, derrière la table du téléphone) sur le plan C pour y accrocher le cocktail.
Flux optique (Lucas-Kanade) sur des points du décor autour de la table, filtrés par RANSAC (similitude) -> matrices 2x3 « image d'ancrage -> image i »
(coordonnées 1080x1920). usage : python track_table.py C.mov f_ancre f_fin sortie.npy"""
import sys

import cv2, numpy as np

W, H = 1080, 1920
ROI = (700, 1150, 1080, 1420)          # x0, y0, x1, y1 : la table du fond, ses verres et le décor autour


def main():
    global ROI
    src, f0, f1, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    if len(sys.argv) > 5: ROI = tuple(int(v) for v in sys.argv[5].split(","))          # zone à suivre (x0,y0,x1,y1)
    cap = cv2.VideoCapture(src); cap.set(cv2.CAP_PROP_POS_FRAMES, f0); frames = []
    for _ in range(f0, f1 + 1):
        ok, f = cap.read()
        if not ok: break
        frames.append(cv2.cvtColor(cv2.resize(f, (W, H), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY))
    mask = np.zeros((H, W), np.uint8); mask[ROI[1]:ROI[3], ROI[0]:ROI[2]] = 255
    Ms = [np.eye(3)]                                     # anchor -> frame i
    lk = dict(winSize=(31, 31), maxLevel=4, criteria=(cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 30, 0.01))
    for i in range(1, len(frames)):
        a, b = frames[i - 1], frames[i]
        p = cv2.goodFeaturesToTrack(a, 200, 0.01, 6, mask=mask)
        if p is None or len(p) < 8: Ms.append(Ms[-1]); continue
        q, st, _ = cv2.calcOpticalFlowPyrLK(a, b, p, None, **lk); st = st.ravel() == 1
        A, inl = cv2.estimateAffinePartial2D(p[st], q[st], method=cv2.RANSAC, ransacReprojThreshold=2.0)
        if A is None: Ms.append(Ms[-1]); continue
        S = np.vstack([A, [0, 0, 1]]); Ms.append(S @ Ms[-1])
        # le masque suit la table
        mask = cv2.warpAffine(np.zeros((H, W), np.uint8) + 0, np.eye(2, 3, dtype=np.float32), (W, H)); mask[:] = 0
        pts = cv2.perspectiveTransform(np.float32([[[ROI[0], ROI[1]], [ROI[2], ROI[1]], [ROI[2], ROI[3]], [ROI[0], ROI[3]]]]), Ms[-1].astype(np.float32))
        cv2.fillPoly(mask, [pts.astype(np.int32)], 255)
    np.save(out, np.array(Ms)[:, :2, :]); M = np.array(Ms)
    print("images", len(Ms), "dérive finale", M[-1][:2, 2].round(1), "échelle", round(float(np.hypot(M[-1][0, 0], M[-1][1, 0])), 4))


if __name__ == "__main__":
    main()
