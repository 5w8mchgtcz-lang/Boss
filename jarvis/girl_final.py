#!/usr/bin/env python3
"""Scène finale (séparée du montage) : la petite fille se tourne vers le spectateur, Nosleepin regarde la caméra,
elle dit « Commente PROTOCOLE et je t'envoie le guide à suivre ».
- fond : clip3.mov (selfie face caméra) ; il tourne la tête vers l'objectif (live), puis image figée + léger travelling avant ;
- fille : T3 (tournée vers lui, bras au repos) -> T1 (trois quarts) -> A (de face) par fondu + écrasement horizontal ;
- on réutilise girl_scene2.build_one (cône de lumière, hologramme, pulsation de parole) via un « rig » compatible.
Images fixes : python girl_final.py --clip clip3.mov --phone phone3_raw.npy --sprites T3.jpg T1.jpg A.jpg --out planche.jpg --t 0.2 0.8 1.2
Vidéo : ajouter --video --range 0,186
"""
import argparse, math, os, sys
import cv2, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d, median_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import girl_scene2 as g2
from girl_scene import panel, clamp, lerp, sm, S
import sobre as SB

W, H = 1080, 1920
DUR = 6.3
LIVE = (16.9, 18.6)                       # secondes de la source jouées en direct (il tourne la tête vers la caméra), puis image figée
TURN = (0.35, 1.35)                       # elle se retourne
SPEAK = [(1.6, 4.9)]
CFG = dict(appear=None, present=[], listen=[], speak=SPEAK, site=(-5.0, 0.1, -4.0), swipes=[], creas=None, status=[])


class TurnRig:
    """expose la même interface que g2.Rig (compose / place / k / Wc / Hc / h0 / PAD) mais la fille pivote de T3 vers la face."""
    PAD = g2.Rig.PAD

    def __init__(self, sprites, height, rest=None):
        self.rig = g2.Rig(sprites[0], height, dict(CFG), rest=rest); r = self.rig
        self.k, self.Wc, self.Hc, self.h0 = r.k, r.Wc, r.Hc, r.h0; self.nx = r.neck[0]
        self.poses = [self.fit(p) for p in sprites[1:]]

    def fit(self, path):
        """sprite de face mis à l'échelle de T3, pieds alignés, tête centrée sur le cou de T3 ; (tête, corps) séparés au cou."""
        im = cv2.imread(path); mx = im.max(axis=2); ys, xs = np.where(mx > 35)
        x0, x1, y0, y1 = max(0, xs.min() - 20), xs.max() + 20, max(0, ys.min() - 10), ys.max() + 10
        crop = np.maximum(im[y0:y1, x0:x1].astype(np.float32) - 20.0, 0) * (255.0 / 235.0); s = self.h0 / crop.shape[0]
        crop = cv2.resize(crop, (int(crop.shape[1] * s), self.h0), interpolation=cv2.INTER_AREA); ch, cw = crop.shape[:2]
        top = crop[: int(0.25 * ch)].max(axis=2); cxh = float((top.sum(axis=0) * np.arange(cw)).sum() / max(top.sum(), 1.0))
        can = np.zeros((self.Hc, self.Wc, 3), np.float32); ox = int(round(self.nx - cxh)); xa, xb = max(0, ox), min(self.Wc, ox + cw)
        can[:, xa:xb] = crop[:, xa - ox: xb - ox]; neck_y = 0.235 * ch
        yy = np.arange(self.Hc, dtype=np.float32)[:, None, None]; mh = np.clip((neck_y - yy) / 22.0, 0, 1)
        return dict(head=can * mh, body=can * (1 - mh), neck=(self.nx, neck_y))

    def pose_img(self, p, t):
        speak = max([sm((t - a) / 0.5) * (1 - sm((t - b) / 0.5)) for a, b in SPEAK] + [0.0])
        ah = 0.8 * math.sin(2 * math.pi * 0.37 * t) + speak * (0.7 * math.sin(2 * math.pi * 2.1 * t) + 0.6 * math.sin(2 * math.pi * 0.9 * t + 0.7))
        return np.maximum(p["body"], cv2.warpAffine(p["head"], cv2.getRotationMatrix2D(p["neck"], ah, 1.0), (self.Wc, self.Hc), flags=cv2.INTER_LINEAR))

    def compose(self, t):
        a, _ = self.rig.compose(t); T1, A = self.poses; u = clamp((t - TURN[0]) / (TURN[1] - TURN[0])); e = sm(u)
        if e <= 0: out = a
        elif e < 0.5: w = sm(e / 0.5); out = a * (1 - w) + self.pose_img(T1, t) * w
        else: w = sm((e - 0.5) / 0.5); out = self.pose_img(T1, t) * (1 - w) + self.pose_img(A, t) * w
        sq = 1.0 - 0.16 * math.sin(math.pi * u)                      # elle « tourne » : léger écrasement horizontal au milieu du mouvement
        if sq < 0.999:
            M = np.float32([[sq, 0, (1 - sq) * self.nx], [0, 1, 0]]); out = cv2.warpAffine(out, M, (self.Wc, self.Hc), flags=cv2.INTER_LINEAR)
        return out, {}

    def place(self, cx, by): return self.rig.place(cx, by)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--clip", required=True); ap.add_argument("--phone", required=True); ap.add_argument("--sprites", nargs=3, required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--t", type=float, nargs="+", default=[0.2, 0.8, 1.2, 1.9, 3.0, 4.6]); ap.add_argument("--video", action="store_true"); ap.add_argument("--range", default="0,189")
    ap.add_argument("--height", type=int, default=600); ap.add_argument("--noblur", action="store_true"); ap.add_argument("--rest", default=None); ap.add_argument("--cols", type=int, default=0); ap.add_argument("--sobre", action="store_true")
    a = ap.parse_args(); g2.SOBRE = a.sobre; pv = SB.flat_panel(330, 126, "Commentaire", [("Mot-clé", "PROTOCOLE"), ("Guide", "Envoyé en DM")], scale=1.25) if a.sobre else None; rig = TurnRig(a.sprites, a.height, rest=a.rest); icn = None; P = np.load(a.phone); n = len(P)
    xs = gaussian_filter1d(median_filter(P[:, 1], 9, mode="nearest"), 6) * 1.5; ys = gaussian_filter1d(median_filter(P[:, 2], 9, mode="nearest"), 6) * 1.5
    cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30
    def frame_at(i): cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read(); return cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
    fi = int(round(LIVE[1] * fps)); fz = frame_at(fi).astype(np.float32); fza = (xs[fi], ys[fi])
    def base_at(t):
        i = int(round((LIVE[0] + t) * fps)); live_end = LIVE[1] - LIVE[0]
        if t <= live_end - 0.25: return frame_at(i), (xs[i], ys[i])
        i = min(i, fi); f, an = frame_at(i).astype(np.float32), (xs[i], ys[i]); w = sm((t - (live_end - 0.25)) / 0.25)
        return (f * (1 - w) + fz * w).astype(np.uint8), (lerp(an[0], fza[0], w), lerp(an[1], fza[1], w))
    def shot(t):
        fr, an = base_at(t); im = g2.build(fr, t, an, rig, None, None, None, CFG, blur=not a.noblur)
        if pv is not None and t > 2.2:                                   # carte plate aux couleurs de la boutique
            al = clamp((t - 2.2) / 0.35) * clamp((DUR - 0.3 - t) / 0.3)
            im = np.clip(g2.put_pil(im.astype(np.float32), pv, 560 + pv.width / 2, 560 + pv.height / 2, al, lerp(0.95, 1.0, sm((t - 2.2) / 0.35))), 0, 255).astype(np.uint8)
        elif t > 2.2:                                                    # panneau : le mot-clé
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); p = panel(330, 126, "COMMENTAIRE", [("Mot-clé", "PROTOCOLE", 0.2), ("Guide", "Envoyé en DM", 0.9)], t - 2.3)
            al = clamp((t - 2.2) / 0.35) * clamp((DUR - 0.3 - t) / 0.3); sc = 1.32
            if al > 0:
                img = p.resize((int(p.width / S * sc), int(p.height / S * sc)), Image.LANCZOS); r_, g_, b_, a_ = img.split(); a_ = a_.point(lambda q: int(q * al)); lay.alpha_composite(Image.merge("RGBA", (r_, g_, b_, a_)), (int(560 - p.margin * sc), int(560 - p.margin * sc)))
                L = np.array(lay).astype(np.float32); la = L[..., 3:4] / 255.0; im = np.clip(im.astype(np.float32) * (1 - la) + L[..., :3][..., ::-1] * la, 0, 255).astype(np.uint8)
        z = 1.0 + 0.05 * clamp(t / DUR); cw, ch = int(W / z), int(H / z); x0, y0 = int((W - cw) * 0.75), int((H - ch) * 0.6)
        return cv2.resize(im[y0:y0 + ch, x0:x0 + cw], (W, H), interpolation=cv2.INTER_CUBIC)
    if a.video:
        os.makedirs(a.out, exist_ok=True); f0, f1 = [int(v) for v in a.range.split(",")]
        for i in range(f0, f1): cv2.imwrite(os.path.join(a.out, f"k_{i:04d}.jpg"), shot(i / fps), [cv2.IMWRITE_JPEG_QUALITY, 97])
        print("done"); return
    tw, th = (360, 640); tiles = []
    for t in a.t:
        im = cv2.resize(shot(t), (tw, th)); cv2.putText(im, f"{t:.1f} s", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2, cv2.LINE_AA); tiles.append(im)
    cols = a.cols or len(tiles); rows = [np.concatenate(tiles[r:r + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[r:r + cols])), axis=1) for r in range(0, len(tiles), cols)]
    cv2.imwrite(a.out, np.concatenate(rows, axis=0), [cv2.IMWRITE_JPEG_QUALITY, 92]); print("ok", a.out)


if __name__ == "__main__": main()
