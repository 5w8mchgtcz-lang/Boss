#!/usr/bin/env python3
"""Planning 3 publications par jour (12:43 Reel avec voix, 18:43 visuel, 21:43 visuel), idées étalées sur les jours.
Sources : Reels mythe vs fait (formats/reels), Reels du lot 7 jours avec voix (lot7), 40 variantes avec voix (lot7/variantes),
visuels Ads Ecom (formats), visuels du lot 7 jours (lot7). Jamais de Reel sans voix. Un seul « mythe vs fait » par jour.
Usage (depuis video_cloud4d/organique) : python3 -I tools/planning3.py [jours]  -> formats/planning_3parjour.csv"""
import csv, os, sys, datetime, itertools
ORG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(p, d=";"):
    with open(os.path.join(ORG, p), encoding="utf-8-sig") as f: return list(csv.DictReader(f, delimiter=d))
def done(p):
    q = os.path.join(ORG, p); return set(open(q).read().split()) if os.path.exists(q) else set()
dv, dr, dl = done("formats/etat_envois.txt"), done("formats/reels/etat_envois.txt"), done("lot7/etat_envois.txt")
NDAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 14
K_IG, K_TT = "légende Instagram + Facebook", "légende TikTok (150 max)"
mvf = [("mythe_vs_fait_reel", "formats/reels/" + r["fichier"], r[K_IG], r[K_TT]) for r in read("formats/reels/calendrier_reels_mvf.csv") if r["fichier"] not in dr]
l7 = read("lot7/calendrier.csv")
l7r = [("reel_lot7", "lot7/" + r["fichier"], r[K_IG], r[K_TT]) for r in l7 if r["type"] == "Reel" and "_voix" in r["fichier"]]
l7v = [("visuel_lot7", "lot7/" + r["fichier"], r[K_IG], r[K_IG][:150]) for r in l7 if r["type"] != "Reel"]
var = read("lot7/variantes/calendrier_variantes.csv")
var.sort(key=lambda r: ((int(r["variante"]) - 3) % 5, r["reel d'origine"]))  # on commence à la variante 3 : loin de l'original
vr = [("reel_variante", "lot7/variantes/" + r["fichier"], r[K_IG], r[K_TT]) for r in var if "lot7/variantes/" + r["fichier"] not in dl]
fv = [r for r in read("formats/calendrier_formats.csv") if r["fichier"] not in dv]
groups = {}
for r in fv: groups.setdefault(r["format"], []).append(r)
fseq = [x for tup in itertools.zip_longest(*groups.values()) for x in tup if x]
fvis = [(r["format"], "formats/" + r["fichier"], r["legende"], r["legende"][:150]) for r in fseq]
rows = []; day = datetime.date(2026, 12, 11)
pools = {"mvf": mvf, "l7r": l7r, "var": vr}; order = ["mvf", "l7r", "var"]
def pop(pool): return pool.pop(0) if pool else None
for d in range(NDAYS):
    first = day == datetime.date(2026, 12, 11)
    slots = [("18:43", "visuel"), ("21:43", "visuel")] if first else [("12:43", "reel"), ("18:43", "visuel"), ("21:43", "visuel")]
    mythe = False
    for h, k in slots:
        if k == "reel":
            item = None
            for off in range(3):
                item = pop(pools[order[(d + off) % 3]])
                if item: break
            mythe = bool(item and item[0] == "mythe_vs_fait_reel")
        elif h == "21:43" and d % 2 == 1 and l7v:
            item = l7v.pop(0)
        else:
            j = next((i for i, x in enumerate(fvis) if not (mythe and x[0] == "mythe_vs_fait")), None)
            item = fvis.pop(j) if j is not None else (l7v.pop(0) if l7v else None)
            if item and item[0] == "mythe_vs_fait": mythe = True
        if item: rows.append([day.isoformat(), h, *item])
    day += datetime.timedelta(days=1)
with open(os.path.join(ORG, "formats/planning_3parjour.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["date", "heure (Paris)", "format", "fichier", "légende Instagram + Facebook", "légende TikTok"]); w.writerows(rows)
print(len(rows), "publications jusqu'au", rows[-1][0])
for dd, g in itertools.groupby(rows, key=lambda r: r[0]): print(dd, [x[2] for x in g])
