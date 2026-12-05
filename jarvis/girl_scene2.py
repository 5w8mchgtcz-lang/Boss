#!/usr/bin/env python3
"""Scène 2 : la petite fille-hologramme (sprite T3, tournée vers Lucas), debout SUR le téléphone.
- plan 1 : elle écoute, répond (panneaux), puis le site Shopify naît dans sa main ;
- plan 2 : elle FAIT DÉFILER le site de la main (chaque balayage de la main fait avancer ton enregistrement), puis crée 3 créatives Meta Ads
           qui naissent dans ses mains, flottent en tournant, puis partent vers Facebook / Instagram / TikTok.
Images fixes : python girl_scene2.py --scene 2 --clip clip2.mov --phone phone2_raw.npy --sprite girl_T3_presente.jpg --site site_small.mp4 --creas crea1.jpg crea2.jpg crea3.jpg --t 1.5 22 34 --out planche.jpg
Vidéo (images k_XXXX.jpg) : ajouter --video --range 0,300
"""
import argparse, math, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter1d, median_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from girl_scene import panel, site_card, F, clamp, lerp, sm, S
import sobre as SB

SOBRE = False      # --sobre : panneaux, cartes et logos au style de la boutique (pas de verre, de dégradé, de halo ; vrais logos ; une chose à la fois)

W, H = 1080, 1920
# ---------------------------------------------------------------- script (secondes de chaque plan)
SCN = {
    1: dict(appear=4.0, present=[(15.9, 22.3), (30.2, 999.0)], raise_=[(15.9, 22.1)], listen=[(7.0, 14.0)], speak=[(5.0, 7.3), (15.4, 22.0), (33.0, 34.5)],
            site=(31.0, 1.5, 999.0), swipes=[], creas=None, photo=(16.3, 22.0), photo_s=(16.0, 18.5), panel_s=(18.5, 22.3),
            status=[(5.5, "J'écoute…"), (14.0, "Je traite…"), (25.0, "Création…")]),
    2: dict(appear=None, present=[(-9.0, 7.0), (19.4, 38.9)], listen=[(8.7, 19.7), (27.7, 37.7)], speak=[(0.3, 2.5), (20.4, 23.2), (37.85, 39.8)],
            site=(-5.0, 0.1, 7.4), swipes=[0.3, 1.4, 2.5, 3.5], creas=dict(t0=20.4, gap=0.55, grow=1.1, send=33.0, sgap=0.45, fly=0.95, end=40.5),
            creas_s=dict(t0=20.6, show=4.0, send=33.2, sgap=1.4, fly=0.9, end=40.5),
            status=[(0.0, "Boutique prête"), (8.7, "J'écoute…"), (20.0, "Création…"), (33.0, "Envoi…"), (38.6, "Envoyé ✓")]),
}
SWIPE_DUR, SWIPE_ADV = 0.85, 2.7                       # un balayage de la main = 0,85 s, il fait avancer le site de 2,7 s d'enregistrement
PW, PH = 330, 412                                      # carte photo de la semelle
CW, CH = 190, 238                                      # taille d'une créative en orbite
ORBIT = (640.0, 790.0, 118.0, 26.0)                    # centre x, y, rayon horizontal, rayon vertical de l orbite
ICON_OFF = [(-125.0, 34.0), (0.0, -10.0), (125.0, 34.0)]   # Instagram, Facebook, TikTok : décalage (px à taille 820) par rapport au dessus de sa tête
ICON_SZ = 92.0
ICON_SHIFT = 0.0                                       # décalage horizontal (px) des logos des réseaux en style sobre (fille près du bord droit)
CARD_C = None                                          # style sobre : centre (x, y) absolu des cartes (photo, créatives, panneau) ; None = à côté de la fille
CARD_K = 1.0                                           # style sobre : agrandissement des cartes
PANEL_K = 1.0                                          # style sobre : agrandissement des panneaux (« Produit viral »)
SITE_C = None; SITE_K = 1.0                            # idem pour le site
BEAM = False                                           # projection blanche « divine » qui sort de ses mains vers la carte qu'elle présente
LAST = {}                                              # mains, masque de la fille… de la dernière image (pour les cartes ajoutées après build)


def divine_beam(out, hands, q, a, t):
    """projection blanche « divine » : un cône de lumière lisse (aucune rayure) part de ses mains et ENVELOPPE toute la carte q
    (4 coins), aura blanche tout autour de la carte, paumes lumineuses, poussière de lumière. Passe DERRIÈRE la fille (masque)."""
    if a <= 0.01 or not hands: return out
    hs = sorted(hands, key=lambda p: p[0]); q = np.float32(q); qc = q.mean(axis=0)
    qe = qc + (q - qc) * np.float32([1.0 + 70.0 / max(1.0, np.ptp(q[:, 0])), 1.0 + 70.0 / max(1.0, np.ptp(q[:, 1]))])   # carte agrandie de 35 px
    pts = np.float32([p for p in hs] + list(qe))
    x0, y0 = int(max(0, pts[:, 0].min() - 140)), int(max(0, pts[:, 1].min() - 140)); x1, y1 = int(min(W, pts[:, 0].max() + 140)), int(min(H, pts[:, 1].max() + 140))
    if x1 <= x0 or y1 <= y0: return out
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32); o = np.float32([x0, y0])
    cone = np.zeros(yy.shape, np.float32); cv2.fillConvexPoly(cone, np.int32(cv2.convexHull(pts) - o), 1.0, cv2.LINE_AA)
    cone = cv2.GaussianBlur(cone, (0, 0), 16)
    hy = float(np.mean([p[1] for p in hs])); cb = float(q[:, 1].max())
    sv = np.clip((hy - yy) / max(1.0, hy - cb), 0, 1.4)
    lon = 0.40 + 0.45 * np.exp(-sv * 4.0) + 0.45 * np.clip(sv - 0.75, 0, 1) / 0.25           # fort près des mains et autour de la carte, plus doux entre les deux
    acc = cone * np.minimum(lon, 1.0)
    gm = LAST.get("gm")
    if gm is not None: acc = acc * (1.0 - 0.80 * gm[y0:y1, x0:x1])                                  # la lumière passe derrière son corps
    ring = np.zeros(yy.shape, np.float32); cv2.fillConvexPoly(ring, np.int32(qe - o), 1.0, cv2.LINE_AA)
    aura = cv2.GaussianBlur(ring, (0, 0), 14) * 0.85 + cv2.GaussianBlur(ring, (0, 0), 45) * 0.55       # halo blanc qui entoure la carte
    dust = np.zeros(yy.shape, np.float32); rr = np.random.default_rng(3)
    for hx, hy_ in hs:
        for _ in range(24):                                                                       # poussière de lumière qui monte de la main vers la carte
            ph = (t * 0.55 + rr.random()) % 1.0; tx_, ty_ = qe[3] + (qe[2] - qe[3]) * rr.random()
            cv2.circle(dust, (int(hx + (tx_ - hx) * ph + rr.uniform(-8, 8) - x0), int(hy_ + (ty_ - hy_) * ph - y0)), int(rr.integers(1, 3)), float(math.sin(math.pi * ph) ** 0.6), -1, cv2.LINE_AA)
    palm = np.zeros(yy.shape, np.float32)
    for hx, hy_ in hs:
        d2 = (xx - hx) ** 2 + (yy - hy_) ** 2; palm = palm + np.exp(-d2 / (2 * 13.0 ** 2)) * 1.1 + np.exp(-d2 / (2 * 42.0 ** 2)) * 0.45
    br = 1.0 + 0.06 * math.sin(t * 2.6)                                                             # la lumière « respire » doucement
    L = (acc * 0.85 + cv2.GaussianBlur(acc, (0, 0), 40) * 0.45 + aura) * br + palm + (dust + 1.5 * cv2.GaussianBlur(dust, (0, 0), 3)) * 0.6
    inner = np.zeros(yy.shape, np.float32); cv2.fillConvexPoly(inner, np.int32(q - o), 1.0, cv2.LINE_AA); inner = cv2.GaussianBlur(inner, (0, 0), 5)
    L = L * (1.0 - 0.85 * inner)                                                                      # la lumière entoure la carte mais ne la délave pas : on voit l'image naître
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] + (L * a)[..., None] * np.float32([242, 250, 255])
    return out


def beam_alpha(t, a0, card_a):
    """éclat fort quand la carte naît, puis lumière plus douce tant qu'elle la présente."""
    return card_a * (0.85 + 0.45 * math.exp(-((t - a0 - 0.25) / 0.55) ** 2))


class Rig:
    """sprite T3 articulée : base + 2 avant-bras pivotant aux coudes (poupée), repos = bras le long du corps."""
    ELB = {"L": (240.0, 535.0), "R": (468.0, 540.0)}
    TIP = {"L": (32.0, 516.0), "R": (298.0, 510.0)}
    PALM = {"L": (80.0, 512.0), "R": (335.0, 520.0)}
    REST = {"L": 95.0, "R": 100.0}                     # rotation (° antihoraire à l'écran) de « bras ouvert » vers « bras le long du corps »
    NECK = (335.0, 300.0)
    PAD = 330

    def __init__(self, path, height, cfg, rest=None):
        self.cfg = cfg; im = cv2.imread(path); mx = im.max(axis=2); ys, xs = np.where(mx > 35)
        x0, x1, y0, y1 = max(0, xs.min() - 20), xs.max() + 20, max(0, ys.min() - 10), ys.max() + 10
        crop = np.maximum(im[y0:y1, x0:x1].astype(np.float32) - 20.0, 0) * (255.0 / 235.0); self.h0, self.w0 = crop.shape[:2]; self.k = height / self.h0
        self.rest_band = None
        if rest:                                                                                    # pose « repos » dessinée (bras le long du corps, mains naturelles) : remplace les bras tournés
            rim = cv2.imread(rest); rc = np.maximum(rim[y0:y1, x0:x1].astype(np.float32) - 20.0, 0) * (255.0 / 235.0)
            yb = np.arange(self.h0, dtype=np.float32)[:, None, None]; self.band = np.clip((yb - 360.0) / 40.0, 0, 1) * np.clip((700.0 - yb) / 40.0, 0, 1)
            rcan = np.zeros((self.h0, self.w0 + 2 * self.PAD, 3), np.float32); rcan[:, self.PAD:self.PAD + self.w0] = rc; self.rest_band = rcan * self.band
        P = self.PAD; self.Wc, self.Hc = self.w0 + 2 * P, self.h0
        base = np.zeros((self.Hc, self.Wc, 3), np.float32); base[:, P:P + self.w0] = crop
        yy, xx = np.mgrid[0:self.Hc, 0:self.Wc].astype(np.float32); self.pieces = {}; inp = np.zeros((self.Hc, self.Wc), np.uint8)
        for s in ("L", "R"):
            ex, ey = self.ELB[s][0] + P, self.ELB[s][1]; tx, ty = self.TIP[s][0] + P, self.TIP[s][1]
            d = np.float32([tx - ex, ty - ey]); L = float(np.hypot(*d)); dn = d / L
            px, py = xx - ex, yy - ey; along = px * dn[0] + py * dn[1]; perp = np.abs(-px * dn[1] + py * dn[0])
            rad = np.where(along > 0.60 * L, 46.0, 30.0)
            m = ((along > -6) & (along < L + 20) & (perp < rad)).astype(np.float32)
            md = cv2.GaussianBlur(m, (0, 0), 2.0); mk = np.clip(md * 1.6, 0, 1)[..., None]
            self.pieces[s] = base * mk; cut = np.clip(cv2.dilate(m, np.ones((7, 7), np.uint8)), 0, 1)
            base = base * (1 - cut[..., None])
            inp = np.maximum(inp, (cut * 255).astype(np.uint8))                              # les deux bras laissent un trou : on le bouche
        b8 = np.clip(base, 0, 255).astype(np.uint8); b8 = cv2.inpaint(b8, inp, 7, cv2.INPAINT_TELEA); base = np.where(inp[..., None] > 0, b8.astype(np.float32), base)
        scan = (0.92 + 0.08 * np.sin(np.arange(self.Hc, dtype=np.float32) * 1.7))[:, None, None]; base = np.where(inp[..., None] > 0, base * scan, base)
        yy2 = np.arange(self.Hc, dtype=np.float32)[:, None, None]; mh = np.clip((300.0 - yy2) / 22.0, 0, 1)
        self.head = base * mh; self.body = base * (1 - mh); self.neck = (self.NECK[0] + P, self.NECK[1])
        self.q = {"L": 0.0, "R": 0.0}; self.v = {"L": 0.0, "R": 0.0}; self.cur_t = -1e9; self.reset()

    def reset(self):
        q0 = self.target(0.0); self.q = {"L": q0, "R": q0}; self.v = {"L": 0.0, "R": 0.0}; self.cur_t = 0.0

    def target(self, t):                               # 1 = bras ouverts, 0 = au repos (rampes de 0,8 s)
        v = 0.0
        for a, b in self.cfg["present"]: v = max(v, sm((t - a) / 0.8) * (1.0 - sm((t - b) / 0.8)))
        return v

    def advance(self, t):
        if t < self.cur_t - 1e-6: self.reset()
        w, z, dt = 6.0, 0.86, 1.0 / 60.0
        while self.cur_t < t - 1e-9:
            for s in ("L", "R"):
                tg = self.target(self.cur_t - (0.07 if s == "R" else 0.0)); a = w * w * (tg - self.q[s]) - 2 * z * w * self.v[s]
                self.v[s] += a * dt; self.q[s] += self.v[s] * dt
            self.cur_t += dt

    def extras(self, t):
        """gestes en plus (degrés) : balayages de la main gauche (défilement) et geste d'envoi des deux mains."""
        ex = {"L": 0.0, "R": 0.0}
        for s0 in self.cfg["swipes"]:
            ph = (t - s0) / SWIPE_DUR
            if 0 < ph < 1: ex["L"] += 13.0 * math.sin(math.pi * ph) * (1.0 - 0.5 * ph)                  # la main monte et balaie vers le haut
        wr = max([sm((t - a_) / 0.45) * (1.0 - sm((t - b_) / 0.6)) for a_, b_ in self.cfg.get("raise_", [])] + [0.0])        # elle lève les mains à chaque projection qu'elle présente
        ex["L"] -= 36.0 * wr * (1.0 + 0.08 * math.sin(2 * math.pi * 0.7 * t)); ex["R"] -= 32.0 * wr * (1.0 + 0.08 * math.sin(2 * math.pi * 0.7 * t + 1.2))
        sp_ = max([sm((t - a_) / 0.4) * (1.0 - sm((t - b_) / 0.4)) for a_, b_ in self.cfg["speak"]] + [0.0])                      # et elle accompagne ses phrases avec les mains
        ex["L"] += sp_ * (9.0 * math.sin(2 * math.pi * 1.15 * t) - 6.0); ex["R"] += sp_ * (9.0 * math.sin(2 * math.pi * 1.15 * t + 2.1) - 5.0)
        c = self.cfg["creas"]
        if c:
            for i, s in enumerate(("L", "R")):
                ph = (t - (c["send"] - 0.1 + 0.12 * i)) / 0.8
                if 0 < ph < 1: ex[s] += 16.0 * math.sin(math.pi * ph) ** 2
        return ex

    def compose(self, t):
        self.advance(t); P = self.PAD; hands = {}
        listen = max([sm((t - a) / 0.7) * (1 - sm((t - b) / 0.7)) for a, b in self.cfg["listen"]] + [0.0])
        speak = max([sm((t - a) / 0.5) * (1 - sm((t - b) / 0.5)) for a, b in self.cfg["speak"]] + [0.0])
        ah = 0.9 * math.sin(2 * math.pi * 0.37 * t) + 2.5 * listen + speak * (0.6 * math.sin(2 * math.pi * 2.1 * t) + 0.6 * math.sin(2 * math.pi * 0.9 * t + 0.7))
        out = np.maximum(self.body, cv2.warpAffine(self.head, cv2.getRotationMatrix2D(self.neck, ah, 1.0), (self.Wc, self.Hc), flags=cv2.INTER_LINEAR))
        ex = self.extras(t)
        for s in ("L", "R"):
            sway = (1.0 if s == "L" else -1.0) * math.sin(2 * math.pi * 0.42 * t + (0.0 if s == "L" else 1.6)); q = self.q[s]
            ang = ((1.0 - q) * self.REST[s] + sway * (1.0 - clamp(q)) + ex[s] * clamp(q)) if self.rest_band is None else (sway * clamp(q) + ex[s] * clamp(q))
            exx, eyy = self.ELB[s][0] + P, self.ELB[s][1]; M = cv2.getRotationMatrix2D((exx, eyy), ang, 1.0)
            out = np.maximum(out, cv2.warpAffine(self.pieces[s], M, (self.Wc, self.Hc), flags=cv2.INTER_LINEAR))
            hands[s] = M @ np.float32([self.PALM[s][0] + P, self.PALM[s][1], 1.0])
        if self.rest_band is not None:                                                            # fondu entre bras « présentation » (rig) et bras « repos » dessinés
            w = sm(clamp(self.q["L"] * 0.5 + self.q["R"] * 0.5)); out = out * (1.0 - self.band * (1.0 - w)) + self.rest_band * (1.0 - w)
        return out, hands

    def place(self, cx, by): return cx - self.Wc * self.k / 2, by - self.Hc * self.k


# ---------------------------------------------------------------- cartes holographiques (quad perspective local)
def quad(cx, cy, w, h, yaw, f=900.0):
    """coins d'une carte qui tourne autour de son axe vertical (yaw en degrés) -> (4,2) + profondeur moyenne."""
    c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        x = sx * w / 2 * c; z = sx * w / 2 * s_; k = f / (f - z); pts.append((cx + x * k, cy + sy * h / 2 * k))
    return np.float32(pts), math.sin(math.radians(yaw))


def blit(out, tex, q, alpha=1.0, glow=0.5):
    """tex RGBA prémultiplié (h,w,4) warpée dans le quad q, composée sur out (float BGR) avec halo cyan."""
    th, tw = tex.shape[:2]; x0, y0 = int(max(0, q[:, 0].min() - 40)), int(max(0, q[:, 1].min() - 40)); x1, y1 = int(min(W, q[:, 0].max() + 40)), int(min(H, q[:, 1].max() + 40))
    if x1 <= x0 or y1 <= y0 or alpha <= 0: return
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (tw, 0), (tw, th), (0, th)]), (q - np.float32([x0, y0])).astype(np.float32))
    wp = cv2.warpPerspective(tex, M, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR); a = np.clip(wp[..., 3:4], 0, 1) * alpha
    roi = out[y0:y1, x0:x1]; hal = np.clip(cv2.GaussianBlur(a[..., 0], (0, 0), 14) * glow, 0, 1)[..., None] * np.float32([255, 215, 120])
    out[y0:y1, x0:x1] = roi * (1 - a * 0.92) + wp[..., :3] * alpha + hal


def site_flat(site_cap, t_site, w, h):
    """vraie capture du site (ton enregistrement), sans teinte ni trame : coins arrondis, liseré #DFDFDF."""
    sn = int(site_cap.get(cv2.CAP_PROP_FRAME_COUNT)); sf = site_cap.get(cv2.CAP_PROP_FPS) or 30
    site_cap.set(cv2.CAP_PROP_POS_FRAMES, int(clamp(t_site * 1.3, 0, 1e9) * sf) % max(1, sn)); ok, f = site_cap.read()
    h0 = f.shape[0]; return SB.rounded_tex(f[int(h0 * 0.075): int(h0 * 0.86)], w, h, radius=12)


def drop_shadow(out, q, al_):
    """ombre portée douce sous une carte (pas de lueur)."""
    x0, y0 = int(max(0, q[:, 0].min() - 60)), int(max(0, q[:, 1].min() - 40)); x1, y1 = int(min(W, q[:, 0].max() + 80)), int(min(H, q[:, 1].max() + 90))
    if x1 <= x0 or y1 <= y0: return out
    shp = np.zeros((y1 - y0, x1 - x0), np.float32); cv2.fillConvexPoly(shp, np.int32(q + np.float32([10 - x0, 22 - y0])), 1.0)
    out[y0:y1, x0:x1] = out[y0:y1, x0:x1] * (1 - cv2.GaussianBlur(shp, (0, 0), 16)[..., None] * 0.5 * al_); return out


def put_pil(out, p, cx, cy, alpha, s=1.0):
    """colle une image PIL RGBA (non prémultipliée) centrée en (cx, cy) sur out (float BGR)."""
    if alpha <= 0: return out
    if abs(s - 1.0) > 1e-3: p = p.resize((max(2, int(p.width * s)), max(2, int(p.height * s))), Image.LANCZOS)
    a = np.array(p).astype(np.float32); h, w = a.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return out
    s_ = a[ya - y0:yb - y0, xa - x0:xb - x0]; al = s_[..., 3:4] / 255.0 * alpha
    out[ya:yb, xa:xb] = out[ya:yb, xa:xb] * (1 - al) + s_[..., 2::-1] * al; return out


CHECK = None
ORB_S, ORB_K = (720.0, 530.0, 240.0, 80.0), 0.9        # orbite des pubs dans le ciel : centre, rayons (px) ; échelle des cartes


def crea_tex(path, w, h):
    f = cv2.imread(path); f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    yv = np.arange(h, dtype=np.float32)[:, None]; xv = np.arange(w, dtype=np.float32)[None, :]
    feather = np.clip(np.minimum(xv, w - 1 - xv) / 5.0, 0, 1) * np.clip(np.minimum(yv, h - 1 - yv) / 5.0, 0, 1)
    scan = 0.93 + 0.07 * np.sin(yv * 1.9); rgb = f * np.float32([1.0, 0.97, 0.90]) * scan[..., None]
    edge = np.clip(1.0 - np.minimum(np.minimum(xv, w - 1 - xv), np.minimum(yv, h - 1 - yv)) / 2.5, 0, 1)[..., None]
    rgb = rgb * (1 - edge) + np.float32([255, 235, 150]) * edge; a = 0.90 * feather
    return np.dstack([rgb * a[..., None], a])


def photo_tex(path, w, h):
    """photo brute (aucun filtre hologramme) : recadrée au format de la carte, coins arrondis, fin liseré blanc -> RGBA prémultiplié BGR."""
    f = cv2.imread(path); fh, fw = f.shape[:2]; sc = max(w / fw, h / fh); f = cv2.resize(f, (int(fw * sc + 0.5), int(fh * sc + 0.5)), interpolation=cv2.INTER_AREA)
    y0, x0 = (f.shape[0] - h) // 2, (f.shape[1] - w) // 2; f = f[y0:y0 + h, x0:x0 + w].astype(np.float32)
    m = Image.new("L", (w * 3, h * 3), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, w * 3 - 1, h * 3 - 1], 26 * 3, fill=255); a = np.array(m.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
    ring = np.array(Image.new("L", (w * 3, h * 3), 0)); mi = Image.new("L", (w * 3, h * 3), 0); ImageDraw.Draw(mi).rounded_rectangle([4 * 3, 4 * 3, w * 3 - 1 - 4 * 3, h * 3 - 1 - 4 * 3], 22 * 3, fill=255)
    inner = np.array(mi.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0; edge = np.clip(a - inner, 0, 1)[..., None]
    rgb = f * (1 - edge) + np.float32([255, 255, 255]) * edge
    return np.dstack([rgb * a[..., None], a])


def icons(size=170):
    """icônes holographiques simplifiées : Instagram, Facebook, TikTok (RGBA premultiplié BGR)."""
    res = []; u = 3; sz = size * u
    for kind in ("ig", "fb", "tt"):
        im = Image.new("RGBA", (sz, sz), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        if kind == "ig":
            for y in range(sz):
                t = y / sz; c = (int(lerp(110, 250, t)), int(lerp(60, 190, t)), int(lerp(220, 60, t)), 255); d.line([(0, y), (sz, y)], fill=c)
            mask = Image.new("L", (sz, sz), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, sz - 1, sz - 1], sz * 0.26, fill=255); im.putalpha(mask); d = ImageDraw.Draw(im)
            d.rounded_rectangle([sz * .22, sz * .22, sz * .78, sz * .78], sz * .16, outline=(255, 255, 255, 255), width=int(sz * .055)); d.ellipse([sz * .36, sz * .36, sz * .64, sz * .64], outline=(255, 255, 255, 255), width=int(sz * .055)); d.ellipse([sz * .64, sz * .27, sz * .72, sz * .35], fill=(255, 255, 255, 255))
        elif kind == "fb":
            d.ellipse([0, 0, sz - 1, sz - 1], fill=(24, 119, 242, 255)); d.text((sz * .56, sz * .56), "f", font=F(sz * .86, "Bold"), fill=(255, 255, 255, 255), anchor="mm")
        else:
            d.rounded_rectangle([0, 0, sz - 1, sz - 1], sz * 0.26, fill=(12, 12, 16, 255))
            for dx, col in ((-sz * .03, (37, 244, 238, 255)), (sz * .03, (254, 44, 85, 255)), (0, (255, 255, 255, 255))):
                x = sz * .5 + dx; w_ = int(sz * .075); d.line([(x + sz * .02, sz * .24), (x + sz * .02, sz * .66)], fill=col, width=w_); d.ellipse([x - sz * .2, sz * .56, x + sz * .04, sz * .8], fill=col)
                d.line([(x + sz * .02, sz * .24), (x + sz * .2, sz * .36)], fill=col, width=w_)
        im = im.resize((size, size), Image.LANCZOS); a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255.0
        res.append(np.dstack([a[..., :3][..., ::-1] * al, al[..., 0]]))
    return res


def crea_state(c, t, i):
    """position/échelle/angle de la créative i : naît dans une main, orbite en tournant, puis part vers son réseau. -> dict ou None"""
    tb = c["t0"] + i * c["gap"]; ts = c["send"] + i * c["sgap"]
    if t < tb: return None
    return dict(tb=tb, ts=ts, u=clamp((t - tb) / c["grow"]), v=clamp((t - ts) / c["fly"]))


_PV = None; _PB = None; _TC = None


def build_one(frame, t, anchor, rig, site_cap, cards, icn, cfg):
    base = frame.astype(np.float32); ax, ay = anchor
    soft = cv2.GaussianBlur(base, (0, 0), 1.6); base = np.clip(base + 0.55 * (base - soft), 0, 255)                       # netteté (la source est upscalée)
    lum0 = base.mean(axis=2, keepdims=True) / 255.0; base = np.clip((base - 128.0) * 1.07 + 128.0 + 4.0 * (1.0 - lum0), 0, 255)   # contraste léger, noirs un peu relevés
    out = base
    if cfg["appear"] is None: ap, u = 1.0, 1.0
    else: ap = sm((t - cfg["appear"] + 0.5) / 0.8); u = clamp((t - cfg["appear"]) / 1.3)
    canvas, hands = rig.compose(t)
    cx = ax - 60 + 0.8 * math.sin(2 * math.pi * 0.31 * t + 1.0); by = ay + 10 + 1.2 * math.sin(2 * math.pi * 0.55 * t); x0, y0 = rig.place(cx, by); k = rig.k
    spr = cv2.resize(canvas, (int(rig.Wc * k), int(rig.Hc * k)), interpolation=cv2.INTER_AREA); gh, gw = spr.shape[:2]; X0, Y0 = int(x0), int(y0)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    pj = cfg["appear"] is not None; ta = cfg["appear"] if pj else 0.0                                              # projection : elle sort de l'écran du téléphone
    gk = sm((t - (ta - 0.5)) / 0.9) if pj else 1.0                                                                  # le faisceau monte depuis l'écran
    fl = math.exp(-((t - (ta - 0.25)) / 0.30) ** 2) if pj else 0.0; fb = math.exp(-((t - (ta + 0.3)) / 0.7) ** 2) if pj else 0.0
    glow = np.exp(-(((xx - ax) / 170) ** 2 + ((yy - ay) / 70) ** 2)) * ap * (1.0 + 2.2 * fl)
    top = lerp(ay - 40, by - gh * 0.55, gk); wt = lerp(30.0, 110.0, gk)
    cone = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(cone, np.int32([(ax - 60, ay - 10), (ax + 60, ay - 10), (cx + wt, top), (cx - wt, top)]), 255)
    cone = cv2.GaussianBlur(cone.astype(np.float32) / 255.0, (0, 0), 22 if not pj else 16) * ap * 0.55 * (1.0 + 1.1 * fb)
    out = out + glow[..., None] * np.float32([255, 215, 110]) * 0.70 + cone[..., None] * np.float32([255, 200, 90]) * 0.40
    if pj:
        pr = clamp((t - (ta - 0.3)) / 0.9)
        if 0 < pr < 1:
            ring = np.exp(-((np.hypot(xx - ax, (yy - ay) / 0.28) - 30.0 - 260.0 * sm(pr)) / 9.0) ** 2) * (1.0 - pr)                 # onde lumineuse sur l'écran
            out = out + ring[..., None] * np.float32([255, 225, 120]) * 0.9
        fo_ = (1.0 - sm((t - (ta + 1.1)) / 1.0)) * sm((t - (ta - 0.4)) / 0.3)
        if fo_ > 0:                                                                                              # particules de lumière qui montent dans le faisceau
            P_ = np.zeros((H, W), np.float32); rr = np.random.default_rng(5)
            for i_ in range(80):
                ph_ = (t * 0.75 + rr.random()) % 1.0; sx_ = rr.uniform(-1, 1); rad_ = int(rr.integers(1, 4))
                xp, yp = cx + sx_ * (25.0 + 110.0 * ph_) * gk, (ay - 10) - ph_ * (gh * 0.85) * gk
                cv2.circle(P_, (int(xp), int(yp)), rad_, float((1.0 - ph_) ** 0.7), -1, cv2.LINE_AA)
            out = out + (P_ + 1.6 * cv2.GaussianBlur(P_, (0, 0), 4))[..., None] * np.float32([255, 235, 140]) * fo_ * 0.9
    pal = {s: (X0 + hands[s][0] * k, Y0 + hands[s][1] * k) for s in hands}
    LAST.clear(); LAST.update(pal=pal, gm=None, cx=cx, by=by)
    gr = rig.h0 * rig.k / 820.0; szk = min(1.0, max(0.8, gr * 1.25))               # échelle de la fille ; les cartes la suivent (positions relatives à ses pieds)
    hcx, hcy = X0 + (rig.PAD + 330.0) * k, Y0 - 140.0 * gr; ICONS = [(hcx + dx * gr, hcy + dy * gr) for dx, dy in ICON_OFF]; isz = ICON_SZ * max(gr, 0.85)      # logos juste au-dessus de sa tête
    orb = (cx - 217.0 * gr, by - 655.0 * gr, ORBIT[2] * gr, ORBIT[3] * gr); site_fin = SITE_C if (SOBRE and SITE_C) else (cx - 207.0 * gr, by - 805.0 * gr)
    card_c = CARD_C if CARD_C else (cx - 330.0 * gr, by - 745.0 * gr)
    if pj and 0 < u < 1:                                                                                        # elle se déploie depuis l'écran : écrasée au départ, elle s'étire vers le haut
        e_ = sm(u); sy_ = 0.03 + 0.97 * e_ ** 0.85; sx_ = 0.30 + 0.70 * sm(u ** 0.8)
        spr = cv2.warpAffine(spr, np.float32([[sx_, 0, (1 - sx_) * gw / 2], [0, sy_, (1 - sy_) * gh]]), (gw, gh), flags=cv2.INTER_LINEAR)
    if u > 0:
        sp = spr.copy(); yv = np.linspace(0, 1, gh, dtype=np.float32)
        if pj and u < 1: front = (1.0 - sy_) - 0.02                                                                # la ligne de scan suit le haut de la silhouette qui s'étire
        else: front = 1.0 - u ** 0.8
        vis = np.clip((yv - front) / 0.05, 0, 1); bar = np.exp(-((yv - front) / 0.010) ** 2) * (1.0 if u < 1 else 0.0)
        msk = np.clip(cv2.GaussianBlur((spr.max(axis=2) > 12).astype(np.float32), (0, 0), 3) * 1.5, 0, 1)[..., None]   # la ligne ne s'allume que sur la silhouette
        sp = sp * vis[:, None, None] + bar[:, None, None] * msk * np.float32([255, 240, 160])
        r = np.random.default_rng(int(t * 30) + 11); flick = 1.0 - (0.35 * (1 - u) * float(r.random() > 0.5)) - 0.015 * math.sin(t * 41)
        if u < 0.9 and r.random() < 0.3:
            for _ in range(2): gy_ = int(r.uniform(0, gh - 50)); gh_ = int(r.uniform(8, 36)); sp[gy_:gy_ + gh_] = np.roll(sp[gy_:gy_ + gh_], int(r.choice([-1, 1]) * r.uniform(6, 18)), axis=1)
        sk = any(a <= t <= b for a, b in cfg["speak"]); G = np.zeros((H, W, 3), np.float32)
        xa, ya, xb, yb = max(0, X0), max(0, Y0), min(W, X0 + gw), min(H, Y0 + gh)
        G[ya:yb, xa:xb] = sp[ya - Y0: yb - Y0, xa - X0: xb - X0] * flick * (1.0 + (0.10 * (0.5 + 0.5 * math.sin(t * 9.0)) if sk else 0.0))
        veil = np.clip(cv2.GaussianBlur(np.clip(G.max(axis=2) / 255.0 - 0.05, 0, 1), (0, 0), 25) * 0.9, 0, 0.5); out = out * (1 - veil[..., None])
        gm = np.clip(G.max(axis=2) / 255.0, 0, 1); LAST["gm"] = np.clip(cv2.GaussianBlur(gm, (0, 0), 2) * 2.5, 0, 1)
        sp1 = cv2.GaussianBlur(gm, (0, 0), 34); lum = np.clip(base.mean(axis=2, keepdims=True) / 255.0, 0, 1)
        spill = np.clip(sp1 * 2.4, 0, 1)[..., None] * (0.35 + 0.65 * lum) * 0.55 * u * ap                        # la lumière de l'hologramme éclaire sa main, le téléphone, la table
        out = out + spill * np.float32([255, 205, 80]) * 0.55
        bl = (cv2.GaussianBlur(G, (0, 0), 7) * 0.40 + cv2.GaussianBlur(G, (0, 0), 24) * 0.30)                    # bloom
        out = out + bl
        out = 255.0 - (255.0 - np.clip(out, 0, 255)) * (255.0 - np.clip(G * 1.15, 0, 255)) / 255.0
    # --- le site Shopify : naît dans la paume gauche, grossit de façon exponentielle, puis défile sous ses balayages
    st0, sdur, send = cfg["site"]; us = clamp((t - st0) / sdur); fo = clamp((send - t) / 0.7)
    if us > 0 and fo > 0:
        s0 = 0.03; scl = s0 ** (1.0 - us); e = (scl - s0) / (1.0 - s0); hx, hy = pal["L"]; fx, fy = site_fin
        cxs = lerp(hx, fx, e); cys = lerp(hy, fy, e) - 70 * math.sin(math.pi * e); yaw = -24.0 * sm(us * 1.4)
        if send - t < 0.7: cxs, cys = lerp(hx, cxs, fo), lerp(hy, cys, fo); scl *= (0.2 + 0.8 * fo)                               # il se range dans sa main
        if cfg.get("scroll"):                                                                                       # défilement continu et fluide de ta capture (pas de saut)
            k0, k1, rec = cfg["scroll"]                                                       # temps du centre de l'image : pas de double image du texte pendant le défilement
            x_ = clamp(((_TC if _TC is not None else t) - k0) / (k1 - k0)); tt = rec * (0.35 * sm(x_) + 0.65 * x_)
        else: tt = sum(SWIPE_ADV * sm((t - s0_) / SWIPE_DUR) for s0_ in cfg["swipes"]) if cfg["swipes"] else (0.0 if cfg["appear"] is not None else SWIPE_ADV * len(SCN[2]["swipes"]))
        if SOBRE:
            tex = site_flat(site_cap, tt / 1.3, 300 * 2, 510 * 2); q, _ = quad(cxs, cys, 300 * szk * scl * SITE_K, 510 * szk * scl * SITE_K, 0.0)
            if BEAM and us > 0.2: out = divine_beam(out, list(pal.values()), q, beam_alpha(t, st0 + 0.3, sm((us - 0.2) * 3.0) * fo), t)
            out = drop_shadow(out, q, sm(us * 3.0) * fo); blit(out, tex, q, alpha=sm(us * 3.0) * fo, glow=0.0)
        else:
            tex = site_card(site_cap, tt / 1.3, 300, 510); q, _ = quad(cxs, cys, 300 * szk * scl, 510 * szk * scl, yaw + 24.0 * (1 - sm(us)))
            blit(out, tex, q, alpha=sm(us * 3.0) * fo, glow=0.35)
        if not SOBRE:
            trail = np.zeros((H, W, 3), np.uint8); cv2.line(trail, (int(hx), int(hy)), (int(cxs), int(cys)), (255, 225, 120), 3, cv2.LINE_AA); cv2.circle(trail, (int(hx), int(hy)), int(10 + 16 * (1 - us)), (255, 245, 200), -1, cv2.LINE_AA)
            out = out + (cv2.GaussianBlur(trail.astype(np.float32), (0, 0), 6) * 0.9 + trail.astype(np.float32) * 0.5) * (1 - us) * fo
        if not SOBRE and cfg["swipes"] and any(s_ < t < s_ + SWIPE_DUR for s_ in cfg["swipes"]):                                                    # petit éclat là où ses doigts balaient
            hx2, hy2 = pal["L"]; ph = max((t - s_) / SWIPE_DUR for s_ in cfg["swipes"] if s_ < t < s_ + SWIPE_DUR)
            out = out + np.exp(-(((xx - hx2) / 40) ** 2 + ((yy - (hy2 - 60 * ph)) / 40) ** 2))[..., None] * np.float32([255, 230, 150]) * 0.5
    # --- photo brute de la semelle : apparaît quand elle en parle (carte « verre » 3D, ombre, lueur bleue)
    ph = cfg.get("photo_s") if SOBRE else cfg.get("photo")
    if SOBRE and ph and cards is not None and len(cards) > 3:
        up = clamp((t - ph[0]) / 0.60); fp = clamp((ph[1] - t) / 0.35)                              # la photo des semelles naît plus lentement : on la voit apparaître
        if up > 0 and fp > 0:
            px, py = card_c; scp = lerp(0.94, 1.0, sm(up)) * CARD_K; qp, _ = quad(px, py, PW * szk * scp, PH * szk * scp, 0.0)
            if BEAM: out = divine_beam(out, list(pal.values()), qp, beam_alpha(t, ph[0], up * fp), t)
            out = drop_shadow(out, qp, up * fp); blit(out, cards[3], qp, alpha=up * fp, glow=0.0)
    elif ph and cards is not None and len(cards) > 3:
        up = clamp((t - ph[0]) / 0.35); fp = clamp((ph[1] - t) / 0.35)                              # même apparition que les panneaux : fondu + léger grossissement
        if up > 0 and fp > 0:
            px = cx - 330.0 * gr; py = by - 745.0 * gr + 2.0 * math.sin(2 * math.pi * 0.6 * t)
            scp = lerp(0.92, 1.0, sm(up)) * (0.96 + 0.04 * fp); qp, _ = quad(px, py, PW * szk * scp, PH * szk * scp, 1.5 * math.sin(t * 1.1))                # face au spectateur
            al_ = up * fp * (0.93 + 0.07 * math.sin(t * 37)); mq = np.zeros((H, W), np.float32); cv2.fillConvexPoly(mq, np.int32(qp), 1.0)
            shp = np.zeros((H, W), np.float32); cv2.fillConvexPoly(shp, np.int32(qp + np.float32([12, 26])), 1.0)
            shp = cv2.GaussianBlur(shp, (0, 0), 18) * 0.62 * al_; out = out * (1 - shp[..., None])
            out = out + cv2.GaussianBlur(mq, (0, 0), 16)[..., None] * np.float32([255, 190, 70]) * 0.42 * al_             # lueur bleue autour de la carte
            blit(out, cards[3], qp, alpha=al_, glow=0.08)
    # --- créatives : naissent dans ses mains, orbitent en tournant, puis partent vers les réseaux
    c = cfg.get("creas_s") if SOBRE else cfg["creas"]
    if c and SOBRE:                                                                      # les 3 pubs naissent dans ses mains, tournent en flottant dans le ciel, puis partent vers les logos
        global CHECK
        if CHECK is None: CHECK = SB.check_tex(48)
        ta = t + cfg.get("t_off", 0.0)                                                   # temps absolu (le plan D continue le plan A)
        ox, oy, rx, ry = ORB_S; ICO = [(hcx + ICON_SHIFT + dx * gr * 1.6, hcy + dy * gr * 1.2 - 30 * gr) for dx, dy in ICON_OFF]; isz2 = isz * 1.5
        sa = clamp((ta - (c["send"] - 0.3)) / 0.3) * clamp((c["end"] - ta) / 0.5); items = []
        for i in range(3):
            b0 = c["t0"] + i * c["show"]; u = clamp((ta - b0) / c["grow"])
            if u <= 0 or ta > c["end"]: continue
            eg = sm(u); th = 2 * math.pi * (ta - c["t0"]) / c["period"] + i * 2 * math.pi / 3 + 0.6; dep = math.cos(th)
            tx = ox + rx * math.sin(th); ty = oy + ry * dep + 14 * math.sin(2 * math.pi * 0.55 * ta + 1.7 * i)               # flottement
            sc = (0.90 + 0.14 * dep) * ORB_K; yaw = 46.0 * math.sin(th + 0.9) + 9.0 * math.sin(ta * 1.7 + i)
            hx, hy = pal["L" if i != 1 else "R"]
            px, py = lerp(hx, tx, eg), lerp(hy, ty, eg) - 90 * gr * math.sin(math.pi * eg)                                    # arc depuis la paume
            sc *= 0.06 + 0.94 * eg; yaw *= eg; al = clamp(u * 4.0); ts = c["send"] + i * c["sgap"]; v = clamp((ta - ts) / c["fly"])
            if v > 0:                                                                                                          # envoi vers le logo
                gx, gy = ICO[i]; ev = sm(v); px = lerp(px, gx, ev); py = lerp(py, gy, ev) - 70 * gr * math.sin(math.pi * ev)
                sc = lerp(sc, isz2 / (PW * szk), ev); yaw = lerp(yaw, 0.0, ev); al *= 1.0 - clamp((v - 0.85) / 0.15)
            items.append((dep if v <= 0 else 2.0, i, px, py, sc, yaw, al, u, hx, hy))
        for dep, i, px, py, sc, yaw, al, u, hx, hy in sorted(items):
            q, _ = quad(px, py, PW * szk * sc, PH * szk * sc, yaw)
            if BEAM and u < 1.0: out = divine_beam(out, list(pal.values()), q, beam_alpha(ta, c["t0"] + i * c["show"], al * (1.0 - 0.6 * sm(clamp((u - 0.5) / 0.5)))), ta)   # projection blanche pendant la naissance
            out = drop_shadow(out, q, al * 0.8); blit(out, cards[i], q, alpha=al, glow=0.0)
            if u < 1.0: out = out + np.exp(-(((xx - hx) / 50) ** 2 + ((yy - hy) / 50) ** 2))[..., None] * np.float32([255, 245, 190]) * (1 - u) * 0.9      # éclat dans la paume
        if sa > 0:
            for i in range(3):
                gx, gy = ICO[i]; q, _ = quad(gx, gy, isz2, isz2, 0.0); blit(out, icn[i], q, alpha=sa, glow=0.0)
                ts = c["send"] + i * c["sgap"]
                if ta > ts + c["fly"]:
                    q, _ = quad(gx + isz2 * 0.40, gy + isz2 * 0.40, isz2 * 0.46, isz2 * 0.46, 0.0); blit(out, CHECK, q, alpha=sa * sm((ta - ts - c["fly"]) / 0.2), glow=0.0)
    elif c:
        order = []; st = []
        for i in range(3):
            s_ = crea_state(c, t, i)
            if s_: st.append((i, s_))
        for i, s_ in st:
            th = 2 * math.pi * (t - c["t0"]) / 4.2 + i * 2 * math.pi / 3; ox, oy, rx, ry = orb
            tx, ty = ox + rx * math.sin(th), oy - ry * math.cos(th) - 40 * math.sin(2 * math.pi * 0.7 * t + i)
            depth = math.cos(th); sc = 0.88 + 0.16 * depth; yaw = 62.0 * math.sin(th * 0.9 + 0.6) + 14.0 * math.sin(t * 1.7 + i)
            hx, hy = pal["L" if i != 1 else "R"]; e0 = s_["u"]; sg = 0.04 ** (1.0 - e0); eg = (sg - 0.04) / 0.96
            px, py = lerp(hx, tx, eg), lerp(hy, ty, eg) - 50 * math.sin(math.pi * eg); sc *= sg
            if s_["v"] > 0:                                                              # envoi vers l'icône
                v = s_["v"]; ev = sm(v); gx, gy = ICONS[i]; px = lerp(px, gx, ev); py = lerp(py, gy, ev) - 70 * gr * math.sin(math.pi * ev); sc = lerp(sc, isz / (CW * szk), ev) * (1.0 - 0.7 * clamp((v - 0.8) / 0.2))
                yaw = lerp(yaw, 0.0, ev)
            order.append((depth if s_["v"] <= 0 else 2.0, i, px, py, sc, yaw, s_))
        for _, i, px, py, sc, yaw, s_ in sorted(order):
            q, _ = quad(px, py, CW * szk * sc, CH * szk * sc, yaw); blit(out, cards[i], q, alpha=sm(s_["u"] * 3.0) * (1.0 - clamp((s_["v"] - 0.85) / 0.15)), glow=0.55)
            if 0 < s_["u"] < 1:                                                          # halo à la naissance dans la paume
                hx, hy = pal["L" if i != 1 else "R"]; out = out + np.exp(-(((xx - hx) / 45) ** 2 + ((yy - hy) / 45) ** 2))[..., None] * np.float32([255, 240, 170]) * (1 - s_["u"]) * 0.9
        for i in range(3):                                                               # icônes des réseaux : apparaissent quand la carte s'envole
            s_ = crea_state(c, t, i)
            if not s_ or t < s_["ts"] - 0.4: continue
            gx, gy = ICONS[i]; a_in = sm((t - (s_["ts"] - 0.4)) / 0.4) * (1.0 - clamp((t - c["end"] + 1.2) / 0.8)); arr = clamp((t - (s_["ts"] + c["fly"] * 0.85)) / 0.5)
            pul = 1.0 + 0.25 * math.sin(math.pi * clamp(arr * 1.2)) * (1 - arr) * 2
            icq, _ = quad(gx, gy, isz * pul, isz * pul, 0.0); blit(out, icn[i], icq, alpha=a_in, glow=0.22 + 0.25 * arr)
            if arr > 0:
                rad = 30 + 110 * arr; ring = np.zeros((H, W, 3), np.uint8); cv2.circle(ring, (int(gx), int(gy)), int(rad), (255, 235, 150), 3, cv2.LINE_AA)
                out = out + cv2.GaussianBlur(ring.astype(np.float32), (0, 0), 3) * (1 - arr) * 1.2 * a_in
                if t > s_["ts"] + c["fly"] + 0.3:
                    ck = np.zeros((H, W, 3), np.uint8); p0 = (int(gx + 42), int(gy + 40)); cv2.circle(ck, p0, 17, (90, 210, 70), -1, cv2.LINE_AA); cv2.polylines(ck, [np.int32([(p0[0] - 8, p0[1]), (p0[0] - 2, p0[1] + 7), (p0[0] + 9, p0[1] - 7)])], False, (255, 255, 255), 3, cv2.LINE_AA)
                    kk = sm((t - s_["ts"] - c["fly"] - 0.3) / 0.25) * a_in; out = np.where(ck.max(axis=2, keepdims=True) > 0, out * (1 - kk) + ck.astype(np.float32) * kk, out)
    # --- panneaux de requêtes
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); PS = 1.32
    def put(p, x, y, t0, dur=99.0):
        a = clamp((t - t0) / 0.35) * clamp((t0 + dur - t) / 0.35)
        if a <= 0: return
        s_ = lerp(0.92, 1.0, sm((t - t0) / 0.35)); img = p.resize((int(p.width / S * s_ * PS), int(p.height / S * s_ * PS)), Image.LANCZOS); r_, g_, b_, a_ = img.split()
        a_ = a_.point(lambda q_: int(q_ * a * (0.93 + 0.07 * math.sin(t * 37)))); lay.alpha_composite(Image.merge("RGBA", (r_, g_, b_, a_)), (int(x - p.margin * PS * s_), int(y - p.margin * PS * s_)))
    if SOBRE:
        ps = cfg.get("panel_s")
        if ps:
            a_ = clamp((t - ps[0]) / 0.35) * clamp((ps[1] - t) / 0.35)
            if a_ > 0:
                global _PV, _PB
                if _PV is None: _PV = SB.flat_panel(330, 170, "Produit viral", [("Produit", "Semelles Cloud 4D"), ("Marge estimée", "62 %"), ("Tendance", "+180 %")], scale=1.25)
                if _PB is None: _PB = SB.flat_panel(330, 202, "Boutique en ligne", [("Boutique", "Cocoon & Cie"), ("Produit", "Semelles Cloud 4D"), ("Prix", "14,90 €"), ("Domaine", "cocooncie.shop")], scale=1.25)
                PNL = _PB if cfg.get("panel_kind") == "boutique" else _PV                                   # 1re demande : la boutique ; 2e demande : le site (capture qui défile)
                s_ = lerp(0.95, 1.0, sm((t - ps[0]) / 0.35)) * PANEL_K; px, py = card_c
                if BEAM:
                    hw, hh = (PNL.width / 2 - PNL.margin) * s_, (PNL.height / 2 - PNL.margin) * s_
                    out = divine_beam(out, list(pal.values()), np.float32([(px - hw, py - hh), (px + hw, py - hh), (px + hw, py + hh), (px - hw, py + hh)]), beam_alpha(t, ps[0], a_), t)
                out = put_pil(out, PNL, px, py, a_, s_)
        return np.clip(out, 0, 255).astype(np.uint8)
    stt = None
    for ts_, txt in cfg["status"]:
        if t >= ts_: stt = txt
    if stt and (cfg["appear"] is None or t > cfg["appear"] + 1.5): put(panel(270, 74, "CLAUDE  ·  EN LIGNE", [("Statut", stt, 0.0)], 99), 700, 300, -9.0 if cfg["appear"] is None else 5.5, 999)
    if cfg["appear"] is not None:
        put(panel(330, 170, "PRODUIT VIRAL", [("Produit", "Semelles Cloud 4D", 0.2), ("Marge estimée", "62 %", 0.8), ("Tendance", "+180 %", 1.4)], t - 15.0), 560, 460, 15.0, 6.2)
        put(panel(330, 126, "AUDIENCE", [("Public", "18 – 45 ans", 0.2), ("Livraison", "Offerte", 0.8)], t - 21.4), 560, 460, 21.4, 4.0)
    L = np.array(lay).astype(np.float32); la = L[..., 3:4] / 255.0; out = out * (1 - la) + L[..., :3][..., ::-1] * la
    return np.clip(out, 0, 255).astype(np.uint8)


def build(frame, t, anchor, rig, site_cap, cards, icn, cfg, blur=True):
    if not blur: return build_one(frame, t, anchor, rig, site_cap, cards, icn, cfg)
    global _TC
    _TC = t; d = 1.0 / 90.0; acc = None
    for dt in (-d, 0.0, d):
        o = build_one(frame, t + dt, anchor, rig, site_cap, cards, icn, cfg).astype(np.float32); acc = o if acc is None else acc + o
    return np.clip(acc / 3.0, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scene", type=int, required=True); ap.add_argument("--clip", required=True); ap.add_argument("--sprite", required=True); ap.add_argument("--phone", required=True)
    ap.add_argument("--site", required=True); ap.add_argument("--creas", nargs=3, required=True); ap.add_argument("--t", type=float, nargs="+", default=[1.5, 22.0, 34.0]); ap.add_argument("--out", required=True)
    ap.add_argument("--video", action="store_true"); ap.add_argument("--range", default="0,300"); ap.add_argument("--height", type=int, default=600); ap.add_argument("--cols", type=int, default=0); ap.add_argument("--noblur", action="store_true"); ap.add_argument("--photo", default=None); ap.add_argument("--rest", default=None); ap.add_argument("--crop", default=None); ap.add_argument("--smooth", type=float, default=6.0); ap.add_argument("--gen", default=None, help="video IA : remplace le fond entre t_debut et t_fin"); ap.add_argument("--gen_t", type=float, nargs=3, default=[4.0, 7.2, 0.2], help="t_debut t_fin fondu"); ap.add_argument("--freeze", type=float, nargs=4, default=None, help="t_source t_debut t_fin fondu : fige l image source entre t_debut et t_fin (regard fixé)"); ap.add_argument("--sobre", action="store_true")
    a = ap.parse_args(); cfg = SCN[a.scene]; rig = Rig(a.sprite, a.height, cfg, rest=a.rest); P = np.load(a.phone); n = len(P)
    global SOBRE; SOBRE = a.sobre
    if SOBRE:
        cards = [SB.rounded_tex(cv2.imread(p), PW * 2, PH * 2) for p in a.creas] + ([SB.rounded_tex(cv2.imread(a.photo), PW * 2, PH * 2, radius=16)] if a.photo else [])
        icn = [SB.logo_tex(nm, int(ICON_SZ * 2)) for nm in ("ig", "fb", "tt_app")]
    else:
        cards = [crea_tex(p, CW * 2, CH * 2) for p in a.creas] + ([photo_tex(a.photo, PW * 2, PH * 2)] if a.photo else []); icn = icons()
    xs = gaussian_filter1d(median_filter(P[:, 1], 5, mode="nearest"), a.smooth) * 1.5; ys = gaussian_filter1d(median_filter(P[:, 2], 5, mode="nearest"), a.smooth) * 1.5
    cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30; site = cv2.VideoCapture(a.site)
    def frame_at(i): cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read(); return cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
    fz = None
    if a.freeze: fi = int(round(a.freeze[0] * fps)); fz = (frame_at(fi).astype(np.float32), (xs[min(fi, n - 1)], ys[min(fi, n - 1)]))
    gv = None
    if a.gen:
        gc = cv2.VideoCapture(a.gen); gfr = []
        while True:
            ok, f = gc.read()
            if not ok: break
            gfr.append(cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC))
        gi = int(round(a.gen_t[0] * fps)); gv = (gfr, (xs[min(gi, n - 1)], ys[min(gi, n - 1)]))
    def base_gen(i):
        if gv is not None:
            f, an = frame_at(i), (xs[min(i, n - 1)], ys[min(i, n - 1)]); t_ = i / fps; t0_, t1_, fd = a.gen_t
            if t0_ <= t_ <= t1_:
                k_ = (t_ - t0_) / (t1_ - t0_) * (len(gv[0]) - 1); k0 = int(k_); k1 = min(len(gv[0]) - 1, k0 + 1); g = (gv[0][k0].astype(np.float32) * (1 - (k_ - k0)) + gv[0][k1].astype(np.float32) * (k_ - k0))
                w = sm((t_ - t0_) / max(fd, 1e-3)) * (1.0 - sm((t_ - (t1_ - fd)) / max(fd, 1e-3)))
                return (f.astype(np.float32) * (1 - w) + g * w).astype(np.uint8), (lerp(an[0], gv[1][0], w), lerp(an[1], gv[1][1], w))
            return f, an
    def base_at(i):
        """image de fond + ancre du téléphone ; entre t_debut et t_fin on fige l'image source (fondu à l'entrée) pour que son regard reste sur elle."""
        if gv is not None: return base_gen(i)
        f, an = frame_at(i), (xs[min(i, n - 1)], ys[min(i, n - 1)])
        if fz is None: return f, an
        t_ = i / fps; t0_, t1_, fd = a.freeze[1], a.freeze[2], a.freeze[3]
        if t_ < t0_ or t_ > t1_: return f, an
        w = sm((t_ - t0_) / max(fd, 1e-3)) * (1.0 - sm((t_ - (t1_ - fd)) / max(fd, 1e-3))); return (f.astype(np.float32) * (1 - w) + fz[0] * w).astype(np.uint8), (lerp(an[0], fz[1][0], w), lerp(an[1], fz[1][1], w))
    if a.video:
        os.makedirs(a.out, exist_ok=True); f0, f1 = [int(v) for v in a.range.split(",")]
        for i in range(max(0, f0 - 120), f0): rig.advance(i / fps)
        for i in range(f0, f1): fr_, an_ = base_at(i); cv2.imwrite(os.path.join(a.out, f"k_{i:04d}.jpg"), build(fr_, i / fps, an_, rig, site, cards, icn, cfg), [cv2.IMWRITE_JPEG_QUALITY, 97])
        print("done"); return
    tiles = []; tw, th = (540, 960) if not a.cols else (360, 640)
    for t in a.t:
        i = min(n - 1, int(t * fps)); fr_, an_ = base_at(i); im_ = build(fr_, t, an_, rig, site, cards, icn, cfg, blur=not a.noblur); cx0, cy0, cx1, cy1 = [int(v) for v in a.crop.split(',')] if a.crop else (0, 0, W, H); im_ = cv2.resize(im_[cy0:cy1, cx0:cx1], (tw, th)); cv2.putText(im_, f"{t:.1f} s", (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA); tiles.append(im_)
    cols = a.cols or len(tiles); rows = [np.concatenate(tiles[r:r + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[r:r + cols])), axis=1) for r in range(0, len(tiles), cols)]
    cv2.imwrite(a.out, np.concatenate(rows, axis=0), [cv2.IMWRITE_JPEG_QUALITY, 92]); print("ok", a.out)


if __name__ == "__main__": main()
