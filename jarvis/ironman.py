#!/usr/bin/env python3
"""Overlay « Iron Man / Jarvis » : aucune carte ni rectangle. Des anneaux HUD segmentés qui tournent autour du faisceau, un compteur lumineux en l'air,
une courbe en fil de lumière et des étiquettes de données qui orbitent autour de la lumière. Tout est additif (transparent) + halo sombre derrière
pour rester lisible sur un décor clair. Se pose sur un plan IA (faisceau déjà présent) ou sur la vidéo brute.
usage : python ironman.py --plate plan_ia.mp4 --anchor anchor.npy --start 3.0 --scene shopify --out frames [--frames a,b] [--plate-start 0]
"""
import argparse, math, os
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Light"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
ICE, CY, GREEN, WHITE = (205, 245, 255), (110, 215, 255), (120, 235, 140), (255, 255, 255)     # RGB (le canevas est en RGB, converti en BGR à la fin)
eo = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x))
lerp = lambda a, b, t: a + (b - a) * t
ARR = [2.6 + 0.62 * i for i in range(6)]
LEAN = 0.38                                                                                    # inclinaison du faisceau de l'IA (dx/dy)
TILT = math.degrees(math.atan(LEAN))
SERIES = np.clip(np.cumsum(np.random.default_rng(4).normal(0.012, 0.07, 40)) * 0.5 + 0.30, 0.08, 0.95)

SCENES = {
    "shopify": dict(title="N O S L E E P I N H U B   ·   V E N T E S   E N   D I R E C T", unit="$", chips=[("#1041", "+$450"), ("#1042", "+$450"), ("#1043", "+$370"), ("#1044", "+$450"), ("#1045", "+$450"), ("#1046", "+$520")],
                    vals=[329, 534, 736, 980, 1176, 1244, 1396], sub="+30 % vs semaine"),
    "claude": dict(title="C L A U D E   ·   P R O D U I T   G A G N A N T", unit="", chips=[("LAMPE LED", "62 %"), ("ORGANISEUR", "58 %"), ("MASQUE 3D", "71 %"), ("BOUTEILLE", "55 %"), ("SUPPORT TEL", "66 %"), ("TAPIS YOGA", "60 %")],
                   vals=None, sub="marge estimée"),
    "meta": dict(title="M E T A   A D S   ·   C A M P A G N E   A C T I V E", unit="", chips=[("VENTE", "38,90 €"), ("VENTE", "38,90 €"), ("VENTE", "54,90 €"), ("VENTE", "38,90 €"), ("VENTE", "38,90 €"), ("VENTE", "54,90 €")],
                 vals=None, sub="ROAS 3,2x"),
}
def fr(n): return f"{int(n):,}".replace(",", " ")


class IronMan:
    def __init__(self, scene="shopify"):
        self.sc = SCENES[scene]; self.name = scene; self.rng = np.random.default_rng(3)
        self.digits = [(self.rng.uniform(0, 1), self.rng.uniform(0.4, 1.0), self.rng.uniform(-1, 1), self.rng.choice(list("01"))) for _ in range(90)]

    def axis(self, ex, ey, d): return np.float32([ex + LEAN * d, ey - d])

    def counter_text(self, t):
        if self.name == "shopify":
            v = self.sc["vals"][0]
            for i, a in enumerate(ARR):
                if t >= a: v = lerp(self.sc["vals"][i], self.sc["vals"][i + 1], eo((t - a) / 0.55))
            return "$" + fr(v)
        if self.name == "claude":
            txt = "PRODUIT GAGNANT"; return txt[: int(len(txt) * clamp((t - 1.6) / 1.2))]
        v = 48920 * eo((t - 2.0) / 5.0); return fr(v)

    def layer(self, t, ex, ey):
        """image BGR uint8 des éléments lumineux (fond noir) + masque de halo sombre."""
        C = np.zeros((H, W, 3), np.uint8)
        # --- ondulations au pied (sur le téléphone)
        for k in range(3):
            u = ((t - 0.5) * 0.8 + k / 3) % 1.0
            if t > 0.5: cv2.ellipse(C, (int(ex), int(ey + 20)), (int(50 + 190 * u), int(16 + 58 * u)), TILT, 0, 360, tuple(int(c * (1 - u)) for c in CY), 2, cv2.LINE_AA)
        # --- anneaux HUD segmentés le long du faisceau
        rings = [(300, 170, 0.45, 1), (560, 215, 0.34, -1), (830, 255, 0.28, 1)]
        for k, (d, rx, ry_k, sgn) in enumerate(rings):
            a = eo((t - 0.9 - 0.25 * k) / 0.8)
            if a <= 0: continue
            c = self.axis(ex, ey, d * (0.35 + 0.65 * a)); rxx = int(rx * a); ryy = int(rx * ry_k * a); base = t * 38 * sgn + k * 70
            col = tuple(int(v * a) for v in CY)
            for s in range(4):
                a0 = base + s * 90 + 6; cv2.ellipse(C, (int(c[0]), int(c[1])), (rxx, ryy), TILT, a0, a0 + 62, col, 3, cv2.LINE_AA)
            cv2.ellipse(C, (int(c[0]), int(c[1])), (int(rxx * 0.86), int(ryy * 0.86)), TILT, -base * 1.4, -base * 1.4 + 120, tuple(int(v * 0.8 * a) for v in ICE), 2, cv2.LINE_AA)
            for tk in range(0, 360, 10):                                                               # graduations
                an = math.radians(tk + base * 0.5); x0, y0 = rxx * math.cos(an), ryy * math.sin(an); x1, y1 = (rxx + 11) * math.cos(an), (ryy + 4) * math.sin(an)
                ca, sa = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
                P0 = (int(c[0] + x0 * ca - y0 * sa), int(c[1] + x0 * sa + y0 * ca)); P1 = (int(c[0] + x1 * ca - y1 * sa), int(c[1] + x1 * sa + y1 * ca))
                cv2.line(C, P0, P1, tuple(int(v * 0.55 * a) for v in CY), 1, cv2.LINE_AA)
        # --- courbe en fil de lumière (au-dessus des anneaux)
        sa = eo((t - 1.7) / 0.8)
        if sa > 0:
            c0 = self.axis(ex, ey, 1010); pts = []
            ser = np.convolve(np.pad(SERIES, (2, 2), mode='edge'), np.ones(5) / 5, mode='valid'); n = max(2, int(len(ser) * sa)); prog = clamp(0.3 + 0.7 * (t - 1.7) / 6)
            for i in range(n):
                x = c0[0] - 250 + 500 * i / (len(SERIES) - 1); y = c0[1] + 150 - ser[i] * 150 * (0.6 + 0.4 * prog)
                pts.append((int(x), int(y)))
            if len(pts) > 1:
                cv2.polylines(C, [np.array(pts, np.int32)], False, tuple(int(v * sa) for v in CY), 2, cv2.LINE_AA)
                cv2.circle(C, pts[-1], 8 + int(3 * math.sin(t * 8)), WHITE, -1, cv2.LINE_AA)
                for i in range(0, len(pts), 8): cv2.line(C, pts[i], (pts[i][0], int(c0[1] + 160)), tuple(int(v * 0.35 * sa) for v in CY), 1, cv2.LINE_AA)
            cv2.line(C, (int(c0[0] - 255), int(c0[1] + 160)), (int(c0[0] + 255), int(c0[1] + 160)), tuple(int(v * 0.6 * sa) for v in CY), 2, cv2.LINE_AA)
        # --- chiffres binaires qui montent le long du faisceau
        im = Image.fromarray(C); d = ImageDraw.Draw(im); fnt = F(22, "Regular")
        for u0, sp, off, ch in self.digits:
            u = (u0 + t * 0.12 * sp) % 1.0; dd = 90 + u * 1050; c = self.axis(ex, ey, dd); x = c[0] + off * (90 + 70 * u); y = c[1]
            al = clamp(min(u / 0.1, (1 - u) / 0.2)) * clamp((t - 1.0) / 0.6)
            if 0 < x < W and 0 < y < H and al > 0: d.text((x, y), ch, font=fnt, fill=(int(120 * al), int(225 * al), int(255 * al)), anchor="mm")
        # --- compteur / titre en l'air
        ta = eo((t - 1.6) / 0.7)
        if ta > 0:
            c = self.axis(ex, ey, 1180 - 40 * (1 - ta)); cx, cy = int(np.clip(c[0], 330, 750)), int(c[1])
            d.text((cx, cy - 135), self.sc["title"], font=F(21, "Medium"), fill=(int(110 * ta), int(220 * ta), int(255 * ta)), anchor="mm")
            txt = self.counter_text(t); fsz = 150 if self.name != "claude" else 86
            d.text((cx, cy), txt, font=F(fsz, "Light"), fill=(int(255 * ta),) * 3, anchor="mm")
            d.text((cx, cy + 112 if self.name != "claude" else cy + 70), self.sc["sub"], font=F(26, "Medium"), fill=(int(140 * ta), int(235 * ta), int(120 * ta)), anchor="mm")
            L0 = (cx - 280, cy - 175); L1 = (cx + 280, cy + 150)
            for (px, py, sx, sy) in ((L0[0], L0[1], 1, 1), (L1[0], L0[1], -1, 1), (L0[0], L1[1], 1, -1), (L1[0], L1[1], -1, -1)):
                d.line([(px, py + sy * 34), (px, py), (px + sx * 34, py)], fill=(int(120 * ta), int(220 * ta), int(255 * ta)), width=3)
        # --- étiquettes de données qui orbitent
        for i, (ref, amt) in enumerate(self.sc["chips"]):
            u = (t - ARR[i]) / 0.6
            if u <= 0: continue
            k = i % 3; dd, rx, ry_k, sgn = rings[k]; th = math.radians(200 + i * 61 + (t - ARR[i]) * 38 * sgn); e = eo(u)
            c = self.axis(ex, ey, dd); lx, ly = rx * math.cos(th), rx * ry_k * math.sin(th); ca, sa2 = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
            ox, oy = c[0] + lx * ca - ly * sa2, c[1] + lx * sa2 + ly * ca; ox, oy = lerp(ex, ox, e), lerp(ey, oy, e)
            front = math.sin(th) > -0.2; sc = 1.0 if front else 0.78; al = e * (1.0 if front else 0.5) * clamp((ARR[i] + 3.4 - t) / 0.6)
            if front: d.line([(c[0], c[1]), (ox, oy)], fill=(int(60 * al), int(130 * al), int(160 * al)), width=1)
            fn = F(36 * sc, "SemiBold"); fa = F(40 * sc, "Medium"); w1 = d.textlength(ref, font=fn); w2 = d.textlength(amt, font=fa); tw = w1 + w2 + 26 * sc
            x0 = ox - tw / 2; d.text((x0, oy), ref, font=fn, fill=(int(255 * al), int(250 * al), int(215 * al)), anchor="lm"); d.text((x0 + w1 + 26 * sc, oy), amt, font=fa, fill=(int(130 * al), int(235 * al), int(130 * al)), anchor="lm")
            d.line([(x0 - 14, oy - 22 * sc), (x0 - 14, oy + 22 * sc)], fill=(int(120 * al), int(220 * al), int(255 * al)), width=2); d.line([(x0 + tw + 14, oy - 22 * sc), (x0 + tw + 14, oy + 22 * sc)], fill=(int(120 * al), int(220 * al), int(255 * al)), width=2)
        out = np.array(im)[..., ::-1].copy()                                                          # RGB(PIL) -> BGR(cv2) ; les couleurs PIL ci-dessus sont (R,G,B) ; cv2 plus haut en BGR
        return out


def comp(plate, L):
    Lf = L.astype(np.float32)
    mask = np.clip(cv2.GaussianBlur(Lf.max(axis=2), (0, 0), 9) / 100.0, 0, 1)                         # halo sombre = lisibilité sur fond clair
    base = plate.astype(np.float32) * (1 - 0.40 * mask[..., None])
    Lq = cv2.resize(Lf, (W // 4, H // 4), interpolation=cv2.INTER_AREA)
    bloom = cv2.resize(cv2.GaussianBlur(Lq, (0, 0), 3), (W, H)) * 0.9 + cv2.resize(cv2.GaussianBlur(Lq, (0, 0), 12), (W, H)) * 1.0 + cv2.resize(cv2.GaussianBlur(Lq, (0, 0), 32), (W, H)) * 0.8
    add = np.clip(Lf * 1.1 + bloom, 0, 255)
    out = 255.0 - (255.0 - np.clip(base, 0, 255)) * (255.0 - add) / 255.0
    return np.clip(out, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--plate", required=True); ap.add_argument("--anchor", required=True); ap.add_argument("--start", type=float, default=3.0)
    ap.add_argument("--plate-start", type=float, default=0.0); ap.add_argument("--dur", type=float, default=10.0); ap.add_argument("--scene", default="shopify"); ap.add_argument("--out", required=True); ap.add_argument("--frames", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    P = np.load(a.anchor).astype(np.float32) * 1.5; k = np.ones(9, np.float32) / 9
    Ps = np.stack([np.convolve(np.pad(P[:, i], (4, 4), mode="edge"), k, mode="valid") for i in range(2)], 1)
    cap = cv2.VideoCapture(a.plate); fps = cap.get(cv2.CAP_PROP_FPS) or 30; n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); im = IronMan(a.scene)
    fr_ = [int(x) for x in a.frames.split(",")] if a.frames else range(int(a.dur * FPS))
    for i in fr_:
        t = i / FPS; cap.set(cv2.CAP_PROP_POS_FRAMES, min(n - 1, int((a.plate_start + t) * fps))); ok, f = cap.read()
        f = cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC); idx = min(len(Ps) - 1, int((a.start + t) * 30))
        ex, ey = float(np.clip(Ps[idx, 0], 60, W - 60)), float(np.clip(Ps[idx, 1] - 20, 300, H - 120))
        cv2.imwrite(os.path.join(a.out, f"i_{i:04d}.jpg"), comp(f, im.layer(t, ex, ey)), [cv2.IMWRITE_JPEG_QUALITY, 94])
    print("done")


if __name__ == "__main__": main()
