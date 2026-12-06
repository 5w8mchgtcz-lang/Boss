"""Reel Instagram 4K (2160x3840) @nosleepinboy, DA noir / rouge / or (+ vert pour l'argent).

A partir de la vidéo Shopify (rush 576x1024 avec sous-titres incrustés et hologramme) :
  - montage resserré (12 plans) coupé dans les silences de la voix ;
  - sous-titres « un mot à la fois » repris tels quels de jarvis/soustitres2.py (Instrument Serif blanc, ombre douce, pop) ;
  - anciens sous-titres incrustés effacés mot par mot (inpainting limité aux lettres, la bouche n'est jamais touchée) ;
  - l'hologramme de Claude et ses cartes restent à l'image quand Claude parle ;
  - lumière studio : key light chaude sur le visage, décor qui tombe dans le noir, bloom + reflets anamorphiques sur les lampes ;
  - fenêtres B-roll : plans Artlist du compte (<clips>/<nom>.mp4, ou .png pour une image fixe posée comme une page), sinon un fond bokeh ;
  - hook (titre d'ouverture) et CTA « PROTOCOLE » dans la DA ;
  - transitions (punch-in, whip, flash doré) et bruitages Artlist calés sur l'image ;
  - musique Artlist avec ducking sous la voix, -14 LUFS.

usage : python3 reel4k.py SRC.mp4 WORDS.json SONS_DIR FONTS_DIR OUT.mp4 --plan PLAN.json [--clips DIR] [--sr MODELE.onnx] [--test t1 t2 ...] [--half]
  WORDS.json : [[mot, début, fin], ...] (faster-whisper, temps de SRC : insta/transcribe.py)
  PLAN.json  : le montage de CETTE vidéo (plans, hook, CTA, mots forts, bruitages) : voir insta/plans/ et insta/METHODE.md
  SONS_DIR   : whoosh1/2/3, boom, hit, ice, cash, riser, typing, pop, ping, shutter (.aac) + music.aac
  --test     : planche contact (jpg) aux temps donnés (temps du Reel) au lieu de la vidéo
  --half     : rendu 1080x1920 (aperçu rapide)
"""
import argparse, json, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FPS = 30
SW, SH = 576, 1024                      # rush source
PW, PH = 1080, 1920                     # résolution de travail (image)
NOIR, ROUGE, OR, OR_CLAIR, VERT, IVOIRE = (11, 10, 9), (200, 16, 46), (201, 162, 74), (226, 196, 122), (47, 191, 113), (242, 235, 221)

# ------------------------------------------------------------------ montage (lu dans le plan JSON de la vidéo)
# segs : (a, b) dans le rush, mode d'image, zoom, indices des mots ; options : face, clip, still, money, check, cta, kill, sfx
# mode : "full" = plan entier ; "crop" = recadré (fenêtre CROP du rush) ; "broll" = fenêtre B-roll (<clips>/<clip>.mp4|.png)
CROP = (0, 0, 0)
SEGS, FIX, HOOK, HOOK_TAG, HOOK_DUR, CTA, EMPH, WORD_SFX, MUSIC, OLD_SUBS = [], {}, [], "", 3.4, {}, (), {}, {}, []
LAYOUT = dict(sub_y=1010 / 1920, handle_y=1 - 330 / 1920, key=1.0)   # key : force de la key light (baisser si le visage est déjà éclairé)              # hauteur des sous-titres et de la signature (fraction de l'image)
FACE = {"full": (0.20, 0.42), "crop": (0.30, 0.30)}                    # visage par défaut dans le rush (fraction), remplacé par plan["face"]
CTA_T = 0.0


def load_plan(path):
    """charge le plan de montage de la vidéo dans les réglages du module."""
    global CROP, SEGS, FIX, HOOK, HOOK_TAG, HOOK_DUR, CTA, EMPH, WORD_SFX, MUSIC, OLD_SUBS, FACE
    P = json.load(open(path))
    SEGS = [{k: (tuple(v) if k in ("w", "face") else v) for k, v in g.items() if not k.startswith("_")} for g in P["segs"]]
    for g in SEGS:
        if "kill" in g: g["kill"] = [tuple(r) for r in g["kill"]]
    W0 = P.get("crop")
    CROP = tuple(W0) if W0 else (0, 0, SW)
    FIX = {int(k): v for k, v in P.get("fix", {}).items()}
    hk = P.get("hook", {}); HOOK = [(t, bool(k)) for t, k in hk.get("lines", [])]; HOOK_TAG = hk.get("tag", ""); HOOK_DUR = hk.get("dur", 3.4)
    CTA = dict(top="commente", word="PROTOCOLE", bottom="je t'envoie le guide", y=1010 / 1920); CTA.update(P.get("cta", {}))
    LAYOUT.update(P.get("layout", {}))
    if P.get("face"): FACE = {"full": tuple(P["face"]), "crop": tuple(P["face"])}
    EMPH = tuple(P.get("emph", ())); WORD_SFX = P.get("word_sfx", {})
    MUSIC = dict(file="music.aac", start=0.0, gain=0.26); MUSIC.update(P.get("music", {}))
    OLD_SUBS = P.get("old_subs", [])


def probe_size(src):
    """résolution du rush (largeur, hauteur)."""
    global SW, SH
    o = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height:stream_side_data=rotation",
                                   "-of", "json", src], capture_output=True, text=True).stdout)["streams"][0]
    SW, SH = int(o["width"]), int(o["height"])
    if any(abs(int(d.get("rotation", 0))) % 180 == 90 for d in o.get("side_data_list", [])): SW, SH = SH, SW   # vidéo de téléphone tournée


def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.2 * (u - 1) ** 3 + 1.2 * (u - 1) ** 2


def ease_out(u): u = min(1.0, max(0.0, u)); return 1 - (1 - u) ** 3


def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))


# ------------------------------------------------------------------ timeline du Reel
def emph_times(tl, disp):
    """mots forts -> zoom sec + bruitage ; jamais collé à une coupe, au moins 0,7 s entre deux."""
    cuts = [g["t0"] for g in tl[1:]]; out = []
    for w, a, b in disp:
        k = w.lower().strip(".,!?'")
        if not any(k.startswith(e) for e in EMPH): continue
        g = next((g for g in tl if g["t0"] <= a < g["t1"]), None)
        if g is None or g.get("cta") is not None and a >= g["cta"] + g["shift"] - 0.5: continue
        if a < HOOK_DUR * 0.25: continue
        if any(-0.25 < a - c < 0.30 for c in cuts) or (out and a - out[-1] < 0.7): continue
        out.append(a)
    return out


def emph_scale(t, ems, seg):
    """zoom d'emphase : attaque sèche (2 images), puis relâche lente jusqu'à la moitié ; remis à zéro à la coupe."""
    a = max((e for e in ems if seg["t0"] <= e <= t), default=None)
    if a is None: return 1.0, 0.0
    u = t - a; att = ease_out(u / 0.07); rel = 1 - 0.5 * ease_out(clamp((u - 0.07) / 0.9))
    return 1 + 0.12 * att * rel, clamp(1 - u / 0.07)


def build_timeline(words):
    tl, t = [], 0.0
    for s in SEGS:
        n = int(round((s["b"] - s["a"]) * FPS)); seg = dict(s); seg["t0"] = t; seg["n"] = n; seg["t1"] = t + n / FPS
        seg["shift"] = t - s["a"]; tl.append(seg); t += n / FPS
    total = t
    # mots affichés (temps du Reel), apostrophes et tirets recollés au mot précédent
    out = []
    for seg in tl:
        i0, i1 = seg["w"]
        for i in range(i0, i1 + 1):
            w, a, b = words[i]; w = FIX.get(i, w)
            a, b = clamp(a + seg["shift"], seg["t0"], seg["t1"]), clamp(b + seg["shift"], seg["t0"], seg["t1"])
            if w == "" or (w[:1] in "'-" and out):
                if out: out[-1][0] += w; out[-1][2] = b
                continue
            out.append([w, a, b])
    disp = []
    for i, (w, a, b) in enumerate(out):
        nxt = out[i + 1][1] if i + 1 < len(out) else 1e9
        end = nxt if nxt - b <= 0.30 else b + 0.30
        disp.append((w, a, max(end, a + 0.10)))
    return tl, total, disp


# ------------------------------------------------------------------ polices et textes
class Fonts:
    def __init__(self, d):
        self.serif = f"{d}/instrument-serif/package/files/instrument-serif-latin-400-normal.woff"
        self.serif_i = f"{d}/instrument-serif/package/files/instrument-serif-latin-400-italic.woff"
        self.big = f"{d}/big-shoulders-display/package/files/big-shoulders-display-latin-900-normal.woff"
        self.mono = f"{d}/jetbrains-mono/package/files/jetbrains-mono-latin-700-normal.woff"


_lc = {}


def lucas_img(F, w, size):
    """copie exacte du rendu des sous-titres aimés (jarvis/soustitres2.py, lucas_img) ; RGBA float32, RGB non prémultiplié."""
    key = (w, size)
    if key in _lc: return _lc[key]
    f = ImageFont.truetype(F.serif, size); P = int(size * 0.42); tw = int(f.getlength(w)) + 2 * P; th = int(size * 1.6); k = size / 120.0
    org = (P, th // 2)
    sh = Image.new("L", (tw, th), 0); ImageDraw.Draw(sh).text((org[0], org[1] + 5 * k), w, font=f, fill=255, anchor="lm", stroke_width=max(1, round(2 * k)), stroke_fill=255)
    sh = np.array(sh.filter(ImageFilter.GaussianBlur(7 * k)), np.float32) / 255.0 * 0.62
    tx = Image.new("L", (tw, th), 0); ImageDraw.Draw(tx).text(org, w, font=f, fill=255, anchor="lm", stroke_width=max(1, round(k)), stroke_fill=255)
    tx = np.array(tx, np.float32) / 255.0
    a = tx + sh * (1 - tx); rgb = np.zeros((th, tw, 3), np.float32) + 255.0 * tx[..., None] / np.maximum(a, 1e-3)[..., None]
    _lc[key] = np.dstack([np.clip(rgb, 0, 255), a * 255.0]).astype(np.float32); return _lc[key]


def paste(frame, rgba, cx, cy, scale=1.0, alpha=1.0):
    """colle une image RGBA (RGB non prémultiplié, float32) centrée en (cx, cy) sur frame (RGB float32)."""
    if alpha <= 0.01: return
    if abs(scale - 1.0) > 1e-3:
        rgba = cv2.resize(rgba, (max(2, int(rgba.shape[1] * scale)), max(2, int(rgba.shape[0] * scale))), interpolation=cv2.INTER_LINEAR)
    H, W = frame.shape[:2]; h, w = rgba.shape[:2]; x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0]; al = s[..., 3:4] / 255.0 * alpha
    frame[ya:yb, xa:xb] = frame[ya:yb, xa:xb] * (1 - al) + s[..., :3] * al


def text_layer(lines, W):
    """lines : liste de (texte, police, taille, couleur RGB, fond RGB|None, x_centre|None, y) -> RGBA float32 pleine largeur W, avec ombre."""
    hmax = max(y for *_, y in lines) + 400
    im = Image.new("RGBA", (W, hmax), (0, 0, 0, 0)); d = ImageDraw.Draw(im); boxes = Image.new("RGBA", (W, hmax), (0, 0, 0, 0)); db = ImageDraw.Draw(boxes)
    for txt, font, size, col, bg, cx, y in lines:
        f = ImageFont.truetype(font, size); tw = f.getlength(txt); x = (W - tw) / 2 if cx is None else cx - tw / 2
        if bg is not None:
            asc, desc = f.getmetrics(); pad = size * 0.16
            db.rectangle([x - pad * 1.4, y - asc * 0.80 - pad, x + tw + pad * 1.4, y + desc * 0.15 + pad * 0.9], fill=bg + (255,))
        d.text((x, y), txt, font=f, fill=col + (255,), anchor="ls")
    lay = Image.alpha_composite(boxes, im); a = np.array(lay, np.float32)
    sh = cv2.GaussianBlur(a[..., 3], (0, 0), W / 140.0) * 0.55
    sh = np.roll(sh, int(W / 220), axis=0)
    al = a[..., 3] / 255.0; sha = sh / 255.0 * (1 - al)
    out_a = al + sha; rgb = a[..., :3] * (al / np.maximum(out_a, 1e-4))[..., None]
    return np.dstack([rgb, out_a * 255.0]).astype(np.float32)


# ------------------------------------------------------------------ image : nettoyage du rush
def read_segment(src, a, n):
    p = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-i", src, "-vf", f"fps={FPS}", "-frames:v", str(n), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                       capture_output=True).stdout                      # 30 i/s quelle que soit la cadence du téléphone (60, 24, variable)
    k = len(p) // (SW * SH * 3); fr = np.frombuffer(p[: k * SW * SH * 3], np.uint8).reshape(k, SH, SW, 3)
    if k < n: fr = np.concatenate([fr, np.repeat(fr[-1:], n - k, 0)])
    return fr


def text_mask(band):
    """lettres blanches de l'ancien sous-titre dans une bande : blanc pur, peu saturé, regroupé en un mot de faible hauteur.
    Les dents, les reflets et les mèches ne forment pas de mot : ils ne sont pas touchés."""
    mn = band.min(2).astype(np.int16); mx = band.max(2).astype(np.int16)
    core = ((mn > 175) & (mx - mn < 55)).astype(np.uint8)
    word = cv2.dilate(core, np.ones((5, 17), np.uint8))
    k, lab, st, _ = cv2.connectedComponentsWithStats(word)
    keep = np.zeros(k, bool)
    for i in range(1, k):
        x, y, w, h, _a = st[i]
        npx = int(core[lab == i].sum())
        keep[i] = npx >= 25 and 8 <= h <= 60 and w >= 14 and w / h >= 0.9
    m = (keep[lab] & (core > 0)).astype(np.uint8) * 255
    return cv2.dilate(m, np.ones((7, 7), np.uint8))


OLD = {}                                  # mots de la transcription + police : pour retrouver les anciens sous-titres incrustés


def _word_tmpl(w):
    """forme du mot dans la police des sous-titres (taille 120 à 1080 de large), recadrée au plus près."""
    if w not in OLD.setdefault("tm", {}):
        f = ImageFont.truetype(OLD["F"].serif, 120); P = 20; tw = int(f.getlength(w)) + 2 * P
        im = Image.new("L", (tw, 150), 0); ImageDraw.Draw(im).text((P, 75), w, font=f, fill=255, anchor="lm", stroke_width=1, stroke_fill=255)
        a = np.array(im); ys, xs = np.where(a > 0)
        OLD["tm"][w] = a[max(0, ys.min() - 4):ys.max() + 5, max(0, xs.min() - 4):xs.max() + 5].astype(np.float32)
    return OLD["tm"][w]


def _old_words(t):
    ws, c = OLD["words"], []
    for i, (w, a, b) in enumerate(ws):
        if a - 0.35 <= t <= b + 0.45:
            c.append(w)
            if i + 1 < len(ws) and ws[i + 1][0][:1] in "'-": c.append(w + ws[i + 1][0])
            if w[:1] in "'-" and i > 0: c.append(ws[i - 1][0] + w)
    return c


def old_sub_mask(fr, src_t, y0, y1, scales):
    """retrouve l'ancien sous-titre par sa forme exacte (mot prononcé à ce moment-là, même police) : masque des lettres seules."""
    g = fr[y0:y1].min(2).astype(np.float32); best = (0.0, None)
    for w in _old_words(src_t):
        T = _word_tmpl(w)
        for sc in scales:
            Ts = cv2.resize(T, (max(3, int(T.shape[1] * sc)), max(3, int(T.shape[0] * sc))), interpolation=cv2.INTER_AREA)
            if Ts.shape[0] >= g.shape[0] or Ts.shape[1] >= g.shape[1]: continue
            _, mv, _, ml = cv2.minMaxLoc(cv2.matchTemplate(g, Ts, cv2.TM_CCOEFF_NORMED))
            if mv > best[0]: best = (mv, (Ts, ml))
    m = np.zeros(g.shape, np.uint8)
    if best[0] < 0.55: return m, best[0]
    Ts, (x, y) = best[1]; h, w = Ts.shape
    m[y:y + h, x:x + w] = (Ts > 40).astype(np.uint8) * 255
    return cv2.dilate(m, np.ones((5, 5), np.uint8)), best[0]


def text_mask(band):
    """repli : lettres blanches regroupées en un mot de faible hauteur (dents, reflets et mèches ne forment pas de mot)."""
    mn = band.min(2).astype(np.int16); mx = band.max(2).astype(np.int16)
    core = ((mn > 175) & (mx - mn < 55)).astype(np.uint8)
    word = cv2.dilate(core, np.ones((5, 17), np.uint8))
    k, lab, st, _ = cv2.connectedComponentsWithStats(word)
    keep = np.zeros(k, bool)
    for i in range(1, k):
        x, y, w, h, _a = st[i]
        keep[i] = int(core[lab == i].sum()) >= 25 and 8 <= h <= 60 and w >= 14 and w / h >= 0.9
    return cv2.dilate((keep[lab] & (core > 0)).astype(np.uint8) * 255, np.ones((7, 7), np.uint8))


def clean(fr, src_t, kill=()):
    """efface les anciens sous-titres incrustés (uniquement les lettres : la bouche n'est jamais touchée) + zones à supprimer.
    Bandes lues dans le plan (old_subs) : t = [début, fin] dans le rush, y = bande (fraction de la hauteur), scales = taille du mot."""
    mask = np.zeros((SH, SW), np.uint8)
    for z in OLD_SUBS:
        if not z["t"][0] <= src_t <= z["t"][1]: continue
        y0, y1 = int(z["y"][0] * SH), int(z["y"][1] * SH)
        m, sc = old_sub_mask(fr, src_t, y0, y1, np.arange(z["scales"][0], z["scales"][1], 0.02) * SW / 576) if OLD else (None, 0)
        if sc >= 0.55: mask[y0:y1] |= m
        elif src_t < z.get("fallback_until", -1): mask[y0:y1] |= text_mask(fr[y0:y1])
    for (xa, ya, xb, yb) in kill: mask[ya:yb, xa:xb] = 255
    if mask.any(): fr = cv2.inpaint(np.ascontiguousarray(fr), mask, 5, cv2.INPAINT_TELEA)
    return fr


def view_matrix(mode, z, face):
    """matrice affine rush (576x1024) -> image de travail PW x PH."""
    if mode == "full": x0, y0, w = 0.0, 0.0, float(SW)
    else: x0, y0, w = map(float, CROP)
    h = w * 16 / 9; fx, fy = x0 + face[0] * w, y0 + face[1] * h
    w2, h2 = w / z, h / z; cx = clamp(fx, x0 + w2 / 2, x0 + w - w2 / 2); cy = clamp(fy, y0 + h2 / 2, y0 + h - h2 / 2)
    return np.float32([[PW / w2, 0, -(cx - w2 / 2) * PW / w2], [0, PH / h2, -(cy - h2 / 2) * PH / h2]])


# ------------------------------------------------------------------ super-résolution (Real-ESRGAN general x4v3, ONNX, CPU)
_SRM = {}


def sr_session(path):
    if "s" not in _SRM:
        import onnxruntime as ort
        o = ort.SessionOptions(); o.intra_op_num_threads = int(os.environ.get("SR_THREADS", "2"))
        _SRM["s"] = ort.InferenceSession(path, o, providers=["CPUExecutionProvider"])
    return _SRM["s"]


def super_res(fr, path):
    """rush 576x1024 -> 2304x4096 (float32 RGB 0..255). Mélangé à 35 % d'agrandissement classique : net sans effet « plastique »."""
    s = sr_session(path); x = fr.astype(np.float32).transpose(2, 0, 1)[None] / 255.0
    y = np.clip(s.run(None, {s.get_inputs()[0].name: x})[0][0].transpose(1, 2, 0), 0, 1) * 255.0
    lz = cv2.resize(fr, (y.shape[1], y.shape[0]), interpolation=cv2.INTER_LANCZOS4).astype(np.float32)
    return y * 0.65 + lz * 0.35


def face_px(mode, z, face):
    """position du visage dans l'image de travail (pixels), après recadrage et zoom : la lumière et les zooms le suivent."""
    if abs(z - 1.0) < 1e-3 and mode == "full": return (face[0] * PW, face[1] * PH)
    if mode == "full": x0, y0, w = 0.0, 0.0, float(SW)
    else: x0, y0, w = map(float, CROP)
    h = w * 16 / 9; M = view_matrix(mode, z, face)
    return tuple(M @ np.float32([x0 + face[0] * w, y0 + face[1] * h, 1.0]))


def frame_view(fr, mode, z, face):
    """recadrage 9:16 dans le rush -> image de travail PW x PH (float32 RGB 0..255)."""
    if mode == "full": x0, y0, w = 0.0, 0.0, float(SW)
    else: x0, y0, w = map(float, CROP)
    h = w * 16 / 9; fx, fy = x0 + face[0] * w, y0 + face[1] * h
    w2, h2 = w / z, h / z; cx = clamp(fx, x0 + w2 / 2, x0 + w - w2 / 2); cy = clamp(fy, y0 + h2 / 2, y0 + h - h2 / 2)
    M = np.float32([[PW / w2, 0, -(cx - w2 / 2) * PW / w2], [0, PH / h2, -(cy - h2 / 2) * PH / h2]])
    return cv2.warpAffine(fr, M, (PW, PH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT).astype(np.float32)


def bokeh_bg(fr):
    """fond de secours d'une fenêtre B-roll : le décor (auvent rouge, lampes) très flou, hologramme cyan éteint."""
    im = cv2.resize(fr, (PW // 4, PH // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    hsv = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    cy = ((hsv[..., 0] > 80) & (hsv[..., 0] < 115) & (hsv[..., 1] > 50)).astype(np.float32)
    wh = ((hsv[..., 1] < 70) & (hsv[..., 2] > 150)).astype(np.float32)          # cartes blanches de l'ancien montage
    cy = cv2.GaussianBlur(np.maximum(cy, wh), (0, 0), 6); im = im * (1 - 0.92 * np.clip(cy * 2, 0, 1))[..., None]
    im = cv2.GaussianBlur(im, (0, 0), 7); im = cv2.resize(im, (PW, PH), interpolation=cv2.INTER_CUBIC)
    return im * 0.72


_caps = {}


def _fill(f):
    h, w = f.shape[:2]; k = max(PW / w, PH / h)
    f = cv2.resize(f, (int(w * k + .5), int(h * k + .5)), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_LANCZOS4)
    y0, x0 = (f.shape[0] - PH) // 2, (f.shape[1] - PW) // 2
    return f[y0:y0 + PH, x0:x0 + PW].astype(np.float32)


_card = {}


def page_card(img, u):
    """image fixe Artlist (visuel de la page) posée comme une page qui flotte : fond flou sombre, carte arrondie, ombre, Ken Burns."""
    if "bg" not in _card:
        _card["bg"] = night_grade(cv2.GaussianBlur(_fill(img), (0, 0), 30)) * 0.45
        h, w = img.shape[:2]; cw = int(PW * 0.62); ch = int(cw * h / w)
        card = cv2.resize(img, (cw, ch), interpolation=cv2.INTER_AREA) * 0.94
        r = int(34); a = np.zeros((ch, cw), np.uint8)
        cv2.rectangle(a, (r, 0), (cw - r, ch), 255, -1); cv2.rectangle(a, (0, r), (cw, ch - r), 255, -1)
        for (cx, cy) in ((r, r), (cw - r, r), (r, ch - r), (cw - r, ch - r)): cv2.circle(a, (cx, cy), r, 255, -1, cv2.LINE_AA)
        _card["card"], _card["alpha"] = card, a.astype(np.float32) / 255.0
    bg = _card["bg"].copy(); card, al = _card["card"], _card["alpha"]
    k = 0.94 + 0.08 * ease_out(u)                                            # la page arrive vers la caméra
    cw, ch = int(card.shape[1] * k), int(card.shape[0] * k)
    cd = cv2.resize(card, (cw, ch), interpolation=cv2.INTER_LINEAR); a = cv2.resize(al, (cw, ch))
    x0 = (PW - cw) // 2; y0 = int(PH * (0.285 - 0.01 * u)) - ch // 2
    sh = np.zeros((PH, PW), np.float32); sh[max(0, y0 + 40):y0 + ch + 40, max(0, x0):x0 + cw] = 1
    sh = cv2.GaussianBlur(sh, (0, 0), 40); bg *= (1 - 0.75 * sh)[..., None]                   # ombre portée
    ya, yb = max(0, y0), min(PH, y0 + ch); xa, xb = max(0, x0), min(PW, x0 + cw)
    a = a[ya - y0:yb - y0, xa - x0:xb - x0][..., None]
    bg[ya:yb, xa:xb] = bg[ya:yb, xa:xb] * (1 - a) + cd[ya - y0:yb - y0, xa - x0:xb - x0] * a
    return bg


def clip_frame(clips, name, tl):
    """image du plan Artlist <clips>/<nom>.mp4 (vidéo) ou .png/.jpg (image fixe), recadrée en 9:16."""
    if not clips: return None
    for ext in (".mp4", ".mov", ".png", ".jpg"):
        path = f"{clips}/{name}{ext}"
        if os.path.exists(path): break
    else: return None
    if ext in (".png", ".jpg"):
        if name not in _caps: _caps[name] = cv2.cvtColor(cv2.imread(path), cv2.COLOR_BGR2RGB).astype(np.float32)
        return _caps[name]
    if name not in _caps: _caps[name] = cv2.VideoCapture(path)
    c = _caps[name]; n = max(1, int(c.get(cv2.CAP_PROP_FRAME_COUNT))); fps = c.get(cv2.CAP_PROP_FPS) or 30
    c.set(cv2.CAP_PROP_POS_FRAMES, int(tl * fps) % n); ok, f = c.read()
    if not ok: return None
    return _fill(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))


# ------------------------------------------------------------------ lumière studio + étalonnage
def night_grade(im):
    """plans Artlist tournés en plein jour : exposition baissée, ciel bleu tiré vers l'ardoise, hautes lumières chaudes."""
    x = im / 255.0
    lum = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = lum + (x - lum) * 0.80                                               # moins de bleu ciel
    x = x * np.array([1.06, 0.98, 0.86], np.float32)                         # balance chaude (or)
    x = np.power(np.clip(x, 0, 1), 1.18) * 0.86                              # plus dense, plus nuit
    return np.clip(x * 255.0, 0, 255).astype(np.float32)


YY, XX = np.mgrid[0:PH, 0:PW].astype(np.float32)


def radial(cx, cy, rx, ry):
    return np.exp(-(((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2))


VIG = np.clip(1.0 - 0.55 * (((XX - PW / 2) / (PW * 0.75)) ** 2 + ((YY - PH * 0.45) / (PH * 0.70)) ** 2), 0.35, 1.0)


def studio_light(im, face_px, key=1.0):
    """key light chaude sur le visage, fill doux, décor qui tombe, bloom doré + reflets anamorphiques, noirs « nuit »."""
    x = im / 255.0
    if face_px is not None:
        fx, fy = face_px
        k = radial(fx + PW * 0.05, fy - PH * 0.01, PW * 0.30, PH * 0.17)          # key : légèrement de face-côté, au niveau du visage
        body = radial(fx + PW * 0.10, fy + PH * 0.20, PW * 0.55, PH * 0.30)       # fill sur le buste
        gain = (0.76 + 0.24 * np.maximum(body * 0.85, k)) * (1.0 + 0.42 * key * k)
        x = x * gain[..., None]
        x = x + (k * 0.045 * key)[..., None] * np.array([1.0, 0.78, 0.45], np.float32)   # chaleur de la key (or)
        rim = radial(fx - PW * 0.16, fy - PH * 0.06, PW * 0.10, PH * 0.16) * key       # contre-jour doré sur les tresses, côté lampes
        x = x + (rim * 0.05)[..., None] * np.array([1.0, 0.72, 0.38], np.float32) * np.clip(x.mean(2, keepdims=True) * 3, 0, 1)
        lc = cv2.GaussianBlur(x, (0, 0), PW * 0.012)                                # contraste local (clarté) sur le visage
        x = x + (x - lc) * (0.35 * k * key)[..., None]
    x = x * VIG[..., None]
    lum = x @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hi = np.clip((lum - 0.62) / 0.38, 0, 1) ** 1.5
    small = cv2.resize(hi, (PW // 4, PH // 4), interpolation=cv2.INTER_AREA)
    bloom = cv2.resize(cv2.GaussianBlur(small, (0, 0), 9), (PW, PH))
    streak = cv2.resize(cv2.GaussianBlur(small, (0, 0), sigmaX=60, sigmaY=1.2), (PW, PH))
    x = x + bloom[..., None] * np.array([0.55, 0.40, 0.20], np.float32) * 0.55 + streak[..., None] * np.array([0.95, 0.70, 0.35], np.float32) * 0.35
    # courbe en S douce, noirs relevés vers le noir nuit (#0B0A09), hautes lumières ivoire
    x = np.clip(x, 0, 1.4); x = x / (1 + 0.18 * x)
    x = 0.5 + (x - 0.5) * 1.12; x = np.clip(x, 0, 1)
    x = x * x * (3 - 2 * x) * 0.35 + x * 0.65
    lum = (x @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    x = lum + (x - lum) * 1.08                                                   # un peu plus de rouge / or
    base = np.array(NOIR, np.float32) / 255.0
    x = base + x * (1 - base)
    return np.clip(x * 255.0, 0, 255)


# ------------------------------------------------------------------ incrustations (dessinées en 4K)
class Overlays:
    def __init__(self, F, W, H):
        self.F, self.W, self.H, s = F, W, H, W / 1080.0
        self.s = s
        L = []; y = int(330 * s)
        if HOOK_TAG: L.append((HOOK_TAG, F.mono, int(40 * s), OR_CLAIR, NOIR, None, y))
        y += int(140 * s)
        for txt, key in HOOK:
            L.append((txt, F.big, int(112 * s), IVOIRE, ROUGE if key else None, None, y)); y += int(116 * s)
        self.hook = text_layer(L, W)
        cw = CTA["word"]; csz = int(min(200, 200 * 9 / max(9, len(cw))) * s)                 # mot du CTA : réduit s'il est long
        cy0 = CTA["y"] * 1920
        self.cta = text_layer([(CTA["top"], F.serif_i, int(84 * s), IVOIRE, None, None, int(cy0 * s)),
                               (cw, F.big, csz, OR_CLAIR, None, None, int((cy0 + 190) * s)),
                               (CTA["bottom"], F.serif_i, int(66 * s), IVOIRE, None, None, int((cy0 + 300) * s))], W)
        self.money = {}
        self.handle = text_layer([("@nosleepinboy", F.mono, int(28 * s), OR, None, None, int(60 * s))], W)

    def money_img(self, txt, sub="de marge"):
        if (txt, sub) not in self.money:
            s = self.s; L = [(txt, self.F.big, int(330 * s), VERT, None, None, int(380 * s))]
            if sub: L.append((sub, self.F.serif_i, int(84 * s), IVOIRE, None, None, int(500 * s)))
            self.money[(txt, sub)] = text_layer(L, self.W)
        return self.money[(txt, sub)]


def draw_check(fr, cx, cy, r, u, s):
    """coche verte dans un cercle (C'est envoyé)."""
    if u <= 0: return
    ov = np.zeros(fr.shape[:2], np.float32)
    cv2.circle(ov, (int(cx), int(cy)), int(r), 1.0, int(10 * s), cv2.LINE_AA)
    p = [(cx - r * .45, cy + r * .02), (cx - r * .12, cy + r * .34), (cx + r * .48, cy - r * .32)]
    k = clamp(u * 1.6)
    if k > 0:
        a = np.array(p[0]); b = np.array(p[1]); c = np.array(p[2])
        e1 = a + (b - a) * clamp(k * 2); cv2.line(ov, tuple(map(int, a)), tuple(map(int, e1)), 1.0, int(14 * s), cv2.LINE_AA)
        if k > .5: e2 = b + (c - b) * clamp((k - .5) * 2); cv2.line(ov, tuple(map(int, b)), tuple(map(int, e2)), 1.0, int(14 * s), cv2.LINE_AA)
    sc = 0.85 + 0.15 * ease_out_back(u * 3); M = cv2.getRotationMatrix2D((cx, cy), 0, sc); ov = cv2.warpAffine(ov, M, (fr.shape[1], fr.shape[0]))
    glow = cv2.GaussianBlur(ov, (0, 0), 18 * s)
    a = np.clip(ov, 0, 1)[..., None] * clamp(u * 4)
    fr[:] = fr * (1 - a) + np.array(VERT, np.float32) * a + glow[..., None] * np.array(VERT, np.float32) * 0.5 * clamp(u * 4)


# ------------------------------------------------------------------ rendu
def render(args):
    probe_size(args.src); load_plan(args.plan)
    if args.sr and SW >= 800:
        print(f"rush {SW}x{SH} : déjà net, agrandissement IA inutile (désactivé)"); args.sr = None
    words = json.load(open(args.words)); F = Fonts(args.fonts)
    OLD.update(F=F, words=words)
    tl, total, disp = build_timeline(words)
    W, H = (PW, PH) if args.half else (2160, 3840); s = W / 1080.0
    OV = Overlays(F, W, H)
    print(f"durée {total:.2f} s, {len(disp)} mots, {W}x{H}")
    for g in tl: print(f"  {g['t0']:6.2f}-{g['t1']:6.2f}  {g['mode']:5s} {g.get('clip') or (g.get('broll') or ('',))[0]}")
    cuts = [g["t0"] for g in tl[1:]]
    kinds = {}                                       # type de transition à chaque coupe
    for i, g in enumerate(tl[1:], 1):
        p = tl[i - 1]; kinds[round(g["t0"], 3)] = "whip" if (p["mode"] == "broll") != (g["mode"] == "broll") else "punch"
    grain = [np.random.default_rng(i).normal(0, 1, (H // 2, W // 2)).astype(np.float32) for i in range(6)]
    grain = [cv2.resize(g, (W, H), interpolation=cv2.INTER_LINEAR) * 4.0 for g in grain]
    DET = {}
    EMS = emph_times(tl, disp); print("zooms d'emphase :", " ".join(f"{e:.2f}" for e in EMS))

    def frame_at(seg, j, raw, bg_cache):
        t = seg["t0"] + j / FPS; src_t = seg["a"] + j / FPS
        mode = seg["mode"]; br = seg.get("broll"); clipname = seg.get("clip")
        if br and t >= br[1] + seg["shift"]: mode, clipname = "broll", br[0]
        if mode == "broll":
            c = clip_frame(args.clips, clipname, t - seg["t0"])
            if c is None:
                im = bokeh_bg(raw[j]); zz = 1.0 + 0.04 * (j / max(1, seg["n"]))
                M = cv2.getRotationMatrix2D((PW / 2, PH / 2), 0, zz); im = cv2.warpAffine(im, M, (PW, PH), borderMode=cv2.BORDER_REFLECT)
                return studio_light(im, None)
            u = j / max(1, seg["n"])
            if seg.get("still"): return studio_light(page_card(c, u), (PW * .5, PH * .30), key=0.5)
            zz = 1.0 + 0.05 * u; M = cv2.getRotationMatrix2D((PW / 2, PH / 2), 0, zz)
            c = night_grade(cv2.warpAffine(c, M, (PW, PH), borderMode=cv2.BORDER_REFLECT))
            return studio_light(c, (PW * .5, PH * .45), key=0.3)
        fr = clean(raw[j], src_t, seg.get("kill", ()))
        z = seg.get("z", 1.0) * (1.0 + 0.025 * (j / max(1, seg["n"])))          # léger push-in continu
        face = seg.get("face", FACE[mode]); fp = face_px(mode, z, face)
        if not args.sr:
            return studio_light(frame_view(fr, mode, z, face), fp, LAYOUT["key"])
        M = view_matrix(mode, z, face); sr = super_res(fr, args.sr)            # rush agrandi x4 par IA
        sr2 = cv2.resize(sr, (sr.shape[1] // 2, sr.shape[0] // 2), interpolation=cv2.INTER_AREA)
        M2 = M.copy(); M2[:, :2] /= 2
        base = cv2.warpAffine(sr2, M2, (PW, PH), flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        out = studio_light(base, fp, LAYOUT["key"])
        if W != PW:                                                              # détails fins 4K pris dans l'image IA, à la lumière du plan
            M4 = M.copy(); M4[:, :2] /= 4; M4 *= W / PW
            hi = cv2.warpAffine(sr, M4, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
            det = hi - cv2.GaussianBlur(hi, (0, 0), 2.0)
            lum = lambda a: a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
            ratio = cv2.resize(np.clip((lum(out) + 6) / (lum(base) + 6), 0, 3), (W, H), interpolation=cv2.INTER_LINEAR)
            DET[round(t, 4)] = det * ratio[..., None]
        return out

    def transition(im, t):
        """punch : zoom-blur 3 images ; whip : filé horizontal + flash doré 4 images de part et d'autre de la coupe."""
        for c in cuts:
            d = t - c; k = kinds[round(c, 3)]
            if k == "punch" and -2 / FPS <= d < 3 / FPS:
                u = 1 - abs(d) * FPS / 3; sc = 1 + 0.10 * u
                acc = np.zeros_like(im)
                for q in range(5):
                    M = cv2.getRotationMatrix2D((PW / 2, PH * .42), 0, 1 + (sc - 1) * q / 4); acc += cv2.warpAffine(im, M, (PW, PH), borderMode=cv2.BORDER_REFLECT)
                im = acc / 5
            if k == "whip" and -4 / FPS <= d < 4 / FPS:
                u = 1 - abs(d) * FPS / 4.5; sh = int(PW * 0.18 * u * (1 if d < 0 else -1))
                im = np.roll(im, sh, axis=1); kk = int(1 + 90 * u) | 1
                im = cv2.blur(im, (kk, 1))
                leak = radial(PW * (0.5 - d * 6), PH * 0.35, PW * 0.6, PH * 0.5)[..., None] * np.array([255, 190, 110], np.float32) * 0.55 * u
                im = im + leak
        return np.clip(im, 0, 255)

    def overlays(img, t, seg):
        # sous-titres (un mot à la fois, pop) : même rendu que soustitres2.py, à l'échelle
        cy = LAYOUT["sub_y"] * H
        cta_on = seg.get("cta") is not None and t >= seg["cta"] + seg["shift"] - 0.05
        for w, a, b in ([] if cta_on else disp):
            if a <= t < b:
                u = (t - a) / 0.09; sc = 0.80 + 0.20 * ease_out_back(u); al = clamp((t - a) / 0.05) * clamp((b - t) / 0.05)
                paste(img, lucas_img(F, w, int(120 * s)), 560 * s, cy, sc, al); break
        if t < HOOK_DUR and HOOK:                                          # hook
            u = ease_out(t / 0.35); al = clamp(t / 0.12) * clamp((HOOK_DUR - t) / 0.2)
            paste(img, OV.hook, W / 2, OV.hook.shape[0] / 2 - (1 - u) * 40 * s, 1.0, al)
        if seg.get("money") and t >= seg["t0"] + 0.03:                     # 62 % en vert
            u = (t - seg["t0"] - 0.03) / 0.25; m = OV.money_img(seg["money"], seg.get("money_sub", "de marge"))
            paste(img, m, W / 2, m.shape[0] / 2, 0.7 + 0.3 * ease_out_back(u), clamp(u * 3))
        if seg.get("check"):
            draw_check(img, W / 2, 560 * s, 120 * s, (t - seg["t0"]) / 0.5, s)
        if seg.get("cta") is not None:
            tc = seg["cta"] + seg["shift"]
            if t >= tc - 0.05:
                u = (t - tc + 0.05) / 0.30
                paste(img, OV.cta, W / 2, OV.cta.shape[0] / 2 + (1 - ease_out(u)) * 30 * s, 0.9 + 0.1 * ease_out_back(u), clamp(u * 2.5))
        paste(img, OV.handle, W / 2, LAYOUT["handle_y"] * H, 1.0, 0.85)
        return img

    def finish(im, t, fi):
        img = cv2.resize(im, (W, H), interpolation=cv2.INTER_LANCZOS4) if (W, H) != (PW, PH) else im.copy()
        det = DET.pop(round(t, 4), None)
        in_tr = any(-4 / FPS <= t - c < 4 / FPS for c in cuts)
        if det is not None and not in_tr: img = img + det * 0.9                              # détails IA
        elif W != PW:
            bl = cv2.GaussianBlur(img, (0, 0), 1.6); img = img + (img - bl) * 0.55              # netteté après agrandissement
        seg = next(g for g in tl if g["t0"] - 1e-6 <= t < g["t1"] + 1e-6)
        zf, blur = emph_scale(t, EMS, seg)
        if zf > 1.002:                                                         # zoom d'emphase sur le visage (sous les textes)
            if seg["mode"] == "broll": fc = (0.5, 0.45)
            else:
                fx, fy = face_px(seg["mode"], seg.get("z", 1.0), seg.get("face", FACE[seg["mode"]])); fc = (fx / PW, fy / PH)
            ctr = (W * fc[0] + W * 0.08, H * fc[1])
            if blur > 0.05:                                                    # flou de mouvement pendant l'attaque
                acc = np.zeros_like(img)
                for q in range(4):
                    M = cv2.getRotationMatrix2D(ctr, 0, zf - (zf - 1) * 0.35 * blur * q / 3); acc += cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
                img = acc / 4
            else:
                M = cv2.getRotationMatrix2D(ctr, 0, zf); img = cv2.warpAffine(img, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        img = overlays(img, t, seg)
        img = img + grain[fi % 6][..., None]
        return np.clip(img, 0, 255).astype(np.uint8)

    if args.test:
        tiles = []
        for tt in args.test:
            seg = next(g for g in tl if g["t0"] <= tt < g["t1"]); j = int((tt - seg["t0"]) * FPS)
            raw = read_segment(args.src, seg["a"], seg["n"]); tt = seg["t0"] + j / FPS; im = transition(frame_at(seg, j, raw, {}), tt)
            img = finish(im, tt, j); sm = cv2.resize(img, (540, 960), interpolation=cv2.INTER_AREA)
            if os.environ.get("TEST_FULL"): cv2.imwrite(f"{args.out}_{tt:.2f}.png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
            cv2.putText(sm, f"{tt:.2f}", (8, 28), 0, 0.8, (255, 255, 0), 2); tiles.append(sm)
        rows = [np.hstack(tiles[i:i + 6] + [np.zeros_like(tiles[0])] * (6 - len(tiles[i:i + 6]))) for i in range(0, len(tiles), 6)]
        cv2.imwrite(args.out, cv2.cvtColor(np.vstack(rows), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88]); print("planche", args.out); return

    def encode(path, segs):
        enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p",
                                "-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709", path], stdin=subprocess.PIPE)
        for seg in segs:
            raw = read_segment(args.src, seg["a"], seg["n"]); cache = {}
            for j in range(seg["n"]):
                t = seg["t0"] + j / FPS; fi = int(round(t * FPS))
                im = transition(frame_at(seg, j, raw, cache), t)
                enc.stdin.write(finish(im, t, fi).tobytes())
                if j % 30 == 0: print(f"  plan {tl.index(seg)} : {j}/{seg['n']} images", flush=True)
        enc.stdin.close(); enc.wait()

    if args.seg is not None:                                     # un seul plan (rendu parallèle)
        encode(f"{args.out}.seg{args.seg:02d}.mp4", [tl[args.seg]]); print("ok plan", args.seg); return
    aud = f"{args.out}.wav"; build_audio(args, tl, total, disp, aud)
    jobs = max(1, args.jobs); procs = []
    for i in range(len(tl)):
        cmd = [sys.executable, os.path.abspath(__file__), args.src, args.words, args.snd, args.fonts, args.out, "--plan", args.plan, "--seg", str(i)] + \
              (["--clips", args.clips] if args.clips else []) + (["--sr", args.sr] if args.sr else []) + (["--half"] if args.half else [])
        procs.append(subprocess.Popen(cmd, stdout=subprocess.DEVNULL))
        while sum(p.poll() is None for p in procs) >= jobs: __import__("time").sleep(1)
    for p in procs: p.wait()
    bad = [i for i, p in enumerate(procs) if p.returncode != 0]
    if bad: sys.exit(f"plans en échec : {bad} (relancer avec --seg N)")
    lst = f"{args.out}.txt"
    with open(lst, "w") as f:
        for i in range(len(tl)): f.write(f"file '{os.path.abspath(args.out)}.seg{i:02d}.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-i", aud, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", "-shortest", args.out], check=True)
    for i in range(len(tl)): os.unlink(f"{args.out}.seg{i:02d}.mp4")
    os.unlink(lst); print("ok", args.out)


# ------------------------------------------------------------------ son
SR = 48000


def dec(path, ss=0.0, t=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(ss)] + (["-t", str(t)] if t else []) + ["-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32).copy()


def build_audio(args, tl, total, disp, out):
    from scipy import signal
    N = int(total * SR) + 1; voice = np.zeros(N, np.float32)
    for g in tl:
        a = dec(args.src, g["a"], g["n"] / FPS)[: int(g["n"] / FPS * SR)]; f = int(0.015 * SR)
        a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f); i = int(g["t0"] * SR); voice[i:i + len(a)] += a[: N - i]
    # voix : passe-haut, présence, compression douce
    voice = signal.sosfilt(signal.butter(2, 85, "hp", fs=SR, output="sos"), voice)
    env = np.sqrt(signal.sosfilt(signal.butter(1, 12, "lp", fs=SR, output="sos"), voice ** 2) + 1e-9)
    voice = voice * np.clip((0.10 / (env + 1e-6)) ** 0.4, 0.6, 2.6)
    voice = voice + 0.15 * signal.sosfilt(signal.butter(2, [2500, 6000], "bp", fs=SR, output="sos"), voice)
    voice = np.tanh(voice * 1.2) * 0.85
    snd = lambda n: dec(f"{args.snd}/{n}.aac")
    S = {}
    mus = dec(f"{args.snd}/{MUSIC['file']}", MUSIC["start"], total + 1)[:N]; music = np.zeros(N, np.float32); music[:len(mus)] = mus; music /= np.abs(music).max() + 1e-9
    venv = np.sqrt(np.convolve(voice ** 2, np.ones(int(.08 * SR)) / int(.08 * SR), "same"))
    duck = signal.sosfilt(signal.butter(1, 5, "lp", fs=SR, output="sos"), 1 - 0.62 * np.clip(venv / 0.06, 0, 1))
    tt = np.arange(N) / SR; fade = np.clip(tt / 0.05, 0, 1) * np.clip((total - tt) / 1.2, 0, 1)
    mix = voice + music * duck * fade * MUSIC["gain"]
    sfx = np.zeros(N, np.float32)

    def put(name, t, g, align="start", maxd=None):
        if name not in S:
            S[name] = snd(name)
            if not len(S[name]): print(f"  son manquant : {name}.aac"); return
            S[name] = S[name] / (np.abs(S[name]).max() + 1e-9)
        x = S[name]
        if not len(x): return
        if maxd: x = x[: int(maxd * SR)].copy(); k = int(.08 * SR); x[-k:] *= np.linspace(1, 0, k)
        off = 0
        if align == "peak": sm = np.convolve(np.abs(x), np.ones(480) / 480, "same"); off = int(np.argmax(sm))
        i = int(t * SR) - off
        if i < 0: x = x[-i:]; i = 0
        j = min(N, i + len(x)); sfx[i:j] += x[: j - i] * g

    def word_t(prefix, after=0.0):
        for w, a, b in disp:
            if a >= after and w.lower().startswith(prefix.lower()): return a
        return None

    put("boom", 0.0, 0.55, "peak", 2.5); put("shutter", 0.02, 0.35)                 # ouverture : impact + déclencheur sur le hook
    for k, e in WORD_SFX.items():                                                   # bruitage calé sur un mot (« cocktail » -> glaçons)
        tw = word_t(k)
        if tw is not None: put(e["s"], tw + e.get("dt", 0.0), e.get("g", 0.4), e.get("align", "start"), e.get("max"))
    for i, g in enumerate(tl[1:], 1):                                               # chaque coupe
        p = tl[i - 1]; whip = (p["mode"] == "broll") != (g["mode"] == "broll")
        if whip: put(["whoosh1", "whoosh3"][i % 2], g["t0"], 0.42, "peak")
        else: put("whoosh2", g["t0"], 0.22, "peak")
    for g in tl:
        for e in g.get("sfx", ()):                                                  # bruitages du plan : t = temps du rush, dt = après le début du plan
            te = e["t"] + g["shift"] if "t" in e else g["t0"] + e.get("dt", 0.0)
            put(e["s"], te, e.get("g", 0.3), e.get("align", "start"), e.get("max"))
        if g.get("money"): put("cash", g["t0"] + 0.02, 0.55); put("boom", g["t0"], 0.30, "peak", 1.5)
        if g.get("check"): put("ping", g["t0"] + 0.05, 0.40); put("cash", g["t0"] + 0.35, 0.35)
        if g.get("cta") is not None:
            tc = g["cta"] + g["shift"]; put("riser", tc - 1.4, 0.18, "start", 1.4); put("boom", tc, 0.50, "peak", 2.5); put("shutter", tc, 0.25)
    for q, e in enumerate(emph_times(tl, disp)):                              # bruitage de chaque zoom d'emphase
        put(["whoosh3", "whoosh1"][q % 2], e, 0.24, "peak", 0.8)
        put("hit", e, 0.10 if q % 3 else 0.16, "start", 0.6)
    mix = mix + sfx * 0.9
    st = np.stack([mix, mix], 1) * 0.7
    tmp = out + ".pre.wav"
    with wave.open(tmp, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(st, -1, 1) * 32767).astype("<i2").tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", tmp, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    af = (f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-af", af, "-ar", str(SR), out], check=True); os.unlink(tmp)
    print("son ok", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for k in ("src", "words", "snd", "fonts", "out"): ap.add_argument(k)
    ap.add_argument("--clips"); ap.add_argument("--sr", help="modèle ONNX Real-ESRGAN (realesr-general-x4v3) : agrandissement IA du rush"); ap.add_argument("--test", type=float, nargs="*"); ap.add_argument("--half", action="store_true")
    ap.add_argument("--plan", required=True, help="plan de montage JSON de la vidéo (insta/plans/)")
    ap.add_argument("--seg", type=int); ap.add_argument("--jobs", type=int, default=4)
    render(ap.parse_args())
