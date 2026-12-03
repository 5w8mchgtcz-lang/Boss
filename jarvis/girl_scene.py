#!/usr/bin/env python3
"""Hologramme de petite fille (Claude) projeté depuis le téléphone posé sur la table du restaurant.
- squelette 2D : les avant-bras sont découpés et pivotent autour des coudes (articulations de poupée), mouvement fluide par ressort amorti ;
- le site Shopify (ton enregistrement) SORT DE SA MAIN : il naît dans la paume et grossit de façon exponentielle jusqu'à sa place ;
- apparition en projection (balayage bas -> haut), suivi du téléphone (écran bleu), requêtes affichées au-dessus d'elle.
Images fixes : python girl_scene.py --clip clip1.mov --sprite girl_A_verre.jpg --phone phone_raw.npy --site site_small.mp4 --t 24 26 27.5 29 --out planche.jpg
Vidéo (images k_XXXX.jpg) : ajouter --video --range 735,945
"""
import argparse, math, os, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter1d, median_filter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sketch_scene import card_geom

W, H = 1080, 1920
FD = "/usr/share/fonts/opentype/inter/Inter-"
def F(sz, w="Medium"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))
clamp = lambda x, a=0.0, b=1.0: min(b, max(a, x)); lerp = lambda a, b, t: a + (b - a) * t
sm = lambda x: clamp(x) * clamp(x) * (3 - 2 * clamp(x))
S = 2
T_APPEAR = 4.0
# --- événements du plan 1 (secondes) : l'avant-bras s'ouvre pour « présenter », le site naît dans la paume
PRESENT = [(25.4, 34.6)]                  # intervalles où elle ouvre les bras
SITE_T0, SITE_DUR = 27.2, 1.5             # naissance du site dans sa main, durée de croissance
SITE_END = 34.6
YAW_GIRL = 30.0                           # elle se tourne vers Lucas (à gauche de l'image) : son côté droit se rapproche
LISTEN = [(7.0, 14.0)]                    # elle écoute (tête légèrement penchée vers Lucas)
SPEAK = [(14.0, 24.0), (26.0, 33.0)]      # elle répond (petits hochements)


class Rig:
    """petite fille articulée : base (sans avant-bras) + 2 avant-bras qui pivotent autour des coudes."""
    ELB = {"L": (125.0, 520.0), "R": (390.0, 520.0)}          # coudes (repère du sprite recadré)
    PALM = {"L": (66.0, 708.0), "R": (455.0, 706.0)}          # centre des paumes au repos
    TIP = {"L": (62.0, 745.0), "R": (462.0, 745.0)}           # bout des doigts au repos
    GOAL = {"L": (-0.66, -0.75), "R": (0.66, -0.75)}          # direction de l'avant-bras ouvert (vers l'extérieur et le haut)
    PAD = 330

    def __init__(self, path, height):
        im = cv2.imread(path); mx = im.max(axis=2); ys, xs = np.where(mx > 35); x0, x1, y0, y1 = xs.min() - 20, xs.max() + 20, ys.min() - 10, ys.max() + 10
        crop = im[max(0, y0): y1, max(0, x0): x1].astype(np.float32)
        self.h0, self.w0 = crop.shape[:2]; self.k = height / self.h0
        P = self.PAD; self.Wc, self.Hc = self.w0 + 2 * P, self.h0
        base = np.zeros((self.Hc, self.Wc, 3), np.float32); base[:, P:P + self.w0] = crop
        yy, xx = np.mgrid[0:self.Hc, 0:self.Wc].astype(np.float32); self.pieces = {}
        for s in ("L", "R"):
            ex, ey = self.ELB[s][0] + P, self.ELB[s][1]; tx, ty = self.TIP[s][0] + P, self.TIP[s][1]
            d = np.float32([tx - ex, ty - ey]); L = float(np.hypot(*d)); dn = d / L
            px, py = xx - ex, yy - ey; along = px * dn[0] + py * dn[1]; perp = np.abs(-px * dn[1] + py * dn[0])
            rad = np.where(along > 0.62 * L, 46.0, 32.0)                                                       # la main est plus large que l'avant-bras
            m = ((along > -6) & (along < L + 18) & (perp < rad)).astype(np.float32)
            md = cv2.GaussianBlur(m, (0, 0), 2.2); mk = np.clip(md * 1.6, 0, 1)[..., None]
            self.pieces[s] = base * mk; base = base * (1 - np.clip(cv2.dilate(m, np.ones((5, 5), np.uint8)), 0, 1)[..., None])
        yy2 = np.arange(self.Hc, dtype=np.float32)[:, None, None]; mh = np.clip((300.0 - yy2) / 22.0, 0, 1)             # séparation tête / corps au niveau du cou (fondu de 22 px)
        self.head = base * mh; self.body = base * (1 - mh); self.neck = (self.w0 / 2.0 + P, 290.0)
        self.base = base; self.q = {"L": 0.0, "R": 0.0}; self.v = {"L": 0.0, "R": 0.0}; self.cur_t = 0.0
        self.delta = {}
        for s in ("L", "R"):
            c = np.float32(self.TIP[s]) - np.float32(self.ELB[s]); g = np.float32(self.GOAL[s]); ac, ag = math.atan2(c[1], c[0]), math.atan2(g[1], g[0])
            dl = ag - ac
            self.delta[s] = (dl + math.pi) % (2 * math.pi) - math.pi if s == "R" else dl % (2 * math.pi)                # on passe toujours par l'extérieur (jamais à travers le corps)
            if s == "L" and self.delta[s] > math.pi: self.delta[s] -= 2 * math.pi

    def target(self, t):
        # consigne LISSÉE (rampes de 0,8 s) : pas de départ brusque, accélération continue
        v = 0.0
        for a, b in PRESENT: v = max(v, sm((t - a) / 0.8) * (1.0 - sm((t - b) / 0.8)))
        return v

    def advance(self, t):
        """ressort amorti (légèrement sous-amorti : suivi naturel avec un petit dépassement)."""
        if t < self.cur_t - 1e-6: self.q = {"L": 0.0, "R": 0.0}; self.v = {"L": 0.0, "R": 0.0}; self.cur_t = 0.0
        w, z, dt = 6.0, 0.86, 1.0 / 60.0
        while self.cur_t < t - 1e-9:
            for s in ("L", "R"):
                tg = self.target(self.cur_t - (0.07 if s == "R" else 0.0))                                           # la main droite suit avec un léger retard (plus naturel)
                a = w * w * (tg - self.q[s]) - 2 * z * w * self.v[s]; self.v[s] += a * dt; self.q[s] += self.v[s] * dt
            self.cur_t += dt

    def compose(self, t):
        self.advance(t); P = self.PAD; hands = {}
        listen = max([sm((t - a) / 0.7) * (1 - sm((t - b) / 0.7)) for a, b in LISTEN] + [0.0]); speak = max([sm((t - a) / 0.5) * (1 - sm((t - b) / 0.5)) for a, b in SPEAK] + [0.0])
        ah = 2.0 * math.sin(2 * math.pi * 0.37 * t) + 3.2 * listen + speak * (1.3 * math.sin(2 * math.pi * 2.1 * t) + 1.0 * math.sin(2 * math.pi * 0.9 * t + 0.7))        # tête : respiration, penchée vers Lucas en écoutant, petits hochements en parlant
        Mh = cv2.getRotationMatrix2D(self.neck, ah, 1.0); out = np.maximum(self.body, cv2.warpAffine(self.head, Mh, (self.Wc, self.Hc), flags=cv2.INTER_LINEAR))
        for s in ("L", "R"):
            sway = (2.2 if s == "L" else -2.2) * math.sin(2 * math.pi * 0.42 * t + (0.0 if s == "L" else 1.6))        # léger balancement des bras au repos
            ang = self.q[s] * math.degrees(self.delta[s]) + sway * (1.0 - clamp(self.q[s]))
            ex, ey = self.ELB[s][0] + P, self.ELB[s][1]; M = cv2.getRotationMatrix2D((ex, ey), -ang, 1.0)
            out = np.maximum(out, cv2.warpAffine(self.pieces[s], M, (self.Wc, self.Hc), flags=cv2.INTER_LINEAR))
            pc = np.float32([self.PALM[s][0] + P, self.PALM[s][1], 1.0]); hands[s] = (M @ pc)
        return out, hands

    def place(self, cx, by):
        """(x0, y0, k) de la toile dans l'image, pieds en bas au centre."""
        return cx - self.Wc * self.k / 2, by - self.Hc * self.k, self.k


def panel(w, h, title, rows, t_local, yaw=-24.0):
    """panneau « verre » pro : fond sombre dégradé, liseré lumineux, reflet, épaisseur (extrusion), perspective 3D et ombre portée.
    L image renvoyée a une marge (p.margin, en px à l échelle 1) autour du panneau pour l ombre."""
    u = S; R = 20 * u; face = Image.new("RGBA", (w * u, h * u), (0, 0, 0, 0))
    gy = np.linspace(0, 1, h * u, dtype=np.float32)[:, None, None]; top = np.float32([34, 34, 38]); bot = np.float32([8, 8, 10])                     # RGB : noir iOS, léger dégradé
    grad = (top * (1 - gy) + bot * gy) * np.ones((1, w * u, 1), np.float32); fill = Image.fromarray(np.dstack([grad, np.full((h * u, w * u), 244, np.float32)]).astype(np.uint8), "RGBA")
    mask = Image.new("L", (w * u, h * u), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * u - 1, h * u - 1], R, fill=255); face.paste(fill, (0, 0), mask); d = ImageDraw.Draw(face)
    d.rounded_rectangle([0, 0, w * u - 1, h * u - 1], R, outline=(255, 255, 255, 46), width=int(1.2 * u)); d.line([(R, 1.2 * u), (w * u - R, 1.2 * u)], fill=(255, 255, 255, 90), width=int(1.2 * u))   # liseré + arête haute
    ic = Image.new("RGBA", (30 * u, 30 * u), (0, 0, 0, 0)); icg = np.linspace(0, 1, 30 * u, dtype=np.float32); gg = (np.float32([64, 156, 255]) * (1 - icg[:, None, None]) + np.float32([94, 92, 230]) * icg[:, None, None]) * np.ones((1, 30 * u, 1), np.float32)
    ic = Image.fromarray(np.dstack([gg, np.full((30 * u, 30 * u), 255, np.float32)]).astype(np.uint8), "RGBA"); im_ = Image.new("L", (30 * u, 30 * u), 0); ImageDraw.Draw(im_).rounded_rectangle([0, 0, 30 * u - 1, 30 * u - 1], 8 * u, fill=255)
    idr = ImageDraw.Draw(ic); c_ = 15 * u; st = [(c_, c_ - 9 * u), (c_ + 2.6 * u, c_ - 2.6 * u), (c_ + 9 * u, c_), (c_ + 2.6 * u, c_ + 2.6 * u), (c_, c_ + 9 * u), (c_ - 2.6 * u, c_ + 2.6 * u), (c_ - 9 * u, c_), (c_ - 2.6 * u, c_ - 2.6 * u)]; idr.polygon(st, fill=(255, 255, 255, 255))   # petite étincelle
    face.paste(ic, (14 * u, 7 * u), im_); d = ImageDraw.Draw(face)
    ttl = " ".join(title.split()); ttl = ttl[0] + ttl[1:].lower(); d.text((52 * u, 22 * u), ttl, font=F(16 * u, "SemiBold"), fill=(255, 255, 255, 255), anchor="lm")
    d.line([(14 * u, 44 * u), ((w - 14) * u, 44 * u)], fill=(255, 255, 255, 34), width=1)
    y = 66
    for k, v, t0 in rows:
        a = clamp((t_local - t0) / 0.3)
        if a <= 0: continue
        d.text((16 * u, y * u), k, font=F(15 * u, "Regular"), fill=(152, 152, 159, int(255 * a)), anchor="lm"); d.text(((w - 16) * u, y * u), v, font=F(17 * u, "SemiBold"), fill=(255, 255, 255, int(255 * a)), anchor="rm"); y += 30
    # --- 3D : perspective (rotation autour de l axe vertical) + épaisseur + ombre portée
    m = 56 * u; Wc, Hc = w * u + 2 * m, h * u + 2 * m; can = np.zeros((Hc, Wc, 4), np.float32); fa = np.array(face).astype(np.float32); fa[..., :3] *= fa[..., 3:4] / 255.0; can[m:m + h * u, m:m + w * u] = fa
    th = math.radians(yaw); f = 900.0 * u; cx, cy = m + w * u / 2.0, m + h * u / 2.0; src = np.float32([[m, m], [m + w * u, m], [m + w * u, m + h * u], [m, m + h * u]]); dst = []
    for px, py in src:
        x, yy = px - cx, py - cy; z = x * math.sin(th); xr = x * math.cos(th); sc = f / (f + z); dst.append((cx + xr * sc, cy + yy * sc))
    can = cv2.warpPerspective(can, cv2.getPerspectiveTransform(src, np.float32(dst)), (Wc, Hc), flags=cv2.INTER_LINEAR)
    sil = np.clip(can[..., 3] / 255.0, 0, 1); ext = np.zeros((Hc, Wc), np.float32); layers = np.zeros((Hc, Wc, 3), np.float32); col = np.float32([18, 52, 98])                              # RGB : tranche bleu foncé
    for dd in range(int(6 * u), 0, -1):
        M = np.float32([[1, 0, dd * 0.55], [0, 1, dd * 0.9]]); sh = cv2.warpAffine(sil, M, (Wc, Hc)); layers = np.where(sh[..., None] > 0.4, col * (0.55 + 0.45 * dd / (6.0 * u)), layers); ext = np.maximum(ext, (sh > 0.4).astype(np.float32))
    allm = np.maximum(sil, ext)
    shd = np.clip(cv2.GaussianBlur(cv2.warpAffine(allm, np.float32([[1, 0, 8 * u], [0, 1, 18 * u]]), (Wc, Hc)), (0, 0), 14 * u) * 1.5, 0, 0.88) * np.clip(1.0 - allm, 0, 1) * 0 + \
          np.clip(cv2.GaussianBlur(cv2.warpAffine(allm, np.float32([[1, 0, 8 * u], [0, 1, 18 * u]]), (Wc, Hc)), (0, 0), 14 * u) * 1.5, 0, 0.88)                       # ombre large et dense derrière
    gl_ = np.clip(cv2.GaussianBlur(cv2.dilate(allm, np.ones((5, 5), np.uint8)), (0, 0), 16 * u) * 1.15, 0, 0.55)                                                  # lueur bleue qui émane du panneau
    ea = ext[..., None]; face_pm = can[..., :3]; fa_ = can[..., 3:4] / 255.0
    ra = np.zeros((Hc, Wc, 4), np.float32)                                                                                                                         # prémultiplié, RGB 0-255
    ra[..., 3] = shd; 
    g_rgb = np.float32([70, 190, 255]); ga = gl_[..., None]; ra[..., :3] = ra[..., :3] * (1 - ga) + g_rgb * ga; ra[..., 3] = ra[..., 3] * (1 - gl_) + gl_            # lueur par-dessus l ombre
    ex_a = ext[..., None]; ra[..., :3] = ra[..., :3] * (1 - ex_a) + layers * ex_a; ra[..., 3] = ra[..., 3] * (1 - ext) + ext                                        # tranche
    ra[..., :3] = ra[..., :3] * (1 - fa_) + face_pm; ra[..., 3] = ra[..., 3] * (1 - fa_[..., 0]) + fa_[..., 0]                                                     # face
    rgb = ra[..., :3] / np.maximum(ra[..., 3:4], 1e-3); res = Image.fromarray(np.clip(np.dstack([rgb, ra[..., 3] * 255.0]), 0, 255).astype(np.uint8), "RGBA"); res.margin = m / u
    return res


def site_card(site_cap, t_site, w=330, h=560):
    """carte du site Shopify (ton enregistrement, barres d'état rognées), teinte hologramme, bords fondus -> RGBA prémultiplié."""
    sn = int(site_cap.get(cv2.CAP_PROP_FRAME_COUNT)); sf = site_cap.get(cv2.CAP_PROP_FPS) or 30
    site_cap.set(cv2.CAP_PROP_POS_FRAMES, int(clamp(t_site * 1.3, 0, 1e9) * sf) % max(1, sn)); ok, f = site_cap.read()
    h0, w0 = f.shape[:2]; f = f[int(h0 * 0.075): int(h0 * 0.86)]; f = cv2.resize(f, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    yv = np.arange(h, dtype=np.float32)[:, None]; xv = np.arange(w, dtype=np.float32)[None, :]
    feather = np.clip(np.minimum(xv, w - 1 - xv) / 16.0, 0, 1) * np.clip(np.minimum(yv, h - 1 - yv) / 16.0, 0, 1)
    scan = 0.90 + 0.10 * np.sin(yv * 1.7)
    rgb = f * np.float32([1.0, 0.93, 0.80]) * scan[..., None]                                                          # BGR : teinte bleutée
    a = 0.80 * feather
    return np.dstack([rgb * a[..., None], a])


def build_one(frame, t, anchor, rig, site_cap):
    base = frame.astype(np.float32); ax, ay = anchor
    ap = sm((t - T_APPEAR + 0.5) / 0.8); u = clamp((t - T_APPEAR) / 1.3)
    canvas, hands = rig.compose(t)
    x0, y0, k = rig.place(ax - 120 + 3 * math.sin(2 * math.pi * 0.31 * t + 1.0), ay - 24 + 5 * math.sin(2 * math.pi * 0.55 * t))
    cx, by = x0 + rig.Wc * k / 2, y0 + rig.Hc * k
    spr = cv2.resize(canvas, (int(rig.Wc * k), int(rig.Hc * k)), interpolation=cv2.INTER_AREA); gh, gw = spr.shape[:2]
    X0, Y0 = int(x0), int(y0)
    out = base
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    glow = np.exp(-(((xx - ax) / 170) ** 2 + ((yy - ay) / 70) ** 2)) * ap
    cone = np.zeros((H, W), np.uint8); cv2.fillConvexPoly(cone, np.int32([(ax - 60, ay - 10), (ax + 60, ay - 10), (cx + 110, by - gh * 0.55), (cx - 110, by - gh * 0.55)]), 255)
    cone = cv2.GaussianBlur(cone.astype(np.float32) / 255.0, (0, 0), 22) * ap * 0.55
    out = out + (glow[..., None] * np.float32([255, 215, 110]) * 0.70) + (cone[..., None] * np.float32([255, 200, 90]) * 0.40)
    # --- positions des paumes dans l'image
    qg, _ = card_geom(X0 + gw / 2.0, Y0 + gh / 2.0, gw, gh, ax=0.0, ay=YAW_GIRL, T=0.0, f=1100.0)
    Mg = cv2.getPerspectiveTransform(np.float32([(0, 0), (gw, 0), (gw, gh), (0, gh)]), qg.astype(np.float32))
    def wp_pt(px_, py_): v_ = Mg @ np.float32([px_, py_, 1.0]); return (float(v_[0] / v_[2]), float(v_[1] / v_[2]))
    pal = {s: wp_pt(hands[s][0] * k, hands[s][1] * k) for s in hands}
    if u > 0:
        sp = spr.copy(); yv = np.linspace(0, 1, gh, dtype=np.float32); front = 1.0 - u ** 0.8
        vis = np.clip((yv - front) / 0.05, 0, 1); bar = np.exp(-((yv - front) / 0.010) ** 2) * (1.0 if u < 1 else 0.0)
        sp = sp * vis[:, None, None] + bar[:, None, None] * np.float32([255, 240, 160])
        r = np.random.default_rng(int(t * 30) + 11); flick = 1.0 - (0.35 * (1 - u) * float(r.random() > 0.5)) - 0.04 * math.sin(t * 41)
        if (u < 0.9 or r.random() < 0.04) and r.random() < 0.3:
            for _ in range(2): gy_ = int(r.uniform(0, gh - 50)); gh_ = int(r.uniform(8, 36)); sp[gy_:gy_ + gh_] = np.roll(sp[gy_:gy_ + gh_], int(r.choice([-1, 1]) * r.uniform(6, 18)), axis=1)
        speak = 1.0 + (0.10 * (0.5 + 0.5 * math.sin(t * 9.0)) if (14.0 < t < 24.0 or 26.0 < t < 33.0) else 0.0)
        G = cv2.warpPerspective(sp, Mg, (W, H), flags=cv2.INTER_LINEAR) * flick * speak                                 # elle est tournée vers Lucas
        veil = np.clip(cv2.GaussianBlur(G.max(axis=2) / 255.0, (0, 0), 25) * 0.9, 0, 0.5)
        out = out * (1 - veil[..., None])
        out = 255.0 - (255.0 - np.clip(out, 0, 255)) * (255.0 - np.clip(G * 1.15, 0, 255)) / 255.0
    # --- le site Shopify SORT DE SA MAIN (paume gauche de l'image) : naît dans la paume, grossit de façon exponentielle jusqu'à sa place
    us = clamp((t - SITE_T0) / SITE_DUR); fade_out = clamp((SITE_END - t) / 0.5)
    if us > 0 and fade_out > 0:
        s0 = 0.03; scl = s0 ** (1.0 - us); e = (scl - s0) / (1.0 - s0)
        hx, hy = pal["L"]; fx, fy = 590.0, 660.0                                                                           # place finale (au-dessus du mur, à gauche d'elle)
        cxs = lerp(hx, fx, e); cys = lerp(hy, fy, e) - 70 * math.sin(math.pi * e)                                          # petit arc : la carte monte puis se pose
        yaw = -24.0 * sm(us * 1.4)
        q, _ = card_geom(cxs, cys, 330 * scl, 560 * scl, ax=6.0 * sm(us), ay=yaw, T=0.0, f=900.0)
        tex = site_card(site_cap, t - SITE_T0, 330, 560); M = cv2.getPerspectiveTransform(np.float32([(0, 0), (330, 0), (330, 560), (0, 560)]), q.astype(np.float32))
        wp = cv2.warpPerspective(tex, M, (W, H), flags=cv2.INTER_LINEAR); a = np.clip(wp[..., 3:4], 0, 1) * sm(us * 3.0) * fade_out
        rg = np.random.default_rng(int(t * 30) + 71); jit = 1.0 - 0.4 * (1 - us) * float(rg.random() > 0.55)
        veil2 = np.clip(cv2.GaussianBlur(a[..., 0], (0, 0), 30) * 0.55, 0, 0.45); out = out * (1 - veil2[..., None])
        out = out * (1 - a * 0.9) + wp[..., :3] * sm(us * 3.0) * fade_out * jit
        trail = np.zeros((H, W, 3), np.uint8); cv2.line(trail, (int(hx), int(hy)), (int(cxs), int(cys)), (255, 225, 120), 3, cv2.LINE_AA); cv2.circle(trail, (int(hx), int(hy)), int(10 + 16 * (1 - us)), (255, 245, 200), -1, cv2.LINE_AA)
        tr = cv2.GaussianBlur(trail.astype(np.float32), (0, 0), 6) * 0.9 * (1 - us) * fade_out + trail.astype(np.float32) * 0.5 * (1 - us) * fade_out
        out = out + tr
    # --- panneaux de requêtes au-dessus d'elle
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); PS = 1.32
    def put(p, x, y, t0, dur=99.0):
        a = clamp((t - t0) / 0.35) * clamp((t0 + dur - t) / 0.35)
        if a <= 0: return
        s_ = lerp(0.92, 1.0, sm((t - t0) / 0.35)); img = p.resize((int(p.width / S * s_ * PS), int(p.height / S * s_ * PS)), Image.LANCZOS); r_, g_, b_, a_ = img.split(); a_ = a_.point(lambda q_: int(q_ * a * (0.93 + 0.07 * math.sin(t * 37)))); lay.alpha_composite(Image.merge("RGBA", (r_, g_, b_, a_)), (int(x), int(y)))
    if t > 5.5: put(panel(270, 74, "CLAUDE  ·  EN LIGNE", [("Statut", "J'écoute…" if t < 14.0 else ("Je traite…" if t < 25.0 else "Création…"), 0.0)], 99), 690, 250, 5.5, 99)
    put(panel(330, 170, "PRODUIT VIRAL", [("Produit", "Semelles Cloud 4D", 0.2), ("Marge estimée", "62 %", 0.8), ("Tendance", "+180 %", 1.4)], t - 15.0), 560, 372, 15.0, 6.2)
    put(panel(330, 126, "AUDIENCE", [("Public", "18 – 45 ans", 0.2), ("Livraison", "Offerte", 0.8)], t - 21.4), 560, 372, 21.4, 4.0)
    L = np.array(lay).astype(np.float32); la = L[..., 3:4] / 255.0
    out = out * (1 - 0.30 * la) + L[..., :3][..., ::-1] * la
    return np.clip(out, 0, 255).astype(np.uint8)


def build(frame, t, anchor, rig, site_cap, blur=True):
    """flou de mouvement (obturateur ~180°) : moyenne de 3 instants -> les gestes rapides sont lissés, comme avec une vraie caméra."""
    if not blur: return build_one(frame, t, anchor, rig, site_cap)
    d = 1.0 / 90.0; acc = None
    for dt in (-d, 0.0, d):
        o = build_one(frame, t + dt, anchor, rig, site_cap).astype(np.float32); acc = o if acc is None else acc + o
    return np.clip(acc / 3.0, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--clip", required=True); ap.add_argument("--sprite", required=True); ap.add_argument("--phone", required=True); ap.add_argument("--site", required=True)
    ap.add_argument("--t", type=float, nargs="+", default=[24.0, 26.0, 27.6, 29.0]); ap.add_argument("--out", required=True); ap.add_argument("--video", action="store_true"); ap.add_argument("--range", default="735,945"); ap.add_argument("--height", type=int, default=820); ap.add_argument("--cols", type=int, default=0); ap.add_argument("--noblur", action="store_true")
    a = ap.parse_args(); rig = Rig(a.sprite, a.height)
    Pn = np.load(a.phone); n = len(Pn); xs, ys = Pn[:, 1].copy(), Pn[:, 2].copy()
    xs = gaussian_filter1d(median_filter(xs, 9, mode="nearest"), 6) * 1.5; ys = gaussian_filter1d(median_filter(ys, 9, mode="nearest"), 6) * 1.5
    cap = cv2.VideoCapture(a.clip); fps = cap.get(cv2.CAP_PROP_FPS) or 30; site = cv2.VideoCapture(a.site)
    def frame_at(i): cap.set(cv2.CAP_PROP_POS_FRAMES, i); ok, f = cap.read(); return cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)
    if a.video:
        os.makedirs(a.out, exist_ok=True); f0, f1 = [int(v) for v in a.range.split(",")]
        for i in range(max(0, f0 - 120), f0): rig.advance(i / fps)                                                      # état initial des bras avant la plage rendue (continuité entre processus)
        for i in range(f0, f1): cv2.imwrite(os.path.join(a.out, f"k_{i:04d}.jpg"), build(frame_at(i), i / fps, (xs[min(i, n - 1)], ys[min(i, n - 1)]), rig, site), [cv2.IMWRITE_JPEG_QUALITY, 94])
        print("done"); return
    tiles = []; tw, th = (540, 960) if not a.cols else (360, 640)
    for t in a.t:
        i = min(n - 1, int(t * fps)); im_ = cv2.resize(build(frame_at(i), t, (xs[i], ys[i]), rig, site, blur=not a.noblur), (tw, th)); cv2.putText(im_, f"{t:.1f} s", (10, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2, cv2.LINE_AA); tiles.append(im_)
    cols = a.cols or len(tiles); rows = [np.concatenate(tiles[r:r + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[r:r + cols])), axis=1) for r in range(0, len(tiles), cols)]
    cv2.imwrite(a.out, np.concatenate(rows, axis=0), [cv2.IMWRITE_JPEG_QUALITY, 92]); print("ok", a.out)


if __name__ == "__main__": main()
