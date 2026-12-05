#!/usr/bin/env python3
"""Glossy 3D chrome subtitles (one unit = 1-2 words), rendered with numpy/cv2, cached, glint on pop-in."""
import os, json, shutil, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
O = os.path.join(HERE, 'out5')
SUBS = os.path.join(O, 'subs')
FPS = 30
W, H = 2160, 3840
BAND_H = 1100
CENTER_Y = 0.345
BAND_Y = int(H * CENTER_Y) - BAND_H // 2
FONT_PATH = '/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf'
MAXW, MINW, MAXFS, MINFS = 2000, 1450, 640, 200

WHITE = [(0, (255, 255, 255)), (0.55, (255, 255, 255)), (1, (244, 245, 248))]
CHROME = {'bw': WHITE, 'red': WHITE}
SIDE = {'bw': ((252, 252, 253), (206, 208, 214)), 'red': ((252, 252, 253), (206, 208, 214))}
GLOW = {'bw': (255, 255, 255), 'red': (255, 255, 255)}


def units_for_cut(c):
    """group words (<=3 letters) with the next word; returns [(text, t0, t1)] local seconds"""
    ws = [w for w in c['words'] if w['text']]
    units, i = [], 0
    while i < len(ws):
        w = ws[i]
        group = [w]
        while len(group) < 2 and len(''.join(ch for ch in group[-1]['text'] if ch.isalnum())) <= 3 \
                and i + len(group) < len(ws) and not group[-1]['text'][-1] in '.,?!':
            group.append(ws[i + len(group)])
        i += len(group)
        units.append([' '.join(g['text'] for g in group), group[0]['t0'], group[-1]['t1']])
    out = []
    for k, (t, a, b) in enumerate(units):
        nxt = units[k + 1][1] if k + 1 < len(units) else c['dur']
        end = nxt if nxt - b < 0.45 else min(nxt, b + 0.35)
        out.append((t, max(0.0, a - 0.03), end))
    return out


def all_units(cuts):
    res = []
    for c in cuts:
        base = c['off'] / FPS
        for t, a, b in units_for_cut(c):
            res.append((t, base + a, base + b, c['mode']))
    return res


def lerp_stops(stops, t):
    pos = [s[0] for s in stops]
    return np.stack([np.interp(t, pos, [s[1][k] for s in stops]) for k in range(3)], -1)


def shift(a, dx, dy):
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_LINEAR, borderValue=0)


def render_unit(text, mode):
    """returns premultiplied float RGBA (h,w,4) in 0..1, and face mask"""
    # font size so the word fits MINW..MAXW
    f0 = ImageFont.truetype(FONT_PATH, 400)
    bb = ImageDraw.Draw(Image.new('L', (4, 4))).textbbox((0, 0), text, font=f0)
    w0 = bb[2] - bb[0]
    fs = int(np.clip(400 * (MAXW if w0 * (MAXFS / 400) > MAXW else min(MAXW, max(MINW, w0 * MAXFS / 400))) / w0, MINFS, MAXFS)) if w0 else 300
    fs = int(min(fs, 400 * MAXW / w0)) if w0 else fs
    font = ImageFont.truetype(FONT_PATH, fs)
    bb = ImageDraw.Draw(Image.new('L', (4, 4))).textbbox((0, 0), text, font=font)
    D = max(14, int(fs * 0.085))
    pad = 150 + D
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = tw + 2 * pad, th + 2 * pad
    mk = Image.new('L', (w, h), 0)
    ImageDraw.Draw(mk).text((pad - bb[0], pad - bb[1]), text, font=font, fill=255, stroke_width=max(1, fs // 130), stroke_fill=255)
    m = np.asarray(mk, np.float32) / 255
    # --- chrome face
    ys = np.arange(h, dtype=np.float32)
    ty = np.clip((ys - pad) / max(th, 1), 0, 1)
    col = lerp_stops(CHROME[mode], ty)[:, None, :] / 255.0                      # (h,1,3)
    col = np.repeat(col, w, 1)
    g = cv2.GaussianBlur(m, (0, 0), max(3, fs * 0.022))
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3) / 8; gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3) / 8
    k = 1.0 / max(1e-3, np.abs(g).max() and (fs * 0.0022))
    shade = np.clip(-(gx * 0.55 + gy * 0.83) / (0.012 * 400 / 400 * max(fs / 400, 0.4) * 1.0) * 0.5, -1, 1)
    face = col * (0.955 + 0.045 * shade)[..., None] + (np.clip(shade, 0, 1) ** 2.2 * 0.2)[..., None]
    # inner edge darkening (gives metallic rim)
    er = cv2.erode(m, np.ones((5, 5), np.uint8))
    rim = np.clip(m - er, 0, 1)
    face = face * (1 - 0.04 * rim[..., None])
    face = np.clip(face, 0, 1)
    # --- extrusion
    dx, dy = D * 0.55, D
    sc0, sc1 = [np.array(c, np.float32) / 255 for c in SIDE[mode]]
    ext_rgb = np.zeros((h, w, 3), np.float32); ext_a = np.zeros((h, w), np.float32)
    steps = max(6, int(D))
    for s in range(steps, 0, -1):
        u = s / steps
        a = shift(m, dx * u, dy * u)
        c = sc0 * (1 - u) + sc1 * u
        # light falloff along the extrusion + faint vertical banding
        ext_rgb = ext_rgb * (1 - a[..., None]) + c * a[..., None]
        ext_a = ext_a + a * (1 - ext_a)
    # --- glow + shadow
    glow = GLOW[mode]; glow = np.array(glow, np.float32) / 255
    gl1 = cv2.GaussianBlur(np.maximum(m, ext_a * 0.7), (0, 0), fs * 0.16)
    gl2 = cv2.GaussianBlur(np.maximum(m, ext_a * 0.7), (0, 0), fs * 0.05)
    glow_a = np.clip(gl1 * 0.75 + gl2 * 0.35, 0, 1)
    shadow_a = np.clip(shift(cv2.GaussianBlur(ext_a, (0, 0), fs * 0.06), D * 0.9, D * 1.5) * 0.75, 0, 1)
    # --- composite premultiplied: glow (bottom) -> shadow -> extrusion -> face
    out = np.zeros((h, w, 4), np.float32)

    def over(rgb, a):
        nonlocal out
        out[..., :3] = rgb * a[..., None] + out[..., :3] * (1 - a[..., None])
        out[..., 3] = a + out[..., 3] * (1 - a)
    over(np.broadcast_to(glow, (h, w, 3)), glow_a * 0.85)
    over(np.zeros((h, w, 3), np.float32), shadow_a)
    over(ext_rgb, ext_a)
    over(face, m)
    return out, m, (pad, th, tw)


_ucache = {}


def get_unit(text, mode):
    k = (text, mode)
    if k not in _ucache:
        _ucache[k] = render_unit(text, mode)
    return _ucache[k]


def frame_for(text, mode, age):
    img, m, geo = get_unit(text, mode)
    h, w = m.shape
    # pop-in scale
    q = min(1.0, age / 0.14)
    sc = 0.78 + 0.22 * (1 - (1 - q) ** 3) + 0.05 * np.sin(q * np.pi)
    # glint sweep
    glint = None
    if age < 0.55:
        u = age / 0.55
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        s = xx / w + 0.35 * yy / h
        p = -0.25 + 1.8 * u
        glint = np.exp(-((s - p) / 0.055) ** 2) * 0.8 * m
    im = img.copy()
    if glint is not None:
        im[..., :3] += (glint * im[..., 3].clip(0, 1))[..., None] * 0.9
        im[..., :3] = np.clip(im[..., :3], 0, 1)
    if abs(sc - 1) > 1e-3:
        im = cv2.resize(im, (max(1, int(w * sc)), max(1, int(h * sc))), interpolation=cv2.INTER_AREA if sc < 1 else cv2.INTER_LINEAR)
    ih, iw = im.shape[:2]
    band = np.zeros((BAND_H, W, 4), np.float32)
    x0, y0 = (W - iw) // 2, (BAND_H - ih) // 2
    sx0, sy0 = max(0, -x0), max(0, -y0)
    x1, y1 = min(W, x0 + iw), min(BAND_H, y0 + ih)
    band[max(0, y0):y1, max(0, x0):x1] = im[sy0:sy0 + (y1 - max(0, y0)), sx0:sx0 + (x1 - max(0, x0))]
    # to straight alpha 8-bit RGBA
    a = band[..., 3:4]
    rgb = np.where(a > 1e-4, band[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.concatenate([np.clip(rgb, 0, 1), np.clip(a, 0, 1)], -1)
    return (out * 255 + 0.5).astype(np.uint8)


def render_all(cuts, total):
    shutil.rmtree(SUBS, ignore_errors=True); os.makedirs(SUBS)
    blank = os.path.join(SUBS, 'blank.png')
    cv2.imwrite(blank, np.zeros((BAND_H, W, 4), np.uint8))
    units = all_units(cuts)
    cache = {}
    for f in range(total):
        t = f / FPS + 1e-4
        key = None
        for text, a, b, mode in units:
            if a <= t < b:
                age = t - a
                qa = round(min(age, 0.6) * FPS)       # frame-quantised age (pop + glint)
                key = (text, mode, qa if age < 0.6 else 99); break
        dst = os.path.join(SUBS, f'{f + 1:05d}.png')
        if key is None:
            os.link(blank, dst); continue
        p = cache.get(key)
        if p is None:
            p = os.path.join(SUBS, f'u{len(cache):04d}.png')
            rgba = frame_for(key[0], key[1], 1.0 if key[2] == 99 else key[2] / FPS)
            cv2.imwrite(p, cv2.cvtColor(rgba, cv2.COLOR_RGBA2BGRA), [cv2.IMWRITE_PNG_COMPRESSION, 1])
            cache[key] = p
        os.link(p, dst)
        if f % 100 == 0: print('subs', f, flush=True)


if __name__ == '__main__':
    cuts = json.load(open(os.path.join(O, 'timeline.json')))
    total = sum(c['n'] for c in cuts)
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        os.makedirs(O + '/subtest', exist_ok=True)
        for txt, mode in [('Combien de', 'bw'), ('MAINTENANT', 'red'), ('Lance-toi', 'red'), ('10 euros,', 'red'), ('engagements,', 'bw')]:
            rgba = frame_for(txt, mode, 1.0)
            bg = np.full((BAND_H, W, 3), 90, np.uint8)
            a = rgba[..., 3:4] / 255
            comp = (rgba[..., :3][..., ::-1] * 0 + rgba[..., :3] * a + bg * (1 - a)).astype(np.uint8)
            cv2.imwrite(f'{O}/subtest/{txt[:6].strip()}_{mode}.jpg', cv2.cvtColor(cv2.resize(comp, None, fx=0.4, fy=0.4), cv2.COLOR_RGB2BGR))
        for u in units_for_cut(json.load(open(O + '/timeline.json'))[4]): print(u)
    else:
        render_all(cuts, total)
