#!/usr/bin/env python3
"""Éléments graphiques de l'original (suite 22 -> 60 s), dessinés en post pour que les textes soient nets :
bandeau « L'ENCEINTE GÉANTE », panneau « RÉSISTE… 1 000 000 € », chrono du défi + tampon « PERDU », plaquette « BERNARD comptable »,
étiquettes de scène (L'ENTRETIEN, LE PERMIS, MON MARIAGE, CHAQUE MATIN, CHAQUE SOIR), tampon « RECALÉ », plan anti-Doudou, « JOUR 1 ».
Sortie : vidéo RGBA (qtrle) de 60 s à 30 fps, à superposer avant les sous-titres.
"""
import math, subprocess
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
FB = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
FM = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
YEL, RED, CREAM, DARK, GREEN = (255, 214, 0), (214, 40, 40), (250, 240, 215), (30, 30, 34), (30, 150, 60)


def font(sz, mono=False): return ImageFont.truetype(FM if mono else FB, int(sz))


def pill(text, sz=40, fg=YEL, bg=(20, 20, 24, 215), pad=(26, 14)):
    f = font(sz); l, t, r, b = f.getbbox(text); w, h = r - l + 2 * pad[0], b - t + 2 * pad[1]
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], h // 4, fill=bg, outline=(255, 255, 255, 230), width=3)
    d.text((pad[0] - l, pad[1] - t), text, font=f, fill=fg + (255,)); return im


def outlined(text, sz, fill, stroke=8, sfill=(0, 0, 0)):
    f = font(sz); l, t, r, b = f.getbbox(text, stroke_width=stroke); w, h = r - l + 2 * stroke + 8, b - t + 2 * stroke + 8
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(im).text((stroke + 4 - l, stroke + 4 - t), text, font=f, fill=fill + (255,), stroke_width=stroke, stroke_fill=sfill + (255,)); return im


def stamp(text, sz, col=RED, angle=-12):
    f = font(sz); l, t, r, b = f.getbbox(text); pad = 22; w, h = r - l + 2 * pad, b - t + 2 * pad
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 14, outline=col + (255,), width=9, fill=(255, 255, 255, 40)); d.text((pad - l, pad - t), text, font=f, fill=col + (255,))
    return im.rotate(angle, expand=True, resample=Image.BICUBIC)


def sign_card():
    w, h = 880, 760; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 26, fill=RED + (255,)); d.rounded_rectangle([22, 22, w - 23, h - 23], 14, fill=CREAM + (255,))
    def ctr(text, y, sz, fill):
        f = font(sz); l, t, r, b = f.getbbox(text); d.text(((w - (r - l)) / 2 - l, y), text, font=f, fill=fill + (255,))
    ctr("RÉSISTE À", 70, 70, DARK); ctr("ALLÔ DOUDOU", 160, 92, (200, 30, 30)); ctr("PENDANT 30 SECONDES", 280, 54, DARK)
    ctr("1 000 000 €", 395, 124, GREEN); ctr("SANS DANSER. MÊME UN PEU.", 570, 44, DARK); ctr("PERSONNE N'A JAMAIS RÉUSSI.", 650, 44, (200, 30, 30))
    return im


def plan_card(show_30, show_0):
    w, h = 940, 360; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 20, fill=CREAM + (245,), outline=RED + (255,), width=8)
    f = font(66); l, t, r, b = f.getbbox("PLAN ANTI-DOUDOU"); d.text(((w - (r - l)) / 2 - l, 24 - t), "PLAN ANTI-DOUDOU", font=f, fill=RED + (255,))
    if show_30:
        d.rounded_rectangle([90, 140, 430, 330], 16, fill=(255, 255, 255, 255), outline=DARK + (255,), width=5)
        f1, f2 = font(96), font(44); d.text((260, 205), "30", font=f1, fill=DARK + (255,), anchor="mm"); d.text((260, 290), "JOURS", font=f2, fill=DARK + (255,), anchor="mm")
    if show_0:
        d.ellipse([560, 130, 850, 330], fill=(255, 255, 255, 255), outline=RED + (255,), width=9)
        d.text((705, 210), "0", font=font(110), fill=RED + (255,), anchor="mm"); d.text((705, 288), "DANSE", font=font(40), fill=RED + (255,), anchor="mm")
    return im


def timer(v, lost):
    t = f"00:{int(v):02d}.{int(round((v - int(v)) * 100)) % 100:02d}"; f = font(70, mono=True); l, tt, r, b = f.getbbox(t); pad = 24
    w, h = r - l + 2 * pad, b - tt + 2 * pad; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = RED if lost else (255, 255, 255)
    d.rounded_rectangle([0, 0, w - 1, h - 1], 18, fill=(15, 15, 18, 235), outline=col + (255,), width=5); d.text((pad - l, pad - tt), t, font=f, fill=col + (255,)); return im


def build_elements():
    E = []   # (t0, t1, image ou fonction(t)->image, centre (x, y), animation)
    E.append((22.24, 24.23, outlined("L'ENCEINTE", 92, YEL, 9), (540, 250), "pop"))
    E.append((22.24, 24.23, outlined("GÉANTE", 92, YEL, 9), (540, 360), "pop"))
    E.append((24.23, 27.93, sign_card(), (540, 690), "pop"))
    def tm(t):
        v = min(0.37 + 0.68 * (t - 28.0), 1.90) if t >= 28.0 else 0.0
        return timer(max(v, 0.0), t >= 30.3)
    E.append((27.93, 33.3, tm, (540, 170), "none"))
    E.append((30.5, 33.3, stamp("PERDU", 150), (540, 520), "pop"))
    E.append((33.6, 37.9, pill("BERNARD", 52, (20, 20, 24), YEL + (255,)), (250, 1430), "pop"))
    E.append((33.6, 37.9, pill("comptable", 32, (255, 255, 255), (20, 20, 24, 215), (18, 8)), (250, 1505), "pop"))
    for a, b, txt in ((38.1, 42.6, "L'ENTRETIEN"), (42.6, 46.0, "LE PERMIS"), (46.0, 51.53, "MON MARIAGE"), (55.23, 57.4, "CHAQUE MATIN"), (57.4, 59.6, "CHAQUE SOIR")):
        im = pill(txt, 46); E.append((a, b, im, (40 + im.width // 2, 130), "pop"))
    E.append((44.9, 46.0, stamp("RECALÉ", 150, RED, -14), (540, 700), "pop"))
    E.append((51.7, 53.3, plan_card(False, False), (540, 330), "pop"))
    E.append((53.3, 54.3, plan_card(True, False), (540, 330), "none"))
    E.append((54.3, 55.23, plan_card(True, True), (540, 330), "none"))
    E.append((59.6, 60.0, outlined("JOUR 1", 190, (255, 255, 255), 12), (540, 700), "pop"))
    return E


def render(path, total=60.0):
    E = build_elements()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "qtrle", path], stdin=subprocess.PIPE)
    empty = Image.new("RGBA", (W, H), (0, 0, 0, 0)).tobytes()
    for f in range(int(total * FPS)):
        T = f / FPS; act = [e for e in E if e[0] <= T < e[1]]
        if not act: p.stdin.write(empty); continue
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for t0, t1, img, (cx, cy), anim in act:
            el = img(T) if callable(img) else img; a = T - t0
            if anim == "pop" and a < 0.18:
                s = 0.7 + 0.45 * math.sin(min(a / 0.18, 1) * math.pi / 2 * 1.0) if a < 0.12 else 1.15 - 0.15 * ((a - 0.12) / 0.06)
                el = el.resize((max(1, int(el.width * s)), max(1, int(el.height * s))), Image.BICUBIC)
            im.alpha_composite(el, (int(cx - el.width / 2), int(cy - el.height / 2)))
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()


if __name__ == "__main__":
    import sys; render(sys.argv[1] if len(sys.argv) > 1 else "hud.mov")
