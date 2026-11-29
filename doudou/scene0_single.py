#!/usr/bin/env python3
"""Scène 1 en UN SEUL plan continu : Lucas chill, puis il se met à danser d'un coup, calé sur le début de la musique (2,30 s).

1. un seul clip image->vidéo (caméra fixe) où il reste immobile ~3 s puis danse ;
2. on mesure l'instant exact où le mouvement démarre (différence d'images dans la zone centrale) ;
3. on recale le clip pour que cet instant tombe pile à 2,30 s : si le geste arrive plus tard on rogne le début,
   s'il arrive plus tôt on ralentit légèrement la partie immobile (imperceptible) ;
4. zoom numérique progressif sur toute la scène (4,4 s), sans coupe.

usage: python scene0_single.py --start-image img.jpg --tag B --out out --source video_source.mp4
"""
import argparse, os, subprocess, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, VID_MODEL

MUSIC_T, DUR = 2.30, 4.40
PROMPT = ("Locked-off static camera, absolutely no camera movement. Blocky Roblox-style world. The young man stands absolutely still like a statue, "
          "with a serious stern face, mouth closed, no smile, no expression, eyes open looking straight at the camera, arms hanging at his sides; "
          "only the small blocky townspeople walk calmly in the background. After exactly three seconds he suddenly bursts into an energetic happy dance "
          "with a big smile, arms up, hips swinging, and keeps dancing until the end.")
# Variante : au même instant, TOUS les habitants se mettent aussi à danser ("tout le monde danse")
PROMPT_CROWD = ("Locked-off static camera, absolutely no camera movement. Blocky Roblox-style world. The young man stands absolutely still like a statue, "
                "with a serious stern face, mouth closed, no smile, no expression, eyes open looking straight at the camera, arms hanging at his sides; "
                "the small blocky townspeople walk calmly in the background. After exactly three seconds, at the same instant, the young man AND ALL the townspeople "
                "behind him suddenly stop walking and burst into an energetic happy dance together, arms up, hips swinging, everybody dancing, and they keep dancing until the end.")


def motion_start(path):
    """instant (s) où le mouvement de la zone centrale décolle nettement."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", "fps=24,scale=96:170,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 170, 96).astype(np.float32)
    c = fr[:, 25:150, 20:76]                                           # zone centrale = personnage
    d = np.abs(np.diff(c, axis=0)).mean((1, 2))
    base = np.median(d[:24]) + 0.15
    for i in range(24, len(d) - 3):
        if d[i:i + 3].min() > max(3.0 * base, 1.2): return i / 24.0
    return None


def compose(clip, t_tr, out):
    """recale t_tr -> MUSIC_T, durée DUR, 30 fps, 1080x1920, zoom 1.00 -> 1.12."""
    base = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    zoom = f"scale=w='trunc(1080*(1+0.12*t/{DUR})/2)*2':h='trunc(1920*(1+0.12*t/{DUR})/2)*2':eval=frame,crop=1080:1920,setsar=1"
    if t_tr >= MUSIC_T:
        vf = f"{base},fps=30,{zoom}"; ss = ["-ss", f"{t_tr - MUSIC_T:.3f}"]
    else:
        f = MUSIC_T / t_tr                                              # ralentit la partie immobile
        vf = f"setpts='if(lt(T,{t_tr:.3f}),PTS*{f:.4f},({MUSIC_T}+(T-{t_tr:.3f}))/TB)',{base},fps=30,{zoom}"; ss = []
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ss, "-i", clip, "-an", "-vf", vf, "-frames:v", str(int(round(DUR * 30))), "-c:v", "libx264", "-crf", "17", "-pix_fmt", "yuv420p", out], check=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--start-image", required=True); ap.add_argument("--tag", required=True)
    ap.add_argument("--out", default="out_doudou"); ap.add_argument("--source"); ap.add_argument("--res", default="720p"); ap.add_argument("--max-usd", type=float, default=0.5); ap.add_argument("--crowd", action="store_true")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); p = lambda n: os.path.join(a.out, n)
    raw = p(f"single_{a.tag}.mp4")
    if not os.path.exists(raw):
        api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd)
        download(api.run(VID_MODEL, {"prompt": PROMPT_CROWD if a.crowd else PROMPT, "image_url": api.upload(a.start_image), "resolution": a.res, "duration": 8}, f"plan continu {a.tag}"), raw)
        print(f"Dépensé : {api.spent:.3f} $")
    t = motion_start(raw); print(f"[{a.tag}] début de la danse mesuré à {t} s")
    if t is None: sys.exit("aucun démarrage de mouvement détecté : refaire une prise")
    if t > 8 - DUR + MUSIC_T: sys.exit(f"danse trop tardive ({t:.2f} s) pour garder {DUR} s après recalage : refaire une prise")
    compose(raw, t, p(f"scene0_{a.tag}.mp4"))
    if a.source:                                                        # aperçu avec l'audio d'origine
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p(f"scene0_{a.tag}.mp4"), "-ss", "0", "-t", str(DUR), "-i", a.source, "-map", "0:v", "-map", "1:a",
                        "-c:v", "copy", "-c:a", "aac", "-t", str(DUR), p(f"preview0_{a.tag}.mp4")], check=True)
    print("ok", p(f"scene0_{a.tag}.mp4"))


if __name__ == "__main__":
    main()
