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
# ---------------- A : « 10 H DEBOUT » (compte à rebours, rupture, soulagement)
build("A_10h", 15.0,
  [(0.0, "mu/S1_debout", .3, 1.0, 1.12), (1.6, "ugc/U3_massage", .8, 1.05, 1.15), (3.2, "ugc/U1_hook", 1.0, 1.0, 1.1, dict(spd=1.2)),
   (4.6, "ugc/U2_carton", .5, 1.05, 1.15, dict(spd=1.2)), (5.9, "ugc/U4_mousse", 0.0, 1.0, 1.06), (8.5, "mu/S3_nuage", .2, 1.0, 1.08),
   (10.0, "ugc/U5_pied", 1.0, 1.0, 1.1), (11.5, "ugc/U7_marche", .5, 1.0, 1.08), (13.0, "il/paire", 0, 1.0, 1.1)],
  [(1.6, 3.2, "TES *PIEDS TRINQUENT"), (3.2, 4.6, "TA SEMELLE ?"), (4.6, 5.8, "UN *BOUT DE *CARTON"), (6.7, 8.5, "*APPUIE."), (8.5, 10.0, "*RESSENS."),
   (10.0, 11.5, "COMME UN *NUAGE"), (11.5, 13.0, "MARCHE *LÉGER."), (13.2, 15.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.5, text="10 H|DEBOUT.", y=760), dict(kind="clock", t=0.0, t1=5.9, h0=8, h1=18),
   dict(kind="full", t=5.9, dur=.8, text="ET SI|ÇA CHANGEAIT ?"), dict(kind="cta", t=13.2)],
  dict(file="funk_groove", start=27.2, gain=.5),
  sfx_extra=[dict(name="tick", t=0.0, g=.2, loop=5.8), dict(name="heart", t=4.8, g=.5), dict(name="heart", t=5.2, g=.55), dict(name="heart", t=5.55, g=.6)])
# ---------------- B : « ASMR NUAGE » (sensation pure, son d'abord)
build("B_asmr", 12.0,
  [(0.0, "mu/G3_mousse", .3, 1.0, 1.1), (1.8, "ugc/U4_mousse", 2.0, 1.05, 1.15), (3.4, "il/mousse", 0, 1.0, 1.15), (4.6, "mu/S3_nuage", .2, 1.0, 1.08),
   (6.2, "mu/G3_mousse", 2.5, 1.15, 1.05), (7.6, "ugc/U5_pied", 2.0, 1.0, 1.1), (9.4, "v3/V2_produit", .5, 1.0, 1.1)],
  [(1.8, 3.3, "*ÇA."), (3.4, 4.5, "ET *ÇA."), (4.6, 5.6, "IMAGINE ÇA"), (5.6, 6.2, "SOUS TES *PIEDS"), (6.2, 7.5, "TOUTE LA *JOURNÉE"), (7.6, 9.3, "SANS Y *PENSER"), (9.6, 12.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.6, text="METS|LE SON.", y=760), dict(kind="cta", t=9.6)],
  dict(file="dep", start=80.7, gain=.3), cutsfx=False)
# ---------------- C : « SANS vs AVEC » (écran partagé)
build("C_sansavec", 12.0,
  [(0.0, "ugc/U2_carton+ugc/U4_mousse", .5, 1.0, 1.08), (4.4, "ugc/U3_massage+ugc/U5_pied", .5, 1.0, 1.08), (8.0, "il/compar", 0, 1.0, 1.05, dict(fit=1))],
  [(1.6, 3.0, "*SANS : LE CARTON"), (3.0, 4.3, "AVEC : LE *NUAGE"), (4.5, 6.2, "LE SOIR, TU LE *SENS"), (6.2, 7.9, "FINI LES *PIEDS EN FEU"), (9.0, 12.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.5, text="MÊME|JOURNÉE.", y=900), dict(kind="tag", t=0.0, t1=8.0, text="SANS", x=270, y=330), dict(kind="tag", t=0.0, t1=8.0, text="AVEC", x=810, y=330), dict(kind="cta", t=8.6)],
  dict(file="funk_groove", start=60.0, gain=.5))
# ---------------- D : « LE SOIR » (émotion → soulagement)
build("D_soir", 14.0,
  [(0.0, "v3/V1_chaussure", 0.0, 1.15, 1.3), (2.4, "v3/V1_chaussure", 2.4, 1.45, 1.3), (4.8, "ugc/U3_massage", 3.0, 1.05, 1.15), (6.4, "ugc/U2_carton", 2.0, 1.05, 1.15, dict(spd=1.2)),
   (8.0, "v3/V2_produit", .5, 1.4, 1.55), (9.8, "ugc/U7_marche", 1.0, 1.0, 1.08), (11.4, "v3/V3_affale", .5, 1.3, 1.45)],
  [(1.5, 2.4, "TU *RENTRES."), (2.4, 4.7, "ENFIN, LES *CHAUSSURES"), (4.8, 6.3, "TES *PIEDS ONT TENU"), (6.4, 8.0, "SUR UN *CARTON."), (8.0, 9.7, "TU MÉRITES *MIEUX."), (9.8, 11.3, "MARCHE SUR UN *NUAGE"), (11.8, 14.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.4, text="LE SOIR.", y=760), dict(kind="clock", t=0.0, t1=4.8, h0=17.9667, h1=18.0), dict(kind="cta", t=11.8)],
  dict(file="grace", start=119.0, gain=.45), sfx_extra=[dict(name="heart", t=4.8, g=.4), dict(name="heart", t=5.3, g=.45)])
