#!/usr/bin/env python3
"""Montage « dynamique » (guide VIDÉOS DYNAMIQUES) à partir des images rendues r1/r2(/r3) et des bandes son v8 :
- coupes dans les silences (on retire les temps morts), plans courts, changement de cadrage toutes les ~2,7 s ;
- micro-glitch à chaque coupe, plans d'impact (zoom + séparation RVB + flash + mot géant) sur 3 mots clés ;
- sous-titres MAJUSCULES, 1 à 4 mots, une ligne, mot clé en jaune, « pop » à chaque apparition ;
- bruitages réalistes (whoosh / impact / pop / glitch) calés sur les coupes et les mots clés, musique avec ducking, -14 LUFS ; grain léger.
usage : python dynamique.py SORTIE.mp4 [--final]     (--final : ajoute la scène finale r3 à la suite)"""
import json, math, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

G = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/girl"
SX = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/sfx"
W, H, FPS, SR = 1080, 1920, 30, 44100
FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"; FONT_K = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
YELLOW = (255, 214, 0)

# ---- montage v8 : ce que gardait chaque plan (pour convertir la ligne de temps T du montage v8 en (plan, temps source))
CUTS = {1: [(0.0, 7.4), (8.15, 26.1), (26.75, 30.7), (31.0, 34.6)], 2: [(0.0, 8.1), (9.05, 25.6), (27.5, 31.7), (32.5, 40.27)]}
BOUNDS = []; _t = 0.0
for _c in (1, 2):
    for _a, _b in CUTS[_c]: BOUNDS.append((_c, _a, _b, _t, _t + (_b - _a))); _t += _b - _a

# ---- plans gardés (ligne de temps du montage v8). Chaque bord est recalé sur le silence le plus proche.
SEG_T = [(0.00, 7.35), (7.40, 13.60), (14.30, 21.15), (21.20, 22.95), (24.00, 29.35), (31.30, 37.00), (37.65, 38.95),
         (41.50, 45.15), (47.80, 51.30), (52.40, 56.90), (61.85, 69.52)]

# ---- sous-titres (T, T, texte, mots clés, locuteur L = Lucas / C = Claude) : petits, 1 ligne de préférence, 2 max
SUBS = [
    (0.00, 2.00, "Donc là, j'ai parlé à mon meilleur ami", [], "L"), (2.10, 4.00, "Mon date de ce soir : c'est Claude", ["Claude"], "L"),
    (4.95, 7.30, "Bonjour No Sleepin, je t'écoute.", [], "C"),
    (7.50, 10.50, "Claude, tu peux me trouver un produit viral", ["viral"], "L"),
    (10.50, 11.90, "qui va faire de grosses marges", [], "L"), (11.90, 13.60, "qui va me rapporter beaucoup d'argent, s'il te plaît", [], "L"),
    (14.55, 16.95, "J'ai trouvé : les semelles Cloud 4D.", ["Cloud", "4D"], "C"),
    (17.80, 20.95, "62 % de marge, et la tendance explose.", ["62", "%"], "C"),
    (21.30, 22.95, "J'aime bien ce qu'elle propose", [], "L"),
    (24.15, 25.15, "On va partir sur ça.", [], "L"), (25.20, 27.40, "Fais-moi une boutique Shopify, s'il te plaît,", ["Shopify"], "L"),
    (27.40, 29.35, "qui vend un max", [], "L"),
    (31.45, 32.75, "Je construis ta boutique…", [], "C"), (33.20, 35.50, "Voilà ta boutique. Regarde.", [], "C"),
    (37.80, 38.90, "OK, c'est cool.", [], "L"),
    (41.55, 43.90, "Maintenant, il faut faire des pubs", [], "L"), (43.90, 45.15, "que les gens viennent sur ma boutique", [], "L"),
    (47.85, 51.30, "Tu peux faire des pubs qui donnent envie aux gens d'acheter ?", [], "L"),
    (52.60, 56.90, "Trois créatives, prêtes à vendre.", [], "C"),
    (61.90, 65.00, "Maintenant, je vais aller sur Facebook,", [], "C"), (65.05, 66.35, "Instagram et TikTok.", [], "C"),
    (66.40, 69.50, "C'est envoyé, No Sleepin.", [], "C"),
]
FINAL_SUBS = [(1.70, 3.00, "Commente PROTOCOLE,", ["PROTOCOLE,"], "C"), (3.05, 5.40, "et je t'envoie le guide à suivre !", [], "C")]
# ---- plans d'impact (T, mot géant)
IMPACTS = [(9.95, ""), (17.85, ""), (67.35, "")]      # punch zoom + flash, sans texte
# ---- bruitages ponctuels (T, nom, volume)
POPS = [(15.55, "pop", 0.35), (29.40, "pop", 0.35), (52.45, "pop", 0.35)]
WHOOSH_APPEAR = 3.70                                    # la petite fille sort du téléphone


def snap_silence(env, t, win=0.13):
    """déplace t vers le point de plus faible énergie voisin (une coupe tombe toujours dans un silence)."""
    i0, i1 = int(max(0, (t - win)) * 100), int(min(len(env) - 1, (t + win) * 100))
    return (i0 + int(np.argmin(env[i0:i1 + 1]))) / 100.0


def ld_audio(path, ch=2):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.float32); return a.reshape(-1, 2) if ch == 2 else a


def pieces(T0, T1):
    """[(plan, src0, src1)] : on découpe aux frontières des coupes du montage v8."""
    out = []
    for c, a, b, ta, tb in BOUNDS:
        lo, hi = max(T0, ta), min(T1, tb)
        if hi - lo > 1e-3: out.append((c, a + (lo - ta), a + (hi - ta)))
    return out


def ease_out_back(u):
    u = min(1.0, max(0.0, u)); return 1 + 2.7 * (u - 1) ** 3 + 1.7 * (u - 1) ** 2


def _lines(f, words, maxw):
    """1 ligne si elle tient, sinon 2 lignes équilibrées."""
    wsp = f.getlength(" "); L = lambda ws_: f.getlength(" ".join(ws_))
    if L(words) <= maxw or len(words) < 2: return [words]
    best = min(range(1, len(words)), key=lambda k: max(L(words[:k]), L(words[k:])))
    return [words[:best], words[best:]]


def render_text(text, keys, size, stroke, maxw=960, claude=False):
    """sous-titre -> RGBA (PIL), 1 ligne de préférence, 2 max.
    normal : blanc + contour noir, mots clés en jaune.  claude : cyan clair, liseré bleu, halo bleu lumineux, mots clés blancs."""
    words = text.split(" ")
    while True:
        f = ImageFont.truetype(FONT, size); lines = _lines(f, words, maxw)
        if max(f.getlength(" ".join(l)) for l in lines) <= maxw or size < 30: break
        size -= 2
    wsp = f.getlength(" "); lh = int(size * 1.22); pad = stroke + 6 + (int(size * 0.6) if claude else 0)
    tw = max(f.getlength(" ".join(l)) for l in lines)
    sz = (int(tw) + 2 * pad, lh * len(lines) + 2 * pad)

    def draw(dr, fill_fn, sw, sf):
        for li, l in enumerate(lines):
            x = pad + (tw - f.getlength(" ".join(l))) / 2; y = pad + lh * li + lh // 2
            for w in l:
                dr.text((x, y), w, font=f, fill=fill_fn(w), anchor="lm", stroke_width=sw, stroke_fill=sf); x += f.getlength(w) + wsp
    if not claude:
        sh = Image.new("RGBA", sz, (0, 0, 0, 0)); draw(ImageDraw.Draw(sh), lambda w: (0, 0, 0, 255), stroke + 2, (0, 0, 0, 255))
        a = np.array(sh.filter(ImageFilter.GaussianBlur(size * 0.12))); a[..., 3] = (a[..., 3] * 0.55).astype(np.uint8)
        txt = Image.new("RGBA", sz, (0, 0, 0, 0))
        draw(ImageDraw.Draw(txt), lambda w: YELLOW if w in keys else (255, 255, 255), stroke, (0, 0, 0))
        return Image.alpha_composite(Image.fromarray(a, "RGBA"), txt)
    m = Image.new("L", sz, 0); draw(ImageDraw.Draw(m), lambda w: 255, stroke, 255)
    g = (np.array(m.filter(ImageFilter.GaussianBlur(size * 0.30)), np.float32) * 1.4
         + np.array(m.filter(ImageFilter.GaussianBlur(size * 0.09)), np.float32) * 0.9)
    glow = np.zeros((sz[1], sz[0], 4), np.uint8); glow[..., 0] = 20; glow[..., 1] = 150; glow[..., 2] = 255
    glow[..., 3] = np.clip(g, 0, 225).astype(np.uint8)
    txt = Image.new("RGBA", sz, (0, 0, 0, 0))
    draw(ImageDraw.Draw(txt), lambda w: (255, 255, 255) if w in keys else (175, 238, 255), max(3, stroke - 1), (0, 52, 130))
    return Image.alpha_composite(Image.fromarray(glow, "RGBA"), txt)


def overlay(frame, rgba, cx, cy, scale=1.0, alpha=1.0):
    if scale != 1.0: rgba = rgba.resize((max(2, int(rgba.width * scale)), max(2, int(rgba.height * scale))), Image.BILINEAR)
    a = np.array(rgba); h, w = a.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    s = a[ya - y0: yb - y0, xa - x0: xb - x0].astype(np.float32); al = s[..., 3:4] / 255.0 * alpha
    roi = frame[ya:yb, xa:xb].astype(np.float32); frame[ya:yb, xa:xb] = np.clip(roi * (1 - al) + s[..., :3][..., ::-1] * al, 0, 255).astype(np.uint8)


def zoom_img(img, z):
    if z <= 1.0001: return img
    cw, ch = W / z, H / z; x0 = (W - cw) * 0.7; y0 = (H - ch) * 0.3
    return cv2.warpAffine(img, np.float32([[z, 0, -x0 * z], [0, z, -y0 * z]]), (W, H), flags=cv2.INTER_LINEAR)


def rgb_split(img, amp):
    a = int(round(amp))
    if a <= 0: return img
    o = img.copy(); o[..., 2] = np.roll(img[..., 2], a, axis=1); o[..., 0] = np.roll(img[..., 0], -a, axis=1); return o


def glitch_slices(img, seed, n=3, mx=40):
    r = np.random.default_rng(seed); o = img.copy()
    for _ in range(n):
        y = int(r.integers(0, H - 120)); h = int(r.integers(20, 110)); o[y:y + h] = np.roll(o[y:y + h], int(r.integers(-mx, mx)), axis=1)
    return o


def main():
    out_path = sys.argv[1]; final = "--final" in sys.argv
    aud = {1: ld_audio(f"{G}/audio1_v8.wav"), 2: ld_audio(f"{G}/audio2_v8.wav")}
    # ---- enveloppe d'énergie du montage v8 (pour recaler les coupes sur les silences)
    st = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"{G}/montage_fille_v8.mp4", "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    env = np.array([np.sqrt((st[i * 160: i * 160 + 480] ** 2).mean() + 1e-12) for i in range(len(st) // 160 - 2)], np.float32)
    env = np.convolve(env, np.ones(3) / 3, mode="same")
    segs = []
    for a, b in SEG_T:
        a2 = a if a <= 0.01 else snap_silence(env, a); b2 = b if b >= 69.4 else snap_silence(env, b); segs.append((a2, b2))
    # ---- ligne de temps de sortie
    tl = []; t_out = 0.0   # (T0, T1, out0, out1)
    for a, b in segs: n = round((b - a) * FPS); tl.append((a, b, t_out, t_out + n / FPS)); t_out += n / FPS
    main_dur = t_out; fin_dur = 6.3 if final else 0.0; total = main_dur + fin_dur

    def Tout(T):
        for a, b, o0, o1 in tl:
            if a - 1e-6 <= T <= b + 1e-6: return o0 + (T - a)
        return None
    print("plans (T):", [(round(a, 2), round(b, 2)) for a, b in segs]); print("durée principale %.2f s%s" % (main_dur, " + finale 6.3 s" if final else ""))
    # ---- coupes / battements de cadrage
    cuts = []   # (t_out, kind) kind: 'seg' coupe de plan, 'piece' raccord interne, 'beat' changement de cadrage
    frames = []  # (plan, src_frame, t_out, cut_start_t_out)
    for si, (a, b, o0, o1) in enumerate(tl):
        pcs = pieces(a, b); n_tot = round((b - a) * FPS); fo = 0
        for pi, (c, s0, s1) in enumerate(pcs):
            n = round((s1 - s0) * FPS) if pi < len(pcs) - 1 else n_tot - fo
            for j in range(n): frames.append((c, int(round(s0 * FPS)) + j, o0 + (fo + j) / FPS))
            if pi == 0: cuts.append((o0 + fo / FPS, "seg"))
            else: cuts.append((o0 + fo / FPS, "piece"))
            fo += n
        # battements de cadrage toutes les ~2,7 s dans les plans longs
        t = o0 + 2.7
        while t < o1 - 1.3: cuts.append((t, "beat")); t += 2.7
    if final:
        cuts.append((main_dur, "seg"))
        for j in range(int(6.3 * FPS)): frames.append((3, j, main_dur + j / FPS))
        t = main_dur + 2.4
        while t < total - 1.2: cuts.append((t, "beat")); t += 2.4
    cuts.sort(); cut_frames = [(int(round(t * FPS)), k) for t, k in cuts]
    # ---- sous-titres et impacts en temps de sortie
    subs = []
    for (a, b, txt, keys, who) in SUBS:
        ta, tb = Tout(a), Tout(b)
        if ta is None: ta = Tout(a + 0.15)
        if tb is None: tb = Tout(b - 0.15)
        if ta is None or tb is None: continue
        subs.append((ta, tb, txt, keys, who))
    if final: subs += [(main_dur + a, main_dur + b, t, k, wh) for a, b, t, k, wh in FINAL_SUBS]
    subs_img = [(ta, tb, render_text(txt, keys, 54, 5, claude=(who == "C"))) for ta, tb, txt, keys, who in subs]
    imps = [(Tout(T), w) for T, w in IMPACTS if Tout(T) is not None]
    imp_img = {}  # plus de mots géants
        # ---- vidéo
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "17", "-preset", "slow", "-pix_fmt", "yuv420p", "/tmp/_d_video.mp4"], stdin=subprocess.PIPE)
    state = 0; ci = 0; last_cut_f = -999; rng = np.random.default_rng(1); imp_frames = [(int(round(t * FPS)), w) for t, w in imps]
    for fi, (c, sf, to) in enumerate(frames):
        while ci < len(cut_frames) and cut_frames[ci][0] <= fi:
            state ^= 1; last_cut_f = cut_frames[ci][0]; ck = cut_frames[ci][1]; ci += 1
        d = {1: f"{G}/r1", 2: f"{G}/r2", 3: f"{G}/r3"}[c]; img = cv2.imread(f"{d}/k_{sf:04d}.jpg")
        if img is None: img = np.zeros((H, W, 3), np.uint8)
        kc = fi - last_cut_f; z = (1.0, 1.07)[state] * (1 + 0.05 * math.exp(-kc / 3.5) if kc >= 0 else 1.0)
        ik = None
        for f0, w in imp_frames:
            if 0 <= fi - f0 < 26: ik = (fi - f0, w)
        if ik: z *= 1 + 0.26 * math.exp(-ik[0] / 6.0) + (0.10 if ik[0] < 24 else 0.0) * (1 - ik[0] / 24)
        img = zoom_img(img, z)
        if kc in (0, 1, 2): img = glitch_slices(rgb_split(img, 12 - 3 * kc), fi * 7 + kc, 2 + (kc == 0))
        if kc == 0: img = np.clip(img.astype(np.float32) * 0.82 + 255 * 0.18, 0, 255).astype(np.uint8)
        if ik:
            k, w = ik; img = rgb_split(img, 18 * math.exp(-k / 3.5))
            if k < 4: img = np.clip(img.astype(np.float32) * (1 - 0.5 * math.exp(-k / 1.4)) + 255 * 0.5 * math.exp(-k / 1.4), 0, 255).astype(np.uint8)
            if w and 1 <= k <= 22: overlay(img, imp_img[w], W // 2, 900, ease_out_back((k - 1) / 5.0) * (1.0 + 0.04 * (k / 22.0)), alpha=min(1.0, (23 - k) / 5.0))
        for ta, tb, im in subs_img:
            if ta <= to < tb:
                u = (to - ta) / 0.15; overlay(img, im, W // 2, 1470, 0.94 + 0.06 * ease_out_back(u), alpha=min(1.0, u * 1.5))
        # grain léger + contraste
        g = rng.standard_normal((H // 2, W // 2, 1)).astype(np.float32) * 3.2; g = cv2.resize(g[..., 0], (W, H))[..., None]
        img = np.clip((img.astype(np.float32) - 128.0) * 1.04 + 128.0 + g, 0, 255).astype(np.uint8)
        enc.stdin.write(img.tobytes())
    enc.stdin.close(); enc.wait()
    # ---- audio : voix + musique (ducking) + bruitages
    fade = int(0.012 * SR); parts = []
    for si, (a, b, o0, o1) in enumerate(tl):
        pcs = pieces(a, b); n_tot = round((b - a) * FPS) * SR // FPS; seg = []
        for c, s0, s1 in pcs:
            x = aud[c][int(round(s0 * FPS) / FPS * SR): int(round(s0 * FPS) / FPS * SR) + int(round((s1 - s0) * FPS) / FPS * SR)].copy(); seg.append(x)
        x = np.concatenate(seg)[:n_tot]
        if len(x) < n_tot: x = np.concatenate([x, np.zeros((n_tot - len(x), 2), np.float32)])
        x[:fade] *= np.linspace(0, 1, fade)[:, None]; x[-fade:] *= np.linspace(1, 0, fade)[:, None]; parts.append(x)
    if final:
        x = ld_audio(f"{G}/audio3_v8.wav")[: int(6.3 * SR)].copy(); x[:fade] *= np.linspace(0, 1, fade)[:, None]; parts.append(x)
    voice = np.concatenate(parts); N = len(voice)
    def put(dst, snd, t, gain, peak_align=True):
        pk = int(np.argmax(np.abs(snd).max(axis=1))) if peak_align else 0; s = int(t * SR) - pk
        a0, b0 = max(0, s), min(len(dst), s + len(snd))
        if b0 > a0: dst[a0:b0] += snd[a0 - s: b0 - s] * gain
    def sfx(name, maxlen=None, fadeout=0.08):
        x = ld_audio(f"{SX}/{name}.aac")
        if maxlen: x = x[: int(maxlen * SR)]
        if fadeout and len(x) > int(fadeout * SR): x = x.copy(); x[-int(fadeout * SR):] *= np.linspace(1, 0, int(fadeout * SR))[:, None]
        return x
    S_ = {"w1": sfx("whoosh1", 1.2, 0.25), "w2": sfx("whoosh2", 1.0, 0.25), "imp": sfx("impact1", 1.3, 0.5), "pop": sfx("pop1", 0.3, 0.05), "gl": sfx("glitch1", 0.45, 0.1)}
    fx = np.zeros((N, 2), np.float32); wi = 0
    for t, k in cuts:
        if k == "seg" and t > 0.05:
            put(fx, S_["w1" if wi % 2 == 0 else "w2"], t - 0.02, 0.30); wi += 1
            if wi % 2 == 0: put(fx, S_["gl"], t, 0.20)
        elif k == "piece": put(fx, S_["gl"], t, 0.18)
        elif k == "beat": put(fx, S_["w2"], t, 0.16)
    put(fx, S_["w1"], Tout(WHOOSH_APPEAR) or WHOOSH_APPEAR, 0.40)
    for ti, w in imps: put(fx, S_["imp"], ti + 0.05, 0.50); put(fx, S_["w1"], ti, 0.32)
    for T, nm, gv in POPS:
        to = Tout(T)
        if to is not None: put(fx, S_[nm], to, gv)
    mu = ld_audio(f"{SX}/music1.aac"); mu = mu[:N] if len(mu) >= N else np.concatenate([mu, np.zeros((N - len(mu), 2), np.float32)])
    mu = mu.copy(); mu[: int(0.4 * SR)] *= np.linspace(0, 1, int(0.4 * SR))[:, None]; mu[-int(1.6 * SR):] *= np.linspace(1, 0, int(1.6 * SR))[:, None]
    for nm, arr in (("voice", voice), ("music", mu * 0.55), ("fx", fx)):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", f"/tmp/_d_{nm}.wav"], input=np.clip(arr, -1, 1).astype(np.float32).tobytes(), check=True)
    fc = ("[0:a]highpass=f=90,acompressor=threshold=0.1:ratio=2.2:attack=6:release=140:makeup=1.2,asplit=2[v][vs];"
          "[1:a][vs]sidechaincompress=threshold=0.02:ratio=9:attack=15:release=280:makeup=1[m];"
          "[v][m][2:a]amix=inputs=3:normalize=0[o]")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/_d_voice.wav", "-i", "/tmp/_d_music.wav", "-i", "/tmp/_d_fx.wav", "-filter_complex", fc, "-map", "[o]", "-ar", "44100", "/tmp/_d_pre.wav"], check=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", "/tmp/_d_pre.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr
    m = json.loads(r[r.rindex("{"):r.rindex("}") + 1])
    ln = (f"loudnorm=I=-14:TP=-1.5:LRA=9:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true,alimiter=limit=0.84")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/_d_pre.wav", "-af", ln, "-ar", "44100", "/tmp/_d_mix.wav"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", "/tmp/_d_video.mp4", "-i", "/tmp/_d_mix.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_path], check=True)
    print("ok", out_path, "durée %.2f" % total)


if __name__ == "__main__": main()
