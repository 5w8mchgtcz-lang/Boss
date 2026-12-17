#!/usr/bin/env python3
"""Reels v2 : voix de Céline + sous-titres « Classic » (Poppins SemiBold) comme les Reels validés, visuels 3D (clips/noel).
Accroche universelle, puis le message se précise vers la cible (journées debout, baskets) et les semelles.
Voix : phrases existantes voix/celine/*.wav + 2 nouvelles accroches voix/celine_new/n1.wav, n2.wav.
Usage (depuis video_cloud4d/organique) : python3 -I tools/reels2.py"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lot7 as L
ORG = L.ORG; VT = 1.3
OUT = os.path.join(ORG, "formats/reels2"); SP = os.path.join(OUT, "specs")
def wl(f): return L.wlen(f)
R = {
 "cadeau": [  # (voix, texte, mode, image)
  ("voix/celine_new/n1.wav", "Le cadeau de Noël que tout le monde va adorer. {1f380}", "big", "noel/12"),
  ("voix/celine/p03.wav", "Comme marcher sur un nuage. {2601}", "classic", "noel/04"),
  ("voix/celine/p02.wav", "Souple, légère, douce. {1f495}", "classic", "noel/05"),
  ("voix/celine/p05.wav", "Mousse nuage 4D. {2728}", "classic", "noel/a2"),
  ("voix/celine/p04.wav", "Elle garde la forme de ton pied. {1f90d}", "classic", "noel/03"),
  ("voix/celine/p07.wav", "Elle se glisse dans toutes tes baskets. {1f45f}", "classic", "noel/06"),
  ("voix/celine/p08.wav", "Et le soir, tes pieds te disent merci. {1f979}", "classic", "noel/a1"),
  ("voix/celine/s08.wav", "10,97 € la paire, en pack de 3. {1f380}", "pill", "noel/08"),
  ("voix/celine/s10.wav", "Clique sur mon profil, et offre-toi un nuage! {1f495}", "big", "noel/04"),
 ],
 "secret": [
  ("voix/celine_new/n2.wav", "Tu veux connaître le secret de mes baskets ? {1f45f}", "big", "noel/07"),
  ("voix/celine/s02.wav", "J'ai glissé un nuage dans mes baskets. {2601}", "classic", "noel/03"),
  ("voix/celine/s03.wav", "Une mousse douce et légère, qui garde la forme de mon pied. {1f495}", "classic", "noel/a2"),
  ("voix/celine/s04.wav", "Le dessus est respirant, et on ne le sent presque pas. {1f338}", "classic", "noel/a3"),
  ("voix/celine/s05.wav", "Elle se glisse dans toutes mes baskets. {1f45f}", "classic", "noel/06"),
  ("voix/celine/s06.wav", "Et le soir, mes pieds me disent merci! {1f979}", "classic", "noel/a1"),
  ("voix/celine/s10.wav", "Clique sur mon profil, et offre-toi un nuage! {1f495}", "big", "noel/a4"),
 ],
}
def spec(name):
    shots = []
    for vf, t, mode, img in R[name]:
        d = round(wl(vf) / VT + 0.22, 2)
        shots.append({"clip": img, "ss": 0.0, "dur": d, "voicefile": vf,
                      "texts": [L.txt(t, mode, **({"size": 31} if mode == "pill" else {}))]})
    return {"name": name, "pops": False, "speed": 1.0, "vtempo": VT, "shots": shots}
def render(name):
    out = os.path.join(OUT, f"{name}_celine.mp4"); sp = os.path.join(SP, f"{name}.json")
    json.dump(spec(name), open(sp, "w"), ensure_ascii=False, indent=1)
    tmp = out + ".raw.mp4"
    subprocess.run([sys.executable, "-I", os.path.join(ORG, "tools/tt_native.py"), sp, tmp], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "6M", "-bufsize", "12M",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    os.remove(tmp); print("ok", out, flush=True)
if __name__ == "__main__":
    for n in R: render(n)
