#!/usr/bin/env python3
"""Scènes 22 -> 60 s d'Allô Doudou (suite : l'enceinte géante, le défi, Bernard le comptable, le plan anti-Doudou), Lucas dans les rôles principaux.
Même méthode que le début : image NORMALE (même cadre) -> au coup de musique, image/plan de DANSE ; les scènes calmes restent des images.
Les textes (panneau, chrono, étiquettes, tampons) sont dessinés ensuite par hud.py : on demande donc des décors SANS texte.
usage: python extend_scenes.py --photo lucas.jpg --style-ref rest2/normal_1_bus.jpg --out rest60   (clé dans MUAPI_KEY)
"""
import argparse, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, VID_MODEL

IMG = "nano-banana-2-1-edit"
LOOK = ("Roblox game screenshot look: blocky plastic characters with simplified boxy bodies, glossy toy materials, bright colors, clean low-poly world, "
        "vertical 9:16, absolutely no readable text, letters or numbers anywhere. No colorful checkered floor, use natural ground textures")
HERO = ("The main character is the same Roblox blocky character as in the second reference image (same face, long black locs, light goatee, gold stud earring, "
        "thin gold chain, gold bracelet). He is large in the frame, filling about half of the frame height")
KEEP = "Locked-off static camera. He keeps a big happy smile the whole time and never looks regretful. "
SAME = "Keep the exact same image, same camera, same framing and same scene. Change only: "

# nom, [image normale], [édition -> image de danse | None], [mouvement | None], durée du plan (s)
SCENES = [
    ("enceinte", f"{LOOK}. Close-up of a giant black loudspeaker with two huge round woofers on a wooden stage, festival bunting flags above, a town square behind; at the bottom left "
                 f"edge of the frame stands a small {HERO.split('. He is large')[0].replace('The main character is','Lucas, who is')} looking up at the speaker, serious", None, None, 0),
    ("panneau", f"{LOOK}. Town square with colorful festival bunting, a large wooden notice board on two thick posts standing in the center with a plain blank cream board and a red frame, "
                "low camera angle, blue sky, nobody in the frame", None, None, 0),
    ("candidat", f"{LOOK}. {HERO}: wearing a green t-shirt and dark pants, standing on a wooden stage in front of a giant black loudspeaker, clenched jaw, straining determined face, fists tight, "
                 "trying hard not to dance, red X marks on the floor, townspeople watching far behind",
     SAME + "he is now dancing wildly with a huge smile, arms up, unable to resist the music.",
     KEEP + "He cannot resist anymore and explodes into wild dancing in front of the giant loudspeaker, jumping with arms up, the crowd cheers.", 4),
    ("bernard", f"{LOOK}. {HERO}: playing Bernard the accountant, white shirt with a red tie, round glasses, holding a brown briefcase, standing stiffly on a sidewalk in front of "
                "red and green row houses, awkward serious face",
     SAME + "he is now dancing awkwardly but happily with a big smile, the briefcase swinging.",
     KEEP + "He suddenly starts dancing awkwardly but happily at the worst moment, briefcase swinging in his hand.", 3),
    ("entretien", f"{LOOK}. {HERO}: Bernard in a white shirt and red tie with round glasses, sitting nervously at a white desk in a modern office across from an interviewer (a blocky woman "
                  "in a blue jacket with a laptop), job interview, serious worried face",
     SAME + "he is now dancing in his chair with a big smile and arms up, while the interviewer stares in shock.",
     KEEP + "He suddenly dances in his chair with a big smile, arms up, the interviewer staring at him in shock.", 2),
    ("sueur", f"{LOOK}. {HERO}: extreme close-up of Bernard with round glasses, a drop of sweat on his forehead, very worried face, white shirt and red tie, blurred office behind", None, None, 0),
    ("permis", f"{LOOK}. {HERO}: Bernard in a white shirt and red tie standing on a sidewalk next to a small blue car with a driving school sign (no text), an examiner in a gray suit with a clipboard "
               "standing beside him, serious tense face, colorful houses behind",
     SAME + "he is now dancing next to the car with a big smile, the examiner staring in disbelief.",
     KEEP + "He dances next to the car with a big smile, honking the car horn, the examiner staring in disbelief.", 3),
    ("mariage", f"{LOOK}. {HERO}: the groom in a black tuxedo standing next to a bride in a white dress at an outdoor wedding in front of a flower arch, guests seated behind, green trees, "
                "serious face",
     SAME + "he is now dancing with a big smile and arms up, the bride standing shocked beside him.",
     KEEP + "He dances and walks away from the altar toward the DJ booth, the bride stands shocked, balloons float up.", 4),
    ("dj", f"{LOOK}. {HERO}: as a DJ wearing sunglasses and big headphones behind turntables and speakers with colorful flashing lights, dancing with a big smile, close-up", None, None, 0),
    ("plan", f"{LOOK}. {HERO}: Bernard in a white shirt and red tie standing proudly in the middle of a cozy living room with an orange sofa, blue rug, a floor lamp and a plain cork board "
             "on the wall behind him, pointing at the board, determined face", None, None, 0),
    ("matin", f"{LOOK}. {HERO}: Bernard in a white shirt and red tie wearing big black headphones, standing in a bright room in front of a large plain white picture frame on the wall, "
              "small music notes floating around him, serious", None, None, 0),
    ("soir", f"{LOOK}. {HERO}: Bernard with round glasses and big black headphones, tied to a wooden chair with a rope in a dim living room with an orange sofa, gritting his teeth and "
             "struggling not to move, sweat drops", None, None, 0),
]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--photo", required=True); ap.add_argument("--style-ref", required=True)
    ap.add_argument("--out", default="rest60"); ap.add_argument("--res", default="720p"); ap.add_argument("--max-usd", type=float, default=4.0); ap.add_argument("--only", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd); lock = threading.Lock()
    photo, ref = api.upload(a.photo), api.upload(a.style_ref)
    todo = set(filter(None, a.only.split(","))) or {s[0] for s in SCENES}

    def work(s):
        name, pn, pd, pv, dur = s
        if name not in todo: return
        norm, img, clip = (os.path.join(a.out, f"{k}_{name}.{e}") for k, e in (("normal", "jpg"), ("dance", "jpg"), ("clip", "mp4")))
        if not os.path.exists(norm):
            u = api.run(IMG, {"prompt": pn, "images_list": [photo, ref], "aspect_ratio": "9:16", "resolution": "2k"}, f"normal {name}", retries=3)
            with lock: download(u, norm)
        if pd and not os.path.exists(img):
            with lock: nu = api.upload(norm)
            u = api.run(IMG, {"prompt": pd, "images_list": [nu], "aspect_ratio": "9:16", "resolution": "2k"}, f"danse {name}", retries=3)
            with lock: download(u, img)
        if pv and not os.path.exists(clip):
            with lock: iu = api.upload(img)
            u = api.run(VID_MODEL, {"prompt": pv, "image_url": iu, "resolution": a.res, "duration": dur}, f"vidéo {name}", retries=3)
            with lock: download(u, clip)
    with ThreadPoolExecutor(4) as ex: list(ex.map(work, SCENES))
    print(f"Dépensé : {api.spent:.3f} $")


if __name__ == "__main__":
    main()
