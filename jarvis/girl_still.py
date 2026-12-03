"""Stills : la petite fille (sprite tournée vers Lucas) DEBOUT SUR LE TÉLÉPHONE, avant toute vidéo."""
import argparse, cv2, numpy as np
from scipy.ndimage import gaussian_filter1d, median_filter
W, H = 1080, 1920

def sprite(path, height):
    im = cv2.imread(path); mx = im.max(axis=2); ys, xs = np.where(mx > 35)
    c = im[max(0, ys.min() - 10): ys.max() + 10, max(0, xs.min() - 20): xs.max() + 20].astype(np.float32)
    k = height / c.shape[0]; return cv2.resize(c, (int(c.shape[1] * k), height), interpolation=cv2.INTER_AREA)

def put(frame, spr, fx, fy, ax, ay, ap=1.0):
    out = frame.astype(np.float32); h, w = spr.shape[:2]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - ax) / 150) ** 2 + ((yy - ay) / 60) ** 2)) * ap
    out = out + glow[..., None] * np.float32([255, 215, 110]) * 0.7
    G = np.zeros((H, W, 3), np.float32); x0, y0 = int(fx - w * 0.5), int(fy - h)
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + w), min(H, y0 + h)
    G[ya:yb, xa:xb] = spr[ya - y0: yb - y0, xa - x0: xb - x0]
    veil = np.clip(cv2.GaussianBlur(G.max(axis=2) / 255.0, (0, 0), 25) * 0.9, 0, 0.5); out = out * (1 - veil[..., None])
    return np.clip(255.0 - (255.0 - np.clip(out, 0, 255)) * (255.0 - np.clip(G * 1.15, 0, 255)) / 255.0, 0, 255).astype(np.uint8)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--clip"); ap.add_argument("--phone"); ap.add_argument("--out"); ap.add_argument("--sprites", nargs="+"); ap.add_argument("--t", type=float, default=10.0)
    ap.add_argument("--dx", type=float, default=-60); ap.add_argument("--dy", type=float, default=10); ap.add_argument("--height", type=int, default=820); ap.add_argument("--mark", action="store_true")
    a = ap.parse_args(); P = np.load(a.phone); n = len(P)
    xs = gaussian_filter1d(median_filter(P[:, 1], 9, mode="nearest"), 6) * 1.5; ys = gaussian_filter1d(median_filter(P[:, 2], 9, mode="nearest"), 6) * 1.5
    cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30; i = min(n - 1, int(a.t * fps)); cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read(); f = cv2.resize(f, (W, H))
    ax, ay = xs[i], ys[i]; print("anchor", ax, ay); tiles = []
    for s in a.sprites:
        o = put(f, sprite(s, a.height), ax + a.dx, ay + a.dy, ax, ay)
        if a.mark: cv2.circle(o, (int(ax), int(ay)), 10, (0, 0, 255), -1)
        tiles.append(cv2.resize(o, (540, 960)))
    cv2.imwrite(a.out, np.concatenate(tiles, axis=1), [cv2.IMWRITE_JPEG_QUALITY, 92])
