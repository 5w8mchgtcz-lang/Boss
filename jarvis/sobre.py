"""Style « sobre » : ce qui s'affiche autour de la fille suit l'identité de la boutique Cocoon & Cie
(thème Shopify : police Inter, fond #FFFFFF, texte #000000 / #333333, bordure #DFDFDF, accent #1E5EFF, coins 14 px).

Règles appliquées : pas de dégradé, pas de carte en verre flou, pas de halo lumineux, pas d'emoji, pas de texte
qui s'écrit lettre par lettre, de vrais logos et de vraies captures, une seule chose à l'écran à la fois.
"""
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FD = "/usr/share/fonts/opentype/inter/Inter-"
WHITE, BLACK, GREY, BORDER, ACCENT = (255, 255, 255), (0, 0, 0), (51, 51, 51), (223, 223, 223), (30, 94, 255)
LOGOS = "/tmp/claude-0/-home-user-Boss/a2f2678e-1913-595a-b01c-b13ddd7063d2/scratchpad/logos"


def F(sz, w="Regular"): return ImageFont.truetype(f"{FD}{w}.otf", int(sz))


def _shadow(size, box, radius, blur=10, off=(0, 8), alpha=0.28):
    m = Image.new("L", size, 0); x0, y0, x1, y1 = box
    ImageDraw.Draw(m).rounded_rectangle([x0 + off[0], y0 + off[1], x1 + off[0], y1 + off[1]], radius, fill=int(255 * alpha))
    return m.filter(ImageFilter.GaussianBlur(blur))


def flat_panel(w, h, title, rows, scale=1.0):
    """carte plate blanche (aucun flou, aucun dégradé, aucune lueur), ombre portée discrète -> PIL RGBA, attribut .margin (px)."""
    u = 2 * scale; m = int(24 * u); W_, H_ = int(w * u) + 2 * m, int(h * u) + 2 * m; R = int(14 * u)
    im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); box = (m, m, m + int(w * u) - 1, m + int(h * u) - 1)
    sh = _shadow((W_, H_), box, R, blur=10 * u, off=(0, 6 * u), alpha=0.30); im.putalpha(sh)
    d = ImageDraw.Draw(im); d.rounded_rectangle(box, R, fill=WHITE + (255,), outline=BORDER + (255,), width=max(1, int(1 * u)))
    d.text((m + 18 * u, m + 26 * u), title, font=F(19 * u, "Bold"), fill=BLACK, anchor="lm")
    d.line([(m + 18 * u, m + 48 * u), (m + (w - 18) * u, m + 48 * u)], fill=BORDER, width=max(1, int(1 * u)))
    y = 74
    for k, v in rows:
        d.text((m + 18 * u, m + y * u), k, font=F(16 * u, "Regular"), fill=GREY, anchor="lm")
        d.text((m + (w - 18) * u, m + y * u), v, font=F(18 * u, "SemiBold"), fill=BLACK, anchor="rm"); y += 32
    im = im.resize((W_ // 2, H_ // 2), Image.LANCZOS); im.margin = m / 2
    return im


def rounded_tex(img_bgr, w, h, radius=14, border=True):
    """vraie image (capture, créative, photo) recadrée, coins arrondis, fin liseré #DFDFDF -> RGBA prémultiplié BGR float."""
    fh, fw = img_bgr.shape[:2]; sc = max(w / fw, h / fh)
    f = cv2.resize(img_bgr, (int(fw * sc + 0.5), int(fh * sc + 0.5)), interpolation=cv2.INTER_AREA)
    y0, x0 = (f.shape[0] - h) // 2, (f.shape[1] - w) // 2; f = f[y0:y0 + h, x0:x0 + w].astype(np.float32)
    k = 3; mk = Image.new("L", (w * k, h * k), 0); ImageDraw.Draw(mk).rounded_rectangle([0, 0, w * k - 1, h * k - 1], radius * k, fill=255)
    a = np.array(mk.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
    if border:
        mi = Image.new("L", (w * k, h * k), 0); ImageDraw.Draw(mi).rounded_rectangle([2 * k, 2 * k, w * k - 1 - 2 * k, h * k - 1 - 2 * k], (radius - 2) * k, fill=255)
        edge = np.clip(a - np.array(mi.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0, 0, 1)[..., None]
        f = f * (1 - edge) + np.float32(BORDER[::-1]) * edge
    return np.dstack([f * a[..., None], a])


def logo_tex(name, size):
    """vrai logo (Instagram, Facebook, TikTok) -> RGBA prémultiplié BGR float."""
    im = Image.open(f"{LOGOS}/{name}.png").convert("RGBA").resize((size, size), Image.LANCZOS)
    a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255.0
    return np.dstack([a[..., :3][..., ::-1] * al, al[..., 0]])


def check_tex(size):
    """pastille de validation : disque accent #1E5EFF + coche blanche."""
    k = 4; s = size * k; im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=ACCENT + (255,), outline=WHITE + (255,), width=int(s * 0.08))
    d.line([(s * .28, s * .52), (s * .44, s * .67), (s * .73, s * .36)], fill=WHITE + (255,), width=int(s * .11), joint="curve")
    im = im.resize((size, size), Image.LANCZOS); a = np.array(im).astype(np.float32); al = a[..., 3:4] / 255.0
    return np.dstack([a[..., :3][..., ::-1] * al, al[..., 0]])
