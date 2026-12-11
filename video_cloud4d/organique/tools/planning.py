#!/usr/bin/env python3
"""Planning Ads Ecom : étale les formats sur tous les jours (5 créneaux/jour : 09:43 Reel, 12:43 / 15:43 / 18:43 / 21:43 visuels).
Un seul Reel « mythe vs fait » par jour, jamais deux fois le même format dans une journée, rotation des formats.
Usage (depuis video_cloud4d/organique) : python3 -I tools/planning.py   -> formats/planning_ads_ecom.csv"""
import csv, os, datetime, itertools
ORG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
F = os.path.join(ORG, "formats")
def read(p, d=";"):
    with open(p, encoding="utf-8-sig") as f: return list(csv.DictReader(f, delimiter=d))
done_v = set(open(os.path.join(F, "etat_envois.txt")).read().split()) if os.path.exists(os.path.join(F, "etat_envois.txt")) else set()
done_r = set(open(os.path.join(F, "reels/etat_envois.txt")).read().split()) if os.path.exists(os.path.join(F, "reels/etat_envois.txt")) else set()
vis = [r for r in read(os.path.join(F, "calendrier_formats.csv")) if r["fichier"] not in done_v]
reels = [r for r in read(os.path.join(F, "reels/calendrier_reels_mvf.csv")) if r["fichier"] not in done_r]
# rotation des formats visuels
groups = {}
for r in vis: groups.setdefault(r["format"], []).append(r)
seq = []
for tup in itertools.zip_longest(*groups.values()): seq += [x for x in tup if x]
slots_v = ["12:43", "15:43", "18:43", "21:43"]
rows = []; day = datetime.date(2026, 12, 11); vi = ri = 0
while (vi < len(seq) or ri < len(reels)) and day < datetime.date(2026, 12, 19):
    first = day == datetime.date(2026, 12, 11)  # aujourd'hui : seuls 18:43 et 21:43 restent
    todo = [("09:43", "reel")] + [(h, "visuel") for h in slots_v]
    if first: todo = [(h, k) for h, k in todo if h in ("18:43", "21:43")]
    used_fmt = set()
    for h, k in todo:
        if k == "reel" and ri < len(reels):
            r = reels[ri]; ri += 1; used_fmt.add("mythe_vs_fait"); rows.append([day.isoformat(), h, "mythe_vs_fait_reel", "reels/" + r["fichier"], r["légende Instagram + Facebook"], r["légende TikTok (150 max)"]])
        elif vi < len(seq):
            j = next((i for i in range(vi, len(seq)) if seq[i]["format"] not in used_fmt), None)
            if j is None: continue
            seq[vi], seq[j] = seq[j], seq[vi]; r = seq[vi]; vi += 1; used_fmt.add(r["format"])
            rows.append([day.isoformat(), h, r["format"], r["fichier"], r["legende"], r["legende"][:150]])
    day += datetime.timedelta(days=1)
with open(os.path.join(F, "planning_ads_ecom.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f, delimiter=";"); w.writerow(["date", "heure (Paris)", "format", "fichier", "légende Instagram + Facebook", "légende TikTok"]); w.writerows(rows)
print(len(rows), "publications planifiées jusqu'au", rows[-1][0], "| visuels restants non planifiés :", len(seq) - vi)
for d, g in itertools.groupby(rows, key=lambda r: r[0]): print(d, [x[2].replace("mythe_vs_fait", "mvf") for x in g])
