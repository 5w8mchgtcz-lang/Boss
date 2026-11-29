#!/usr/bin/env python3
"""Scène 1 d'Allô Doudou avec un changement net synchronisé sur la musique.

La musique démarre à 2,31 s dans l'audio source (silence numérique à 2,28-2,30 s puis coup fort) : on mesure donc
2,30 s = image 69 à 30 fps. Le plan A (0 -> 2,30 s) montre Lucas sérieux, immobile, la foule qui marche, la caméra
qui zoome ; le plan B démarre sur une image où il danse déjà (générée à partir de la dernière image de A) et est collé
pile à 2,30 s. Les modèles vidéo ne savent pas déclencher un geste à l'image près : la coupe le fait.

usage: python scene0.py --photo lucas.jpg --out out   (clé dans MUAPI_KEY ; coût total ~0,3 $)
Produit out/clip_0a.mp4 et out/clip_0b.mp4, utilisés par muapi_doudou.py --assemble-only.
"""
import argparse, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, PERSO, IMG_MODEL, VID_MODEL

STYLE_TOY = ("Stylized 3D animated render, Roblox-inspired glossy toy-like characters with slightly simplified shapes, "
             "colorful toy town, soft natural lighting, vertical 9:16, no readable text or lettering anywhere")
A_IMG = (f"{STYLE_TOY}. Medium shot at eye level: {PERSO}, standing serious and motionless in the middle of the main street, "
         "arms relaxed at his sides, stern neutral face looking straight at the camera, filling about a third of the frame height; "
         "behind him a crowd of small blocky townspeople walking calmly in all directions; rows of red, yellow and blue houses, snowy mountains")
A_VID = ("The camera slowly pushes in toward the young man, who stays completely still and serious, only blinking; "
         "the blocky townspeople walk calmly around behind him. No dancing at all.")
B_IMG = ("Keep exactly the same scene, camera position, framing and zoom as the first image. Change only the poses: the young man "
         "(same face as the second reference photo, same long locs and gold jewelry) now strikes an explosive dance pose, big open-mouth grin, "
         "one arm up, hips swinging; the townspeople behind him are now all dancing with their arms in the air.")
B_VID = ("He keeps dancing energetically with big moves, the whole crowd dances behind him, the camera continues its slow push-in.")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--photo", required=True); ap.add_argument("--out", default="out_doudou")
    ap.add_argument("--max-usd", type=float, default=0.8); ap.add_argument("--res", default="720p")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd)
    photo = api.upload(a.photo)
    p = lambda n: os.path.join(a.out, n)
    if not os.path.exists(p("img_0a.jpg")):
        download(api.run(IMG_MODEL, {"prompt": A_IMG, "images_list": [photo], "aspect_ratio": "9:16", "resolution": "1k"}, "image A"), p("img_0a.jpg"))
    if not os.path.exists(p("clip_0a.mp4")):
        download(api.run(VID_MODEL, {"prompt": A_VID, "image_url": api.upload(p("img_0a.jpg")), "resolution": a.res, "duration": 3}, "vidéo A"), p("clip_0a.mp4"))
    # dernière image utile de A (image 68 = 2,27 s) : sert de base à la pose de danse, pour garder le même cadrage
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "2.267", "-i", p("clip_0a.mp4"), "-frames:v", "1", "-q:v", "2", p("last_0a.jpg")], check=True)
    if not os.path.exists(p("img_0b.jpg")):
        download(api.run(IMG_MODEL, {"prompt": B_IMG, "images_list": [api.upload(p("last_0a.jpg")), photo], "aspect_ratio": "9:16", "resolution": "1k"}, "image B"), p("img_0b.jpg"))
    if not os.path.exists(p("clip_0b.mp4")):
        download(api.run(VID_MODEL, {"prompt": B_VID, "image_url": api.upload(p("img_0b.jpg")), "resolution": a.res, "duration": 2}, "vidéo B"), p("clip_0b.mp4"))
    print(f"Dépensé : {api.spent:.3f} $")


if __name__ == "__main__":
    main()
