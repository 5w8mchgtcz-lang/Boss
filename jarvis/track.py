import cv2, numpy as np, json, sys
V = sys.argv[1]; cap = cv2.VideoCapture(V); frames = []
while True:
    ok, f = cap.read()
    if not ok: break
    frames.append(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY))
N = len(frames); print(N)
seed_f, seed = 120, np.float32([187, 943]); box = 90                    # t=4 s : centre de l'écran du téléphone (frame 720x1280)
def track(order):
    pos = {order[0]: seed.copy()}; cur = seed.copy()
    gx, gy = np.meshgrid(np.linspace(-box, box, 6), np.linspace(-box * 0.7, box * 0.7, 6)); off = np.stack([gx.ravel(), gy.ravel()], 1).astype(np.float32)
    pts = (cur + off).reshape(-1, 1, 2)
    for a, b in zip(order[:-1], order[1:]):
        p1, st, _ = cv2.calcOpticalFlowPyrLK(frames[a], frames[b], pts, None, winSize=(41, 41), maxLevel=4)
        p0, st2, _ = cv2.calcOpticalFlowPyrLK(frames[b], frames[a], p1, None, winSize=(41, 41), maxLevel=4)
        good = (st[:, 0] == 1) & (st2[:, 0] == 1) & (np.linalg.norm(p0 - pts, axis=2)[:, 0] < 1.5)
        if good.sum() >= 4:
            d = np.median((p1 - pts)[good, 0], axis=0); cur = cur + d
        pts = (cur + off).reshape(-1, 1, 2); pos[b] = cur.copy()
    return pos
fw = track(list(range(seed_f, N))); bw = track(list(range(seed_f, -1, -1)))
P = np.zeros((N, 2), np.float32)
for i in range(N): P[i] = fw[i] if i >= seed_f else bw[i]
np.save("anchor.npy", P)
for t in (0, 2, 4, 6, 8, 10, 14, 18, 22):
    i = int(t * 30); cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read(); c = tuple(int(v) for v in P[i]); cv2.circle(f, c, 16, (0, 0, 255), 4); cv2.imwrite(f"trk_{t}.jpg", cv2.resize(f, (360, 640)))
print(P[::60])
