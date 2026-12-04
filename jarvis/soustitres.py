#!/usr/bin/env python3
"""Sous-titres simples, 1 à 3 mots à la fois, calés sur la voix (style des vidéos @buildwithmathias) :
petits, sans contour ni fond, ombre légère, police Inter SemiBold. Aucun halo, aucun dégradé, aucune animation lettre par lettre.

  Lucas  : blanc.
  Claude : néon bleu (cœur presque blanc, lueur bleue #1E5EFF de la boutique autour).

Les mots à venir de la phrase restent affichés en transparence ; le mot dit s'allume au moment où il est prononcé
(horodatage faster-whisper, recalé sur le texte corrigé par alignement difflib).

usage : python soustitres.py montage|finale IN.mp4 OUT.mp4
        python soustitres.py paris IN.mp4 OUT.mp4 words_paris.json
"""
import difflib, json, math, re, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H, FPS = 1080, 1920, 30
G = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/girl"
FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
SIZE, STROKE, Y_C, MAXW = 54, 0, 1690, 960
CHUNK_MAX = 20          # caractères max par bloc
CHUNK_WORDS = 3        # mots max par bloc
WEAK = {"me", "te", "est", "va", "vais", "pour", "à", "a", "de", "du", "un", "une", "le", "la", "les", "mon", "ma", "mes", "ta", "qui", "que", "et", "sur", "des", "aux", "ce", "en", "je", "tu", "il", "on"}
ACCENT = (30, 94, 255)   # #1E5EFF, bleu de la boutique
NEON_FAR, NEON_NEAR, NEON_CORE = (30, 94, 255), (70, 150, 255), (232, 242, 255)   # lueur large, lueur proche, cœur du néon

# (locuteur, début, fin, texte corrigé) — temps du montage v8
MONTAGE = [
    ("L", 0.00, 3.80, "Donc là, j'ai parlé à mon meilleur ami, qui est aussi mon date de ce soir : c'est Claude."),
    ("C", 4.70, 7.30, "Bonjour Nosleepin, je t'écoute."),
    ("L", 7.45, 13.70, "Claude, est-ce que tu peux me trouver un produit qui est viral, qui va faire de grosses marges "
                       "et qui va me rapporter beaucoup d'argent, s'il te plaît ?"),
    ("C", 14.45, 20.95, "J'ai trouvé : les semelles Cloud 4D. 62 % de marge, et la tendance explose."),
    ("L", 21.20, 22.70, "J'aime bien ce qu'elle propose."),
    ("L", 23.05, 24.05, "Vous en pensez quoi, les gars ?"),
    ("L", 24.08, 29.30, "Ok, on va partir sur ça. Fais-moi une boutique Shopify, s'il te plaît, qui vend un max."),
    ("L", 29.50, 31.20, "Le but, c'est de faire un maximum de sales."),
    ("C", 31.32, 32.70, "Je construis ta boutique."),
    ("C", 33.10, 35.50, "Voilà ta boutique. Regarde."),
    ("L", 37.70, 38.90, "Ok, c'est cool."),
    ("L", 40.30, 47.70, "Ok, maintenant, il faut faire des pubs, que les gens viennent sur ma boutique, "
                        "pour qu'ils puissent voir et acheter mes produits."),
    ("L", 47.85, 51.40, "Tu peux faire des pubs qui vont donner envie aux gens d'acheter ?"),
    ("C", 52.50, 55.00, "Trois créatives, prêtes à vendre."),
    ("L", 57.50, 59.00, "Ok, on va autoriser."),
    ("L", 60.20, 61.75, "Bien sûr, vas-y."),
    ("L", 61.85, 66.30, "Maintenant, poste sur Facebook et Instagram."),
    ("C", 66.38, 69.50, "C'est envoyé, Nosleepin."),
]
FINALE = [
    ("L", 0.00, 1.64, "Tout à l'heure, je vais parler à mon meilleur ami"),
    ("C", 1.64, 6.30, "Commente PROTOCOLE, et je t'envoie le guide à suivre !"),
]

# 2e vidéo (Pub Saint-Michel, plans C -> A -> D) — temps du montage montage2.py (alignement fin sur words_paris.json)
PARIS = [
    ("L", 0.10, 3.35, "Les gars, je suis à Marseille, j'ai commandé un petit cocktail."),
    ("L", 3.40, 6.60, "On va tenter de rentabiliser ça avec une partie de roulette."),
    ("L", 6.80, 8.05, "Non, les gars, je rigole."),
    ("L", 8.10, 9.80, "On va faire un business avec Claude."),
    ("L", 10.50, 11.30, "Bonjour Claude !"),
    ("C", 11.40, 13.50, "Bonjour Nosleepin, je t'écoute."),
    ("L", 13.65, 18.30, "Salut, ça va ? J'aimerais que tu trouves un produit viral que tout le monde va vouloir acheter."),
    ("C", 18.30, 21.80, "Les semelles Cloud 4D ! 62 % de marge."),
    ("L", 21.50, 23.40, "Ok, c'est cool, j'aime beaucoup."),
    ("L", 23.55, 28.45, "Maintenant, fais-moi une boutique en ligne, un site internet où les gens vont pouvoir payer."),
    ("C", 28.50, 30.00, "Je construis ta boutique."),
    ("L", 30.40, 34.70, "Ok, cool. Maintenant, fais-moi un site internet qui va donner aux gens envie de payer."),
    ("C", 34.75, 37.00, "Voilà ta boutique. Regarde."),
    ("L", 38.20, 41.30, "Ah ouais, le site, il est banger, les gars ! J'aime trop."),
    ("L", 41.40, 47.35, "Maintenant, il faut faire des pubs pour que les gens puissent venir sur mon site. Et comme ça, ils vont me donner leur argent."),
    ("C", 47.40, 48.85, "Tes trois pubs sont prêtes."),
    ("L", 48.90, 50.40, "Ok."),
    ("L", 51.60, 63.80, "C'est lourd, j'aime trop. Vas-y, maintenant poste sur tous les réseaux, comme ça le maximum de personnes vont voir mes pubs, "
                        "ils vont venir sur mon site et après ils vont acheter."),
    ("C", 63.83, 65.75, "C'est envoyé, Nosleepin."),
    ("L", 65.78, 68.25, "C'est magnifique les gars, j'aime trop, c'est trop facile."),
    ("L", 68.30, 71.80, "Si tu veux faire la même chose, commente PROTOCOLE et je t'envoie le guide."),
]


def norm(w):
    return re.sub(r"[^a-z0-9%]", "", w.lower().replace("é", "e").replace("è", "e").replace("ê", "e").replace("à", "a")
                  .replace("â", "a").replace("ç", "c").replace("î", "i").replace("ô", "o").replace("û", "u"))


def merge_tokens(ws):
    """faster-whisper découpe « j » + « 'ai », « Fais » + « -moi » : on recolle."""
    out = []
    for a, b, w in ws:
        if out and (w.startswith("'") or w.startswith("-")): out[-1] = [out[-1][0], b, out[-1][2] + w]
        elif w in ("?", "!", ":") and out: out[-1] = [out[-1][0], b, out[-1][2]]
        else: out.append([a, b, w])
    return out


def align(lines, wjson):
    """-> liste de blocs (locuteur, t_on, t_off, [(mot, t0, t1)])."""
    ws = merge_tokens(json.load(open(wjson)))
    blocks = []
    for who, ta, tb, text in lines:
        text = re.sub(r" ([:?!%])", "\u00a0\\1", text)   # ponctuation française collée au mot (espace insécable)
        mine = text.split(" ")
        hyp = [x for x in ws if ta - 0.15 <= x[0] < tb]
        sm = difflib.SequenceMatcher(a=[norm(w) for w in mine], b=[norm(x[2]) for x in hyp], autojunk=False)
        t = [None] * len(mine)
        for bl in sm.get_matching_blocks():
            for k in range(bl.size): t[bl.a + k] = (hyp[bl.b + k][0], hyp[bl.b + k][1])
        # mots non reconnus : interpolation entre voisins reconnus (au prorata des lettres)
        st = hyp[0][0] if hyp else ta; en = hyp[-1][1] if hyp else tb
        known = [(-1, st, st)] + [(i, *t[i]) for i in range(len(mine)) if t[i]] + [(len(mine), en, en)]
        for (i0, _, e0), (i1, s1, _) in zip(known, known[1:]):
            gap = list(range(i0 + 1, i1))
            if not gap: continue
            L = [max(1, len(norm(mine[i]))) for i in gap]; tot = sum(L); c = e0
            for i, l in zip(gap, L):
                d = (s1 - e0) * l / tot; t[i] = (c, c + d); c += d
        words = [(w, max(ta, a), b) for w, (a, b) in zip(mine, t)]
        # découpage en blocs d'une ligne : ponctuation, longueur, silence
        cur = []
        def flush():
            if cur: blocks.append([who, cur[0][1], None, list(cur)]); cur.clear()
        for k, x in enumerate(words):
            if cur:
                ln = len(" ".join(y[0] for y in cur + [x]))
                if x[1] - cur[-1][2] > 0.45: flush()
                elif ln > CHUNK_MAX or len(cur) >= CHUNK_WORDS:
                    carry = []
                    if len(cur) > 1 and cur[-1][0].lower() in WEAK: carry.insert(0, cur.pop())
                    flush(); cur.extend(carry)
            cur.append(x)
            if re.search(r"[,.:?!]$", x[0]) and k < len(words) - 1: flush()
        flush()
        # fin d'affichage : début du bloc suivant de la même phrase, sinon fin de phrase
        own = [b for b in blocks if b[2] is None]
        for j, b in enumerate(own):
            b[2] = own[j + 1][1] if j + 1 < len(own) else min(tb + 0.25, b[3][-1][2] + 0.8)
            b[1] = max(ta - 0.05, b[1] - 0.06)
    for j in range(len(blocks) - 1):   # jamais deux blocs en même temps
        blocks[j][2] = min(blocks[j][2], blocks[j + 1][1])
    return blocks


# ---------------------------------------------------------------- rendu des mots
_F = ImageFont.truetype(FONT, SIZE)
PAD = 30


def word_img(w, who, state):
    """-> RGBA numpy. Lucas : blanc, ombre légère. Claude : néon bleu (cœur clair, lueur proche + lueur large)."""
    f = _F; tw = int(f.getlength(w)) + 1; ph = int(SIZE * 1.4); P = PAD + (34 if who == "C" else 0)
    sz = (tw + 2 * P, ph + 2 * P); org = (P, P + ph // 2)
    if who == "L":
        sh = Image.new("RGBA", sz, (0, 0, 0, 0)); ImageDraw.Draw(sh).text((org[0], org[1] + 3), w, font=f, fill=(0, 0, 0, 255), anchor="lm")
        a = np.array(sh.filter(ImageFilter.GaussianBlur(4))); a[..., 3] = (a[..., 3] * 0.55).astype(np.uint8)
        tx = Image.new("RGBA", sz, (0, 0, 0, 0)); ImageDraw.Draw(tx).text(org, w, font=f, fill=(255, 255, 255), anchor="lm")
        return np.array(Image.alpha_composite(Image.fromarray(a, "RGBA"), tx))
    m = Image.new("L", sz, 0); ImageDraw.Draw(m).text(org, w, font=f, fill=255, anchor="lm", stroke_width=2, stroke_fill=255)
    far = np.array(m.filter(ImageFilter.GaussianBlur(SIZE * 0.50)), np.float32) / 255.0
    near = np.array(m.filter(ImageFilter.GaussianBlur(SIZE * 0.13)), np.float32) / 255.0
    rgb = np.zeros((sz[1], sz[0], 3), np.float32); al = np.zeros((sz[1], sz[0]), np.float32)
    for lay, col, k in ((far, NEON_FAR, 2.8), (near, NEON_NEAR, 2.4)):
        la = np.clip(lay * k, 0, 1); rgb = rgb * (1 - la[..., None]) + np.float32(col) * la[..., None]; al = al + la * (1 - al)
    core = Image.new("RGBA", sz, (0, 0, 0, 0)); ImageDraw.Draw(core).text(org, w, font=f, fill=NEON_CORE, anchor="lm")
    c = np.array(core).astype(np.float32); ca = c[..., 3] / 255.0
    rgb = rgb * (1 - ca[..., None]) + c[..., :3] * ca[..., None]; al = al + ca * (1 - al)
    return np.dstack([np.clip(rgb, 0, 255), np.clip(al * 255, 0, 255)]).astype(np.uint8)


def pill_img(w, h):
    """pilule pleine #1E5EFF (coins 100 % arrondis, comme les boutons de la boutique) + ombre portée discrète."""
    m = 24; S2 = 3; im = Image.new("RGBA", ((w + 2 * m) * S2, (h + 2 * m) * S2), (0, 0, 0, 0))
    sh = Image.new("L", im.size, 0); ImageDraw.Draw(sh).rounded_rectangle([m * S2, (m + 5) * S2, (m + w) * S2, (m + h + 5) * S2], h * S2 // 2, fill=90)
    im.putalpha(sh.filter(ImageFilter.GaussianBlur(9 * S2)))
    ImageDraw.Draw(im).rounded_rectangle([m * S2, m * S2, (m + w) * S2, (m + h) * S2], h * S2 // 2, fill=ACCENT + (255,))
    return np.array(im.resize((w + 2 * m, h + 2 * m), Image.LANCZOS))


_cache = {}


def wimg(w, who, state):
    k = (w, who, state)
    if k not in _cache: _cache[k] = word_img(w, who, state)
    return _cache[k]


def paste(frame, rgba, cx, cy, scale=1.0, alpha=1.0, dx=0):
    """colle rgba (RGB) centré en (cx, cy) sur frame (BGR)."""
    if alpha <= 0.01: return
    if abs(scale - 1.0) > 1e-3:
        import cv2
        rgba = cv2.resize(rgba, (max(2, int(rgba.shape[1] * scale)), max(2, int(rgba.shape[0] * scale))), interpolation=cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]; x0, y0 = int(round(cx - w / 2 + dx)), int(round(cy - h / 2))
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    s = rgba[ya - y0:yb - y0, xa - x0:xb - x0].astype(np.float32); al = s[..., 3:4] / 255.0 * alpha
    roi = frame[ya:yb, xa:xb].astype(np.float32)
    frame[ya:yb, xa:xb] = np.clip(roi * (1 - al) + s[..., 2::-1] * al, 0, 255).astype(np.uint8)


def layout(words):
    """positions (cx, cy) de chaque mot ; 1 ligne si possible, sinon 2 équilibrées."""
    sp = _F.getlength(" ") + STROKE + 2; L = [_F.getlength(w) for w in words]
    def width(a, b): return sum(L[a:b]) + sp * (b - a - 1)
    rows = [(0, len(words))]
    if width(0, len(words)) > MAXW and len(words) > 1:
        k = min(range(1, len(words)), key=lambda k: max(width(0, k), width(k, len(words))))
        rows = [(0, k), (k, len(words))]
    lh = int(SIZE * 1.25); pos = [None] * len(words)
    for r, (a, b) in enumerate(rows):
        x = W / 2 - width(a, b) / 2; y = Y_C + (r - (len(rows) - 1) / 2) * lh
        for i in range(a, b): pos[i] = (x + L[i] / 2, y); x += L[i] + sp
    layout.rows = [(width(a, b), Y_C + (r - (len(rows) - 1) / 2) * lh) for r, (a, b) in enumerate(rows)]
    return pos


def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2


def draw_block(frame, blk, t):
    who, ton, toff, words = blk
    a_blk = min(1.0, (t - ton) / 0.06, max(0.0, (toff - t) / 0.06))
    if a_blk <= 0: return
    pos = layout([w for w, _, _ in words])
    if who == "C":                                       # éclairage : le néon diffuse une lumière bleue sur le décor autour du texte
        for rw, ry in layout.rows:
            k = (int(rw), "light")
            if k not in _cache:
                hw, hh = int(rw / 2 + 170), 150; yy, xx = np.mgrid[-hh:hh, -hw:hw].astype(np.float32)
                _cache[k] = np.exp(-((xx / (rw / 2 + 60)) ** 2 + (yy / 62.0) ** 2))[..., None] * np.float32(NEON_FAR[::-1]) * 0.55
            L = _cache[k]; h2, w2 = L.shape[:2]; x0, y0 = int(W / 2 - w2 / 2), int(ry - h2 / 2)
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w2), min(H, y0 + h2)
            if xb > xa and yb > ya:
                roi = frame[ya:yb, xa:xb].astype(np.float32); add = L[ya - y0:yb - y0, xa - x0:xb - x0] * a_blk
                frame[ya:yb, xa:xb] = np.clip(255.0 - (255.0 - roi) * (255.0 - add) / 255.0, 0, 255).astype(np.uint8)
    for (w, _, _), (cx, cy) in zip(words, pos):
        paste(frame, wimg(w, who, "past"), cx, cy, 1.0, a_blk)


def main():
    which, src, out = sys.argv[1], sys.argv[2], sys.argv[3]
    if which == "montage": blocks = align(MONTAGE, f"{G}/fin/words_v8.json")
    elif which == "paris": blocks = align(PARIS, sys.argv[4])
    else: blocks = align(FINALE, f"{G}/fin/words_finale.json")
    for who, a, b, ws in blocks: print(f"{who} {a:6.2f}-{b:6.2f}  {' '.join(w for w, _, _ in ws)}")
    dec = subprocess.Popen(["ffmpeg", "-v", "error", "-i", src, "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], stdout=subprocess.PIPE)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", src, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p",
                            "-c:a", "copy", "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    fi = 0; n = W * H * 3
    while True:
        buf = dec.stdout.read(n)
        if len(buf) < n: break
        fr = np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy(); t = fi / FPS
        for blk in blocks:
            if blk[1] <= t < blk[2]: draw_block(fr, blk, t)
        enc.stdin.write(fr.tobytes()); fi += 1
    enc.stdin.close(); enc.wait(); dec.wait()
    print("ok", out, fi, "images")


if __name__ == "__main__":
    main()
