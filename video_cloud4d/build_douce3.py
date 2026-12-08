"""Version « Nuage 3 » : AUCUN visuel statique de pub (plus de il/*), uniquement des footages. Hook = footage.
usage: python3 -I build_douce3.py <timing_in.json> <timing_out.json>"""
import sys, json
T = json.load(open(sys.argv[1])); total = T["total"]
# (début, fin, clip, début dans le clip, zoom début, zoom fin)  — calé sur la voix ralentie
PLAN = [(0.0, 2.0, "fem/dos", .6, 1.0, 1.06),               # HOOK « Toi après dix heures debout »
        (2.0, 3.4, "fem/pensive", .3, 1.0, 1.05),           # « et moi »
        (3.4, 4.9, "mu/S6_marche_travail", .3, 1.0, 1.06),   # « nos journées debout »
        (4.9, 6.7, "ugc/U2_carton", 1.0, 1.0, 1.05),         # « un bout de carton »
        (6.7, 8.9, "mu/G2_talon", .0, 1.0, 1.05),            # « zéro amorti au talon »
        (8.9, 10.4, "mu/G1_plie", .5, 1.0, 1.05),            # « zéro soutien de la voûte »
        (10.4, 12.3, "ugc/U3_massage", 1.0, 1.0, 1.06),      # « les pieds en feu le soir »
        (12.3, 13.9, "v3/V2_produit", .3, 1.0, 1.05),        # « j'en ai testé plein »
        (13.9, 16.1, "fem/nuages", .5, 1.0, 1.08),           # « marcher sur un nuage »
        (16.1, 17.6, "ugc/U4_mousse", .0, 1.0, 1.05),        # « mousse à mémoire de forme »
        (17.6, 19.3, "mu/G4_maille", .0, 1.0, 1.05),         # « des alvéoles qui amortissent »
        (19.3, 20.0, "hf/s_hook", .5, 1.0, 1.04),            # « chaque pas »
        (20.0, 22.0, "fem/pensive", 2.3, 1.0, 1.06),         # « le dessus respire » (femme face à la mer)
        (22.0, 23.4, "mu/S2_massage", 1.0, 1.0, 1.05),       # « fini le pied qui chauffe »
        (23.4, 25.0, "mu/S4_ciseaux", .5, 1.0, 1.05),        # « tu les découpes à ta pointure »
        (25.0, 26.4, "ugc/U5_pied", .5, 1.0, 1.05),          # « du 35 au 46 »
        (26.4, 28.0, "ugc/U6_basket", 1.0, 1.0, 1.05),       # « je les glisse dans mes baskets »
        (28.0, 30.3, "fem/marche", .4, 1.02, 1.08),          # « je marche toute la journée sans y penser »
        (30.3, 32.2, "mu/S5_marche_ville", .3, 1.0, 1.05),   # « j'en ai repris trois paires »
        (32.2, 34.0, "ugc/U7_marche", 1.0, 1.0, 1.05),       # « 10 euros 97 la paire »
        (34.0, total, "fem/terrasse", .3, 1.0, 1.05)]        # fin calme sous le bandeau
T["shots"] = [dict(t0=a, t1=b, clip=c, cin=cin, z0=z0, z1=z1, spd=1.0, fit=0) for a, b, c, cin, z0, z1 in PLAN]
T["cuts"] = [s["t0"] for s in T["shots"][1:]]
json.dump(T, open(sys.argv[2], "w"), ensure_ascii=False); print(len(T["shots"]), "plans")
