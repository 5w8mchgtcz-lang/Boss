#!/usr/bin/env python3
"""Assemblage final d'Allô Doudou (20 s) : 8 scènes recalées sur les légendes de l'original, notes de musique qui montent
pendant la danse (à partir de 2,30 s), sous-titres sur une ligne, audio d'origine.
usage: python final_assemble.py --scene0 s0/scene0_C.mp4 --rest rest --source video_source.mp4 --out final
"""
import argparse, math, os, random, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import write_ass, FONTSDIR
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
CUTS = [0.0, 4.4, 7.3, 9.9, 12.3, 14.9, 16.6, 18.45, 20.0]            # calés sur le début des légendes de l'original
FRAMES = [round(b * FPS) - round(a * FPS) for a, b in zip(CUTS, CUTS[1:])]
NAMES = {1: "bus", 2: "gardien", 3: "livreur", 4: "maire", 5: "mamie", 6: "chien", 7: "place"}
START = {}                                                            # n -> décalage (s) dans le clip généré, pour viser le gag
MUSIC_T = 2.30


def sh(*a, **k): subprocess.run(a, check=True, **k)


def notes_overlay(path):
    """notes de musique colorées qui montent et ondulent, uniquement à partir du début de la musique (danse)."""
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 90)
    rnd = random.Random(7); cols = [(255, 255, 255), (255, 214, 0), (0, 220, 255), (255, 105, 180), (255, 150, 40)]
    notes, t = [], MUSIC_T
    while t < 20:
        notes.append(dict(t0=t, x=rnd.uniform(300, 780), y=rnd.uniform(1050, 1250), v=rnd.uniform(330, 450), ph=rnd.uniform(0, 6.28),
                          s=rnd.uniform(0.7, 1.1), c=rnd.choice(cols), g=rnd.choice("♪♫"), life=rnd.uniform(1.5, 2.0)))
        t += rnd.uniform(0.18, 0.32)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "qtrle", path], stdin=subprocess.PIPE)
    for f in range(20 * FPS):
        T = f / FPS; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        for n in notes:
            a = T - n["t0"]
            if 0 <= a < n["life"]:
                al = min(1, a / 0.15) * min(1, (n["life"] - a) / 0.5)
                x = n["x"] + 28 * math.sin(a * 4 + n["ph"]); y = n["y"] - n["v"] * a
                lay = Image.new("RGBA", (160, 160), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                ld.text((80, 80), n["g"], font=font, fill=n["c"] + (255,), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 255))
                lay = lay.resize((int(160 * n["s"]),) * 2); r, g, b, aa = lay.split(); aa = aa.point(lambda v: int(v * al))
                im.alpha_composite(Image.merge("RGBA", (r, g, b, aa)), (int(x - lay.width / 2), int(y - lay.height / 2)))
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scene0", required=True); ap.add_argument("--rest", required=True)
    ap.add_argument("--source", required=True); ap.add_argument("--out", default="final"); ap.add_argument("--shift", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); p = lambda n: os.path.join(a.out, n)
    for kv in filter(None, a.shift.split(",")): n, v = kv.split(":"); START[int(n)] = float(v)
    base = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
    segs = []
    seg0 = p("seg_0.mp4"); sh("ffmpeg", "-v", "error", "-y", "-i", a.scene0, "-an", "-vf", f"fps=30,{base}", "-frames:v", str(FRAMES[0]), "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", seg0); segs.append(seg0)
    for n in range(1, 8):
        src = os.path.join(a.rest, f"clip_{n}_{NAMES[n]}.mp4"); seg = p(f"seg_{n}.mp4")
        sh("ffmpeg", "-v", "error", "-y", "-ss", str(START.get(n, 0)), "-i", src, "-an", "-vf", f"fps=30,{base}", "-frames:v", str(FRAMES[n]),
           "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", seg); segs.append(seg)
    open(p("list.txt"), "w").write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
    sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", p("list.txt"), "-c", "copy", p("base.mp4"))
    if not os.path.exists(p("notes.mov")): notes_overlay(p("notes.mov"))
    write_ass(p("subs.ass"))
    fd = f":fontsdir={FONTSDIR}" if FONTSDIR and os.path.isdir(FONTSDIR) else ""
    sh("ffmpeg", "-v", "error", "-y", "-i", "base.mp4", "-i", "notes.mov", "-ss", "0", "-t", "20", "-i", os.path.abspath(a.source),
       "-filter_complex", f"[0:v][1:v]overlay=shortest=1[v];[v]ass=subs.ass{fd}[o]", "-map", "[o]", "-map", "2:a",
       "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", "20", "-movflags", "+faststart", "doudou_final.mp4",
       cwd=a.out)
    print("Terminé :", p("doudou_final.mp4"))


if __name__ == "__main__":
    main()
