#!/usr/bin/env python3
"""Version « sur ta photo » : l'interface Shopify (écran + cartes flottantes) est incrustée en perspective sur une vraie photo de téléphone posé sur une table,
avec un lent zoom caméra. usage: python compose_photo.py photo.jpg flat_dir out_dir"""
import sys, os, cv2, numpy as np
photo, flat, out = sys.argv[1:4]; os.makedirs(out, exist_ok=True)
im = cv2.imread(photo); H0, W0 = im.shape[:2]; k = W0 / 1999
Q = (np.array([(636, 328), (1086, 334), (1150, 1112), (548, 1124)]) * k).astype(np.float32)   # coins de l'écran dans la photo
SW, SH = 828, 1768; SRC = np.float32([(0, 0), (SW, 0), (SW, SH), (0, SH)]); Hm = cv2.getPerspectiveTransform(SRC, Q)
T_LIFT = 7.0; CARDS = [cv2.imread(os.path.join(flat, f'card_{i}.png'), cv2.IMREAD_UNCHANGED) for i in range(3)]
CARD_X, CARD_W, CARD_H, CARD_Y0, CARD_STEP, NARR = 28, 772, 146, 690, 162, 5
eo = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
def over(dst, src, mask_alpha=None):
    a = src[..., 3:4].astype(np.float32) / 255.0
    if mask_alpha is not None: a = a * mask_alpha
    dst[:] = dst * (1 - a) + src[..., :3] * a
def warp_rgba(img, M, size): return cv2.warpPerspective(img, M, size, flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
# on assombrit un peu la photo pour que l'écran allumé « ressorte » comme dans l'original
base = (im.astype(np.float32) * 0.82).clip(0, 255)
_m = np.zeros((H0, W0), np.float32); cv2.fillConvexPoly(_m, Q.astype(np.int32), 1.0); _m = cv2.GaussianBlur(cv2.dilate(_m, np.ones((60, 60), np.uint8)), (0, 0), 110)
base = base * (1 - _m[..., None] * (1 - np.float32([0.66, 0.84, 0.95])) ) * (1 - 0.12 * _m[..., None])   # retire le halo bleuté de l'écran d'origine
OW, OH = 1080, 1920
GLOW = np.zeros((H0, W0, 3), np.float32); cv2.fillConvexPoly(GLOW, Q.astype(np.int32), (235, 215, 170)); GLOW = cv2.GaussianBlur(GLOW, (0, 0), 60) * 0.10
FR = [int(x) for x in sys.argv[4].split(',')] if len(sys.argv) > 4 else range(300)
for f in FR:
    t = f / 30; scr = cv2.imread(os.path.join(flat, f's_{f:04d}.png'), cv2.IMREAD_UNCHANGED)
    # alpha prémultiplié -> BGRA : PNG déjà en RGBA par le navigateur, OpenCV lit BGRA
    frame = base.copy()
    # lueur de l'écran sur la table
    frame = np.clip(frame + GLOW, 0, 255)
    sw = warp_rgba(scr, Hm, (W0, H0)); over(frame, sw)
    # cartes flottantes
    lt = t - T_LIFT
    if lt >= 0:
        for kk in range(3):
            u = eo((lt - 0.18 * kk) / 1.9)
            i = NARR - 1 - kk; slot = NARR - 1 - i
            cx, cy = CARD_X + CARD_W / 2, CARD_Y0 + slot * CARD_STEP + CARD_H / 2
            p0 = cv2.perspectiveTransform(np.float32([[[cx, cy]]]), Hm)[0, 0]
            sc = np.linalg.norm(Q[1] - Q[0]) / SW * (0.9 + 0.1 * cy / SH)            # échelle px/px à cet endroit de l'écran
            w = CARD_W * sc * (1.0 + 0.18 * u); h = CARD_H * sc * (1.0 + 0.18 * u)
            lift = u * (p0[1] - [380, 220, 60][kk]) + np.sin(lt * 1.6 + kk * 1.7) * 6 * u
            cyy = p0[1] - lift; cxx = p0[0] + u * [-10, 6, -4][kk]
            # ombre sur la table (au pied de la carte)
            sh = np.zeros((H0 // 4, W0 // 4), np.float32); cv2.ellipse(sh, (int(p0[0] / 4), int((p0[1] + 8) / 4)), (int(w * 0.125), int(h * 0.055)), 0, 0, 360, 1.0, -1); sh = cv2.resize(cv2.GaussianBlur(sh, (0, 0), 12), (W0, H0)) * 0.28 * u
            frame = frame * (1 - sh[..., None])
            squash = 1 - 0.25 * u                                                 # carte qui se redresse : hauteur apparente
            hw0 = w / 2 * (1 - 0.02 * u); hw1 = w / 2 * (1 + 0.04 * u)
            dst = np.float32([[cxx - hw0, cyy - h * squash / 2], [cxx + hw0, cyy - h * squash / 2], [cxx + hw1, cyy + h * squash / 2], [cxx - hw1, cyy + h * squash / 2]])
            M = cv2.getPerspectiveTransform(np.float32([[0, 0], [CARDS[kk].shape[1], 0], [CARDS[kk].shape[1], CARDS[kk].shape[0]], [0, CARDS[kk].shape[0]]]), dst)
            cw = warp_rgba(CARDS[kk], M, (W0, H0)); over(frame, cw)
    # caméra : cadrage 9:16, lent zoom + dérive vers le haut quand les cartes montent
    z = 1.0 + 0.30 * (1 - np.cos(np.pi * min(1, t / 10))) / 2
    ch = H0 / z; cw_ = ch * 9 / 16; cx_c = (Q[:, 0].mean()) + 0.0; cy_c = lerp = (H0 * 0.52) * (1 - min(1, max(0, (t - 6) / 4)) * 0.28) + 0 
    x0 = np.clip(cx_c - cw_ / 2, 0, W0 - cw_); y0 = np.clip(cy_c - ch / 2, 0, H0 - ch)
    Mc = np.float32([[OW / cw_, 0, -x0 * OW / cw_], [0, OH / ch, -y0 * OH / ch]])
    outf = cv2.warpAffine(np.clip(frame, 0, 255).astype(np.uint8), Mc, (OW, OH), flags=cv2.INTER_CUBIC)
    cv2.imwrite(os.path.join(out, f'p_{f:04d}.jpg'), outf, [cv2.IMWRITE_JPEG_QUALITY, 93])
print('done')
