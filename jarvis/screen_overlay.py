#!/usr/bin/env python3
"""Hologramme « enregistrement d'écran » (technique du tuto TikTok « Phone hologram ») : l'écran réel (Claude, Shopify, Meta Ads…) flotte au-dessus du téléphone,
semi-transparent, avec un fondu en bas pour qu'il semble sortir de l'écran, et suit le téléphone (suivi image par image) sur un plan IA avec faisceau.
usage : python screen_overlay.py --plate plan_ia.mp4 --anchor anchor.npy --start 3.0 --screen enregistrement.mp4 --out frames [--opacity 0.85] [--frames a,b]
"""
import argparse, math, os
import cv2, numpy as np

W, H, FPS = 1080, 1920, 30
LEAN = 0.38
eo = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x))
lerp = lambda a, b, t: a + (b - a) * t


def panel_mask(w, h, fade=0.38, edge=14, opacity=0.85):
    """alpha : plein en haut, fondu en bas (le bas « reste dans le téléphone »), bords adoucis."""
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]; x = np.arange(w, dtype=np.float32)[None, :]
    a = np.clip((1 - y) / fade, 0, 1) ** 1.3 * np.ones((1, w), np.float32)
    a *= np.clip(np.minimum(x, w - 1 - x) / edge, 0, 1) * np.clip(np.minimum(y * h, (1 - y) * h + 9999) / edge, 0, 1)
    return a * opacity


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plate", required=True); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--plate-start", type=float, default=0.0); ap.add_argument("--screen", required=True); ap.add_argument("--screen-start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=10.0); ap.add_argument("--out", required=True); ap.add_argument("--frames", default=""); ap.add_argument("--opacity", type=float, default=0.85)
    ap.add_argument("--width", type=int, default=520); ap.add_argument("--rise", type=float, default=620)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    P = np.load(a.anchor).astype(np.float32) * 1.5; k = np.ones(9, np.float32) / 9
    Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)
    cp = cv2.VideoCapture(a.plate); pf = cp.get(cv2.CAP_PROP_FPS) or 30; pn = int(cp.get(cv2.CAP_PROP_FRAME_COUNT))
    cs = cv2.VideoCapture(a.screen); sf = cs.get(cv2.CAP_PROP_FPS) or 30; sn = int(cs.get(cv2.CAP_PROP_FRAME_COUNT))
    pw = a.width; ph = int(pw * 16 / 9); mask = panel_mask(pw, ph, opacity=a.opacity)
    fr = [int(x) for x in a.frames.split(",")] if a.frames else range(int(a.dur * FPS))
    for i in fr:
        t = i / FPS; cp.set(cv2.CAP_PROP_POS_FRAMES, min(pn - 1, int((a.plate_start + t) * pf))); ok, f = cp.read(); f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        cs.set(cv2.CAP_PROP_POS_FRAMES, int((a.screen_start + t) * sf) % max(1, sn)); ok, s = cs.read()
        h0, w0 = s.shape[:2]; kk = max(pw / w0, ph / h0); s = cv2.resize(s, (int(w0 * kk + .5), int(h0 * kk + .5)), interpolation=cv2.INTER_AREA)
        y0, x0 = (s.shape[0] - ph) // 2, (s.shape[1] - pw) // 2; s = s[y0:y0 + ph, x0:x0 + pw].astype(np.float32)
        idx = min(len(Ps) - 1, int((a.start + t) * 30)); ex, ey = float(np.clip(Ps[idx, 0], 60, W - 60)), float(np.clip(Ps[idx, 1] - 20, 300, H - 120))
        u = eo((t - 1.2) / 0.9)
        if u > 0:
            d = a.rise * u; cx, cy = ex + LEAN * d * 0.6 + 40 * u, ey - d + 6 * math.sin(t * 1.4); sc = lerp(0.12, 1.0, u); roll = math.radians(7) * u
            hw, hh = pw / 2 * sc, ph / 2 * sc; R = np.float32([[math.cos(roll), -math.sin(roll)], [math.sin(roll), math.cos(roll)]])
            quad = (np.float32([(-hw, -hh), (hw, -hh), (hw * 0.96, hh), (-hw * 0.96, hh)]) @ R.T + np.float32([cx, cy]))
            M = cv2.getPerspectiveTransform(np.float32([(0, 0), (pw, 0), (pw, ph), (0, ph)]), quad)
            ws = cv2.warpPerspective(s, M, (W, H), flags=cv2.INTER_LINEAR); wm = cv2.warpPerspective(mask * min(1.0, u * 2), M, (W, H), flags=cv2.INTER_LINEAR)
            glow = cv2.GaussianBlur(wm, (0, 0), 18)[..., None] * np.float32([255, 215, 110]) * 0.30                  # halo cyan autour de l'écran
            f = f * (1 - wm[..., None]) + ws * wm[..., None] + glow
        cv2.imwrite(os.path.join(a.out, f"s_{i:04d}.jpg"), np.clip(f, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    print("done")


if __name__ == "__main__": main()
