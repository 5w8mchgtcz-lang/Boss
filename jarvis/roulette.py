#!/usr/bin/env python3
"""Blague du casino (clip C) : une partie de roulette se lance dans une carte façon appli de casino en ligne
(bleu vif / bleu nuit, jetons, gros bouton), une croix rouge s'abat dessus, puis le tout tombe vers le bas et disparaît.

Pour éviter un blocage par TikTok / Meta (jeux d'argent) : aucune marque, aucun logo, aucun texte, aucun montant,
et le contenu de la carte est flouté (on devine la roulette, rien n'est lisible).

usage : python roulette.py IN_DIR OUT_DIR            (passe sur les images k_XXXX.jpg déjà rendues, 30 i/s)
        python roulette.py --test t1 t2 ... --clip C.mov --out planche.jpg
"""
import argparse, math, os

import cv2, numpy as np
from PIL import Image, ImageDraw

WHEEL = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/new/roulette/wheel.png"
W, H, FPS = 1080, 1920, 30.0
T0, TX, TD, TDUR = 7.35, 9.25, 9.95, 0.36       # apparition, croix, chute, durée de la chute
CW, CH = 540, 640                                 # carte (px image finale)
CX, CY = 832.0, 600.0                             # centre de la carte : en haut à droite, au-dessus de la rue, à distance de sa tête
SCALE = 0.84                                      # taille de la carte à l'écran
WD = 430                                          # diamètre de la roue
BLUR = 5.5                                        # flou du contenu (sigma px)


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(x): x = clamp(x); return x * x * (3 - 2 * x)
def bounce_out(x):
    """rebond classique (easeOutBounce) : 0 -> 1 avec 3 rebonds de plus en plus petits."""
    x = clamp(x)
    if x < 1 / 2.75: return 7.5625 * x * x
    if x < 2 / 2.75: x -= 1.5 / 2.75; return 7.5625 * x * x + 0.75
    if x < 2.5 / 2.75: x -= 2.25 / 2.75; return 7.5625 * x * x + 0.9375
    x -= 2.625 / 2.75; return 7.5625 * x * x + 0.984375


BOUNCE_D, DROP_H = 0.90, 520.0                    # durée de l'entrée rebond ; hauteur de départ (px) : la carte tombe du haut de l'image
BOUNCE_HITS = [1 / 2.75, 2 / 2.75, 2.5 / 2.75, 1.0]   # instants (part de BOUNCE_D) où la carte touche « le sol » : un bruit de goutte à chaque fois


def back_out(x, s=1.9): x = clamp(x) - 1.0; return 1.0 + x * x * ((s + 1) * x + s)


def _hex(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


class Card:
    def __init__(self):
        k = 3; S = (CW * k, CH * k); R = 30 * k
        bg = Image.new("RGB", S, _hex("0F212E")); d = ImageDraw.Draw(bg)
        inner = Image.new("RGB", S, 0); yy, xx = np.mgrid[0:S[1], 0:S[0]].astype(np.float32)
        rr = np.hypot((xx - S[0] / 2) / S[0], (yy - S[1] * 0.42) / S[1]); g = np.clip(rr / 0.75, 0, 1)[..., None]
        c0, c1 = np.float32(_hex("1E88FF")), np.float32(_hex("0A3F9E")); inner = Image.fromarray((c0 * (1 - g) + c1 * g).astype(np.uint8))
        m = Image.new("L", S, 0); ImageDraw.Draw(m).rounded_rectangle([12 * k, 12 * k, S[0] - 12 * k, S[1] - 12 * k], R - 10 * k, fill=255); bg.paste(inner, (0, 0), m)
        dd = Image.new("RGBA", S, (0, 0, 0, 0)); d2 = ImageDraw.Draw(dd)                                      # losanges décoratifs inclinés
        for (x, y, s) in ((0.08, 0.18, 0.16), (0.93, 0.22, 0.13), (0.05, 0.72, 0.10), (0.95, 0.78, 0.15)):
            px, py, ss = x * S[0], y * S[1], s * S[0]
            d2.polygon([(px, py - ss), (px + ss, py), (px, py + ss), (px - ss, py)], fill=_hex("3A9BFF") + (90,))
        bg = Image.alpha_composite(bg.convert("RGBA"), Image.composite(dd, Image.new("RGBA", S, (0, 0, 0, 0)), m)).convert("RGB")
        d = ImageDraw.Draw(bg)
        d.ellipse([S[0] / 2 - 0.62 * WD * k, 300 * k - 0.62 * WD * k, S[0] / 2 + 0.62 * WD * k, 300 * k + 0.62 * WD * k], fill=_hex("0F3A6E"))   # tapis derrière la roue
        for (x0, col) in ((95, ("F5C542", "B8860B")), (445, ("FF4B3E", "A31D14"))):                    # piles de jetons
            for j in range(5):
                y = 590 - j * 9
                d.ellipse([(x0 - 38) * k, (y - 12) * k, (x0 + 38) * k, (y + 12) * k], fill=_hex(col[1]), outline=_hex("FFFFFF"), width=k)
                d.ellipse([(x0 - 38) * k, (y - 15) * k, (x0 + 38) * k, (y + 9) * k], fill=_hex(col[0]))
            d.ellipse([(x0 - 22) * k, (590 - 36 - 9) * k, (x0 + 22) * k, (590 - 36 + 5) * k], outline=_hex("FFFFFF"), width=2 * k)
        d.rounded_rectangle([(CW / 2 - 95) * k, 558 * k, (CW / 2 + 95) * k, 616 * k], 29 * k, fill=_hex("1475E1"), outline=_hex("5FB0FF"), width=2 * k)   # gros bouton « jouer »
        d.polygon([((CW / 2 - 12) * k, 572 * k), ((CW / 2 - 12) * k, 602 * k), ((CW / 2 + 16) * k, 587 * k)], fill=_hex("FFFFFF"))
        self.bg = cv2.cvtColor(np.array(bg.resize((CW, CH), Image.LANCZOS)), cv2.COLOR_RGB2BGR).astype(np.float32)
        am = Image.new("L", S, 0); ImageDraw.Draw(am).rounded_rectangle([0, 0, S[0] - 1, S[1] - 1], R, fill=255)
        self.alpha = np.array(am.resize((CW, CH), Image.LANCZOS)).astype(np.float32) / 255.0
        wl = cv2.imread(WHEEL, cv2.IMREAD_UNCHANGED); wl = cv2.resize(wl, (WD, WD), interpolation=cv2.INTER_AREA).astype(np.float32)
        self.wheel, self.wa = wl[..., :3], wl[..., 3] / 255.0
        self.X = self._cross()

    def _cross(self):
        k = 3; S = int(CW * 0.86) * k; im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im); p = 0.12 * S
        for w, col in ((int(0.19 * S), (255, 255, 255, 255)), (int(0.13 * S), _hex("FF2A2A") + (255,))):
            d.line([(p, p), (S - p, S - p)], fill=col, width=w); d.line([(S - p, p), (p, S - p)], fill=col, width=w)
            for (x, y) in ((p, p), (S - p, S - p), (S - p, p), (p, S - p)): d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)
        a = np.array(im.resize((S // k, S // k), Image.LANCZOS)).astype(np.float32)
        return cv2.cvtColor(a[..., :3], cv2.COLOR_RGB2BGR), a[..., 3] / 255.0

    def content(self, t):
        """carte (BGR float, alpha) à l'instant t : la roue tourne, la bille tourne en sens inverse ; contenu flouté."""
        tau = max(0.0, t - T0); img = self.bg.copy()
        th = 40.0 + 620.0 * 2.2 * (1 - math.exp(-tau / 2.2))                         # roue : lancée vite, ralentit
        M = cv2.getRotationMatrix2D((WD / 2, WD / 2), th, 1.0)
        wr = cv2.warpAffine(self.wheel, M, (WD, WD), flags=cv2.INTER_LINEAR); wa = cv2.warpAffine(self.wa, M, (WD, WD), flags=cv2.INTER_LINEAR)
        x0, y0 = int(CW / 2 - WD / 2), int(300 - WD / 2); roi = img[y0:y0 + WD, x0:x0 + WD]
        sh = cv2.GaussianBlur(wa, (0, 0), 10)[..., None]; roi[:] = roi * (1 - 0.55 * np.roll(sh, 10, axis=0))
        roi[:] = roi * (1 - wa[..., None]) + wr * wa[..., None]
        ph = math.radians(-90.0 - 900.0 * 1.6 * (1 - math.exp(-tau / 1.6)))           # bille : sens inverse, sur la piste
        rb = WD / 2 * (0.70 - 0.05 * clamp(tau / 2.0)); bx, by = CW / 2 + rb * math.cos(ph), 300 + rb * math.sin(ph)
        cv2.circle(img, (int(bx + 2), int(by + 3)), 10, (20, 20, 20), -1, cv2.LINE_AA); cv2.circle(img, (int(bx), int(by)), 10, (238, 240, 242), -1, cv2.LINE_AA)
        cv2.circle(img, (int(bx - 3), int(by - 3)), 3, (255, 255, 255), -1, cv2.LINE_AA)
        img = cv2.GaussianBlur(img, (0, 0), BLUR)                                      # floutage anti-modération
        img = img * 0.94 + 255 * 0.06                                                  # léger voile dépoli
        e = np.clip(self.alpha - cv2.erode(self.alpha, np.ones((5, 5), np.uint8)), 0, 1)[..., None]   # liseré net autour de la carte
        img = img * (1 - e) + np.float32(_hex("2F4553")[::-1]) * e
        return img, self.alpha


CARD = None


def overlay(frame, t):
    """ajoute la roulette sur une image BGR uint8 (1080x1920) à l'instant t du clip C."""
    global CARD
    if t < T0 - 0.01 or t > TD + TDUR + 0.02: return frame
    if CARD is None: CARD = Card()
    img, al = CARD.content(t); tau = t - T0
    u_b = clamp(tau / BOUNCE_D); s = 0.88 + 0.12 * sm(tau / 0.25); a = clamp(tau / 0.08); dx = 0.0; dy = -DROP_H * (1.0 - bounce_out(u_b)); rot = 0.0
    for hb in BOUNCE_HITS[:3]:                                                          # petit écrasement à chaque contact
        d_ = tau - hb * BOUNCE_D
        if 0 <= d_ < 0.10: s *= 1.0 - 0.05 * math.sin(math.pi * d_ / 0.10) * (1.0 - 0.25 * BOUNCE_HITS.index(hb))
    xo = None
    if t >= TX:                                                                        # croix : s'abat (gros -> normal) + secousse de la carte
        u = (t - TX) / 0.14; xs = 1.0 + 0.9 * (1 - sm(u)); xa = clamp(u * 1.6)
        sh = math.exp(-(t - TX) / 0.09) * clamp((t - TX - 0.12) / 0.02) * 14.0; dx += sh * math.sin((t - TX) * 95); dy += sh * 0.6 * math.cos((t - TX) * 80)
        xo = (xs, xa)
    v_px = 0.0
    if t >= TD:                                                                        # chute : petit élan vers le haut, puis accélération vers le bas
        u = clamp((t - TD) / TDUR); dy += -28.0 * math.sin(math.pi * clamp(u / 0.18)) * (u < 0.18) + 1700.0 * max(0.0, (u - 0.12) / 0.88) ** 2
        rot = 16.0 * max(0.0, (u - 0.12) / 0.88) ** 2; a *= 1.0 - clamp((u - 0.62) / 0.38); s *= 1.0 - 0.15 * u
        v_px = 2 * 1700.0 * max(0.0, (u - 0.12) / 0.88) / (0.88 * TDUR) / FPS
    # carte + croix sur un même calque (la croix tombe avec la carte)
    pad = 160; Lw, Lh = CW + 2 * pad, CH + 2 * pad; L = np.zeros((Lh, Lw, 3), np.float32); La = np.zeros((Lh, Lw), np.float32)
    L[pad:pad + CH, pad:pad + CW] = img * al[..., None]; La[pad:pad + CH, pad:pad + CW] = al
    if xo:
        xs, xa = xo; Xc, Xa = CARD.X; sz = int(Xc.shape[0] * xs); Xc = cv2.resize(Xc, (sz, sz)); Xa = cv2.resize(Xa, (sz, sz)) * xa
        x0, y0 = int(Lw / 2 - sz / 2), int(pad + 300 - sz / 2); xa0, ya0 = max(0, x0), max(0, y0); xb, yb = min(Lw, x0 + sz), min(Lh, y0 + sz)
        sx, sy = xa0 - x0, ya0 - y0; Xa_ = Xa[sy:sy + yb - ya0, sx:sx + xb - xa0, None]
        L[ya0:yb, xa0:xb] = L[ya0:yb, xa0:xb] * (1 - Xa_) + Xc[sy:sy + yb - ya0, sx:sx + xb - xa0] * Xa_; La[ya0:yb, xa0:xb] = np.maximum(La[ya0:yb, xa0:xb], Xa_[..., 0])
    M = cv2.getRotationMatrix2D((Lw / 2, Lh / 2), -rot, s * SCALE); M[0, 2] += CX + dx - Lw / 2; M[1, 2] += CY + dy - Lh / 2
    Lf = cv2.warpAffine(L, M, (W, H), flags=cv2.INTER_LINEAR); Laf = cv2.warpAffine(La, M, (W, H), flags=cv2.INTER_LINEAR)
    if v_px > 4:                                                                       # flou de mouvement vertical pendant la chute
        n = int(min(140, v_px * 0.7)) | 1; kk = np.ones((n, 1), np.float32) / n; Lf = cv2.filter2D(Lf, -1, kk); Laf = cv2.filter2D(Laf, -1, kk)
    out = frame.astype(np.float32)
    shd = cv2.GaussianBlur(np.roll(Laf, 22, axis=0), (0, 0), 22) * 0.55 * a; out *= (1 - shd[..., None])        # ombre portée
    out = out * (1 - Laf[..., None] * a) + Lf * a
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src", nargs="?"); ap.add_argument("dst", nargs="?")
    ap.add_argument("--test", type=float, nargs="*"); ap.add_argument("--clip"); ap.add_argument("--out"); a = ap.parse_args()
    if a.test:
        cap = cv2.VideoCapture(a.clip); tiles = []
        for t in a.test:
            cap.set(cv2.CAP_PROP_POS_FRAMES, int(round(t * FPS))); ok, f = cap.read(); f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
            im = cv2.resize(overlay(f, t), (360, 640)); cv2.putText(im, f"{t:.2f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2); tiles.append(im)
        cv2.imwrite(a.out, np.concatenate(tiles, axis=1)); print("ok", a.out); return
    os.makedirs(a.dst, exist_ok=True); n = 0
    for f in sorted(x for x in os.listdir(a.src) if x.startswith("k_")):
        i = int(f[2:6]); t = i / FPS; im = cv2.imread(f"{a.src}/{f}")
        cv2.imwrite(f"{a.dst}/{f}", overlay(im, t), [cv2.IMWRITE_JPEG_QUALITY, 97]); n += 1
    print("ok", a.dst, n)


if __name__ == "__main__":
    main()
