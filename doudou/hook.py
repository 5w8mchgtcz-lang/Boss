#!/usr/bin/env python3
"""HOOK d'Allô Doudou : la ville vue de haut, la caméra plonge à toute vitesse vers Lucas qui se fige, sérieux, au milieu de la rue,
puis, pile sur le coup de musique (2,30 s), il se met à danser dans ce même plan.

1. image aérienne (même monde Roblox, Lucas minuscule dans la rue) ;
2. plongée = plan 'image de départ -> image d'arrivée' (Vidu), l'image d'arrivée étant l'image de départ sérieuse de la scène 1 ;
3. montage : plongée accélérée (1,6 s) + suite du plan continu de la scène 1 recalée pour que la danse démarre à 2,30 s.
usage: python hook.py --photo lucas.jpg --style-ref cmp/roblox__nano-banana-pro-edit.jpg --serious s0/serious_start.jpg --single s0/single_C2.mp4 --out s0
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, PERSO
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scene0_single import motion_start

AERIAL = ("Roblox game screenshot look: blocky plastic characters and simplified boxy buildings, glossy toy materials, bright colors, vertical 9:16, "
          "no readable text. Aerial top-down bird's-eye view from very high above of the same colorful Roblox town: rows of red, yellow and blue houses along a long "
          "main street with a colorful checkered ground, snowy low-poly mountains at the horizon, many tiny townspeople walking; in the exact middle of the street "
          "stands one tiny Roblox character, the same character as in the reference image (long black locs, gold chain), standing still, seen from far above.")
DIVE = ("The camera dives down extremely fast from high above the town straight toward the single man standing in the middle of the street, "
        "ending in a locked medium shot of him standing still with a serious face, facing the camera, townspeople walking behind him.")
MUSIC_T, SWOOP_S, TOTAL = 2.30, 1.6, 4.4


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--photo", required=True); ap.add_argument("--style-ref", required=True)
    ap.add_argument("--serious", required=True); ap.add_argument("--single", required=True); ap.add_argument("--out", default="s0")
    ap.add_argument("--max-usd", type=float, default=0.3)
    a = ap.parse_args(); p = lambda n: os.path.join(a.out, n)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd)
    if not os.path.exists(p("aerial.jpg")):
        download(api.run("nano-banana-2-1-edit", {"prompt": AERIAL, "images_list": [api.upload(a.photo), api.upload(a.style_ref)], "aspect_ratio": "9:16", "resolution": "1k"}, "image aérienne", retries=3), p("aerial.jpg"))
    if not os.path.exists(p("dive.mp4")):
        download(api.run("vidu-q2-turbo-start-end-video", {"prompt": DIVE, "image_url": api.upload(p("aerial.jpg")), "last_image": api.upload(a.serious),
                                                           "duration": 3, "resolution": "720p", "bgm": False, "movement_amplitude": "large"}, "plongée", retries=3), p("dive.mp4"))
    print(f"Dépensé : {api.spent:.3f} $")
    t_tr = motion_start(a.single)                                      # instant où la danse démarre dans le plan continu brut
    print("danse brute à", t_tr, "s")
    base = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
    enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p"]
    ndive, ncont = round(SWOOP_S * 30), round((TOTAL - SWOOP_S) * 30)
    dur = TOTAL - SWOOP_S
    # 1) plongée accélérée pour durer exactement SWOOP_S
    info = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p("dive.mp4")], capture_output=True, text=True).stdout)
    f = SWOOP_S / info
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p("dive.mp4"), "-an", "-vf", f"setpts={f:.4f}*PTS,fps=30,{base}", "-frames:v", str(ndive), *enc, p("hook_a.mp4")], check=True)
    # 2) suite du plan continu : la danse tombe à MUSIC_T - SWOOP_S + SWOOP_S = MUSIC_T (zoom léger continu)
    ss = t_tr - (MUSIC_T - SWOOP_S)
    zoom = f"scale=w='trunc(1080*(1+0.08*t/{dur:.3f})/2)*2':h='trunc(1920*(1+0.08*t/{dur:.3f})/2)*2':eval=frame,crop=1080:1920,setsar=1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{ss:.3f}", "-i", a.single, "-an", "-vf", f"fps=30,{base},{zoom}", "-frames:v", str(ncont), *enc, p("hook_b.mp4")], check=True)
    open(p("hook_list.txt"), "w").write("file 'hook_a.mp4'\nfile 'hook_b.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", p("hook_list.txt"), "-c", "copy", p("scene0_hook.mp4")], check=True)
    print("ok", p("scene0_hook.mp4"))


if __name__ == "__main__":
    main()
