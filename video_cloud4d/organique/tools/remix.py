#!/usr/bin/env python3
"""Remontages de Reels : voix de Céline INCHANGÉE (fichiers voix/celine/sNN.wav), nouveaux scripts (ordre des phrases),
plans alternés réel (clips/real/, banque Coverr, non générés par IA) / IA (plans produit existants).
Liste blanche de plans par phrase : un plan n'apparaît que sur une phrase qu'il illustre vraiment.
Plans EXCLUS (validés par Lucas) : mu/G1_plie, mu/G2_talon, ugc/U2_carton (effet carton), hf/g_shoe, hf/s_insert, gen/* (semelle déformée / à l'envers),
ugc/U6_basket, ugc/U1_hook, mu/S4_ciseaux (découpe), fem/dos, mu/S2_massage, ugc/U3_massage (évoquent douleur / soin), images fixes.
Phrases exclues : s08 (prix) et s09 (livraison offerte dès 29 €, plus à jour).
Usage (depuis video_cloud4d/organique) : python3 -I tools/remix.py [nombre de Reels] [processus]"""
import json, os, random, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lot7
from lot7 import PH, VT, wlen, txt, clip_len, caption, render_one, ORG

OUT = os.path.join(ORG, "lot7", "remix")
SPECS = os.path.join(OUT, "specs")

# phrase -> {"real": [(clip, ss_min, ss_max)], "ai": [(clip, ss_min, ss_max)]}
POOL = {
 "s01": {"real": [("real/heels_sneakers", 0.0, 3.0), ("real/forest", 0.0, 6.0), ("real/street", 0.0, 6.0)],
         "ai": [("mu/S1_debout", 0.0, 2.0), ("mu/S6_marche_travail", 0.0, 2.0)]},
 "s02": {"real": [("real/sneakers_on", 2.4, 3.0), ("real/forest", 0.0, 6.0), ("real/street", 0.0, 6.0)],
         "ai": [("v3/V1_chaussure", 0.0, 1.5), ("hf/s_hook", 0.0, 0.8), ("ugc/U7_marche", 0.0, 3.0)]},
 "s03": {"real": [], "ai": [("mu/G3_mousse", 0.0, 1.5), ("ugc/U4_mousse", 0.0, 3.0), ("mu/G5_lot3", 0.0, 0.5)]},
 "s04": {"real": [("real/forest", 0.0, 6.0), ("real/street", 0.0, 6.0)],
         "ai": [("mu/G4_maille", 0.0, 2.0), ("mu/S5_marche_ville", 0.0, 2.0), ("ugc/U7_marche", 0.0, 3.0)]},
 "s05": {"real": [("real/sneakers_on", 2.4, 3.0), ("real/street", 0.0, 6.0)],
         "ai": [("v3/V1_chaussure", 0.0, 1.5), ("hf/s_hook", 0.0, 0.8), ("ugc/U5_pied", 0.0, 3.0)]},
 "s06": {"real": [("real/couch", 0.5, 6.0), ("real/feet_up", 0.0, 6.0)],
         "ai": [("v3/V3_affale", 0.0, 2.0)]},
 "s07": {"real": [], "ai": [("ugc/U5_pied", 0.0, 3.0), ("mu/G5_lot3", 0.0, 0.5), ("hf/g_pair", 0.0, 0.3)]},
 "s10": {"real": [("real/clouds_hill", 0.0, 8.0)], "ai": [("fem/nuages", 0.0, 2.0), ("mu/S3_nuage", 0.0, 1.0)]},
}
MID = ["s02", "s04", "s05", "s06", "s07"]
SPEED = [1.0, 1.02, 1.03, 1.04, 1.05]
TOPICS = ["Toi après 10 h debout… et moi ☁️", "Journée debout, version nuage ☁️", "Le petit secret des journées debout 🎀",
          "Une mousse douce et légère, à glisser dans tes baskets 👟", "Le soir, tes pieds te disent merci 🥹☁️"]

def pick(phrase, want_real, dur, used, rng):
    order = ["real", "ai"] if want_real else ["ai", "real"]
    for kind in order:
        opts = [o for o in POOL[phrase][kind] if o[0] not in used]
        rng.shuffle(opts)
        for clip, lo, hi in opts:
            mx = clip_len(clip) - dur - 0.3
            if mx < 0: continue
            ss = round(rng.uniform(lo, max(lo, min(hi, mx))), 2)
            return clip, ss, kind
    for kind in order:                       # tous déjà utilisés : on autorise la répétition
        for clip, lo, hi in POOL[phrase][kind]:
            mx = clip_len(clip) - dur - 0.3
            if mx >= 0: return clip, round(min(lo, mx), 2), kind
    raise SystemExit(f"aucun plan pour {phrase}")

SEEN = set()

def build(n):
    for attempt in range(200):               # un script (ordre de phrases) jamais deux fois
        rng = random.Random(7000 + n + 1000 * attempt)
        mids = ["s03"] + rng.sample(MID, 3)
        rng.shuffle(mids)
        if "s06" in mids:                    # « le soir… » plutôt vers la fin
            mids.remove("s06"); mids.append("s06")
        if tuple(mids) not in SEEN: SEEN.add(tuple(mids)); break
    phs = ["s01"] + mids + ["s10"]
    want_real = (n % 2 == 1)
    shots, used, kinds = [], set(), []
    for k, p in enumerate(phs):
        d = round(wlen(f"voix/celine/{p}.wav") / VT + 0.22, 2)
        clip, ss, kind = pick(p, want_real, d, used, rng)
        used.add(clip); kinds.append(kind); want_real = (kind == 'ai')
        t, mode, _ = PH[p] if p != "s01" else (None, None, None)
        if p == "s01":
            texts = [{"text": "Toi après 10 h debout {1f62e-200d-1f4a8}{1f9b6}", "x": 0.3, "y": 0.34, "size": 40, "maxw": 0.42},
                     {"text": "Et moi {2601}{1f9b6}", "x": 0.73, "y": 0.34, "size": 40, "maxw": 0.34, "at": round(d * 0.55, 2)}]
        else:
            texts = [txt(t, mode, **({"size": 31} if mode == "pill" else {}))]
        shots.append({"clip": clip, "ss": ss, "dur": d, "zoom": 1.0 if clip.startswith("real/") else round(rng.uniform(1.02, 1.07), 3),
                      "voicefile": f"voix/celine/{p}.wav", "texts": texts})
    spec = {"name": f"remix{n:02d}", "pops": False, "speed": SPEED[n % len(SPEED)], "vtempo": VT, "shots": shots}
    ig, tt = caption("reel", TOPICS[n % len(TOPICS)], "profil")
    return spec, ig, tt, phs, kinds

if __name__ == "__main__":
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 16
    procs = int(sys.argv[2]) if len(sys.argv) > 2 else 3
    os.makedirs(SPECS, exist_ok=True)
    jobs, rows = [], []
    for n in range(1, count + 1):
        spec, ig, tt, phs, kinds = build(n)
        name = f"remix{n:02d}.mp4"
        sp = os.path.join(SPECS, name.replace(".mp4", ".json"))
        json.dump(spec, open(sp, "w"), ensure_ascii=False, indent=1)
        jobs.append((sp, os.path.join(OUT, name)))
        rows.append([f"lot7/remix/{name}", ig, tt, "+".join(phs), "".join(k[0] for k in kinds)])
    json.dump(rows, open(os.path.join(OUT, "remix_captions.json"), "w"), ensure_ascii=False, indent=1)
    with ThreadPoolExecutor(procs) as ex: list(ex.map(render_one, jobs))
    print("ALLDONE")
