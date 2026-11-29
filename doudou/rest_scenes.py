#!/usr/bin/env python3
"""Scènes 2 à 8 d'Allô Doudou en style Roblox 'haute qualité' (même personnage que la scène 1).
Pour chaque scène : une image de départ (Nano Banana Pro, avec la photo + l'image de style de la scène 1),
puis un plan vidéo (caméra fixe) où Lucas danse en souriant et où le gag arrive PENDANT la danse, sans regret.
usage: python rest_scenes.py --photo lucas.jpg --style-ref cmp/roblox__nano-banana-pro-edit.jpg --out out_rest   (clé dans MUAPI_KEY)
"""
import argparse, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, VID_MODEL

IMG_MODEL = "nano-banana-2-1-edit"   # Nano Banana Pro était indisponible : 2.1 en 2k + image de style donne le même rendu
LOOK = ("Roblox game screenshot look: blocky plastic characters with simplified boxy bodies, glossy toy materials, bright colors, clean low-poly town, "
        "vertical 9:16, no readable text or lettering anywhere")
HERO = ("The main character is exactly the same Roblox blocky character as in the second reference image (same face, long black locs, light goatee, "
        "gold stud earring, thin gold chain, gold bracelet, a few gold rings), with a big happy smile")
KEEP = "Locked-off static camera. He keeps a big happy smile the whole time, he never looks sad or regretful. "

# n, nom, durée du plan généré (s), image de départ, mouvement/gag
SCENES = [
    (1, "bus", 4, f"{LOOK}. {HERO}, now a city bus driver in a blue cap, seated at the wheel of a green city bus seen head-on through the windshield, mid-dance, "
                  "street with colorful houses behind",
        KEEP + "The green bus drives fast in reverse, backwards away from the camera down the street, the driver steers with one hand and dances at the wheel, "
               "other cars swerve and honk, wrong-way chaos."),
    (2, "gardien", 4, f"{LOOK}. {HERO}, now a football goalkeeper in an orange jersey and green gloves, standing in front of a goal net on a green pitch, a football on the penalty spot "
                      "in the foreground, mid-dance with arms up",
        KEEP + "A penalty is taken: the football flies into the goal while the goalkeeper keeps dancing and lets the ball pass straight into the net without caring, arms up, big smile."),
    (3, "livreur", 4, f"{LOOK}. {HERO}, now a pizza delivery guy in a red uniform and red cap holding a tall stack of pizza boxes in front of a red door of a yellow house, mid-dance",
        KEEP + "He dances and the whole stack of pizza boxes slides off his hands, the boxes open and pizzas fly and splat on the ground, he keeps dancing and smiling without regret."),
    (4, "maire", 4, f"{LOOK}. {HERO}, now a French mayor in a black suit with a blue-white-red tricolor sash at an outdoor wedding ceremony, a bride and groom and guests "
                    "behind him, balloons, mid-dance",
        KEEP + "He abandons the wedding ceremony, dancing away from the altar across the lawn, the bride and groom and guests stand there confused, balloons float up."),
    (5, "mamie", 3, f"{LOOK}. {HERO}, now playfully dressed as a grandma with grey locs, round glasses and a purple dress, with a walker frame, in front of red and orange houses, mid-dance",
        KEEP + "The grandma dances with big joy and pushes her walker around like a skateboard, townspeople watching."),
    (6, "chien", 3, f"{LOOK}. {HERO}, wearing a green t-shirt next to a big brown blocky dog in front of a yellow house, mid-dance",
        KEEP + "He dances and the big brown dog stands up on its hind legs and dances in sync with him."),
    (7, "place", 3, f"{LOOK}. {HERO}, wearing a green t-shirt in the foreground of a public square with a giant black loudspeaker on a wooden stage, festival bunting flags, "
                    "a crowd of blocky townspeople behind, mid-dance",
        KEEP + "He dances in front of the giant loudspeaker pulsing with the bass, the crowd cheering and jumping behind him."),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--photo", required=True); ap.add_argument("--style-ref", required=True)
    ap.add_argument("--out", default="out_rest"); ap.add_argument("--res", default="720p"); ap.add_argument("--max-usd", type=float, default=1.4)
    ap.add_argument("--only", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd)
    photo, ref = api.upload(a.photo), api.upload(a.style_ref); lock = threading.Lock()
    todo = {int(x) for x in a.only.split(",") if x} or {s[0] for s in SCENES}

    def work(s):
        n, name, dur, img_p, vid_p = s
        if n not in todo: return
        img, clip = os.path.join(a.out, f"img_{n}_{name}.jpg"), os.path.join(a.out, f"clip_{n}_{name}.mp4")
        if not os.path.exists(img):
            url = api.run(IMG_MODEL, {"prompt": img_p, "images_list": [photo, ref], "aspect_ratio": "9:16", "resolution": "2k"}, f"image {n} {name}", retries=3, pause=20)
            with lock: download(url, img)
        if not os.path.exists(clip):
            with lock: iurl = api.upload(img)
            url = api.run(VID_MODEL, {"prompt": vid_p, "image_url": iurl, "resolution": a.res, "duration": dur}, f"vidéo {n} {name}")
            with lock: download(url, clip)
    with ThreadPoolExecutor(3) as ex: list(ex.map(work, SCENES))
    print(f"Dépensé : {api.spent:.3f} $")


if __name__ == "__main__":
    main()
