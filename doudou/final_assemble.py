#!/usr/bin/env python3
"""Assemblage final d'Allô Doudou (20 s).

Comme dans l'original : dans CHAQUE scène le personnage est d'abord normal (calme, sérieux, immobile), puis, d'un seul coup, il se
met à danser pile sur un coup de musique ; le bandeau de notes ♪ ♫ n'apparaît que pendant la danse.
- scène 1 : plan continu déjà généré (sérieux puis danse à 2,30 s) ;
- scènes 2 à 8 : image 'normale' (même cadre que le plan de danse, léger zoom) jusqu'au coup de musique, puis coupe nette sur le plan de danse.
Coups de musique mesurés dans l'audio source (hausse brusque d'énergie) : 2,29 / 6,48 / 9,07 / 11,51 / 14,08 / 15,83 / 17,63 / 19,68 s ;
la première image de danse est la première image après le coup.

usage: python final_assemble.py --scene0 s0/scene0_C2.mp4 --rest rest --source video_source.mp4 --out final
"""
import argparse, math, os, random, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import write_ass, FONTSDIR
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1920, 30
CUT_F = [0, 114, 159, 218, 296, 370, 447, 499, 553, 600]          # coupes = creux sonores de l'original (3,8 / 5,3 / 7,27 / 9,87 / 12,33 / 14,9 / 16,63 / 18,43 s)
HIT = {0: 2.29, 1: 6.48, 2: 9.07, 3: 11.51, 4: 14.08, 5: 15.83, 6: 17.63, 7: 19.68}      # coups de musique (s)
BURST_F = {n: int(t * FPS) + 1 for n, t in HIT.items()}            # 1re image de danse = 1re image après le coup
NAMES = {1: "bus", 2: "gardien", 3: "livreur", 4: "maire", 5: "mamie", 6: "chien", 7: "place"}
START = {1: 0.4, 2: 1.7, 3: 2.9, 4: 1.2, 5: 1.0, 6: 0.8, 7: 0.5}
CLIPFILE = {2: "clip_2b_gardien.mp4"}                               # gardien : la balle passe entre les jambes  # décalage (s) dans le plan de danse pour viser le gag


def sh(*a, **k): subprocess.run(a, check=True, **k)


def dance_intervals():
    iv = [(BURST_F[0] / FPS, CUT_F[1] / FPS)]
    for n in range(1, 8): iv.append((BURST_F[n] / FPS, CUT_F[n + 2] / FPS))
    return iv


def notes_overlay(path, intervals=None, total=20):
    """notes colorées qui montent et ondulent, UNIQUEMENT pendant les moments de danse."""
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 90)
    rnd = random.Random(7); cols = [(255, 255, 255), (255, 214, 0), (0, 220, 255), (255, 105, 180), (255, 150, 40)]
    notes = []
    for a, b in (intervals or dance_intervals()):
        t = a
        while t < b:
            notes.append(dict(t0=t, end=b, x=rnd.uniform(300, 780), y=rnd.uniform(1050, 1250), v=rnd.uniform(330, 450), ph=rnd.uniform(0, 6.28),
                              s=rnd.uniform(0.7, 1.1), c=rnd.choice(cols), g=rnd.choice("♪♫"), life=rnd.uniform(1.5, 2.0)))
            t += rnd.uniform(0.12, 0.22)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "qtrle", path], stdin=subprocess.PIPE)
    for f in range(int(total * FPS)):
        T = f / FPS; im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        for n in notes:
            a = T - n["t0"]
            if 0 <= a < n["life"] and T < n["end"]:                  # disparaît avec la fin du plan de danse
                al = min(1, a / 0.12) * min(1, (n["life"] - a) / 0.5)
                x = n["x"] + 28 * math.sin(a * 4 + n["ph"]); y = n["y"] - n["v"] * a
                lay = Image.new("RGBA", (160, 160), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)
                ld.text((80, 80), n["g"], font=font, fill=n["c"] + (255,), anchor="mm", stroke_width=5, stroke_fill=(0, 0, 0, 255))
                lay = lay.resize((int(160 * n["s"]),) * 2); r, g, b, aa = lay.split(); aa = aa.point(lambda v: int(v * al))
                im.alpha_composite(Image.merge("RGBA", (r, g, b, aa)), (int(x - lay.width / 2), int(y - lay.height / 2)))
        p.stdin.write(im.tobytes())
    p.stdin.close(); p.wait()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scene0", required=True); ap.add_argument("--rest", required=True)
    ap.add_argument("--source", required=True); ap.add_argument("--out", default="final")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); p = lambda n: os.path.join(a.out, n)
    base = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
    enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p"]
    segs = []
    seg0 = p("seg_0.mp4"); sh("ffmpeg", "-v", "error", "-y", "-i", a.scene0, "-an", "-vf", f"fps=30,{base}", "-frames:v", str(CUT_F[1]), *enc, seg0); segs.append(seg0)
    # 3,8 -> 5,3 s : plan 'Le chauffeur' (cabine, calme) : l'image change pile sur le whoosh
    nc = CUT_F[2] - CUT_F[1]; dc = nc / FPS; segc = p("seg_cab.mp4")
    zc = f"scale=w='trunc(1080*(1+0.05*t/{dc:.3f})/2)*2':h='trunc(1920*(1+0.05*t/{dc:.3f})/2)*2':eval=frame,crop=1080:1920,setsar=1"
    sh("ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", os.path.join(a.rest, "normal_1b_cabine.jpg"), "-vf", f"{base},{zc}", "-frames:v", str(nc), *enc, segc); segs.append(segc)
    for n in range(1, 8):
        name = NAMES[n]; pre_f = BURST_F[n] - CUT_F[n + 1]; dan_f = CUT_F[n + 2] - BURST_F[n]; dur = pre_f / FPS
        pre, dan = p(f"seg_{n}_pre.mp4"), p(f"seg_{n}_dance.mp4")
        # avant le coup de musique : image normale, très léger zoom (vie minimale, comme les plans quasi immobiles de l'original)
        zoom = f"scale=w='trunc(1080*(1+0.05*t/{dur:.3f})/2)*2':h='trunc(1920*(1+0.05*t/{dur:.3f})/2)*2':eval=frame,crop=1080:1920,setsar=1"
        sh("ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", os.path.join(a.rest, f"normal_{n}_{name}.jpg"),
           "-vf", f"{base},{zoom}", "-frames:v", str(pre_f), *enc, pre)
        # à partir du coup de musique : plan de danse (le gag arrive pendant la danse)
        sh("ffmpeg", "-v", "error", "-y", "-ss", str(START[n]), "-i", os.path.join(a.rest, CLIPFILE.get(n, f"clip_{n}_{name}.mp4")), "-an",
           "-vf", f"fps=30,{base}", "-frames:v", str(dan_f), *enc, dan)
        segs += [pre, dan]
    open(p("list.txt"), "w").write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
    sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", p("list.txt"), "-c", "copy", p("base.mp4"))
    if os.path.exists(p("notes2.mov")): os.remove(p("notes2.mov"))
    notes_overlay(p("notes2.mov"))
    write_ass(p("subs.ass"))
    fd = f":fontsdir={FONTSDIR}" if FONTSDIR and os.path.isdir(FONTSDIR) else ""
    sh("ffmpeg", "-v", "error", "-y", "-i", "base.mp4", "-i", "notes2.mov", "-ss", "0", "-t", "20", "-i", os.path.abspath(a.source),
       "-filter_complex", f"[0:v][1:v]overlay=shortest=1[v];[v]ass=subs.ass{fd}[o]", "-map", "[o]", "-map", "2:a",
       "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", "20", "-movflags", "+faststart", "doudou_final.mp4",
       cwd=a.out)
    print("Terminé :", p("doudou_final.mp4"))


if __name__ == "__main__":
    main()
