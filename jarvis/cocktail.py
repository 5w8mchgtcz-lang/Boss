#!/usr/bin/env python3
"""Cocktail « incroyable » posé sur la table du fond (plan C), qui apparaît puis disparaît.
- accroché à la table par le suivi de track_table.py (matrices ancre -> image) ;
- apparition : le verre se révèle du bas vers le haut derrière une ligne de lumière, éclat doré, étincelles ;
- disparition : il se dissout du haut vers le bas, en poussière d'étincelles qui montent ;
- ombre portée et lueur colorée sur la table, flou léger pour coller à la netteté de la vidéo.
Les images viennent de la génération (PNG à fond transparent) : cocktail/cocktail_raw.png."""
import math, os

import cv2, numpy as np

SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/new"
IMG = f"{SP}/cocktail/cocktail_raw.png"; TRACK = f"{SP}/table_track2.npy"
F_ANCHOR = 120                                   # image source d'ancrage du suivi (plan C)
BASE_160 = (1000.0, 1412.0)                       # pied du verre sur MA table (derrière le téléphone, côté droit), à l image source 160 (T = 3,0 s)
HEIGHT = 300.0                                   # hauteur du verre à l'écran (px)
T_IN, T_REVEAL = 2.95, 0.75                      # apparition (secondes de la vidéo) : début, durée
T_OUT, T_DISSOLVE = 7.00, 0.75                   # disparition
_c = {}


def _prep():
    if "img" in _c: return
    im = cv2.imread(IMG, cv2.IMREAD_UNCHANGED).astype(np.float32); sc = HEIGHT / im.shape[0]
    im = cv2.resize(im, (int(im.shape[1] * sc + .5), int(im.shape[0] * sc + .5)), interpolation=cv2.INTER_AREA)
    im = cv2.GaussianBlur(im, (0, 0), 0.7)                                   # même douceur que la vidéo (720p agrandi)
    rgb = im[..., :3] * np.float32([0.92, 0.92, 0.92]); a = im[..., 3] / 255.0
    _c["img"], _c["a"] = rgb, a; _c["h"], _c["w"] = a.shape
    M = np.load(TRACK); T = np.vstack([M[40], [0, 0, 1]]); p = np.linalg.inv(T) @ np.array([BASE_160[0], BASE_160[1], 1.0])
    _c["anchor"], _c["M"] = p[:2], M


def _ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)


def _star(layer, x, y, r, a):
    """étincelle à 4 branches, additive (float32 HxWx3)."""
    if a <= 0.02 or r < 1: return
    x0, y0, x1, y1 = int(x - r * 2.5), int(y - r * 2.5), int(x + r * 2.5), int(y + r * 2.5)
    if x1 < 0 or y1 < 0 or x0 >= layer.shape[1] or y0 >= layer.shape[0]: return
    tile = np.zeros((y1 - y0 + 1, x1 - x0 + 1), np.float32); cx, cy = x - x0, y - y0
    cv2.line(tile, (int(cx - r * 2.2), int(cy)), (int(cx + r * 2.2), int(cy)), 1.0, 1, cv2.LINE_AA); cv2.line(tile, (int(cx), int(cy - r * 2.2)), (int(cx), int(cy + r * 2.2)), 1.0, 1, cv2.LINE_AA)
    cv2.circle(tile, (int(cx), int(cy)), max(1, int(r * 0.45)), 1.0, -1, cv2.LINE_AA)
    tile = np.clip(tile + cv2.GaussianBlur(tile, (0, 0), max(1.0, r * 0.7)) * 2.0, 0, 1) * a
    ya, xa = max(0, y0), max(0, x0); yb, xb = min(layer.shape[0], y1 + 1), min(layer.shape[1], x1 + 1)
    layer[ya:yb, xa:xb] += tile[ya - y0:yb - y0, xa - x0:xb - x0, None] * np.float32([150, 215, 255])      # BGR : or pâle


def apply(frame, T, src):
    """frame BGR uint8 (1080x1920) -> même image avec le cocktail. T = temps de la vidéo, src = numéro d'image du plan C."""
    t_end = T_OUT + T_DISSOLVE
    if not (T_IN <= T <= t_end + 0.5): return frame
    _prep(); i = int(np.clip(src - F_ANCHOR, 0, len(_c["M"]) - 1)); M = _c["M"][i]
    bx, by = M @ np.array([_c["anchor"][0], _c["anchor"][1], 1.0]); sc = float(math.hypot(M[0, 0], M[1, 0])); ang = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    h0, w0 = _c["h"], _c["w"]
    rot = cv2.getRotationMatrix2D((w0 / 2, h0), -ang, sc); rot[0, 2] += bx - w0 / 2; rot[1, 2] += by - h0               # pied du verre -> (bx, by)
    H_, W_ = frame.shape[:2]
    rgb = cv2.warpAffine(_c["img"], rot, (W_, H_), flags=cv2.INTER_LINEAR); al = cv2.warpAffine(_c["a"], rot, (W_, H_), flags=cv2.INTER_LINEAR)
    # visibilité : révélation de bas en haut, dissolution de haut en bas
    top, bot = by - h0 * sc, by; yy = np.arange(H_, dtype=np.float32)[:, None]
    ru = _ease((T - T_IN) / T_REVEAL); du = _ease((T - T_OUT) / T_DISSOLVE)
    edge_in = bot - (bot - top) * ru; edge_out = top + (bot - top) * du
    vis = np.clip((yy - edge_in) / 6.0, 0, 1) * np.clip((edge_out - yy) / 6.0 + (1.0 if du <= 0 else 0.0) * 0, 0, 1) if du > 0 else np.clip((yy - edge_in) / 6.0, 0, 1)
    if du > 0: vis = vis * np.clip((yy - edge_out) / 6.0, 0, 1)
    vis = vis * (1.0 - du * 0.35); al = al * vis
    x0, x1 = int(bx - w0 * sc * 0.6), int(bx + w0 * sc * 0.6)
    out = frame.astype(np.float32)
    # ombre portée + lueur colorée sur la table
    vis_all = 1.0 if (0 < ru and du == 0) else (ru * (1 - du))
    sh = np.zeros((H_, W_), np.float32); cv2.ellipse(sh, (int(bx), int(by + 3 * sc)), (int(w0 * sc * 0.30), int(7 * sc)), 0, 0, 360, 1.0, -1, cv2.LINE_AA); sh = cv2.GaussianBlur(sh, (0, 0), 5 * sc)
    glow = np.zeros((H_, W_, 3), np.float32); cv2.ellipse(glow, (int(bx), int(by + 1 * sc)), (int(w0 * sc * 0.55), int(12 * sc)), 0, 0, 360, (255, 130, 20), -1, cv2.LINE_AA)
    glow = cv2.GaussianBlur(glow, (0, 0), 14 * sc) * (0.22 * vis_all)
    out = out * (1 - sh[..., None] * 0.55 * vis_all) + glow
    # bloom doux autour du verre
    bloom = cv2.GaussianBlur(rgb * al[..., None], (0, 0), 16 * sc) * 0.38
    out = out + bloom * np.float32(1.0)
    out = out * (1 - al[..., None]) + rgb * al[..., None]
    # lignes de lumière qui balayent le verre
    for ed, k, on in ((edge_in, ru, 0 < ru < 1), (edge_out, du, 0 < du < 1)):
        if on:
            band = np.exp(-((yy - ed) / 5.0) ** 2) * np.clip(al.max(axis=1, keepdims=True) * 2, 0, 1) * (1.0 - 0.0)
            band = band * np.clip(cv2.GaussianBlur(al, (0, 0), 6), 0, 1) * 1.6
            out += band[..., None] * np.float32([170, 225, 255]) * 0.9
    # étincelles
    rng = np.random.RandomState(7); N = 16; spark = np.zeros((H_, W_, 3), np.float32)
    for n in range(N):
        px, py_, ph, sp = rng.uniform(-0.40, 0.40), rng.uniform(0.0, 1.0), rng.uniform(0, 6.28), rng.uniform(0.5, 1.0)
        life = ru * (1 - du); burst = math.exp(-((T - T_IN - 0.35) / 0.45) ** 2) + math.exp(-((T - T_OUT - 0.35) / 0.45) ** 2)
        tw = 0.5 + 0.5 * math.sin(T * 9 * sp + ph); rise = (T - T_OUT) * 60 * sp if T > T_OUT else 0.0
        a_ = clamp01(0.25 * life * tw + 0.9 * burst * tw)
        _star(spark, bx + px * w0 * sc * 0.9, by - py_ * h0 * sc * 1.05 - rise, 2.5 + 2.5 * sp, a_)
    out += spark * 255.0 / 255.0
    return np.clip(out, 0, 255).astype(np.uint8)


def clamp01(x): return max(0.0, min(1.0, x))
