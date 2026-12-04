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
L_SIZE, L_CX, L_CY = 120, 560, 1010            # Lucas : taille, centre du mot
SCR = dict(cx=676, cy=985, w=350, h=120)       # écran de Claude (centre, taille) : petit, juste devant sa bouche (bouche ≈ (908, 985)), sous les cartes
MOUTH = (884, 985)                              # bout du petit trait qui relie l'écran à sa bouche
CYAN, WHITE = (150, 215, 255), (255, 255, 255); TXT = 31          # bleu clair
FILL_TOP, FILL_BOT = (100, 198, 255), (48, 146, 252)                # RGB du verre : bleu clair
OPEN, CLOSE, PRE, POST = 0.20, 0.16, 0.14, 0.40   # ouverture, fermeture, avance sur la 1re parole, maintien après la dernière


def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


# ------------------------------------------------------------------ Lucas : un mot à la fois
_lc = {}


def lucas_img(w):
    if w in _lc: return _lc[w]
    f = ImageFont.truetype(SERIF, L_SIZE); P = 50; tw = int(f.getlength(w)) + 2 * P; th = int(L_SIZE * 1.6)
    org = (P, th // 2)
    sh = Image.new("L", (tw, th), 0); ImageDraw.Draw(sh).text((org[0], org[1] + 5), w, font=f, fill=255, anchor="lm", stroke_width=2, stroke_fill=255)
    sh = np.array(sh.filter(ImageFilter.GaussianBlur(7)), np.float32) / 255.0 * 0.55
    tx = Image.new("L", (tw, th), 0); ImageDraw.Draw(tx).text(org, w, font=f, fill=255, anchor="lm", stroke_width=1, stroke_fill=255)   # léger épaississement : trait de la référence
    tx = np.array(tx, np.float32) / 255.0
    a = tx + sh * (1 - tx); rgb = np.zeros((th, tw, 3), np.float32) + 255.0 * tx[..., None] / np.maximum(a, 1e-3)[..., None]
    _lc[w] = np.dstack([np.clip(rgb, 0, 255), a * 255.0]).astype(np.float32); return _lc[w]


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
            u = (t - a) / 0.09; paste(frame, lucas_img(w), L_CX, L_CY, 0.80 + 0.20 * ease_out_back(u), clamp((t - a) / 0.05) * clamp((b - t) / 0.05)); return


# ------------------------------------------------------------------ Claude : écran holographique
_cache = {}


def base_panel():
    """écran de verre bleu translucide : lueur cyan, fond bleu nuit léger, trame fine, liseré lumineux, coins repérés -> RGBA float (h, w, 4), non prémultiplié."""
    if "panel" in _cache: return _cache["panel"]
    w, h = SCR["w"], SCR["h"]; k = 3; m = 26; Wk, Hk = (w + 2 * m) * k, (h + 2 * m) * k; box = [m * k, m * k, (m + w) * k, (m + h) * k]; R = 18 * k

    def mask(draw):
        im = Image.new("L", (Wk, Hk), 0); draw(ImageDraw.Draw(im)); return np.array(im, np.float32) / 255.0
    glow = np.array(Image.fromarray((mask(lambda d: d.rounded_rectangle(box, R, outline=255, width=5 * k)) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10 * k)), np.float32) / 255.0
    body = mask(lambda d: d.rounded_rectangle(box, R, fill=255)); rim = mask(lambda d: d.rounded_rectangle(box, R, outline=255, width=2 * k))
    x0, y0, x1, y1 = box; L = 36 * k

    def corners(d):
        for cx, cy, sx, sy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
            d.line([(cx, cy + sy * 2 * k), (cx + sx * L, cy + sy * 2 * k)], fill=255, width=4 * k); d.line([(cx + sx * 2 * k, cy), (cx + sx * 2 * k, cy + sy * L)], fill=255, width=4 * k)
    br = mask(corners)
    yy = np.linspace(0, 1, Hk, dtype=np.float32)[:, None, None]
    fill = np.float32(FILL_TOP[::-1]) * (1 - yy) + np.float32(FILL_BOT[::-1]) * yy                                                 # BGR : bleu clair, un peu plus clair en haut
    scan = 0.5 + 0.5 * np.sin(np.arange(Hk, dtype=np.float32)[:, None] * (2 * math.pi / (3.6 * k)))
    layers = [(np.float32(CYAN[::-1]), np.clip(glow * 0.80, 0, 1)), (fill, body * (0.80 + 0.07 * scan)), (np.float32(WHITE[::-1]), rim * 0.95), (np.float32(WHITE[::-1]), br)]
    pm = np.zeros((Hk, Wk, 3), np.float32); al = np.zeros((Hk, Wk), np.float32)
    for col, a in layers:
        a3 = a[..., None] if a.ndim == 2 else a; pm = col * a3 + pm * (1 - a3); al = a + al * (1 - a)
    rgb = pm / np.maximum(al, 1e-3)[..., None]
    out = cv2.resize(np.dstack([rgb, al * 255.0]).astype(np.float32), (w + 2 * m, h + 2 * m), interpolation=cv2.INTER_AREA)
    _cache["panel"] = out; _cache["m"] = m; return out


def text_word(w):
    """mot blanc, avec une ombre bleu foncé douce pour rester lisible sur le verre bleu clair (RGBA float, non prémultiplié)."""
    k = ("tw", w)
    if k in _cache: return _cache[k]
    f = ImageFont.truetype(SANS, TXT); P = 18; tw = int(f.getlength(w)) + 2 * P; th = TXT + 2 * P
    m = Image.new("L", (tw, th), 0); ImageDraw.Draw(m).text((P, th // 2), w, font=f, fill=255, anchor="lm"); m = np.array(m, np.float32) / 255.0
    sh = Image.new("L", (tw, th), 0); ImageDraw.Draw(sh).text((P, th // 2 + 2), w, font=f, fill=255, anchor="lm", stroke_width=1, stroke_fill=255)
    sh = np.clip(cv2.GaussianBlur(np.array(sh, np.float32) / 255.0, (0, 0), 2.6) * 1.5, 0, 1) * 0.75
    a = m + sh * (1 - m); c = (np.float32([150, 70, 15]) * (sh * (1 - m))[..., None] + np.float32(WHITE[::-1]) * m[..., None]) / np.maximum(a, 1e-3)[..., None]
    _cache[k] = np.dstack([np.clip(c, 0, 255), a * 255.0]).astype(np.float32); return _cache[k]


def label_img():
    if "label" in _cache: return _cache["label"]
    f = ImageFont.truetype(SANS, 13); s = "C L A U D E"; P = 14; tw = int(f.getlength(s)) + 2 * P
    m = Image.new("L", (tw, 40), 0); ImageDraw.Draw(m).text((P, 20), s, font=f, fill=255, anchor="lm"); m = np.array(m, np.float32) / 255.0
    g = np.clip(cv2.GaussianBlur(m, (0, 0), 4) * 1.4, 0, 1); a = np.clip(m + g * 0.5, 0, 1)
    _cache["label"] = np.dstack([np.zeros((40, tw, 3), np.float32) + np.float32(WHITE[::-1]), a * 255.0]).astype(np.float32); return _cache["label"]


def sessions(blocks):
    """sessions de parole de Claude : blocs « C » consécutifs (écart < 0,5 s) -> (début, fin, [(mot, début, fin)])."""
    S = []
    for who, a, b, words in blocks:
        if who != "C": continue
        if S and a - S[-1][1] < 0.5: S[-1][1] = max(S[-1][1], b); S[-1][2].extend(words)
        else: S.append([a, b, list(words)])
    out = []
    for a, b, ws in S:                                                   # début / fin réels = premier mot / dernier mot
        out.append((ws[0][1], ws[-1][2], ws))
    return out


def wrap(words, maxw):
    f = ImageFont.truetype(SANS, TXT); sp = f.getlength(" "); rows = [[]]; x = 0.0
    for i, (w, a, b) in enumerate(words):
        lw = f.getlength(w)
        if rows[-1] and x + sp + lw > maxw: rows.append([]); x = 0.0
        x += (sp if rows[-1] else 0.0) + lw; rows[-1].append(i)
    return rows


def draw_screen(frame, sess, t):
    a0, b0, words = sess; ta, tb = a0 - PRE, b0 + POST
    if not (ta <= t < tb + CLOSE): return
    op = clamp((t - ta) / OPEN); cl = 1.0 - clamp((t - tb) / CLOSE); s = ease_out_back(op) if op < 1 else 1.0; s = min(1.0, s) * cl
    if s <= 0.02: return
    base = base_panel(); m = _cache["m"]; m_ = m; w, h = SCR["w"], SCR["h"]; P = base.copy()
    rows = wrap(words, w - 44); f = ImageFont.truetype(SANS, TXT); sp = f.getlength(" "); lh = 38
    tot = len(rows) * lh; y0 = m + 22 + (h - 22 - tot) / 2 + lh / 2 - 1                         # sous l'étiquette, texte centré dans le reste de l'écran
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
        cxk, cyk = int(last_on[0] + 8), int(last_on[1]); cv2.rectangle(P, (cxk, cyk - 14), (cxk + 3, cyk + 14), (*WHITE[::-1], 255), -1)
    lab = label_img(); hh, ww = lab.shape[:2]; lx, ly = m + 10, m + 15 - hh // 2 + 2
    dst = P[ly:ly + hh, lx:lx + ww]; sl = lab[..., 3:4] / 255.0 * 0.9; da = dst[..., 3:4] / 255.0; oa = sl + da * (1 - sl)
    dst[..., :3] = (lab[..., :3] * sl + dst[..., :3] * da * (1 - sl)) / np.maximum(oa, 1e-3); dst[..., 3:4] = oa * 255.0
    pulse = 0.55 + 0.45 * math.sin(t * 7.0); cv2.circle(P, (int(m + w - 18), int(m + 16)), 4, (*WHITE[::-1], 255.0 * pulse), -1, cv2.LINE_AA)          # voyant « en ligne »
    yb_ = (t * 0.55 % 1.0) * (h + 40) - 20; bb = np.exp(-((np.arange(P.shape[0], dtype=np.float32) - m - yb_) / 14.0) ** 2)[:, None]                       # bande de lumière qui balaie l'écran
    inside = (P[..., 3:4] > 20).astype(np.float32); P[..., :3] = np.clip(P[..., :3] + (bb * 55.0)[..., None] * inside, 0, 255); P[..., 3:4] = np.clip(P[..., 3:4] + (bb * 38.0)[..., None] * inside, 0, 255)
    sy = max(0.04, s); P = cv2.resize(P, (P.shape[1], max(2, int(P.shape[0] * sy))), interpolation=cv2.INTER_LINEAR)
    fl = 1.0 - 0.04 * (math.sin(t * 53.0) > 0.7) + (0.5 * math.exp(-((t - ta) / 0.08) ** 2))                                                       # scintillement + éclat à l'ouverture
    al = clamp(s * 3.0) * (1.0 if cl >= 1 else cl)
    hh, ww = P.shape[:2]; x0, y0 = int(round(SCR["cx"] - ww / 2)), int(round(SCR["cy"] - hh / 2)); xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + ww), min(H, y0 + hh)
    if xb <= xa or yb <= ya: return
    sl = P[ya - y0:yb - y0, xa - x0:xb - x0]; a_ = sl[..., 3:4] / 255.0 * al; roi = frame[ya:yb, xa:xb].astype(np.float32)
    if cl >= 1.0 and s >= 0.99:                                                                            # petit trait lumineux de l'écran vers sa bouche
        ex = x0 + ww - m_ + 1; ln = np.zeros((H, W), np.float32); cv2.line(ln, (int(ex), int(SCR["cy"])), (int(MOUTH[0]), int(MOUTH[1])), 1.0, 2, cv2.LINE_AA); cv2.circle(ln, (int(MOUTH[0]), int(MOUTH[1])), 4, 1.0, -1, cv2.LINE_AA)
        lg = (ln + 1.8 * cv2.GaussianBlur(ln, (0, 0), 4))[..., None] * clamp((t - ta) / 0.25) * 0.9; fr_ = frame.astype(np.float32); fr_ += lg * np.float32(WHITE[::-1]) * 0.85; frame[:] = np.clip(fr_, 0, 255).astype(np.uint8)
    rgb = np.clip(sl[..., :3] * min(fl, 1.25) + 90.0 * (fl - 1.0 if fl > 1.0 else 0.0), 0, 255)
    frame[ya:yb, xa:xb] = np.clip(roi * (1 - a_) + rgb * a_, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("words")
    ap.add_argument("--test", type=float, nargs="*"); a = ap.parse_args()
    blocks = ST.align(ST.PARIS, a.words); ss = sessions(blocks); lw = lucas_words(blocks, ss)
    for s in ss: print(f"C {s[0]:6.2f}-{s[1]:6.2f}  {' '.join(w for w, _, _ in s[2])}")
    print(len(lw), "mots Lucas")

    def shot(fr, t):
        draw_lucas(fr, lw, t)
        for s in ss: draw_screen(fr, s, t)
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
                            "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
    fi = 0; n = W * H * 3
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n: break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); enc.stdin.write(shot(fr, fi / FPS).tobytes()); fi += 1
    enc.stdin.close(); enc.wait(); dec.wait(); print("ok", a.out, fi, "images")


if __name__ == "__main__":
    main()
