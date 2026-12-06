"""Créatives « rétention + sensation » : 4 formats courts (12-15 s) sans voix, montés à partir des plans déjà payés.
usage: python3 -I creatives.py <clips_dir> <out_root>   -> <out_root>/<id>/timing.json (+ audio.json)
Les sons « squish » sont calés sur les pics de mouvement réels des plans (appui sur la mousse)."""
import sys, os, json, numpy as np, cv2
CD, OUT = sys.argv[1:3]
def peaks(clip, c0, c1, n=2, sep=.7):
    cap = cv2.VideoCapture(f"{CD}/{clip}.mp4"); fps = cap.get(cv2.CAP_PROP_FPS) or 24; prev = None; d = []
    while True:
        ok, f = cap.read()
        if not ok: break
        g = cv2.resize(cv2.cvtColor(f, cv2.COLOR_BGR2GRAY), (48, 86)).astype(np.float32)
        d.append(0 if prev is None else float(np.abs(g - prev).mean())); prev = g
    d = np.convolve(np.array(d), np.ones(5) / 5, "same"); i0, i1 = int(c0 * fps), min(len(d) - 1, int(c1 * fps))
    cand = sorted([(d[i], i / fps) for i in range(max(1, i0), i1) if d[i] >= d[i - 1] and d[i] >= d[min(len(d) - 1, i + 1)]], reverse=True)
    out = []
    for v, t in cand:
        if v > .4 * (cand[0][0] if cand else 1) and all(abs(t - o) > sep for o in out): out.append(t)
        if len(out) == n: break
    return sorted(out)
FOAM = {"ugc/U4_mousse", "mu/G3_mousse", "mu/S3_nuage", "v3/V2_produit", "ugc/U5_pied"}
def build(cid, total, shots, chunks, events, music, cutsfx=True, sfx_extra=()):
    SH = []
    for k, s in enumerate(shots):
        o = s[5] if len(s) > 5 else {}
        t1 = shots[k + 1][0] if k + 1 < len(shots) else total
        SH.append(dict(t0=s[0], t1=t1, clip=s[1], cin=s[2], z0=s[3], z1=s[4], spd=o.get("spd", 1.0), fit=o.get("fit", 0), cin2=o.get("cin2", s[2])))
    EV = list(events); S = []
    for s in SH:                                                      # squish calé sur le mouvement réel
        if s["clip"] in FOAM:
            w = (s["t1"] - s["t0"]) * s["spd"]
            for p in peaks(s["clip"], s["cin"], s["cin"] + w, n=2 if w > 1.5 else 1):
                S.append(dict(name="squish", t=round(s["t0"] + (p - s["cin"]) / s["spd"], 3), g=.7))
    S += list(sfx_extra)
    CH = [dict(t0=a, t1=b, words=w.split()) for a, b, w in chunks]
    d = f"{OUT}/{cid}"; os.makedirs(d, exist_ok=True)
    json.dump(dict(fps=30, total=total, chunks=CH, shots=SH, events=EV + [dict(kind="sfx", **x) for x in S], cuts=[s["t0"] for s in SH[1:]],
                   audio=dict(music=music, cutsfx=cutsfx)), open(f"{d}/timing.json", "w"), ensure_ascii=False, indent=1)
    print(cid, total, "s", len(SH), "plans", [x["t"] for x in S])

# ============ Série « coût de ne rien changer » : peur de perdre, sans promesse de santé, sans fausse rareté
# E : 10 000 pas x 365 = 3,6 millions de pas sur la même semelle plate
build("E_pas", 15.0,
  [(0.0, "mu/S1_debout", .3, 1.0, 1.12), (3.0, "ugc/U2_carton", .5, 1.05, 1.15, dict(spd=1.2)), (6.1, "v3/V1_chaussure", 0.0, 1.15, 1.3),
   (8.4, "ugc/U1_hook", 1.0, 1.0, 1.1), (9.9, "ugc/U4_mousse", 0.0, 1.0, 1.06), (11.5, "mu/S3_nuage", .2, 1.0, 1.08), (13.2, "il/paire", 0, 1.0, 1.1)],
  [(1.7, 3.0, "× 365 *JOURS"), (3.0, 4.6, "= *3,6 MILLIONS DE PAS"), (4.6, 6.0, "SUR UNE SEMELLE *PLATE."), (6.1, 8.3, "ET L'ANNÉE *PROCHAINE ?"), (8.4, 9.8, "OU TU CHANGES *MAINTENANT"),
   (9.9, 11.4, "*APPUIE."), (11.5, 13.1, "MARCHE SUR UN *NUAGE"), (13.2, 15.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.6, text="10 000 PAS|PAR JOUR.", y=760), dict(kind="full", t=6.1, dur=.9, text="ELLE N'A|PAS CHANGÉ."), dict(kind="cta", t=13.2)],
  dict(file="grace", start=119.0, gain=.45), sfx_extra=[dict(name="heart", t=0.1, g=.5), dict(name="heart", t=.5, g=.55), dict(name="impact", t=3.0, g=.5)])
# F : « ta semelle d'origine » fine, plate, dure
build("F_plate", 13.0,
  [(0.0, "ugc/U2_carton", .5, 1.05, 1.15), (4.6, "v3/V1_chaussure", 2.4, 1.45, 1.3), (7.0, "ugc/U4_mousse", 0.0, 1.0, 1.06), (8.8, "mu/S3_nuage", .2, 1.0, 1.08), (10.2, "il/paire", 0, 1.0, 1.1)],
  [(1.6, 2.5, "*FINE."), (2.5, 3.4, "*PLATE."), (3.4, 4.5, "*DURE."), (4.6, 7.0, "ET TU LA GARDES *ENCORE 1 AN ?"), (7.0, 8.7, "*APPUIE."), (8.8, 10.1, "*RESSENS LA DIFFÉRENCE"), (10.4, 13.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.5, text="TA SEMELLE|D'ORIGINE.", y=760), dict(kind="cta", t=10.4)],
  dict(file="grace", start=119.0, gain=.45), sfx_extra=[dict(name="impact", t=1.6, g=.45), dict(name="impact", t=2.5, g=.45), dict(name="impact", t=3.4, g=.5)])
# G : « ce soir, encore ? » boucle de la douleur
build("G_cesoir", 14.0,
  [(0.0, "v3/V1_chaussure", 0.0, 1.15, 1.3), (2.6, "v3/V3_affale", .5, 1.3, 1.45), (5.2, "ugc/U1_hook", 1.0, 1.0, 1.1, dict(spd=1.2)), (6.8, "ugc/U4_mousse", 0.0, 1.0, 1.06),
   (8.6, "mu/S3_nuage", .2, 1.0, 1.08), (10.2, "ugc/U7_marche", .5, 1.0, 1.08), (11.8, "il/paire", 0, 1.0, 1.1)],
  [(1.5, 2.6, "CE SOIR : *PIEDS EN FEU"), (2.7, 4.1, "DEMAIN : *MÊME SEMELLE"), (4.1, 5.1, "ET *APRÈS ?"), (5.2, 6.7, "*TOUJOURS PAREIL."), (6.8, 8.5, "*OU TU CHANGES ÇA"), (8.6, 10.1, "*DÈS CE SOIR"),
   (10.2, 11.7, "MARCHE *LÉGER"), (12.0, 14.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.4, text="CE SOIR,|ENCORE ?", y=760), dict(kind="clock", t=0.0, t1=2.6, h0=17.9667, h1=18.0), dict(kind="cta", t=12.0)],
  dict(file="grace", start=119.0, gain=.45), sfx_extra=[dict(name="heart", t=2.7, g=.45), dict(name="heart", t=3.2, g=.5), dict(name="heart", t=3.7, g=.55)])
