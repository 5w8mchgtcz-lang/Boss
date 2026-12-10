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
                    f"trim=duration={dur},setpts=PTS-STARTPTS,setsar=1,format=yuv420p[v{i}]")
        labels.append(f"[v{i}]")
        for ov in sh.get("texts", []):
            end = t0 + sum(x["dur"] for x in spec["shots"][i:i + ov["span"]]) if ov.get("span") else t0 + ov.get("until", dur)
            overlays.append((t0 + ov.get("at", 0.0), end, ov))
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
    silent = os.path.join(tmp, "silent.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y"] + inputs + ["-filter_complex", ";".join(filt), "-map", f"[{cur}]", "-t", f"{total}",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", silent]
    subprocess.run(cmd, check=True)
    # --- voix de la pub (extraits) + pops optionnels ---
    import wave, re
    import numpy as np
    VOIX = json.load(open(os.path.join(ROOT, "voix", "ad_nuage_mots.json")))
    SR = 44100
    src = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, "voix", "ad_nuage.wav"), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                                       capture_output=True).stdout, np.float32).copy()
    track = np.zeros(int((total + 0.5) * SR), np.float32)
    t = 0.0; has_voice = False
    for sh in spec["shots"]:
        if "voicefile" in sh:                                   # voix générée (Céline ElevenLabs), un fichier par phrase
            vt = float(spec.get("vtempo", 1.0))
            x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(ROOT, sh["voicefile"]), "-af", f"atempo={vt}", "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                                             capture_output=True).stdout, np.float32).copy()
            f = int(.008 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
            i = int((t + 0.05) * SR); track[i:i + len(x)] += x[: len(track) - i]; has_voice = True
        if "voice" in sh:
            a_, b_ = sh["voice"]; s0 = max(0, VOIX[a_][1] - .06); s1 = VOIX[b_][2] + .08
            x = src[int(s0 * SR): int(s1 * SR)].copy(); f = int(.008 * SR)
            x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
            i = int(t * SR); track[i:i + len(x)] += x[: len(track) - i]; has_voice = True
        t += sh["dur"]
    vw = os.path.join(tmp, "voice.wav")
    with wave.open(vw, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(track, -1, 1) * 32767).astype("<i2").tobytes())
    sp = float(spec.get("speed", 1.0))
    ins = ["-i", silent, "-i", vw]
    af = "[1:a]anull[va]"
    mix = ["va"]
    if spec.get("pops"):
        pops = [ta for ta, _, _ in overlays]
        for t_ in pops: ins += ["-i", os.path.join(ROOT, "sons/pop_64991.aac")]
        af += ";" + ";".join(f"[{2+j}:a]adelay={int(t_*1000)}|{int(t_*1000)},volume=0.22[p{j}]" for j, t_ in enumerate(pops))
        mix += [f"p{j}" for j in range(len(pops))]
    af += ";" + "".join(f"[{m}]" for m in mix) + f"amix=inputs={len(mix)}:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11,atempo={sp}[aout]"
    vf = f"[0:v]setpts=PTS/{sp},fps=30[vout]"
    mux = ["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", vf + ";" + af, "-map", "[vout]", "-map", "[aout]",
           "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out]
    subprocess.run(mux, check=True)
    print(out, round(total / sp, 1), "s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
