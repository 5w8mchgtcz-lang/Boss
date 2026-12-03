"""Détecte l'écran bleu du téléphone posé sur la table (blob HSV) dans chaque image -> npy (i, x, y, aire), repère 720x1280."""
import cv2, numpy as np, sys
cap = cv2.VideoCapture(sys.argv[1]); out = sys.argv[2]; ymin = int(sys.argv[3]) if len(sys.argv) > 3 else 800; rows = []; i = 0; last = None
while True:
    ok, f = cap.read()
    if not ok: break
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); m = cv2.inRange(hsv, (95, 110, 90), (130, 255, 255)); m[:ymin] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8)); n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    best = None
    for k in range(1, n):
        if st[k, cv2.CC_STAT_AREA] > 800 and (best is None or st[k, cv2.CC_STAT_AREA] > st[best, cv2.CC_STAT_AREA]): best = k
    if best is not None: last = (i, cen[best][0], cen[best][1], st[best, cv2.CC_STAT_AREA])
    elif last is not None: last = (i, last[1], last[2], 0)
    else: last = (i, 540, 1000, 0)
    rows.append(last); i += 1
np.save(out, np.array(rows, np.float32)); a = np.array(rows); print(len(rows), "frames, sans détection:", int((a[:, 3] == 0).sum())); print(a[::120].round(0))
