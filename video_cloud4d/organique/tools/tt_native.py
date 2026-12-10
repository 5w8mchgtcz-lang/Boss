#!/usr/bin/env python3
"""Reel au style 'TikTok viral' (étudié sur 2 TikTok de semelles) pour Cocoon & Cie.
Usage: tt_native.py spec.json out.mp4
Textes : Poppins SemiBold blanc + contour fin sombre + ombre douce (style 'Classic' TikTok),
ou pastille blanche arrondie (style 'label'), emojis Twemoji en fin de ligne, pop-in rapide.
Aucun son par défaut (on ajoute un son tendance dans TikTok) ; option "pops": petits pops doux.
"""
import json, os, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 720, 1280
F_SEMI = os.path.join(ROOT, "fonts/Poppins-SemiBold.ttf")
F_BOLD = os.path.join(ROOT, "fonts/Poppins-Bold.ttf")
EMO = os.path.join(ROOT, "emoji")
PLUM = (62, 24, 56)

def emoji_img(code, size):
    return Image.open(os.path.join(EMO, code + ".png")).convert("RGBA").resize((size, size), Image.LANCZOS)

def tokens(line):
    out, i = [], 0
    while i < len(line):
        if line[i] == "{":
            j = line.index("}", i); out.append(("e", line[i+1:j])); i = j + 1
        else:
            j = line.find("{", i); j = len(line) if j < 0 else j
            out.append(("t", line[i:j])); i = j
    return out

def line_width(f, line, esz):
    w = 0
    for k, v in tokens(line):
        w += f.getlength(v) if k == "t" else esz + 6
    return w

def wrap(f, text, maxw, esz):
    """découpe en lignes ; les {emoji} restent collés au dernier mot"""
    words, lines, cur = text.replace(" {", "{").split(), [], ""
    for wd in words:
        t = (cur + " " + wd).strip()
        if line_width(f, t, esz) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = wd
    if cur: lines.append(cur)
    return lines

def render_block(text, size, maxw, mode="classic", font=F_SEMI):
    f = ImageFont.truetype(font, size)
    esz = int(size * 1.0)
    lines = wrap(f, text, maxw, esz)
    lh = int(size * 1.28)
    tw = int(max(line_width(f, l, esz) for l in lines))
    th = lh * len(lines)
    pad_x, pad_y = (30, 18) if mode == "pill" else (24, 24)
    cw, ch = tw + 2 * pad_x, th + 2 * pad_y
    img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    if mode == "pill":
        d = ImageDraw.Draw(img)
        d.rounded_rectangle((0, 0, cw - 1, ch - 1), radius=int(size * 0.55), fill=(255, 255, 255, 246))
    txt = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    td = ImageDraw.Draw(txt)
    y = pad_y
    for l in lines:
        x = pad_x + (tw - line_width(f, l, esz)) / 2
        for k, v in tokens(l):
            if k == "t":
                if mode == "pill":
                    td.text((x, y), v, font=f, fill=PLUM + (255,))
                else:
                    td.text((x, y), v, font=f, fill=(255, 255, 255, 255),
                            stroke_width=max(3, size // 11), stroke_fill=(20, 12, 18, 235))
                x += f.getlength(v)
            else:
                txt.alpha_composite(emoji_img(v, esz), (int(x + 5), y + int(size * 0.06))); x += esz + 6
        y += lh
    if mode != "pill":
        sh = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
        sh.paste((0, 0, 0, 175), mask=txt.split()[3].filter(ImageFilter.GaussianBlur(6)))
        img.alpha_composite(sh, (0, 3))
    img.alpha_composite(txt)
    return img

def place(block, cx, cy, scale=1.0):
    b = block if scale == 1.0 else block.resize((max(1, int(block.width * scale)), max(1, int(block.height * scale))), Image.LANCZOS)
    return int(cx * W - b.width / 2), int(cy * H - b.height / 2), b

def main(spec_path, out):
    spec = json.load(open(spec_path))
    tmp = tempfile.mkdtemp(prefix="ttn_")
    inputs, filt, labels, t0, overlays = [], [], [], 0.0, []
    for i, sh in enumerate(spec["shots"]):
        clip, ss, dur = sh["clip"], sh.get("ss", 0.0), sh["dur"]
        inputs += ["-ss", str(ss), "-t", str(dur + 0.05), "-i", os.path.join(ROOT, "clips", clip + ".mp4")]
        z = sh.get("zoom", 1.05)
        n = int(dur * 30)
        filt.append(f"[{i}:v]scale={W*1.12:.0f}:-2,crop={W}:{H},fps=30,zoompan=z='1+{z-1}*on/{n}':d=1:s={W}x{H}:fps=30,"
                    f"trim=duration={dur},setpts=PTS-STARTPTS,format=yuv420p[v{i}]")
        labels.append(f"[v{i}]")
        for ov in sh.get("texts", []):
            overlays.append((t0 + ov.get("at", 0.0), t0 + dur, ov))
        t0 += dur
    filt.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[base]")
    cur, k = "base", len(spec["shots"])
    for idx, (ta, tb, ov) in enumerate(overlays):
        size = ov.get("size", 44)
        blk = render_block(ov["text"], size, int(W * ov.get("maxw", 0.42)), ov.get("mode", "classic"),
                           F_BOLD if ov.get("bold") else F_SEMI)
        steps = [(0.00, 0.07, 0.86), (0.07, 0.14, 1.07), (0.14, None, 1.0)]  # pop-in
        for s, (a, b, sc) in enumerate(steps):
            x, y, im = place(blk, ov["x"], ov["y"], sc)
            p = os.path.join(tmp, f"o{idx}_{s}.png"); im.save(p)
            inputs += ["-loop", "1", "-i", p]
            en = f"between(t,{ta+a:.3f},{(ta+b if b else tb):.3f})"
            filt.append(f"[{cur}][{k}:v]overlay={x}:{y}:enable='{en}':format=auto[b{idx}_{s}]")
            cur = f"b{idx}_{s}"; k += 1
    total = t0
    cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(filt), "-map", f"[{cur}]", "-t", f"{total}"]
    if spec.get("pops"):
        pops = [ta for ta, _, _ in overlays]
        ai = k
        cmd2 = []
        for t in pops: cmd2 += ["-i", os.path.join(ROOT, "sons/pop_64991.aac")]
        # on ajoute les entrées audio puis le mixage
        cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + cmd2
        af = ";".join(f"[{ai+j}:a]adelay={int(t*1000)}|{int(t*1000)},volume=0.35[a{j}]" for j, t in enumerate(pops))
        af += ";" + "".join(f"[a{j}]" for j in range(len(pops))) + f"amix=inputs={len(pops)}:normalize=0[aout]"
        cmd += ["-filter_complex", ";".join(filt) + ";" + af, "-map", f"[{cur}]", "-map", "[aout]", "-t", f"{total}", "-c:a", "aac", "-b:a", "128k"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    subprocess.run(cmd, check=True)
    print(out, round(total, 1), "s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
