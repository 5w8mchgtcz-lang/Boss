#!/usr/bin/env python3
"""Scènes refaites avec un DÉCOR DIFFÉRENT (plus de sol à damier coloré) : bus, livreur, mamie, chien.
Pour chaque scène (3 générations) :
  1. image NORMALE (avant la musique) : Lucas dans son rôle, calme, sérieux, bien présent dans le cadre, décor neuf ;
  2. image de DANSE : la même image, seul le personnage (et le gag) change -> même cadre, même décor ;
  3. plan de danse (image -> vidéo, caméra fixe) où le gag arrive PENDANT la danse, avec le sourire.
usage: python redo_scenes.py --photo lucas.jpg --style-ref rest/img_4_maire.jpg --out rest2   (clé dans MUAPI_KEY)
"""
import argparse, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, VID_MODEL

IMG_MODEL = "nano-banana-2-1-edit"
LOOK = ("Roblox game screenshot look: blocky plastic characters with simplified boxy bodies, glossy toy materials, bright colors, clean low-poly world, "
        "vertical 9:16, no readable text or lettering anywhere. IMPORTANT: NO colorful checkered floor, NO rainbow-tiled ground; "
        "use natural ground textures only")
HERO = ("The main character is the same Roblox blocky character as in the second reference image (same face, long black locs, light goatee, gold stud earring, "
        "thin gold chain, gold bracelet, a few gold rings). He is large in the frame, filling about half of the frame height")
KEEP = "Locked-off static camera. He keeps a big happy smile the whole time and never looks regretful. "

# n, nom, durée du plan généré, [image normale], [édition -> image de danse], [mouvement/gag]
SCENES = [
    (1, "bus", 4,
     f"{LOOK}. {HERO}: a city bus driver in a blue cap, sitting upright at the wheel of a green city bus with both hands on the steering wheel, serious calm face, seen through the "
     "windshield; the bus drives straight on a gray asphalt road with white lane markings, sidewalks, brick buildings with shop fronts, street lamps, trees and a city skyline behind, low three-quarter front angle",
     "Keep the same image, same camera and same scene. Change only: the bus is now drifting sideways with white tire smoke, tilted, and the driver dances happily with a big smile and one arm up.",
     KEEP + "The green bus suddenly starts to drift and zigzag wildly left and right across the asphalt road leaving tire smoke and skid marks, the driver dances at the wheel with a big smile, other cars swerve and honk."),
    (3, "livreur", 4,
     f"{LOOK}. {HERO}: a pizza delivery guy in a red uniform and red cap, standing calmly in front of a brick pizzeria shop with a red awning and a glass door, holding a tall stack of pizza boxes "
     "against his chest, serious neutral face, gray sidewalk, asphalt street, potted plants and street lamps, blue sky",
     "Keep the same image, same camera and same scene. Change only: he is now dancing with a big smile, the stack of pizza boxes starting to tilt in his hands.",
     KEEP + "He dances and the whole stack of pizza boxes slides off his hands, the boxes open and pizzas fly and splat on the sidewalk, he keeps dancing and smiling without regret."),
    (5, "mamie", 3,
     f"{LOOK}. {HERO}: playfully dressed as a grandma with grey locs, round glasses and a purple dress, standing calmly with both hands on a walker frame, serious calm face, in a city park with a green lawn, "
     "a curved stone path, a stone fountain, wooden benches, trees and a blue sky",
     "Keep the same image, same camera and same scene. Change only: the grandma is now dancing joyfully with a big smile, one foot up on the walker like a skateboard.",
     KEEP + "The grandma dances with big joy and pushes her walker around like a skateboard on the stone path, townspeople on the benches watching."),
    (6, "chien", 3,
     f"{LOOK}. {HERO}: wearing a green t-shirt, standing calmly with his arms at his sides next to a big brown blocky dog standing normally, serious neutral face, in a backyard garden with a green lawn, "
     "a white picket fence, flower beds, a wooden doghouse and a big tree",
     "Keep the same image, same camera and same scene. Change only: he is now dancing with a big smile and the dog is standing up on its hind legs dancing too.",
     KEEP + "He dances and the big brown dog stands up on its hind legs and dances in sync with him."),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--photo", required=True); ap.add_argument("--style-ref", required=True)
    ap.add_argument("--out", default="rest2"); ap.add_argument("--res", default="720p"); ap.add_argument("--max-usd", type=float, default=2.0)
    ap.add_argument("--only", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd); lock = threading.Lock()
    photo, ref = api.upload(a.photo), api.upload(a.style_ref)
    todo = {int(x) for x in a.only.split(",") if x} or {s[0] for s in SCENES}

    def work(s):
        n, name, dur, p_norm, p_dance, p_vid = s
        if n not in todo: return
        norm, img, clip = (os.path.join(a.out, f"{k}_{n}_{name}.{e}") for k, e in (("normal", "jpg"), ("img", "jpg"), ("clip", "mp4")))
        if not os.path.exists(norm):
            u = api.run(IMG_MODEL, {"prompt": p_norm, "images_list": [photo, ref], "aspect_ratio": "9:16", "resolution": "2k"}, f"normal {n} {name}", retries=3)
            with lock: download(u, norm)
        if not os.path.exists(img):
            with lock: nu = api.upload(norm)
            u = api.run(IMG_MODEL, {"prompt": p_dance, "images_list": [nu], "aspect_ratio": "9:16", "resolution": "2k"}, f"danse {n} {name}", retries=3)
            with lock: download(u, img)
        if not os.path.exists(clip):
            with lock: iu = api.upload(img)
            u = api.run(VID_MODEL, {"prompt": p_vid, "image_url": iu, "resolution": a.res, "duration": dur}, f"vidéo {n} {name}", retries=3)
            with lock: download(u, clip)
    with ThreadPoolExecutor(4) as ex: list(ex.map(work, SCENES))
    print(f"Dépensé : {api.spent:.3f} $")


if __name__ == "__main__":
    main()
