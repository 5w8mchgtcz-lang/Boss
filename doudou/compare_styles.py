#!/usr/bin/env python3
"""Grille de comparaison pour choisir style + modèle + qualité, sur le même plan (Lucas 'chill' dans la rue).
3 styles (lignes) x 3 modèles (colonnes) = 9 images. Clé dans MUAPI_KEY. Coût ~0,6 $.
usage: python compare_styles.py --photo lucas.jpg --out out_cmp
"""
import argparse, os, sys, threading
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from muapi_doudou import Muapi, download, PERSO

SHOT = (f"Medium shot at eye level: {PERSO}, standing relaxed and calm in the middle of a colorful town street, hands loosely at his sides, "
        "neutral chill expression looking at the camera, filling about a third of the frame height; behind him small townspeople walking calmly in "
        "all directions; rows of red, yellow and blue houses and snowy mountains; vertical 9:16, no readable text or lettering")
STYLES = {
    "roblox": "Roblox game screenshot look: blocky plastic characters with simplified boxy bodies, glossy toy materials, bright colors, clean low-poly town.",
    "pixar": "Pixar-style 3D animated movie look: smooth stylized characters with expressive proportions, soft cinematic lighting, rich colors.",
    "semi": "Semi-realistic 3D game render: realistic proportions and skin, detailed materials, natural lighting, a stylized colorful town.",
}
MODELS = {  # nom -> (endpoint, extra params)
    "rapide (Nano Banana 2.1)": ("nano-banana-2-1-edit", {"resolution": "1k"}),
    "equilibre (Seedream 4.5)": ("bytedance-seedream-v4.5-edit", {"quality": "high"}),
    "haute qualite (Nano Banana Pro)": ("nano-banana-pro-edit", {"resolution": "2k"}),
}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--photo", required=True); ap.add_argument("--out", default="out_cmp"); ap.add_argument("--max-usd", type=float, default=0.8)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    api = Muapi(os.environ.get("MUAPI_KEY") or sys.exit("MUAPI_KEY manquante"), a.max_usd)
    photo = api.upload(a.photo); lock = threading.Lock()
    jobs = [(s, m) for s in STYLES for m in MODELS]
    def run(job):
        s, m = job; ep, extra = MODELS[m]; path = os.path.join(a.out, f"{s}__{ep}.jpg")
        if os.path.exists(path): return
        body = {"prompt": f"{STYLES[s]} {SHOT}", "images_list": [photo], "aspect_ratio": "9:16", **extra}
        url = api.run(ep, body, f"{s} / {m}")
        with lock: download(url, path)
    with ThreadPoolExecutor(3) as ex: list(ex.map(run, jobs))
    print(f"Dépensé : {api.spent:.3f} $")

if __name__ == "__main__":
    main()
