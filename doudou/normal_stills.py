#!/usr/bin/env python3
"""Images 'normales' (avant la musique) des scènes 2 à 8 : même cadre et même décor que l'image de danse existante,
mais le personnage fait son métier calmement, visage sérieux, sans danser. Le plan de danse prend le relais pile au coup de musique.
usage: python normal_stills.py --rest rest   (clé dans MUAPI_KEY ; ~0,04 $ par image en 1k)
"""
import argparse, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download

BASE = ("Keep the exact same image: same Roblox blocky character with the same face, locs and gold jewelry, same camera position, same framing, "
        "same background, same colors and same town. Change ONLY the character's pose and expression: he is completely normal and calm, NOT dancing, "
        "serious neutral face, mouth closed, no smile. ")
NORMAL = {
    1: ("bus", "He sits upright at the wheel of the green bus with both hands on the steering wheel, calmly driving, serious face."),
    2: ("gardien", "He stands in a ready goalkeeper stance, hands in front of him, serious focused face, the football still on the penalty spot."),
    3: ("livreur", "He stands calmly holding the tall stack of pizza boxes with both hands against his chest, serious neutral face, no pizza falling."),
    4: ("maire", "He stands straight and dignified at the wedding ceremony, hands joined in front of him, serious neutral face, the bride and groom behind him."),
    5: ("mamie", "She stands calmly with both hands on the walker frame, serious calm face, not moving."),
    6: ("chien", "He stands calmly next to the brown dog with his arms at his sides, serious neutral face, the dog standing normally on all four legs."),
    7: ("place", "He stands calmly with his arms at his sides facing the camera in front of the giant loudspeaker stage, serious neutral face."),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--rest", default="rest"); ap.add_argument("--max-usd", type=float, default=0.5); ap.add_argument("--res", default="1k")
    ap.add_argument("--only", default="")
    a = ap.parse_args(); api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd); lock = threading.Lock()
    todo = {int(x) for x in a.only.split(",") if x} or set(NORMAL)

    def work(n):
        if n not in todo: return
        name, txt = NORMAL[n]; src = os.path.join(a.rest, f"img_{n}_{name}.jpg"); out = os.path.join(a.rest, f"normal_{n}_{name}.jpg")
        if os.path.exists(out): return
        with lock: url0 = api.upload(src)
        url = api.run("nano-banana-2-1-edit", {"prompt": BASE + txt, "images_list": [url0], "aspect_ratio": "9:16", "resolution": a.res}, f"normal {n} {name}", retries=3, pause=20)
        with lock: download(url, out)
    with ThreadPoolExecutor(3) as ex: list(ex.map(work, sorted(NORMAL)))
    print(f"Dépensé : {api.spent:.3f} $")


if __name__ == "__main__":
    main()
