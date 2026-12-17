#!/usr/bin/env python3
"""Planning 30 publications par jour : 10 passages (08:43 09:43 11:43 12:43 14:43 15:43 17:43 18:43 20:43 21:43 Paris), 3 publications par passage
(H:43 Reel avec voix, H:50 visuel, H:57 visuel). Idées étalées : jamais le même format deux fois de suite, un seul « mythe vs fait » par jour.
Usage (depuis video_cloud4d/organique) : python3 -I tools/planning30.py [jours] [date de départ AAAA-MM-JJ]  -> formats/planning_30parjour.csv"""
import csv, os, sys, datetime, itertools
ORG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read(p, d=";"):
    with open(os.path.join(ORG, p), encoding="utf-8-sig") as f: return list(csv.DictReader(f, delimiter=d))
def done(p):
    q = os.path.join(ORG, p); return set(open(q).read().split()) if os.path.exists(q) else set()
dv, dr, dl = done("formats/etat_envois.txt"), done("formats/reels/etat_envois.txt"), done("lot7/etat_envois.txt")
NDAYS = int(sys.argv[1]) if len(sys.argv) > 1 else 5
START = datetime.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else datetime.date(2026, 12, 11)
HOURS = [8, 9, 11, 12, 14, 15, 17, 18, 20, 21]
K_IG, K_TT = "légende Instagram + Facebook", "légende TikTok (150 max)"
mvf = [("mythe_vs_fait_reel", "formats/reels/" + r["fichier"], r[K_IG], r[K_TT]) for r in read("formats/reels/calendrier_reels_mvf.csv") if r["fichier"] not in dr]
l7 = read("lot7/calendrier.csv")
l7r = [("reel_lot7", "lot7/" + r["fichier"], r[K_IG], r[K_TT]) for r in l7 if r["type"] == "Reel" and "_voix" in r["fichier"]]
l7v = [("visuel_lot7", "lot7/" + r["fichier"], r[K_IG], r[K_IG][:150]) for r in l7 if r["type"] != "Reel"]
var = read("lot7/variantes/calendrier_variantes.csv")
var.sort(key=lambda r: ((int(r["variante"]) - 3) % 5, r["reel d'origine"]))
vr = [("reel_variante", "lot7/variantes/" + r["fichier"], r[K_IG], r[K_TT]) for r in var]
# Règle de Lucas : jamais de visuel à fond blanc ou gris (jugé moche) -> formats mockup SMS / recherche Google exclus
FOND_CLAIR = ("sms_", "recherche_google_")
fv = [r for r in read("formats/calendrier_formats.csv") if r["fichier"] not in dv and not r["fichier"].startswith(FOND_CLAIR)]
groups = {}
for r in fv: groups.setdefault(r["format"], []).append(r)
fvis = [(r["format"], "formats/" + r["fichier"], r["legende"], r["legende"][:150]) for tup in itertools.zip_longest(*groups.values()) for r in tup if r]
for i in range(4, len(fvis) + len(l7v), 5):   # un visuel du lot 7 jours tous les 5 visuels
    if l7v: fvis.insert(min(i, len(fvis)), l7v.pop(0))
pools = [mvf, l7r, vr]
rows = []; ri = 0
for d in range(NDAYS):
    day = START + datetime.timedelta(days=d)
    hours = [h for h in HOURS if not (d == 0 and h < 18)]  # aujourd'hui : seuls les passages à venir
    mythe = False; last = None
    for h in hours:
        item = None
        for off in range(3):
            pool = pools[(ri + off) % 3]
            if pool and not (mythe and pool[0][0] == "mythe_vs_fait_reel"): item = pool.pop(0); break
        ri += 1
        if item:
            mythe = mythe or item[0] == "mythe_vs_fait_reel"; rows.append([day.isoformat(), f"{h:02d}:43", *item])
        for mm in (50, 57):
            j = next((i for i, x in enumerate(fvis) if x[0] != last and not (mythe and x[0] == "mythe_vs_fait")), None)
            if j is None: continue
            it = fvis.pop(j); last = it[0]; mythe = mythe or it[0] == "mythe_vs_fait"
            rows.append([day.isoformat(), f"{h:02d}:{mm}", *it])
with open(os.path.join(ORG, "formats/planning_30parjour.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["date", "heure (Paris)", "format", "fichier", "légende Instagram + Facebook", "légende TikTok"]); w.writerows(rows)
print(len(rows), "publications jusqu'au", rows[-1][0], "| visuels restants :", len(fvis), "| reels restants :", sum(len(p) for p in pools))
for dd, g in itertools.groupby(rows, key=lambda r: r[0]):
    g = list(g); print(dd, len(g), "posts,", sum(1 for x in g if x[3].endswith(".mp4")), "reels,", len({x[2] for x in g}), "formats")
