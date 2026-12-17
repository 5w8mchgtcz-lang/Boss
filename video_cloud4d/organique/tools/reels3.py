#!/usr/bin/env python3
"""10 Reels « hooks viraux » pour Cocoon & Cie (formats : Standing 321, Shocked in Store, Package Unboxing, Store 321,
Grab From Shelf, Laying Down POV, Pass Out In Store, Dragging Person In Store, Checkout Line, Storefront).
Voix : Céline uniquement (phrases déjà enregistrées, x1,3), sous-titres Classic = ce qu'elle dit. Plan d'accroche = clip Seedance (clips/hooks).
Usage (depuis video_cloud4d/organique) : python3 -I tools/reels3.py"""
import json, os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lot7 as L
ORG = L.ORG; VT = 1.3
OUT = os.path.join(ORG, "formats/reels3"); SP = os.path.join(OUT, "specs"); os.makedirs(SP, exist_ok=True)
V = {  # phrase -> (fichier voix, texte affiché = texte dit, mode)
 "n1": ("voix/celine_new/n1.wav", "Le cadeau de Noël que tout le monde va adorer. {1f380}", "big"),
 "n2": ("voix/celine_new/n2.wav", "Tu veux connaître le secret de mes baskets ? {1f45f}", "big"),
 "p01": ("voix/celine/p01.wav", "Toi, après 10 h debout… et moi. {1f62e-200d-1f4a8}", "big"),
 "p02": ("voix/celine/p02.wav", "Souple, légère, douce. {1f495}", "classic"),
 "p03": ("voix/celine/p03.wav", "Comme marcher sur un nuage. {2601}", "classic"),
 "p04": ("voix/celine/p04.wav", "Elle garde la forme de ton pied. {1f90d}", "classic"),
 "p05": ("voix/celine/p05.wav", "Mousse nuage 4D. {2728}", "classic"),
 "p06": ("voix/celine/p06.wav", "Un dessus qui respire. {1f338}", "classic"),
 "p07": ("voix/celine/p07.wav", "Elle se glisse dans toutes tes baskets. {1f45f}", "classic"),
 "p08": ("voix/celine/p08.wav", "Et le soir, tes pieds te disent merci. {1f979}", "classic"),
 "s08": ("voix/celine/s08.wav", "10,97 € la paire, en pack de 3. {1f380}", "pill"),
 "s10": ("voix/celine/s10.wav", "Clique sur mon profil, et offre-toi un nuage! {1f495}", "big"),
 "p11": ("voix/celine/p11.wav", "Clique sur mon profil. {1f495}", "big"),
}
# (nom, plan d'accroche, [(phrase, image de plan)...]) : la 1re phrase et la 2e passent sur le clip d'accroche
R = [
 ("01_standing_321",   "hooks/h01", [("n1", None), ("p03", None), ("p05", "noel2/g2"), ("p07", "noel2/g9"), ("s10", "noel2/g5")]),
 ("02_choc_en_boutique","hooks/h02", [("n2", None), ("p05", None), ("p04", "noel/03"), ("p06", "noel2/g7"), ("p11", "noel2/g5")]),
 ("03_unboxing",       "hooks/h03", [("n1", None), ("p04", None), ("p07", "noel2/g9"), ("p08", "noel/01"), ("s10", "noel2/g4")]),
 ("04_boutique_321",   "hooks/h04", [("n1", None), ("p03", None), ("p06", "noel2/g7"), ("s08", "noel2/g4"), ("p11", "noel2/g5")]),
 ("05_prendre_etagere","hooks/h05", [("n2", None), ("p04", None), ("p05", "noel2/g2"), ("p07", "noel2/g9"), ("s10", "noel2/g5")]),
 ("06_pov_allongee",   "hooks/h06", [("p01", None), ("p03", None), ("p02", "noel2/g6"), ("p08", "noel/01"), ("p11", "noel2/g5")]),
 ("07_course_boutique","hooks/h07", [("p01", None), ("p05", None), ("p07", "noel2/g9"), ("s08", "noel2/g4"), ("s10", "noel2/g5")]),
 ("08_trainee_boutique","hooks/h08", [("n2", None), ("p03", None), ("p02", "noel2/g6"), ("p06", "noel2/g7"), ("p11", "noel2/g4")]),
 ("09_file_caisse",    "hooks/h09", [("n2", None), ("p04", None), ("p05", "noel2/g2"), ("s08", "noel2/g4"), ("s10", "noel2/g5")]),
 ("10_vitrine",        "hooks/h10", [("n1", None), ("p03", None), ("p07", "noel2/g9"), ("p08", "noel/01"), ("p11", "noel2/g5")]),
]
def wl(f): return L.wlen(f)
def spec(name, hook, seq):
    shots = []; used = 0.0
    for ph, img in seq:
        vf, t, mode = V[ph]
        d = round(wl(vf) / VT + 0.22, 2)
        if img is None:
            shots.append({"clip": hook, "ss": round(used, 2), "dur": d, "voicefile": vf, "texts": [L.txt(t, mode)]}); used += d
        else:
            shots.append({"clip": img, "ss": 0.0, "dur": d, "voicefile": vf,
                          "texts": [L.txt(t, mode, **({"size": 31} if mode == "pill" else {}))]})
    assert used <= 5.1, (name, used)
    return {"name": name, "pops": False, "speed": 1.0, "vtempo": VT, "shots": shots}
def render(name, hook, seq):
    out = os.path.join(OUT, f"{name}_celine.mp4"); sp = os.path.join(SP, f"{name}.json")
    json.dump(spec(name, hook, seq), open(sp, "w"), ensure_ascii=False, indent=1)
    tmp = out + ".raw.mp4"
    subprocess.run([sys.executable, "-I", os.path.join(ORG, "tools/tt_native.py"), sp, tmp], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "6M", "-bufsize", "12M",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    os.remove(tmp); print("ok", out, flush=True)
if __name__ == "__main__":
    for n, h, s in R: render(n, h, s)
