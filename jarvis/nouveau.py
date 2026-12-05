#!/usr/bin/env python3
"""Deuxième vidéo (Pub Saint-Michel, Paris) : même montage que la première, sur 3 nouveaux plans fixes.
  C : blague du casino (roulette floutée + croix + chute), il dit « Claude » -> elle sort du téléphone, « Bonjour Nosleepin »,
      il demande un produit viral -> photo de la semelle puis carte « Produit viral ».
  A : il demande la boutique -> le site naît dans sa main ; « Voilà ta boutique » -> elle le fait défiler ;
      il demande des pubs -> « Tes trois pubs sont prêtes », 1re créative.
  D : 2e et 3e créatives, elles partent vers Instagram / Facebook / TikTok (coches), « C'est envoyé, Nosleepin » ;
      elle se tourne vers la caméra, carte « Commentaire / PROTOCOLE ».
Style « sobre » (couleurs de la boutique), logo Claude au-dessus de sa tête.

images fixes : python nouveau.py C --test 8 12 14 22 --out planche.jpg
vidéo        : python nouveau.py C --range 0,200 --out dossier/      (images k_XXXX.jpg, 30 i/s)
"""
import argparse, math, os, sys

import cv2, numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import girl_scene2 as g2
import girl_final as gf
import logo_pass as lp
import roulette as RL
import sobre as SB
from girl_scene import clamp, lerp, sm

SP = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad"
G, N = f"{SP}/girl", f"{SP}/new"
W, H, FPS = 1080, 1920, 30.0
SPRITE, REST = f"{G}/girl_T3_presente.jpg", f"{G}/newarms/r1.png"
SPRITES = [SPRITE, f"{G}/girl_T1_trois_quarts.jpg", f"{G}/girl_A_verre.jpg"]
CREAS = [f"{G}/crea1.jpg", f"{G}/crea2.jpg", f"{G}/crea3.jpg"]; PHOTO = f"{G}/semelle/s1.png"; SITE = f"{G}/site_small.mp4"

NONE = dict(creas=None, creas_s=None, swipes=[], status=[], raise_=[])
CR = dict(t0=26.5, show=1.0, grow=1.0, period=7.0, send=40.27, sgap=0.6, fly=0.9, end=45.97)      # les 3 pubs : naissance à 26,5 / 27,5 / 28,5 s (temps absolu du plan A)
SCN = {
    "C": dict(NONE, appear=11.7, present=[(21.9, 25.9)], raise_=[(21.9, 25.7)], listen=[(16.4, 21.9), (26.9, 30.0)],
              speak=[(13.7, 15.95), (22.1, 24.25)], site=(999.0, 1.5, 999.0), photo_s=(22.1, 23.4), panel_s=(23.4, 26.6)),
    "A": dict(NONE, appear=None, present=[(12.1, 19.6), (26.2, 99.0)], listen=[(-5.0, 1.0), (6.7, 12.2), (19.5, 26.3)],
              speak=[(12.27, 14.15), (26.43, 27.85)], raise_=[(12.1, 14.5), (15.5, 16.5), (26.3, 27.2), (27.3, 28.2), (28.3, 29.5)],
              site=(12.3, 1.5, 19.8), swipes=[13.6, 15.0, 16.4, 17.8], scroll=(13.4, 19.4, 10.2),
              creas_s=CR, t_off=0.0),
    "D": dict(NONE, appear=None, present=[(-9.0, 14.7)], raise_=[(10.3, 14.5)], listen=[(0.0, 10.4)], speak=[(13.08, 14.1)], site=(-5.0, 0.1, -4.0),
              creas_s=CR, t_off=887 / 30.0),
}
TURN_AT = 16.85                     # D : elle se tourne vers la caméra (TURN de girl_final, décalé) pendant que la carte « Commentaire » apparaît
COMMENT = (1e9, 1e9)                # plus de carte « Commentaire » : le mot PROTOCOLE est écrit en grand par soustitres2.py
LOGO_HIDE = (10.1, 16.4)            # D : le logo Claude laisse la place aux logos des réseaux
CARD_C, CARD_K, PANEL_K = (770.0, 520.0), 1.55, 1.2   # générations de Claude : en haut à droite, au-dessus des têtes (ne cachent ni Lucas ni elle), plus grandes
SITE_C, SITE_K = (770.0, 495.0), 1.4
TURN_HANDS = [(-104.0, -352.0), (142.0, -352.0)]      # D, de face (après TURN_AT) : ses mains par rapport à ses pieds (px à l'échelle 820)


PHONE_C = (926.0, 1441.0)          # centre du téléphone posé sur la table (image 1080x1920, caméra fixe dans les 3 plans)
GIRL_DX = 45.0                      # build_one place la fille à ancre - 60 px ; son corps est ~15 px à droite du centre du sprite


def anchor_of(k, n):
    """ancre constante : la fille debout au milieu du téléphone."""
    return PHONE_C[0] + GIRL_DX, PHONE_C[1] - 8.0


class SwitchRig:
    """rig normal (bras, gestes) puis, à partir de TURN_AT, la fille qui se tourne vers la caméra (girl_final.TurnRig)."""
    PAD = g2.Rig.PAD

    def __init__(self, cfg):
        self.a = g2.Rig(SPRITE, 600, cfg, rest=REST); gf.SPEAK = []; self.b = gf.TurnRig(SPRITES, 600, rest=REST)
        self.k, self.Wc, self.Hc, self.h0 = self.a.k, self.a.Wc, self.a.Hc, self.a.h0

    def compose(self, t):
        if t < TURN_AT: return self.a.compose(t)
        return self.b.compose(t - TURN_AT)

    def advance(self, t): self.a.advance(t)
    def place(self, cx, by): return self.a.place(cx, by)


def enhance(frame):
    """même traitement de l'image que build_one quand la fille n'est pas là."""
    base = frame.astype(np.float32); soft = cv2.GaussianBlur(base, (0, 0), 1.6); base = np.clip(base + 0.55 * (base - soft), 0, 255)
    lum0 = base.mean(axis=2, keepdims=True) / 255.0; return np.clip((base - 128.0) * 1.07 + 128.0 + 4.0 * (1.0 - lum0), 0, 255).astype(np.uint8)


class Scene:
    def __init__(self, k):
        self.k = k; self.cfg = SCN[k]; g2.SOBRE = True; g2.ICON_SHIFT = -175.0               # logos des réseaux décalés vers la gauche : la fille est près du bord droit
        g2.CARD_C, g2.CARD_K, g2.PANEL_K, g2.SITE_C, g2.SITE_K, g2.BEAM = CARD_C, CARD_K, PANEL_K, SITE_C, SITE_K, True
        self.rig = SwitchRig(self.cfg) if k == "D" else g2.Rig(SPRITE, 600, self.cfg, rest=REST)
        self.cap = cv2.VideoCapture(f"{N}/{k}.mov"); self.n = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT)); self.an = anchor_of(k, self.n)
        self.site = cv2.VideoCapture(SITE)
        self.cards = [SB.rounded_tex(cv2.imread(p), g2.PW * 2, g2.PH * 2) for p in CREAS] + [SB.rounded_tex(cv2.imread(PHOTO), g2.PW * 2, g2.PH * 2, radius=16)]
        self.icn = [SB.logo_tex(nm, int(g2.ICON_SZ * 2)) for nm in ("ig", "fb", "tt_app")]
        self.pv = SB.flat_panel(330, 126, "Commentaire", [("Mot-clé", "PROTOCOLE"), ("Guide", "Envoyé en DM")], scale=1.25)
        self.logos = {}

    def frame(self, i):
        self.cap.set(cv2.CAP_PROP_POS_FRAMES, min(i, self.n - 1)); ok, f = self.cap.read()
        return cv2.resize(f, (W, H), interpolation=cv2.INTER_CUBIC)

    def logo_alpha(self, t):
        if self.k == "C": return sm((t - (self.cfg["appear"] + 1.4)) / 0.5)
        if self.k == "D": a, b = LOGO_HIDE; return 1.0 - clamp((t - a) / 0.3) * (1.0 - clamp((t - b) / 0.4))
        return 1.0

    def render(self, i, blur=True):
        t = i / FPS; fr = self.frame(i); ax, ay = self.an; cfg = self.cfg
        if self.k == "C" and t < cfg["appear"] - 0.6:                                 # avant qu'elle apparaisse : image seule (+ roulette)
            return RL.overlay(enhance(fr), t)
        im = g2.build(fr, t, (ax, ay), self.rig, self.site, self.cards, self.icn, cfg, blur=blur)
        rig = self.rig; gr = rig.h0 * rig.k / 820.0
        cx = ax - 60 + 0.8 * math.sin(2 * math.pi * 0.31 * t + 1.0); by = ay + 10 + 1.2 * math.sin(2 * math.pi * 0.55 * t)
        if self.k == "D" and t > COMMENT[0]:                                            # carte plate « Commentaire »
            al = clamp((t - COMMENT[0]) / 0.35) * clamp((COMMENT[1] - t) / 0.3); s_ = lerp(0.95, 1.0, sm((t - COMMENT[0]) / 0.35)) * PANEL_K; px, py = CARD_C
            hw, hh = (self.pv.width / 2 - self.pv.margin) * s_, (self.pv.height / 2 - self.pv.margin) * s_
            q = np.float32([(px - hw, py - hh), (px + hw, py - hh), (px + hw, py + hh), (px - hw, py + hh)])
            hands = [(cx + dx * gr, by + dy * gr) for dx, dy in TURN_HANDS]
            imf = g2.divine_beam(im.astype(np.float32), hands, q, g2.beam_alpha(t, COMMENT[0], al), t)
            im = np.clip(g2.put_pil(imf, self.pv, px, py, al, s_), 0, 255).astype(np.uint8)
        la = self.logo_alpha(t)                                                         # logo Claude au-dessus de sa tête
        if la > 0:
            hx, hy, gr2 = lp.head_pos(rig, ax, ay, t); sz = max(8, int(round(lp.SIZE * gr2)))
            if sz not in self.logos: self.logos[sz] = lp.logo_rgba(sz)
            lp.paste(im, self.logos[sz], hx + lp.OFF[0] * gr2, hy + lp.OFF[1] * gr2, la)
        return im


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("clip", choices=list(SCN)); ap.add_argument("--test", type=float, nargs="*"); ap.add_argument("--range"); ap.add_argument("--out", required=True)
    ap.add_argument("--noblur", action="store_true"); a = ap.parse_args(); sc = Scene(a.clip)
    if a.test:
        tiles = []
        for t in a.test:
            im = cv2.resize(sc.render(int(round(t * FPS)), blur=not a.noblur), (360, 640)); cv2.putText(im, f"{t:.2f}", (8, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2); tiles.append(im)
        cols = 6; rows = [np.concatenate(tiles[r:r + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[r:r + cols])), axis=1) for r in range(0, len(tiles), cols)]
        cv2.imwrite(a.out, np.concatenate(rows, axis=0), [cv2.IMWRITE_JPEG_QUALITY, 90]); print("ok", a.out); return
    os.makedirs(a.out, exist_ok=True); f0, f1 = [int(v) for v in a.range.split(",")]; f1 = min(f1, sc.n)
    for i in range(max(0, f0 - 120), f0): sc.rig.advance(i / FPS)
    for i in range(f0, f1): cv2.imwrite(os.path.join(a.out, f"k_{i:04d}.jpg"), sc.render(i), [cv2.IMWRITE_JPEG_QUALITY, 97])
    print("done", a.clip, f0, f1)


if __name__ == "__main__":
    main()
