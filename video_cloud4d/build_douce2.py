"""Version « Douce 2 » : insère des footages féminins/nuage calés sur les mots (3 à 5 s de source, plans de ~2 s).
usage: python3 -I build_douce2.py <timing_in.json> <timing_out.json>"""
import sys, json
T = json.load(open(sys.argv[1]))
# (début, fin, clip, début dans le clip, zoom début, zoom fin) — calés sur la voix ralentie
INS = [(3.0, 4.7, "fem/dos", .4, 1.0, 1.07),         # « nos journées debout »
       (10.5, 12.3, "fem/pensive", .0, 1.0, 1.06),   # « les pieds en feu le soir »
       (13.7, 16.1, "fem/nuages", .5, 1.0, 1.08),    # « marcher sur un nuage »
       (20.0, 22.0, "fem/pensive", 2.3, 1.0, 1.06),  # « le dessus respire » (femme à la fenêtre, mer)
       (28.0, 30.3, "fem/marche", .4, 1.02, 1.08),   # « je marche toute la journée sans y penser »
       (35.0, 38.5, "fem/terrasse", .3, 1.0, 1.05)]  # fin calme sous le bandeau
shots = T["shots"]
for a, b, clip, cin, z0, z1 in INS:
    out = []
    for s in shots:
        if s["t1"] <= a or s["t0"] >= b: out.append(s); continue
        if s["t0"] < a - .05: l = dict(s); l["t1"] = a; out.append(l)
        if s["t1"] > b + .05: r = dict(s); r["cin"] = s["cin"] + (b - s["t0"]) * s.get("spd", 1); r["t0"] = b; out.append(r)
    out.append(dict(t0=a, t1=b, clip=clip, cin=cin, z0=z0, z1=z1, spd=1.0, fit=0))
    shots = sorted(out, key=lambda s: s["t0"])
shots[-1]["t1"] = T["total"]
T["shots"] = shots; T["cuts"] = [s["t0"] for s in shots[1:]]
json.dump(T, open(sys.argv[2], "w"), ensure_ascii=False)
print(len(shots), "plans")
