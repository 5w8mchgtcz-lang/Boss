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

# ============ 3 Reels « positifs » pour équilibrer le calendrier organique @cocooncie
build("H_decoupe", 12.0,
  [(0.0, "mu/S4_ciseaux", .3, 1.0, 1.1), (3.0, "ugc/U6_basket", .5, 1.0, 1.1), (5.4, "ugc/U7_marche", .5, 1.0, 1.08), (7.8, "ugc/U4_mousse", 0.0, 1.0, 1.06), (9.6, "il/paire", 0, 1.0, 1.1)],
  [(1.6, 3.0, "*RETIRE L'ANCIENNE"), (3.0, 5.3, "*DÉCOUPE À TA POINTURE"), (5.4, 7.7, "*GLISSE. C'EST PRÊT."), (7.8, 9.5, "*MOUSSE SOUPLE"), (9.7, 12.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.5, text="30|SECONDES.", y=760), dict(kind="cta", t=9.7)],
  dict(file="funk_groove", start=27.2, gain=.5))
build("I_prix", 12.0,
  [(0.0, "mu/G5_lot3", .3, 1.0, 1.1), (3.0, "il/lot3", 0, 1.0, 1.1), (5.4, "mu/G4_maille", .3, 1.0, 1.08), (7.8, "ugc/U5_pied", 1.0, 1.0, 1.1), (9.8, "il/paire", 0, 1.0, 1.1)],
  [(1.6, 3.0, "EN *PACK DE 3"), (3.0, 5.3, "*LIVRAISON OFFERTE"), (5.4, 7.7, "*MAILLE RESPIRANTE"), (7.8, 9.7, "*MOUSSE SOUPLE"), (9.9, 12.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.5, text="10,97 €|LA PAIRE.", y=760), dict(kind="cta", t=9.9)],
  dict(file="funk_groove", start=60.0, gain=.5))
build("J_ville", 12.0,
  [(0.0, "mu/S5_marche_ville", .3, 1.0, 1.1), (3.0, "mu/S6_marche_travail", .3, 1.0, 1.1), (5.4, "ugc/U7_marche", .5, 1.0, 1.08), (7.8, "mu/S3_nuage", .2, 1.0, 1.08), (9.6, "il/ville", 0, 1.0, 1.1)],
  [(1.6, 3.0, "*EN VILLE"), (3.0, 5.3, "*AU TRAVAIL"), (5.4, 7.7, "SANS Y *PENSER"), (7.8, 9.5, "COMME SUR UN *NUAGE"), (9.7, 12.0, "LE *LIEN ↓")],
  [dict(kind="big", t=0.0, t1=1.5, text="MARCHE|LÉGER.", y=760), dict(kind="cta", t=9.7)],
  dict(file="grace", start=119.0, gain=.45))
