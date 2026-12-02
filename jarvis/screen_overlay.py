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


def panel_border(w, h, th=3):
    """liseré bleu lumineux AUTOUR de l'écran (coins en équerre plus marqués), avec le même fondu en bas que l'écran."""
    b = np.zeros((h, w), np.uint8); cv2.rectangle(b, (th // 2, th // 2), (w - th // 2 - 1, h - th // 2 - 1), 255, th, cv2.LINE_AA)
    for (cx, cy, sx, sy) in ((0, 0, 1, 1), (w - 1, 0, -1, 1), (0, h - 1, 1, -1), (w - 1, h - 1, -1, -1)):
        cv2.line(b, (cx, cy + sy * 46), (cx, cy), 255, th + 1, cv2.LINE_AA); cv2.line(b, (cx, cy), (cx + sx * 46, cy), 255, th + 1, cv2.LINE_AA)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]; return b.astype(np.float32) / 255.0 * np.clip((1 - y) / 0.55, 0, 1) ** 1.1


def cut_beam(f, fo, quad, ex, ey, margin, below=False):
    """on garde le faisceau IA uniquement dans le couloir téléphone -> écran, élargi de `margin` px (≈ 3 mm) ; partout ailleurs on remet l'image d'origine."""
    q_ = np.float32([quad[3] + 0.28 * (quad[0] - quad[3]), quad[2] + 0.28 * (quad[1] - quad[2])]) if below else quad                  # below : la lumière s'arrête dans le fondu du bas de l'écran
    pts = np.vstack([q_, np.float32([(ex - 150, ey + 90), (ex + 150, ey + 90), (ex - 150, ey - 30), (ex + 150, ey - 30)])]).astype(np.float32)
    hull = cv2.convexHull(pts); m = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(m, hull.astype(np.int32), 255)
    m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * margin + 1, 2 * margin + 1))).astype(np.float32) / 255.0
    m = cv2.GaussianBlur(m, (0, 0), 22 if below else 6)[..., None] * (0.88 if below else 1.0)
    return f * m + fo * (1 - m)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plate", required=True); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--plate-start", type=float, default=0.0); ap.add_argument("--screen", required=True); ap.add_argument("--screen-start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=10.0); ap.add_argument("--out", required=True); ap.add_argument("--frames", default=""); ap.add_argument("--opacity", type=float, default=0.50); ap.add_argument("--aspect", type=float, default=19.5 / 9); ap.add_argument("--blend", default="alpha"); ap.add_argument("--speed", type=float, default=1.0); ap.add_argument("--gain", type=float, default=0.9); ap.add_argument("--top-crop", type=float, default=0.06); ap.add_argument("--backdrop", type=float, default=0.42); ap.add_argument("--crop-top", type=float, default=0.0); ap.add_argument("--crop-bottom", type=float, default=1.0); ap.add_argument("--edge", type=int, default=14); ap.add_argument("--fade", type=float, default=0.38); ap.add_argument("--margin", type=int, default=24)
    ap.add_argument("--orig", default=None); ap.add_argument("--width", type=int, default=500); ap.add_argument("--rise", type=float, default=620)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    P = np.load(a.anchor).astype(np.float32) * 1.5; k = np.ones(9, np.float32) / 9
    Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)
    cp = cv2.VideoCapture(a.plate); pf = cp.get(cv2.CAP_PROP_FPS) or 30; pn = int(cp.get(cv2.CAP_PROP_FRAME_COUNT))
    co = cv2.VideoCapture(a.orig) if a.orig else None; on = int(co.get(cv2.CAP_PROP_FRAME_COUNT)) if co else 0; of_ = (co.get(cv2.CAP_PROP_FPS) or 30) if co else 30
    cs = cv2.VideoCapture(a.screen); sf = cs.get(cv2.CAP_PROP_FPS) or 30; sn = int(cs.get(cv2.CAP_PROP_FRAME_COUNT))
    ok0, s0 = cs.read(); h00, w00 = s0.shape[:2]; cs.set(cv2.CAP_PROP_POS_FRAMES, 0)
    pw = a.width; ph = int(pw * ((a.crop_bottom - a.crop_top) * h00 / w00)) if a.blend == 'soft' else int(pw * a.aspect)
    mask = panel_mask(pw, ph, fade=a.fade, edge=a.edge, opacity=a.opacity); border = panel_border(pw, ph) if a.blend == 'alpha' else np.zeros((ph, pw), np.float32)
    fr = [int(x) for x in a.frames.split(",")] if a.frames else range(int(a.dur * FPS))
    for i in fr:
        t = i / FPS; cp.set(cv2.CAP_PROP_POS_FRAMES, min(pn - 1, int((a.plate_start + t) * pf))); ok, f = cp.read(); f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32)
        cs.set(cv2.CAP_PROP_POS_FRAMES, int(clamp((a.screen_start + t) * a.speed * sf, 0, sn - 1))); ok, s = cs.read()
        h0, w0 = s.shape[:2]
        if a.blend == 'soft': s = s[int(h0 * a.crop_top): int(h0 * a.crop_bottom)]; h0 = s.shape[0]                           # on rogne barre d'état et barre Safari
        if a.blend == 'screen': s = s.copy(); s[: int(h0 * a.top_crop)] = 0                                                  # on retire la barre d'état (point rouge, opérateur…)
        kk = max(pw / w0, ph / h0); s = cv2.resize(s, (int(w0 * kk + .5), int(h0 * kk + .5)), interpolation=cv2.INTER_AREA)
        y0, x0 = (s.shape[0] - ph) // 2, (s.shape[1] - pw) // 2; s = s[y0:y0 + ph, x0:x0 + pw].astype(np.float32)
        idx = min(len(Ps) - 1, int((a.start + t) * 30)); ex, ey = float(np.clip(Ps[idx, 0], 60, W - 60)), float(np.clip(Ps[idx, 1] - 20, 300, H - 120))
        if co is not None: co.set(cv2.CAP_PROP_POS_FRAMES, min(on - 1, int((a.plate_start + t) * of_))); ok2, fo = co.read(); fo = cv2.resize(fo, (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) if ok2 else None
        else: fo = None
        u = eo((t - 1.2) / 0.9); quad = None
        if u > 0:
            d = a.rise * u; cx, cy = ex + LEAN * d * 0.6 + 40 * u, ey - d + 6 * math.sin(t * 1.4); sc = lerp(0.12, 1.0, u); roll = math.radians(7) * u
            hw, hh = pw / 2 * sc, ph / 2 * sc; R = np.float32([[math.cos(roll), -math.sin(roll)], [math.sin(roll), math.cos(roll)]])
            quad = (np.float32([(-hw, -hh), (hw, -hh), (hw * 0.96, hh), (-hw * 0.96, hh)]) @ R.T + np.float32([cx, cy]))
            M = cv2.getPerspectiveTransform(np.float32([(0, 0), (pw, 0), (pw, ph), (0, ph)]), quad)
            ws = cv2.warpPerspective(s, M, (W, H), flags=cv2.INTER_LINEAR); wm = cv2.warpPerspective(mask * min(1.0, u * 2), M, (W, H), flags=cv2.INTER_LINEAR)
            if a.blend == 'screen':
                sf_ = s / 255.0; lum = sf_ @ np.float32([0.114, 0.587, 0.299]); kk_ = np.clip((lum - 0.26) / 0.30, 0, 1); kk_ = kk_ * kk_ * (3 - 2 * kk_)     # clé : le fond d'écran sombre disparaît
                gm = panel_mask(pw, ph, opacity=1.0); ui = np.dstack([sf_[..., c] * kk_ * gm for c in range(3)]).astype(np.float32)
                uw = cv2.warpPerspective(ui, M, (W, H), flags=cv2.INTER_LINEAR) * 255.0 * a.gain; kw = cv2.warpPerspective((kk_ * gm).astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
                if fo is not None: f = cut_beam(f, fo, quad, ex, ey, a.margin, below=True)
                gmw = cv2.warpPerspective(gm.astype(np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
                f = f * (1 - np.clip(cv2.GaussianBlur(kw, (0, 0), 10) * 0.9, 0, 0.6)[..., None])                         # halo sombre = lisibilité sur fond clair
                f = f * (1 - np.clip(cv2.GaussianBlur(gmw, (0, 0), 48) * a.backdrop, 0, 0.8)[..., None])                  # voile sombre très diffus (sans bord) derrière l'écran
                A = np.clip(kw * a.gain, 0, 1)[..., None]; f = f * (1 - A) + np.clip(uw, 0, 255)                          # seul l'interface apparaît (pas de fond d'écran, pas de bords)
                cv2.imwrite(os.path.join(a.out, f"s_{i:04d}.jpg"), np.clip(f, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94]); continue
            wb = cv2.warpPerspective(border * min(1.0, u * 2), M, (W, H), flags=cv2.INTER_LINEAR)
            if fo is not None: f = cut_beam(f, fo, quad, ex, ey, a.margin, below=(a.blend == 'soft'))                                              # la lumière ne dépasse pas l'écran de plus de ~3 mm
            qm = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(qm, quad.astype(np.int32), 255); lim = cv2.GaussianBlur(cv2.dilate(qm, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * a.margin + 1, 2 * a.margin + 1))).astype(np.float32) / 255.0, (0, 0), 3)
            glow = (cv2.GaussianBlur(wb, (0, 0), 6) * 0.9)[..., None] * np.float32([255, 215, 110]) * 0.55 * lim[..., None]            # halo discret, limité à ~3 mm
            f = f * (1 - wm[..., None]) + ws * 0.95 * wm[..., None] + glow + wb[..., None] * np.float32([255, 240, 200]) * 0.35
        if u <= 0 and fo is not None: ytop = ey - 80 - 120 * clamp(t / 1.2); m = np.zeros((H, W), np.float32); m[: int(ytop)] = 1; m = cv2.GaussianBlur(m, (0, 0), 24)[..., None]; f = f * (1 - m) + fo * m
        cv2.imwrite(os.path.join(a.out, f"s_{i:04d}.jpg"), np.clip(f, 0, 255).astype(np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 94])
    print("done")


if __name__ == "__main__": main()
