#!/usr/bin/env python3
"""Test d'identité photoréaliste pour la bibliothèque de B-roll de Lucas : mêmes scènes sur plusieurs modèles d'image, pour choisir
le modèle qui ressemble le plus et ne se voit pas comme de l'IA. Photos de référence passées en images_list ; clé dans MUAPI_KEY.
usage: python broll_test.py --refs ref1.jpg ref2.jpg ... --out test_id
"""
import argparse, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "doudou"))
from muapi_doudou import Muapi, download

REAL = ("Ultra-realistic candid smartphone photo shot on an iPhone 15 Pro main camera, natural available light, real skin pores and fabric texture, "
        "subtle sensor grain, no beauty filter, no retouching, no AI sheen, slightly imperfect handheld framing, vertical 9:16, full-bleed photo with no phone frame, no border, no UI, no text overlay.")
PERSON = ("The man is exactly the same real person as in the reference photos: same face, same long black locs, same skin tone, short goatee, athletic muscular build, "
          "about 1m80 tall. He has perfectly straight upright posture, level shoulders and a straight spine: absolutely no scoliosis, no curved spine, no tilted or "
          "uneven shoulders, no leaning. He always wears gold jewelry: small gold stud earrings, a thick gold Cuban link bracelet and a thin gold chain. No tattoos.")
SCENES = {
    "gym_dos": "He is in a modern, well-lit gym in Paris, photographed from behind at a cable machine, black fitted t-shirt, locs loose down his back, his face is not visible.",
    "cafe_face": "He sits at a café terrace on the Promenade des Anglais in Nice at golden hour, an espresso on the small table, relaxed, three-quarter view with his face visible, locs loose, black t-shirt.",
    "boxe_profil": "He punches a heavy bag in a raw, gritty boxing gym, side profile, black tank top, locs tied back in a low ponytail, a little sweat, mid-punch with a straight back.",
    "plage_dos": "He walks toward the turquoise sea on a quiet beach in Martinique, seen from behind, open white linen shirt, locs loose, bright afternoon sun, his face is not visible.",
    "plage_torsenu": "He walks barefoot along the waterline of a quiet turquoise beach in Martinique, seen from behind and slightly from the side, shirtless, plain dark swim shorts, locs loose down his back, thin gold chain, gold bracelet, bright afternoon sun, his face is not visible.",
    "plage_tee": "He walks along a beach on the French Riviera near Nice, three-quarter back view, fitted black t-shirt and dark shorts, locs loose, thin gold chain, gold bracelet, golden light, his face is barely visible.",
    "rooftop_haut": "High-angle shot from above: he sits on the edge of an infinity pool on a luxury hotel rooftop overlooking a big city skyline, shirtless, locs loose, face partly visible.",
}
MODELS = {
    "nano21": ("nano-banana-2-1-edit", {"resolution": "2k"}),
    "seedream45": ("bytedance-seedream-v4.5-edit", {"quality": "high"}),
    "gpt26": ("gpt-image-2.6-sunburst-image-to-image", {"resolution": "2K", "quality": "high"}),
    "nanopro": ("nano-banana-pro-edit", {"resolution": "2k"}),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--refs", nargs="+", required=True); ap.add_argument("--out", default="test_id"); ap.add_argument("--max-usd", type=float, default=1.5)
    ap.add_argument("--models", default=",".join(MODELS)); ap.add_argument("--scenes", default=",".join(SCENES))
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd); lock = threading.Lock()
    refs = [api.upload(r) for r in a.refs]; print(f"{len(refs)} photos de référence envoyées", flush=True)
    jobs = [(s, m) for s in a.scenes.split(",") for m in a.models.split(",")]

    def work(j):
        s, m = j; ep, extra = MODELS[m]; path = os.path.join(a.out, f"{s}__{m}.jpg")
        if os.path.exists(path): return
        try:
            u = api.run(ep, {"prompt": f"{REAL} {PERSON} {SCENES[s]}", "images_list": refs, "aspect_ratio": "9:16", **extra}, f"{s}/{m}", retries=2, pause=10)
            with lock: download(u, path)
        except SystemExit as e: print("ÉCHEC", s, m, e, flush=True)
    with ThreadPoolExecutor(3) as ex: list(ex.map(work, jobs))
    print(f"Dépensé : {api.spent:.3f} $")


if __name__ == "__main__":
    main()
