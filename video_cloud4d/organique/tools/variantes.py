#!/usr/bin/env python3
"""5 variantes de chaque Reel avec voix (banque de contenu, à poster après le lot de 7 jours).
Chaque variante change : l'accroche, les plans choisis, le départ et le zoom de chaque plan, la vitesse (+0 à +5 %)
et parfois une phrase en moins. La voix et le texte restent identiques (texte affiché = phrase dite).
Usage (depuis video_cloud4d/organique) : python3 -I tools/variantes.py [N processus]"""
import csv, json, os, random, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lot7
from lot7 import PH, VOICE_REELS, CTA, VT, wlen, fit_clip, txt, caption, render_one, ORG

OUT = os.path.join(ORG, "lot7", "variantes")
SPECS = os.path.join(OUT, "specs")
POOL = [("POV : tu glisses un nuage dans tes baskets {2601}", "hf/g_shoe"), ("Tu reconnais ? {1f979}", "fem/pensive"),
        ("Le petit secret des journées debout {1f380}", "mu/S2_massage"), ("Mes pieds après 10 h debout {1f62a}", "mu/S1_debout"),
        ("Journée debout, version nuage {2601}", "fem/marche"), ("Dis-moi que tu connais ça {1f631}", "ugc/U1_hook"),
        ("Si tes pieds crient à 17 h… {1f62a}", "mu/S6_marche_travail"), ("Mes baskets ont un nouveau secret {1f45f}", "v3/V1_chaussure"),
        ("Un nuage dans mes baskets {2601}", "ugc/U6_basket"), ("Ce petit détail change mes journées {1f338}", "ugc/U4_mousse")]
SPEED = [1.0, 1.03, 1.05, 1.02, 1.04]

def build(i, v):
    hook, phs, ctak = VOICE_REELS[i]
    rng = random.Random(1000 * (i + 1) + v)
    phs = list(phs)
    if v in (2, 4) and len(phs) > 5:
        phs.remove(rng.choice([p for p in phs[1:-1]]))
    label = (v % 2 == 1) if hook == "s01" else (v % 2 == 0)
    shots, used = [], set()
    if label:
        d = round(wlen("voix/celine/s01.wav") / VT + 0.22, 2)
        shots.append({"clip": "ugc/U5_pied", "ss": round(rng.uniform(0.2, 3.0), 2), "dur": d, "zoom": round(rng.uniform(1.03, 1.09), 3),
                      "voicefile": "voix/celine/s01.wav", "texts": [
            {"text": "Toi après 10 h debout {1f62e-200d-1f4a8}{1f9b6}", "x": 0.3, "y": 0.34, "size": 40, "maxw": 0.42},
            {"text": "Et moi {2601}{1f9b6}", "x": 0.73, "y": 0.34, "size": 40, "maxw": 0.34, "at": round(d * 0.55, 2)}]})
        used.add("ugc/U5_pied"); first = "Toi après 10 h debout… et moi ☁️"
    else:
        cands = [h for h in POOL if h[0] != hook]
        ht, hc = cands[(i * 3 + v) % len(cands)]
        shots.append({"clip": hc, "ss": round(rng.uniform(0.1, 1.5), 2), "dur": 1.5, "zoom": round(rng.uniform(1.03, 1.09), 3), "texts": [txt(ht)]})
        used.add(hc); first = ht.split(" {")[0]
    for p in phs:
        t, mode, opts = PH[p]
        d = round(wlen(f"voix/celine/{p}.wav") / VT + 0.22, 2)
        r = (v + i) % len(opts)
        opts = opts[r:] + opts[:r]
        c = fit_clip(opts, d, used); used.add(c)
        from lot7 import clip_len
        mx = max(0.0, clip_len(c) - d - 0.4)
        shots.append({"clip": c, "ss": round(rng.uniform(0.0, min(mx, 2.5)), 2), "dur": d, "zoom": round(rng.uniform(1.03, 1.09), 3),
                      "voicefile": f"voix/celine/{p}.wav", "texts": [txt(t, mode, **({"size": 31} if mode == "pill" else {}))]})
    spec = {"name": f"var{i+1}_{v}", "pops": False, "speed": SPEED[v - 1], "vtempo": VT, "shots": shots}
    return spec, first, ctak

if __name__ == "__main__":
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    os.makedirs(SPECS, exist_ok=True)
    jobs, rows = [], []
    for i in range(len(VOICE_REELS)):
        folder = os.path.join(OUT, f"reel{i+1}")
        os.makedirs(folder, exist_ok=True)
        for v in range(1, 6):
            spec, first, ctak = build(i, v)
            name = f"reel{i+1}_variante{v}.mp4"
            sp = os.path.join(SPECS, name.replace(".mp4", ".json"))
            json.dump(spec, open(sp, "w"), ensure_ascii=False, indent=1)
            jobs.append((sp, os.path.join(folder, name)))
            ig, tt = caption("reel", first + " ☁️" if "☁" not in first else first, ctak)
            rows.append([f"reel{i+1}", v, os.path.join(f"reel{i+1}", name), ig, tt])
    with open(os.path.join(OUT, "calendrier_variantes.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["reel d'origine", "variante", "fichier", "légende Instagram + Facebook", "légende TikTok (150 max)"]); w.writerows(rows)
    with ThreadPoolExecutor(n) as ex: list(ex.map(render_one, jobs))
    print("ALLDONE")
