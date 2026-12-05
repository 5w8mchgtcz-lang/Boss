#!/usr/bin/env python3
"""Sous-titres, 2e vidéo (Paris) :
  Lucas  : style de la vidéo de référence : UN MOT À LA FOIS, police à empattements très serrée (Instrument Serif), blanche, ombre douce,
           petit « pop » à chaque mot, au centre de l'image (juste au-dessus du milieu, pour ne pas cacher son visage).
  Claude : écran holographique bleu à côté d'elle ; les sous-titres s'écrivent à l'intérieur, mot après mot ; l'écran s'ouvre quand elle
           commence à parler et se referme quand elle se tait.

usage : python soustitres2.py IN.mp4 OUT.mp4 words_paris_fix.json   [--test t1 t2 ... --out planche.jpg]
"""
import argparse, math, os, sys

import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import soustitres as ST
from soustitres import W, H, FPS

SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"
SERIF = f"{SP}/fonts/InstrumentSerif-Regular.ttf"; SANS = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
L_SIZE, L_CX, L_CY = 120, 560, 1010            # Lucas, avant que Claude apparaisse : taille, centre du mot
SMALL_FROM = 9.37                               # secondes (timeline continue) : Claude apparaît -> ses mots passent dans la petite zone
S_SIZE, S_CX, S_CY = 66, 530, 1382              # zone rouge demandée : x 290-770, y 1295-1470
SCR = dict(cx=556, cy=985, w=334, h=128)       # écran HUD de Claude (centre, taille) : petit, juste devant sa bouche (bouche ≈ (908, 985))
MOUTH = (884, 985)                              # bout du petit trait qui relie l'écran à sa bouche
HUD = f"{SP}/fonts/Rajdhani-SemiBold.ttf"; HD = 30; BOW, TILT = 11.0, 5.0                 # police condensée du HUD, hauteur de l'en-tête
CYAN, WHITE = (120, 205, 255), (255, 255, 255); TXT = 32
NAVY, EDGE, EDGE_HI = (6, 18, 42), (90, 180, 255), (185, 230, 255)  # RGB : fond bleu nuit, liseré bleu lumineux, reflet clair
TXT_COL = (226, 245, 255)
GLASS_TOP, GLASS_BOT = (135, 200, 255), (95, 165, 245)   # verre bleu clair translucide
LIP_IN, LIP_OUT = (130, 205, 255), (205, 160, 255)    # tranche de verre : bleu clair, avec un soupçon de rose tout au bord
FRAME_OP = 0.80                                   # opacité du cadre de Claude (fond, liseré, lueur, équerres) ; le texte reste à 100 %
OPEN, CLOSE, PRE, POST = 0.20, 0.16, 0.14, 0.40
LOAD = 1.0                                        # temps de chargement avant chaque réponse : l'écran s'ouvre 1 s avant sa voix et affiche trois points qui pulsent   # ouverture, fermeture, avance sur la 1re parole, maintien après la dernière


def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


# ------------------------------------------------------------------ Lucas : un mot à la fois
_lc = {}


def lucas_img(w, size=None):
    size = size or L_SIZE; key = (w, size)
    if key in _lc: return _lc[key]
    f = ImageFont.truetype(SERIF, size); P = int(size * 0.42); tw = int(f.getlength(w)) + 2 * P; th = int(size * 1.6); k = size / 120.0
    org = (P, th // 2)
    sh = Image.new("L", (tw, th), 0); ImageDraw.Draw(sh).text((org[0], org[1] + 5 * k), w, font=f, fill=255, anchor="lm", stroke_width=max(1, round(2 * k)), stroke_fill=255)
    sh = np.array(sh.filter(ImageFilter.GaussianBlur(7 * k)), np.float32) / 255.0 * 0.62
    tx = Image.new("L", (tw, th), 0); ImageDraw.Draw(tx).text(org, w, font=f, fill=255, anchor="lm", stroke_width=1, stroke_fill=255)   # léger épaississement : trait de la référence
    tx = np.array(tx, np.float32) / 255.0
    a = tx + sh * (1 - tx); rgb = np.zeros((th, tw, 3), np.float32) + 255.0 * tx[..., None] / np.maximum(a, 1e-3)[..., None]
    _lc[key] = np.dstack([np.clip(rgb, 0, 255), a * 255.0]).astype(np.float32); return _lc[key]


def paste(frame, rgba, cx, cy, scale=1.0, alpha=1.0):
    """colle une image RGBA (RGB, non prémultipliée) centrée en (cx, cy) sur frame (BGR uint8)."""
    if alpha <= 0.01: return
    if abs(scale - 1.0) > 1e-3: rgba = cv2.resize(rgba, (max(2, int(rgba.shape[1] * scale)), max(2, int(rgba.shape[0] * scale))), interpolation=cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0]; al = s[..., 3:4] / 255.0 * alpha
    roi = frame[ya:yb, xa:xb].astype(np.float32); frame[ya:yb, xa:xb] = np.clip(roi * (1 - al) + s[..., 2::-1] * al, 0, 255).astype(np.uint8)


def lucas_words(blocks, ss=()):
    """-> liste (mot, t_début, t_fin d'affichage) : chaque mot reste jusqu'au suivant s'ils s'enchaînent, sinon un peu après sa fin ;
    il disparaît avant que l'écran de Claude s'ouvre."""
    ws = [(w, a, b) for who, _, _, words in blocks if who == "L" for (w, a, b) in words]; out = []
    for i, (w, a, b) in enumerate(ws):
        nxt = ws[i + 1][1] if i + 1 < len(ws) else 1e9
        end = nxt if nxt - b <= 0.30 else b + 0.30
        for s0, _, _ in ss:
            if a < s0 - PRE <= end + 0.5: end = min(end, s0 - PRE - 0.02)
        out.append((w, a, max(end, a + 0.10)))
    return out


def draw_lucas(frame, lw, t):
    for w, a, b in lw:
        if a <= t < b:
            u = (t - a) / 0.09; sc = 0.80 + 0.20 * ease_out_back(u); al = clamp((t - a) / 0.05) * clamp((b - t) / 0.05)
            if a >= SMALL_FROM: paste(frame, lucas_img(w, S_SIZE), S_CX, S_CY, sc, al)          # petit, dans la zone rouge
            else: paste(frame, lucas_img(w), L_CX, L_CY, sc, al)
            return


# ------------------------------------------------------------------ Claude : écran holographique
_cache = {}


def base_panel():
    """écran de verre COURBE façon « futuristic HUD » (réf. utilisateur) : verre bleu translucide, deux tranches de verre lumineuses à gauche
    et à droite (bleu, à peine rosé), liseré bleu, petits pictogrammes HUD (cadre, jauges, barres, hexagone) en bleu clair, étiquette « CLAUDE ».
    Dessiné à plat ici ; la courbure est appliquée dans curve() une fois le texte posé -> RGBA float (h, w, 4), non prémultiplié."""
    if "panel" in _cache: return _cache["panel"]
    w, h = SCR["w"], SCR["h"]; k = 3; m = 26; Wk, Hk = (w + 2 * m) * k, (h + 2 * m) * k
    x0, y0, x1, y1 = m * k, m * k, (m + w) * k, (m + h) * k; R = 10 * k

    def mask(draw):
        im = Image.new("L", (Wk, Hk), 0); draw(ImageDraw.Draw(im)); return np.array(im, np.float32) / 255.0
    body = mask(lambda d: d.rounded_rectangle([x0, y0, x1, y1], R, fill=255))
    rim = mask(lambda d: d.rounded_rectangle([x0, y0, x1, y1], R, outline=255, width=2 * k))
    glow = cv2.GaussianBlur(mask(lambda d: d.rounded_rectangle([x0, y0, x1, y1], R, outline=255, width=5 * k)), (0, 0), 8 * k)
    xs = np.arange(Wk, dtype=np.float32)[None, :]; yy = np.linspace(0, 1, Hk, dtype=np.float32)[:, None]
    lip_w = 22 * k
    lipL = np.exp(-np.clip(xs - x0, 0, None) / (7 * k)) * (xs >= x0) * (xs <= x0 + lip_w)
    lipR = np.exp(-np.clip(x1 - xs, 0, None) / (7 * k)) * (xs <= x1) * (xs >= x1 - lip_w)
    lips = np.clip(lipL + lipR, 0, 1) * body                                                          # tranches de verre : lumineuses au bord, vite transparentes
    edge = np.clip(np.maximum(np.exp(-np.clip(xs - x0, 0, None) / (2 * k)), np.exp(-np.clip(x1 - xs, 0, None) / (2 * k))), 0, 1)[..., None]   # 1 au bord extérieur
    lip_col = np.float32(LIP_IN[::-1]) * (1 - edge) + np.float32(LIP_OUT[::-1]) * edge                # bleu clair -> un soupçon de rose à l'extrême bord
    # pictogrammes HUD (traits fins bleu clair)
    dec = Image.new("L", (Wk, Hk), 0); d = ImageDraw.Draw(dec); lw = max(1, int(1.2 * k)); X0, Y0 = x0 + 24 * k, y0
    d.rectangle([X0, y0 + 9 * k, X0 + 46 * k, y0 + 17 * k], outline=255, width=lw); d.line([(X0 + 46 * k, y0 + 13 * k), (X0 + 58 * k, y0 + 13 * k), (X0 + 58 * k, y0 + 24 * k)], fill=255, width=lw)
    for i, cx in enumerate((x1 - 74 * k, x1 - 52 * k)):                                              # deux petites jauges
        cy = y0 + 17 * k; d.arc([cx - 6 * k, cy - 6 * k, cx + 6 * k, cy + 6 * k], 40 + 90 * i, 300 + 30 * i, fill=255, width=int(1.8 * k))
    for i in range(6): d.line([(x0 + 26 * k + i * 4 * k, y1 - 8 * k), (x0 + 26 * k + i * 4 * k, y1 - (8 + 4 + (i * 5) % 9) * k)], fill=255, width=lw)   # barres
    hx, hy_, r = x1 - 38 * k, y1 - 14 * k, 6 * k
    d.polygon([(hx + r * math.cos(math.pi / 3 * j), hy_ + r * math.sin(math.pi / 3 * j)) for j in range(6)], outline=255, width=lw)
    d.line([(x1 - 30 * k, y1 - 7 * k), (x1 - 80 * k, y1 - 7 * k), (x1 - 86 * k, y1 - 13 * k)], fill=255, width=lw)
    d.line([(x0 + 70 * k, y1 - 7 * k), (x0 + 110 * k, y1 - 7 * k)], fill=255, width=lw)
    f = ImageFont.truetype(HUD, 15 * k); lab = "CLAUDE"; tx = (x0 + x1) / 2 - (sum(f.getlength(c) for c in lab) + 3.4 * k * (len(lab) - 1)) / 2
    for c in lab: d.text((tx, y0 + 11 * k), c, font=f, fill=255, anchor="lm"); tx += f.getlength(c) + 3.4 * k
    cxm = (x0 + x1) / 2; d.line([(cxm - 66 * k, y0 + 11 * k), (cxm - 44 * k, y0 + 11 * k)], fill=255, width=lw); d.line([(cxm + 44 * k, y0 + 11 * k), (cxm + 66 * k, y0 + 11 * k)], fill=255, width=lw)
    dec = np.array(dec, np.float32) / 255.0
    fill = np.float32(GLASS_TOP[::-1]) * (1 - yy[..., None]) + np.float32(GLASS_BOT[::-1]) * yy[..., None]                   # BGR, verre un peu plus clair en haut
    scan = 0.5 + 0.5 * np.sin(np.arange(Hk, dtype=np.float32)[:, None] * (2 * math.pi / (3.0 * k)))
    F = FRAME_OP
    layers = [(np.float32(EDGE[::-1]), np.clip(glow * 0.80, 0, 1) * F), (fill, body * (0.24 + 0.03 * scan) * F), (lip_col, np.clip(lips * 1.25, 0, 1) * F),
              (np.float32(EDGE[::-1]), rim * 0.95 * F), (np.float32(EDGE_HI[::-1]), dec * 0.80 * F)]
    pm = np.zeros((Hk, Wk, 3), np.float32); al = np.zeros((Hk, Wk), np.float32)
    for col, a in layers:
        a3 = a[..., None] if a.ndim == 2 else a; pm = col * a3 + pm * (1 - a3); al = a + al * (1 - a)
    rgb = pm / np.maximum(al, 1e-3)[..., None]
    out = cv2.resize(np.dstack([rgb, al * 255.0]).astype(np.float32), (w + 2 * m, h + 2 * m), interpolation=cv2.INTER_AREA)
    _cache["panel"] = out; _cache["m"] = m; return out


def curve(P):
    """courbure de l'écran : les bords haut et bas montent au milieu (écran concave vu un peu d'en haut), le côté droit un peu plus bas."""
    h, w = P.shape[:2]; u = np.arange(w, dtype=np.float32) / (w - 1)
    off = -BOW * (1 - (2 * u - 1) ** 2) + TILT * (2 * u - 1)
    mx = np.tile(np.arange(w, dtype=np.float32), (h, 1)); my = np.tile(np.arange(h, dtype=np.float32)[:, None], (1, w)) - off[None, :]
    return cv2.remap(P, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))


def text_word(w):
    """mot en capitales condensées, blanc bleuté, avec une lueur bleue (RGBA float, non prémultiplié)."""
    k = ("tw", w)
    if k in _cache: return _cache[k]
    f = ImageFont.truetype(HUD, TXT); P = 18; tw = int(f.getlength(w)) + 2 * P; th = TXT + 2 * P
    m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).text((P, th // 2), w, font=f, fill=255, anchor="lm"); m = np.array(m, np.float32) / 255.0
    g = np.clip(cv2.GaussianBlur(m, (0, 0), 3.4) * 1.7, 0, 1) * 0.85
    a = m + g * (1 - m); c = (np.float32((230, 110, 20)) * (g * (1 - m))[..., None] + np.float32(TXT_COL[::-1]) * m[..., None]) / np.maximum(a, 1e-3)[..., None]
    _cache[k] = np.dstack([np.clip(c, 0, 255), a * 255.0]).astype(np.float32); return _cache[k]


def sessions(blocks):
    """sessions de parole de Claude : blocs « C » consécutifs (écart < 0,5 s) -> (début, fin, [(mot, début, fin)])."""
    S = []
    for who, a, b, words in blocks:
        if who != "C": continue
        if S and a - S[-1][1] < 0.5: S[-1][1] = max(S[-1][1], b); S[-1][2].extend(words)
        else: S.append([a, b, list(words)])
    out = []
    for a, b, ws in S:                                                   # début / fin réels = premier mot / dernier mot
        out.append((ws[0][1], ws[-1][2], [(w.upper(), a, b) for w, a, b in ws]))
    return out


def wrap(words, maxw):
    f = ImageFont.truetype(HUD, TXT); sp = f.getlength(" "); rows = [[]]; x = 0.0
    for i, (w, a, b) in enumerate(words):
        lw = f.getlength(w)
        if rows[-1] and x + sp + lw > maxw: rows.append([]); x = 0.0
        x += (sp if rows[-1] else 0.0) + lw; rows[-1].append(i)
    return rows


def draw_screen(frame, sess, t):
    a0, b0, words = sess; ta, tb = a0 - LOAD, b0 + POST
    if not (ta <= t < tb + CLOSE): return
    op = clamp((t - ta) / OPEN); cl = 1.0 - clamp((t - tb) / CLOSE); s = ease_out_back(op) if op < 1 else 1.0; s = min(1.0, s) * cl
    if s <= 0.02: return
    base = base_panel(); m = _cache["m"]; m_ = m; w, h = SCR["w"], SCR["h"]; P = base.copy()
    rows = wrap(words, w - 40); f = ImageFont.truetype(HUD, TXT); sp = f.getlength(" "); lh = 35
    tot = len(rows) * lh; y0 = m + HD + (h - HD - 12 - tot) / 2 + lh / 2 - 1                         # sous l'en-tête, texte centré dans le reste de l'écran
    last_on = None
    for r, idx in enumerate(rows):
        rw = sum(f.getlength(words[i][0]) for i in idx) + sp * (len(idx) - 1); x = m + (w - rw) / 2
        for i in idx:
            wd, a, b = words[i]; img = text_word(wd); lwid = f.getlength(wd); on = clamp((t - a) / 0.07)
            if on > 0:
                hh, ww = img.shape[:2]; cx = x + lwid / 2; px0, py0 = int(round(cx - ww / 2)), int(round(y0 + r * lh - hh / 2)); sl = img[..., 3:4] / 255.0 * on
                dst = P[py0:py0 + hh, px0:px0 + ww]
                if dst.shape[:2] == (hh, ww):
                    da = dst[..., 3:4] / 255.0; oa = sl + da * (1 - sl); dst[..., :3] = (img[..., :3] * sl + dst[..., :3] * da * (1 - sl)) / np.maximum(oa, 1e-3); dst[..., 3:4] = oa * 255.0
                last_on = (x + lwid, y0 + r * lh)
            x += lwid + sp
    if last_on and t < b0 + 0.25 and int(t * 6.0) % 2 == 0:                                      # curseur qui clignote tant qu'elle parle
        cxk, cyk = int(last_on[0] + 8), int(last_on[1]); cv2.rectangle(P, (cxk, cyk - 13), (cxk + 3, cyk + 13), (*TXT_COL[::-1], 255), -1)
    if t < a0 + 0.12:                                                                                       # chargement : trois points qui pulsent l'un après l'autre
        lw_ = clamp(1.0 - (t - a0) / 0.12); ox_, oy_ = m + w / 2, m + HD + (h - HD - 12) / 2; lay = np.zeros(P.shape[:2], np.float32)
        for i_ in range(3):
            ph_ = 0.5 + 0.5 * math.sin(2 * math.pi * (t * 1.5 - i_ * 0.2)); r_ = 8.5 + 4.0 * ph_
            tmp = np.zeros(P.shape[:2], np.uint8); cv2.circle(tmp, (int(round((ox_ + (i_ - 1) * 38) * 1.0)), int(round(oy_))), int(round(r_)), 255, -1, cv2.LINE_AA)
            lay = np.maximum(lay, tmp.astype(np.float32) / 255.0 * (0.45 + 0.55 * ph_))
        lay *= lw_; col = np.float32(TXT_COL[::-1]); P[..., :3] = P[..., :3] * (1 - lay[..., None]) + col * lay[..., None]; P[..., 3:4] = np.maximum(P[..., 3:4], lay[..., None] * 255.0)
    yb_ = (t * 0.55 % 1.0) * (h + 40) - 20; bb = np.exp(-((np.arange(P.shape[0], dtype=np.float32) - m - yb_) / 14.0) ** 2)[:, None]                       # bande de lumière qui balaie l'écran
    inside = (P[..., 3:4] > 20).astype(np.float32); P[..., :3] = np.clip(P[..., :3] + (bb * 55.0 * FRAME_OP)[..., None] * inside, 0, 255); P[..., 3:4] = np.clip(P[..., 3:4] + (bb * 38.0 * FRAME_OP)[..., None] * inside, 0, 255)
    P = curve(P)
    sy = max(0.04, s); P = cv2.resize(P, (P.shape[1], max(2, int(P.shape[0] * sy))), interpolation=cv2.INTER_LINEAR)
    fl = 1.0 - 0.04 * (math.sin(t * 53.0) > 0.7) + (0.5 * math.exp(-((t - ta) / 0.08) ** 2))                                                       # scintillement + éclat à l'ouverture
    al = clamp(s * 3.0) * (1.0 if cl >= 1 else cl)
    hh, ww = P.shape[:2]; x0, y0 = int(round(SCR["cx"] - ww / 2)), int(round(SCR["cy"] - hh / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ww), min(H, y0 + hh)
    if xb <= xa or yb <= ya: return
    sl = P[ya - y0:yb - y0, xa - x0:xb - x0]; a_ = sl[..., 3:4] / 255.0 * al; roi = frame[ya:yb, xa:xb].astype(np.float32)
    if cl >= 1.0 and s >= 0.99:                                                                            # petit trait lumineux de l'écran vers sa bouche
        ex = x0 + ww - m_ + 1; ln = np.zeros((H, W), np.float32); cv2.line(ln, (int(ex), int(SCR["cy"])), (int(MOUTH[0]), int(MOUTH[1])), 1.0, 2, cv2.LINE_AA); cv2.circle(ln, (int(MOUTH[0]), int(MOUTH[1])), 4, 1.0, -1, cv2.LINE_AA)
        lg = (ln + 1.8 * cv2.GaussianBlur(ln, (0, 0), 4))[..., None] * clamp((t - ta) / 0.25) * 0.9; fr_ = frame.astype(np.float32); fr_ += lg * np.float32(CYAN[::-1]) * 0.85; frame[:] = np.clip(fr_, 0, 255).astype(np.uint8)
    rgb = np.clip(sl[..., :3] * min(fl, 1.25) + 90.0 * (fl - 1.0 if fl > 1.0 else 0.0), 0, 255)
    frame[ya:yb, xa:xb] = np.clip(roi * (1 - a_) + rgb * a_, 0, 255).astype(np.uint8)


# lignes de la timeline continue (secondes de la vidéo finale) : Lucas = fenêtres où chercher ses mots, Claude = durée exacte de ses répliques
LUCAS_T = [
    ("L", 0.00, 3.40, "Les gars, je suis à Marseille, j'ai commandé un petit cocktail."),
    ("L", 3.45, 6.80, "On va tenter de rentabiliser ça avec une partie de roulette."),
    ("L", 6.85, 8.15, "Non, les gars, je rigole."),
    ("L", 8.15, 10.17, "On va faire un business avec Claude."),
    ("L", 15.45, 18.75, "J'aimerais que tu trouves un produit viral que tout le monde va vouloir acheter."),
    ("L", 21.85, 24.45, "Ok, c'est cool, j'aime beaucoup."),
    ("L", 34.25, 38.00, "Maintenant, fais-moi un site internet qui va donner aux gens envie de payer."),
    ("L", 41.30, 44.50, "Ah ouais, le site, il est banger, les gars ! J'aime trop."),
    ("L", 46.35, 52.60, "Maintenant, il faut faire des pubs pour que les gens puissent venir sur mon site. Et comme ça, ils vont me donner leur argent."),
    ("L", 55.80, 58.30, "Ok. C'est lourd, j'aime trop."),
    ("L", 59.40, 68.80, "Maintenant, poste sur tous les réseaux, comme ça le maximum de personnes vont voir mes pubs, ils vont venir sur mon site et après ils vont acheter."),
    ("L", 70.75, 73.60, "C'est magnifique les gars, j'aime trop, c'est trop facile."),
    ("L", 73.70, 78.00, "Si tu veux faire la même chose, commente PROTOCOLE et je t'envoie le guide."),
]
CLAUDE_T = [("C", 19.78, 3.91, "Les semelles Cocon, ce produit explose aux États-Unis. 62 % de marge."),
            ("C", 39.20, 1.88, "Voilà ton site. Regarde."), ("C", 53.36, 1.42, "Tes trois pubs sont prêtes."), ("C", 69.58, 0.87, "C'est envoyé !")]


from etirement import st, EXTRA
CUTS_T = [(305 / 30.0, 461 / 30.0), (732 / 30.0 + EXTRA, 1028 / 30.0 + EXTRA)]   # parties retirées (T) : « Bonjour Claude ! » + « Salut, ça va ? » ; la demande « boutique » et la réponse de Claude


def sh(t):
    """temps de la timeline d'origine -> temps de la vidéo après les coupes."""
    return t - sum(max(0.0, min(t, e) - s_) for s_, e in CUTS_T)


def build_blocks(words_json):
    import json, tempfile
    ws = json.load(open(words_json))
    ws = [[st(a), st(b), w] for a, b, w in ws]                  # étirement du moment calme
    ws = [[a, b, w] for a, b, w in ws if not any(s_ - 0.05 <= a < e - 0.05 for s_, e in CUTS_T)]
    ws = [[sh(a), sh(b), w] for a, b, w in ws]
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump(ws, f)
    bl = ST.align([(who, sh(st(a)), sh(st(b)), txt) for who, a, b, txt in LUCAS_T], f.name); os.unlink(f.name)
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f: json.dump([], f)
    bc = ST.align([(who, sh(st(t)), sh(st(t)) + dd, txt) for who, t, dd, txt in CLAUDE_T], f.name)       # sa voix n'est pas dans la transcription : mots répartis au prorata des lettres
    os.unlink(f.name); out = bl + bc; out.sort(key=lambda b: b[1]); return out


# ---- fin de vidéo : « PROTOCOLE » en très grand, bleu, même police / même lueur / même machine à écrire que les sous-titres de Claude
PROTO, PROTO_T0, PROTO_SIZE, PROTO_CY = "PROTOCOLE", 62.40, 205, 440          # mot, début (s de la vidéo finale : quand Lucas dit « commente PROTOCOLE »), taille de police, hauteur du centre
PROTO_RGB = (70, 160, 255)                                                      # bleu clair lumineux
_pc = {}


def proto_mask(n):
    """masque (float 0..1) des n premières lettres de PROTOCOLE, centré dans une image W x 360."""
    if n in _pc: return _pc[n]
    f = ImageFont.truetype(HUD, PROTO_SIZE); full = f.getlength(PROTO); m = Image.new("L", (W, 360), 0)
    x0 = (W - full) / 2.0; ImageDraw.Draw(m).text((x0, 180), PROTO[:n], font=f, fill=255, anchor="lm")
    _pc[n] = (np.array(m, np.float32) / 255.0, x0, full); return _pc[n]


def draw_protocole(frame, t):
    if t < PROTO_T0 - 0.02: return
    tt = t - PROTO_T0; nl = len(PROTO); k = tt / 0.07; n = min(nl, int(k) + 1); part = 1.0 if k >= nl else (k - int(k))
    m, x0, full = proto_mask(n); m_prev, _, _ = proto_mask(max(0, n - 1)); mm = m_prev + (m - m_prev) * part                       # la dernière lettre s'allume progressivement
    if tt < 0.3 and int(tt * 40) % 3 == 0: mm = np.roll(mm, int(14 * math.sin(tt * 90)), axis=1)                                  # petit glitch à l'apparition
    fl = 1.0 - 0.05 * (math.sin(t * 53.0) > 0.7); op = clamp(tt / 0.10)
    g1 = cv2.GaussianBlur(mm, (0, 0), 5.0); g2 = cv2.GaussianBlur(mm, (0, 0), 16.0)
    yv = np.linspace(0, 1, 360, dtype=np.float32)[:, None]; fill = np.array(PROTO_RGB[::-1], np.float32)[None, None, :] * (1.0 - 0.0 * yv[..., None]) + 110.0 * np.clip(0.5 - yv, 0, 1)[..., None]   # bleu, plus clair en haut des lettres
    y0 = int(PROTO_CY - 180); y1 = y0 + 360; ya, yb = max(0, y0), min(H, y1)
    roi = frame[ya:yb].astype(np.float32); sub = slice(ya - y0, yb - y0)
    shade = cv2.GaussianBlur(mm, (0, 0), 28.0)[sub] * 0.55 * op; roi *= (1.0 - shade[..., None])                                          # ombre douce derrière les lettres : lisible sur l'auvent rouge
    glow = (g2[sub] * 1.25 + g1[sub] * 1.1)[..., None] * np.array((255, 95, 10), np.float32) * 0.6 * op                                # lueur bleue (BGR)
    roi = roi + glow
    a_ = np.clip(mm[sub], 0, 1)[..., None] * op; roi = roi * (1 - a_) + np.clip(fill[sub], 0, 255) * fl * a_
    frame[ya:yb] = np.clip(roi, 0, 255).astype(np.uint8)
    # équerres de HUD autour du mot + trait de lumière qui balaie
    cl = clamp(tt / 0.25); bw = full + 70; bx0, bx1 = int(W / 2 - bw / 2), int(W / 2 + bw / 2); by0, by1 = int(PROTO_CY - 105), int(PROTO_CY + 105); L = int(46 * cl)
    ov = np.zeros((H, W, 3), np.uint8); col = tuple(int(c) for c in EDGE[::-1])
    for (px, py, dx, dy) in ((bx0, by0, 1, 1), (bx1, by0, -1, 1), (bx0, by1, 1, -1), (bx1, by1, -1, -1)):
        cv2.line(ov, (px, py), (px + dx * L, py), col, 4, cv2.LINE_AA); cv2.line(ov, (px, py), (px, py + dy * L), col, 4, cv2.LINE_AA)
    sx = int(bx0 + ((t * 0.9) % 1.0) * (bx1 - bx0)); band = np.zeros((H, W), np.float32); cv2.line(band, (sx, by0 + 6), (sx, by1 - 6), 1.0, 3, cv2.LINE_AA)
    lay = ov.astype(np.float32) * 0.9 + cv2.GaussianBlur(ov.astype(np.float32), (0, 0), 5) * 1.2 + (cv2.GaussianBlur(band, (0, 0), 5) * 0.5)[..., None] * np.array((255, 220, 150), np.float32) * (1.0 if tt > 0.4 else 0.0)
    frame[:] = np.clip(frame.astype(np.float32) + lay * op, 0, 255).astype(np.uint8)
    if tt < nl * 0.07 + 0.4 and int(t * 6.0) % 2 == 0:                                                                                     # curseur qui clignote pendant la frappe
        cx = int(x0 + ImageFont.truetype(HUD, PROTO_SIZE).getlength(PROTO[:n]) + 12); cv2.rectangle(frame, (cx, PROTO_CY - 80), (cx + 8, PROTO_CY + 80), tuple(int(c) for c in TXT_COL[::-1]), -1)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("words")
    ap.add_argument("--test", type=float, nargs="*"); a = ap.parse_args()
    blocks = build_blocks(a.words); ss = sessions(blocks); lw = lucas_words(blocks, ss)
    for s in ss: print(f"C {s[0]:6.2f}-{s[1]:6.2f}  {' '.join(w for w, _, _ in s[2])}")
    print(len(lw), "mots Lucas")

    def shot(fr, t):
        draw_lucas(fr, lw, t)
        for s in ss: draw_screen(fr, s, t)
        draw_protocole(fr, t)
        return fr
    if a.test:
        tiles = []
        for t in a.test:
            p = __import__("subprocess").run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", a.src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
            fr = np.frombuffer(p, np.uint8).reshape(H, W, 3).copy(); fr = shot(fr, t); im = cv2.resize(fr, (540, 960)); cv2.putText(im, f"{t:.2f}", (8, 26), 0, 0.8, (255, 255, 0), 2); tiles.append(im)
        cols = min(4, len(tiles)); rows = [np.concatenate(tiles[r:r + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[r:r + cols])), axis=1) for r in range(0, len(tiles), cols)]
        cv2.imwrite(a.out, np.concatenate(rows, axis=0), [cv2.IMWRITE_JPEG_QUALITY, 92]); print("ok", a.out); return
    import subprocess
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", a.src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", a.src, "-map", "0:v", "-map", "1:a",
                            "-c:v", "libx264", "-crf", os.environ.get("QCRF", "17"), "-preset", os.environ.get("QPRESET", "slow"), "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    fi = 0; n = W * H * 3
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n: break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); enc.stdin.write(shot(fr, fi / FPS).tobytes()); fi += 1
    enc.stdin.close(); enc.wait(); dec.wait(); print("ok", a.out, fi, "images")


if __name__ == "__main__":
    main()
