#!/usr/bin/env python3
"""Assemblage 60 s d'Allô Doudou : les 20 premières secondes validées + la suite (22 -> 60 s).
Chaque changement d'image tombe sur un coup de musique / creux sonore mesuré dans l'audio d'origine ; dans les scènes avec danse,
le personnage est d'abord NORMAL puis danse d'un coup au coup de musique ; notes ♪ ♫ seulement pendant la danse.
usage: python final_assemble60.py --scene0 s0/scene0_hook.mp4 --rest rest3 --rest60 rest60 --source video_source.mp4 --out final60
"""
import argparse, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_assemble as FA
import muapi_doudou as MU
import hud
from final_assemble import sh, FPS

# --- chronologie (images à 30 fps) : coupes de l'original / coups de musique mesurés
CUT = {"hook": 0, "cab": 114, "bus": 159, "gardien": 218, "livreur": 296, "maire": 370, "mamie": 447, "chien": 499, "place": 553,
       "enceinte": 667, "panneau": 727, "candidat": 838, "bernard": 999, "entretien": 1143, "sueur": 1211, "permis": 1278, "mariage": 1380,
       "dj": 1510, "plan": 1546, "matin": 1657, "soir": 1722, "fin": 1800}
BURST = {"place": 591, "candidat": 922, "bernard": 1095, "entretien": 1183, "permis": 1314, "mariage": 1428}   # 1re image de danse (après le coup)
SS = {"place": 0.45, "candidat": 0.3, "bernard": 0.3, "entretien": 0.2, "permis": 0.3, "mariage": 0.3}        # fenêtre utile dans le plan de danse
ZOOM = {"enceinte": 0.10, "panneau": 0.06, "sueur": 0.08, "dj": 0.10, "plan": 0.05, "matin": 0.06, "soir": 0.06}
CAPS60 = [c for c in MU.CAPS if c[0] < 19.7] + [
    (19.70, 20.43, "QUE PERSONNE"), (20.43, 20.93, "N'A JAMAIS"), (20.93, 21.80, "RÉUSSI."),
    (21.80, 22.03, "SUR LA"), (22.03, 22.43, "GRANDE"), (22.43, 22.73, "PLACE,"), (22.73, 22.90, "IL Y A"), (22.90, 23.60, "L'ENCEINTE"), (23.60, 24.22, "GÉANTE."),
    (24.27, 24.53, "TIENS"), (24.53, 24.93, "TRENTE"), (24.93, 25.30, "SECONDES"), (25.30, 26.20, "SANS DANSER"), (26.20, 26.47, "ET TU"),
    (26.47, 26.90, "GAGNES"), (26.90, 27.30, "UN MILLION"), (27.30, 27.93, "D'EUROS."),
    (27.97, 28.27, "CHAQUE"), (28.27, 28.87, "JOUR, DES"), (28.87, 29.07, "GENS"), (29.07, 29.77, "ESSAIENT."),
    (29.77, 30.07, "CHAQUE"), (30.07, 30.77, "JOUR, ILS"), (30.77, 31.57, "CRAQUENT"), (31.57, 31.83, "À LA"), (31.83, 32.23, "DEUXIÈME"), (32.23, 33.30, "SECONDE."),
    (33.40, 33.93, "MOI,"), (33.93, 34.88, "C'EST BERNARD."), (34.88, 35.60, "COMPTABLE."), (35.60, 36.00, "ET TOUTE"), (36.00, 36.53, "MA VIE,"),
    (36.53, 36.70, "J'AI"), (36.70, 37.05, "DANSÉ"), (37.05, 37.60, "AU PIRE"), (37.60, 38.10, "MOMENT."),
    (38.20, 38.48, "À MON"), (38.48, 38.80, "ENTRETIEN"), (38.80, 40.30, "D'EMBAUCHE."),
    (40.60, 41.00, "EUH"), (41.00, 41.70, "ON VOUS"), (41.70, 42.55, "RAPPELLERA."),
    (42.67, 42.97, "À MON"), (42.97, 43.17, "PERMIS"), (43.17, 44.13, "DE CONDUIRE."), (45.00, 46.00, "RECALÉ."),
    (46.10, 46.43, "À MON"), (46.43, 46.83, "PROPRE"), (46.83, 47.90, "MARIAGE."),
    (48.90, 49.75, "BON,"), (49.75, 50.55, "JE PARS"), (50.55, 51.53, "AVEC LE DJ."),
    (51.67, 52.23, "ALORS"), (52.23, 52.40, "J'AI"), (52.40, 53.27, "FAIT UN PLAN."), (53.27, 53.57, "TRENTE"), (53.57, 54.30, "JOURS."),
    (54.30, 54.60, "ZÉRO"), (54.60, 55.20, "DANSE."),
    (55.40, 55.80, "CHAQUE"), (55.80, 56.25, "MATIN,"), (56.25, 56.65, "ALLÔ DOUDOU"), (56.65, 57.00, "DANS LE"), (57.00, 57.70, "CASQUE."),
    (57.70, 57.85, "CHAQUE"), (57.85, 58.55, "SOIR,"), (58.55, 58.95, "LIGOTÉ"), (58.95, 59.70, "CHAISE."), (59.75, 60.00, "JOUR 1"),
]


def frames(a, b): return CUT[b] - CUT[a]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--scene0", required=True); ap.add_argument("--rest", required=True); ap.add_argument("--rest60", required=True)
    ap.add_argument("--source", required=True); ap.add_argument("--out", default="final60"); ap.add_argument("--ss", default="")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); p = lambda n: os.path.join(a.out, n)
    for kv in filter(None, a.ss.split(",")): k, v = kv.split(":"); SS[k] = float(v)
    base = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1"
    enc = ["-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p"]
    segs = []

    def still(img, n, tag, z):
        d = n / FPS; zz = f"scale=w='trunc(1080*(1+{z}*t/{d:.3f})/2)*2':h='trunc(1920*(1+{z}*t/{d:.3f})/2)*2':eval=frame,crop=1080:1920,setsar=1"
        out = p(f"s_{tag}.mp4"); sh("ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30", "-i", img, "-vf", f"{base},{zz}", "-frames:v", str(n), *enc, out); segs.append(out)

    def clip(path, ss, n, tag):
        out = p(f"s_{tag}.mp4"); sh("ffmpeg", "-v", "error", "-y", "-ss", str(ss), "-i", path, "-an", "-vf", f"fps=30,{base}", "-frames:v", str(n), *enc, out); segs.append(out)

    # ---- 0 -> 18,43 s : les 20 premières secondes validées (décors variés, coupes sur les whoosh)
    seg0 = p("s_hook.mp4"); sh("ffmpeg", "-v", "error", "-y", "-i", a.scene0, "-an", "-vf", f"fps=30,{base}", "-frames:v", str(CUT["cab"]), *enc, seg0); segs.append(seg0)
    still(os.path.join(a.rest, "normal_1b_cabine.jpg"), frames("cab", "bus"), "cab", 0.05)
    names = {"bus": 1, "gardien": 2, "livreur": 3, "maire": 4, "mamie": 5, "chien": 6, "place": 7}
    order = ["bus", "gardien", "livreur", "maire", "mamie", "chien", "place"]
    for i, nm in enumerate(order):
        n = names[nm]; nxt = {"place": "enceinte"}.get(nm, order[i + 1] if i + 1 < len(order) else "enceinte")
        start, end = CUT[nm], CUT[nxt]; burst = FA.BURST_F[n]
        still(os.path.join(a.rest, f"normal_{n}_{nm}.jpg"), burst - start, f"{nm}_pre", 0.05)
        cf = FA.CLIPFILE.get(n, f"clip_{n}_{nm}.mp4")
        clip(os.path.join(a.rest, cf), FA.START[n] if nm != "place" else SS["place"], end - burst, f"{nm}_dance")
    # ---- 22,24 -> 60 s : la suite
    still(os.path.join(a.rest60, "normal_enceinte.jpg"), frames("enceinte", "panneau"), "enceinte", ZOOM["enceinte"])
    still(os.path.join(a.rest60, "normal_panneau.jpg"), frames("panneau", "candidat"), "panneau", ZOOM["panneau"])
    plan = [("candidat", "bernard"), ("bernard", "entretien"), ("entretien", "sueur"), ("permis", "mariage"), ("mariage", "dj")]
    for nm, nxt in plan:
        still(os.path.join(a.rest60, f"normal_{nm}.jpg"), BURST[nm] - CUT[nm], f"{nm}_pre", 0.05)
        clip(os.path.join(a.rest60, f"clip_{nm}.mp4"), SS[nm], CUT[nxt] - BURST[nm], f"{nm}_dance")
        if nm == "entretien": still(os.path.join(a.rest60, "normal_sueur.jpg"), frames("sueur", "permis"), "sueur", ZOOM["sueur"])
    still(os.path.join(a.rest60, "normal_dj.jpg"), frames("dj", "plan"), "dj", ZOOM["dj"])
    still(os.path.join(a.rest60, "normal_plan.jpg"), frames("plan", "matin"), "plan", ZOOM["plan"])
    still(os.path.join(a.rest60, "normal_matin.jpg"), frames("matin", "soir"), "matin", ZOOM["matin"])
    still(os.path.join(a.rest60, "normal_soir.jpg"), frames("soir", "fin"), "soir", ZOOM["soir"])
    open(p("list.txt"), "w").write("".join(f"file '{os.path.basename(s)}'\n" for s in segs))
    sh("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", p("list.txt"), "-c", "copy", p("base.mp4"))
    # notes de musique : uniquement pendant les danses
    iv = [(FA.BURST_F[0] / FPS, CUT["cab"] / FPS)]
    for nm in ["bus", "gardien", "livreur", "maire", "mamie", "chien"]:
        n = names[nm]; nxt = order[order.index(nm) + 1]; iv.append((FA.BURST_F[n] / FPS, CUT[nxt] / FPS))
    iv += [(BURST["place"] / FPS, CUT["enceinte"] / FPS), (BURST["candidat"] / FPS, CUT["bernard"] / FPS), (BURST["bernard"] / FPS, CUT["entretien"] / FPS),
           (BURST["entretien"] / FPS, CUT["sueur"] / FPS), (BURST["permis"] / FPS, CUT["mariage"] / FPS), (BURST["mariage"] / FPS, CUT["plan"] / FPS),
           (CUT["matin"] / FPS, CUT["soir"] / FPS)]
    if os.path.exists(p("notes60.mov")): os.remove(p("notes60.mov"))
    FA.notes_overlay(p("notes60.mov"), iv, 60)
    if not os.path.exists(p("hud.mov")): hud.render(p("hud.mov"), 60.0)
    MU.CAPS[:] = CAPS60; MU.write_ass(p("subs.ass"))
    fd = f":fontsdir={MU.FONTSDIR}" if MU.FONTSDIR and os.path.isdir(MU.FONTSDIR) else ""
    sh("ffmpeg", "-v", "error", "-y", "-i", "base.mp4", "-i", "notes60.mov", "-i", "hud.mov", "-ss", "0", "-t", "60", "-i", os.path.abspath(a.source),
       "-filter_complex", f"[0:v][1:v]overlay=shortest=1[a];[a][2:v]overlay=shortest=1[b];[b]ass=subs.ass{fd}[o]", "-map", "[o]", "-map", "3:a",
       "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-t", "60", "-movflags", "+faststart", "doudou_60s.mp4", cwd=a.out)
    print("Terminé :", p("doudou_60s.mp4"))


if __name__ == "__main__":
    main()
