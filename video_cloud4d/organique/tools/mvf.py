#!/usr/bin/env python3
"""6 Reels « mythe vs fait » avec la voix de Céline (ElevenLabs), texte à l'écran = phrase dite.
Voix : voix/celine_mvf/mNN.wav (m00 accroche, m01..m12 mythe/fait par paire, m13..m16 appels à l'action).
Usage (depuis video_cloud4d/organique) : python3 -I tools/mvf.py [N]   -> formats/reels/mvf_k.mp4 + calendrier_reels_mvf.csv"""
import csv, json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lot7 as L
ORG = L.ORG; VT = 1.4  # voix plus rapide (x1,4)
OUT = os.path.join(ORG, "formats/reels"); SP = os.path.join(OUT, "specs"); os.makedirs(SP, exist_ok=True)
HOOK = ("Mythe ou fait ? {1f914}", 0)
REELS = [  # (mythe txt, idx mythe, fait txt, idx fait, cta idx, cta txt, légendes)
 ("Mythe : une bonne semelle doit être dure. {274c}", 1, "Fait : le confort, c'est une mousse douce qui garde la forme du pied ! {2705}", 2, 13, "Dis-moi en commentaire ce que tu en penses ! {1f447}", "comment"),
 ("Mythe : il faut changer de baskets pour être plus à l'aise. {274c}", 3, "Fait : tu gardes tes baskets préférées, et tu glisses un nuage dedans ! {2705}", 4, 14, "Enregistre ce post pour t'en souvenir ! {1f516}", "save"),
 ("Mythe : une semelle confort, ça se voit dans les baskets. {274c}", 5, "Fait : elle est légère et discrète, personne ne la remarque ! {2705}", 6, 15, "Partage à une amie qui hésite ! {1f495}", "share"),
 ("Mythe : le confort, ça coûte forcément cher. {274c}", 7, "Fait : dès 14,90 € la paire ! {2705}", 8, 16, "Un like si tu le savais ! {2764}", "like"),
 ("Mythe : il faut un modèle différent pour chaque paire de chaussures. {274c}", 9, "Fait : deux tailles, du 35 au 39 ou du 40 au 44, pour toutes tes baskets ! {2705}", 10, 13, "Dis-moi en commentaire ce que tu en penses ! {1f447}", "comment"),
 ("Mythe : les semelles d'origine suffisent. {274c}", 11, "Fait : elles sont souvent plates, et une mousse douce change la sensation à chaque pas ! {2705}", 12, 14, "Enregistre ce post pour t'en souvenir ! {1f516}", "save"),
]
HOOKC = ["ugc/U1_hook", "ugc/U5_pied", "hf/g_pair", "ugc/U1_hook", "ugc/U5_pied", "hf/g_pair"]
MYTHC = [["mu/S1_debout", "ugc/U7_marche"], ["mu/S6_marche_travail", "ugc/U2_carton"], ["fem/marche", "mu/S5_marche_ville"], ["ugc/U7_marche", "mu/S1_debout"], ["ugc/U2_carton", "fem/terrasse"], ["mu/S1_debout", "mu/S6_marche_travail"]]
FACTC = [["mu/G3_mousse", "ugc/U4_mousse"], ["ugc/U6_basket", "hf/g_shoe"], ["v3/V1_chaussure", "ugc/U6_basket"], ["hf/g_pair", "mu/G5_lot3"], ["hf/g_pair", "ugc/U1_hook"], ["mu/G1_plie", "ugc/U4_mousse"]]
CTAC = [["fem/nuages", "mu/S3_nuage"], ["mu/S3_nuage", "fem/nuages"]]
CAP = {"comment": ("Dis-moi en commentaire ce que tu en penses 👇", "dis-moi en commentaire"), "save": ("Enregistre ce post pour t'en souvenir 🔖", "enregistre pour plus tard"),
       "share": ("Partage à une amie qui hésite 💕", "partage à une amie"), "like": ("Un ❤️ si tu le savais !", "like si tu le savais")}

def wl(i): return L.wlen(f"voix/celine_mvf/m{i:02d}.wav")
def spec(k):
    m, im, f, i_f, ic, ct, cta = REELS[k]; used = set(); shots = []
    d = round(wl(0) / VT + 0.1, 2)
    shots.append({"clip": HOOKC[k], "ss": 0.3, "dur": d, "voicefile": "voix/celine_mvf/m00.wav", "texts": [L.txt(HOOK[0], "classic", size=52)]}); used.add(HOOKC[k])
    for txt, idx, opts, kw in [(m, im, MYTHC[k], {}), (f, i_f, FACTC[k], {})]:
        d = round(wl(idx) / VT + 0.1, 2); c = L.fit_clip(opts, d, used); used.add(c)
        shots.append({"clip": c, "ss": 0.2, "dur": d, "voicefile": f"voix/celine_mvf/m{idx:02d}.wav", "texts": [L.txt(txt, "classic", size=44, maxw=0.82, y=0.3)]})
    d = round(wl(ic) / VT + 0.1, 2); c = L.fit_clip(CTAC[k % 2], d, used)
    shots.append({"clip": c, "ss": 0.2, "dur": d, "voicefile": f"voix/celine_mvf/m{ic:02d}.wav", "texts": [L.txt(ct, "big")]})
    return {"name": f"mvf{k+1}", "pops": False, "speed": 1.0, "vtempo": VT, "shots": shots}

def render(k):
    out = os.path.join(OUT, f"mvf_{k+1}_voix.mp4")
    if os.path.exists(out): return out
    sp = os.path.join(SP, f"mvf_{k+1}.json"); json.dump(spec(k), open(sp, "w"), ensure_ascii=False, indent=1)
    tmp = out + ".raw.mp4"
    subprocess.run([sys.executable, "-I", os.path.join(ORG, "tools/tt_native.py"), sp, tmp], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "6M", "-bufsize", "12M",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    os.remove(tmp); print("ok", out, flush=True); return out

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    with ThreadPoolExecutor(n) as ex: list(ex.map(render, range(len(REELS))))
    with open(os.path.join(OUT, "calendrier_reels_mvf.csv"), "w", newline="") as fh:
        w = csv.writer(fh, delimiter=";"); w.writerow(["fichier", "légende Instagram + Facebook", "légende TikTok (150 max)"])
        for k, r in enumerate(REELS):
            c = CAP[r[6]]; w.writerow([f"mvf_{k+1}_voix.mp4", f"Mythe ou fait ? 🤔 {c[0]}\n\n#semelles #confort #pieds #baskets #cocooncie",
                                       f"Mythe ou fait ? 🤔 {c[0]} #semelles #confort"[:150]])
    print("ALLDONE")
