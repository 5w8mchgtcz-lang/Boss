#!/usr/bin/env python3
"""2e vidéo : place les répliques de Claude (toutes passées par voix_uniforme.py) sur la voix studio de Lucas, plan par plan,
et cale leurs mots pour les sous-titres (la reconnaissance vocale comprend mal la voix robot : on répartit ses mots
sur la durée réelle de chaque réplique, au prorata des lettres).
  python voix_paris.py mix  DOSSIER_NEW DOSSIER_VOIX          -> aC.wav aA.wav aD.wav
  python voix_paris.py mots DOSSIER_VOIX words.json sortie.json"""
import json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from montage2 import to_montage

VOIX = [("L1", "C", 13.70, "Bonjour Nosleepin, je t'écoute."),
        ("L2", "C", 20.95, "Les semelles Cloud 4D ! 62 % de marge."),
        ("L3", "A", 2.75, "Je construis ta boutique."),
        ("L4", "A", 11.00, "Voilà ton site. Regarde."),
        ("L5", "A", 25.45, "Tes trois pubs sont prêtes."),
        ("L6", "D", 12.12, "C'est envoyé, Nosleepin.")]


def dur(p): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout)


def mix(new, voix):
    here = os.path.dirname(os.path.abspath(__file__))
    for plan in "CAD":
        items = [f"{voix}/{n}.wav:{t}" for n, p, t, _ in VOIX if p == plan]
        subprocess.run([sys.executable, f"{here}/mix_voix.py", f"{new}/{plan}_studio.wav", f"{new}/a{plan}.wav"] + items, check=True)


def mots(voix, src, out):
    ws = json.load(open(src))
    for n, p, t, text in VOIX:
        a = to_montage(p, t); b = a + dur(f"{voix}/{n}.wav")
        ws = [w for w in ws if not (a - 0.05 <= w[0] < b - 0.05)]                      # ce que whisper a cru entendre pendant qu'elle parle
        toks = text.replace(" %", " %").replace(" !", " !").split(" ")
        L = [max(1, len(re.sub(r"\W", "", w))) + 1.5 for w in toks]; tot = sum(L); c = a + 0.04; span = (b - 0.08) - c
        for w, l in zip(toks, L):
            d = span * l / tot; ws.append([round(c, 3), round(c + d * 0.92, 3), w.replace(" ", " ")]); c += d
        print(f"{n}  {a:6.2f} - {b:6.2f}  {text}")
    ws.sort(key=lambda w: w[0]); json.dump(ws, open(out, "w"), ensure_ascii=False)


if __name__ == "__main__":
    if sys.argv[1] == "mix": mix(sys.argv[2], sys.argv[3])
    else: mots(sys.argv[2], sys.argv[3], sys.argv[4])
