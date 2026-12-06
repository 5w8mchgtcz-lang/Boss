#!/usr/bin/env python3
"""Page « Veille Reels du matin » : une fiche simple par Reel viral, prête à refaire.

Chaque fiche : sujet, hook, scénario (étapes dans l'ordre), appel à l'action.
Entrées :
  out/<date>/reels.json     (veille.py)
  out/<date>/videos/*.mp4   (pour la vignette)
  out/<date>/fiches.json    (rédigé chaque matin : {"<code>": {"sujet", "hook", "scenario": [...], "cta"}})
Usage : python3 veille/page.py [--date AAAA-MM-JJ]  →  out/<date>/index.html
"""
import argparse
import base64
import datetime as dt
import io
import json
import os
from html import escape as e

import cv2
from PIL import Image

from veille import categorie

ICI = os.path.dirname(os.path.abspath(__file__))
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()


def nb(n):
    if n is None:
        return "—"
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f} M".replace(".", ",")
    if n >= 10_000:
        return f"{n / 1000:.0f} k"
    if n >= 1000:
        return f"{n / 1000:.1f} k".replace(".", ",")
    return str(n)


def vignette(video, t=0.4, largeur=270):
    """Première image de la vidéo, ce que le spectateur voit en arrivant."""
    if not os.path.exists(video):
        return ""
    cap = cv2.VideoCapture(video)
    cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
    ok, f = cap.read()
    cap.release()
    if not ok:
        return ""
    im = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    im = im.resize((largeur, int(largeur * im.height / im.width)))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=75, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def fiche(r, f, img):
    etapes = "".join(f"<li>{e(x)}</li>" for x in f.get("scenario", []))
    return f'''
<article class="fiche">
  <a class="vig" href="{e(r["url"])}">{f'<img src="{img}" alt="Début de la vidéo de @{e(r["compte"])}">' if img else ""}</a>
  <div class="corps">
    <p class="meta"><b class="cat">{e(r.get("categorie") or "")}</b> · <a href="{e(r["url"])}">@{e(r["compte"])}</a> · {nb(r["likes"])} j'aime · {nb(r["vues"])} vues{f" · {r['duree']:.0f} s" if r["duree"] else ""}</p>
    <p class="lab">Sujet</p><p class="sujet">{e(f.get("sujet", ""))}</p>
    <p class="lab">Hook</p><h3>{e(f.get("hook", ""))}</h3>
    <p class="lab">Scénario</p><ol>{etapes}</ol>
    <p class="lab">Appel à l'action</p><p class="cta">{e(f.get("cta", ""))}</p>
  </div>
</article>'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()
    out = os.path.join(ICI, "out", a.date)
    R = json.load(open(os.path.join(out, "reels.json")))
    cf = os.path.join(out, "fiches.json")
    F = json.load(open(cf)) if os.path.exists(cf) else {}
    j = dt.date.fromisoformat(a.date)
    jour = f"{JOURS[j.weekday()]} {j.day} {MOIS[j.month - 1]}"
    reels = R["reels"]
    for r in reels:  # anciens fichiers sans catégorie
        if "categorie" not in r:
            r["categorie"] = categorie({"caption": r["legende"], "hashtags": r["hashtags"]})
    cfg = json.load(open(os.path.join(ICI, "config.json")))
    R["seuil_likes"] = cfg["min_likes"]
    seuil = lambda r: (r["likes"] or 0) >= cfg["min_likes"] if r["likes"] is not None else (r["vues"] or 0) >= cfg["min_vues_si_likes_caches"]
    reels = [r for r in reels if r["categorie"] and seuil(r) and r["code"] not in F.get("_ecartes", [])]

    F = {k: v for k, v in F.items() if not k.startswith("_")}
    fiches = "".join(fiche(r, F[r["code"]], vignette(os.path.join(out, "videos", r["code"] + ".mp4")))
                     for r in reels if r["code"] in F)
    autres = [r for r in reels if r["code"] not in F]
    lignes = "".join(f'<li><a href="{e(r["url"])}">@{e(r["compte"])}</a> · {nb(r["likes"])} j\'aime · {e(r["legende"][:110])}</li>'
                     for r in autres)

    html = f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Veille Reels du matin</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&display=swap" rel="stylesheet">
<style>
/* VOICE: une fiche de tournage : directe, rien en trop.
   IDEA: le bloc-notes du réalisateur : sujet, hook, scénario, appel à l'action, dans cet ordre.
   PICTURE: la première image de chaque Reel, ce que le spectateur voit en arrivant.
   COLOUR and TYPE: blanc, noir, rouge signal #e4002b ; Archivo large et grasse.
   LAYOUT: une fiche par Reel, vignette à gauche, texte à droite, filet épais entre les fiches. */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0e0e0e);--ink:light-dark(#0b0b0b,#f2f2f2);--mut:light-dark(#5f5f5f,#a3a3a3);--soft:light-dark(#ececec,#222);--red:#e4002b}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}}
a{{color:inherit;text-decoration-color:var(--red);text-underline-offset:3px}}
.band{{padding:clamp(24px,4vw,56px) max(5vw,16px);max-width:1040px;margin:0 auto}}
h1,h3{{font-stretch:112%;font-weight:800;line-height:1.08;text-wrap:balance;margin:0}}
h1{{font-size:clamp(30px,4.6vw,48px)}}
.date{{font-weight:700;color:var(--red);margin:0 0 8px}}
.intro{{color:var(--mut);margin:12px 0 0}}
.fiche{{display:grid;grid-template-columns:200px minmax(0,1fr);gap:28px;border-top:6px solid var(--ink);padding:22px 0 34px}}
.vig img{{width:100%;display:block;border-radius:6px;background:#000}}
.meta{{margin:0 0 6px;color:var(--mut);font-size:15px}}
.lab{{margin:16px 0 2px;font-size:13px;font-weight:800;color:var(--red)}}
.cat{{color:var(--red)}}.sujet{{margin:0;font-weight:600}}
h3{{font-size:clamp(22px,2.8vw,30px)}}
ol{{margin:4px 0 0;padding-left:1.3em}}li{{margin:5px 0}}
.cta{{margin:0;font-weight:700}}
.autres{{color:var(--mut);font-size:15px;padding-left:1.1em}}
footer{{color:var(--mut);font-size:14px}}
@media(max-width:620px){{.fiche{{grid-template-columns:1fr;gap:12px}}.vig img{{width:120px}}}}
</style></head><body>
<header class="band">
  <p class="date">Veille Reels · {jour}</p>
  <h1>{sum(r["code"] in F for r in reels)} Reel{"s" if sum(r["code"] in F for r in reels) > 1 else ""} viral{"aux" if sum(r["code"] in F for r in reels) > 1 else ""} à refaire aujourd'hui</h1>
  <p class="intro">Tutos sur Claude et les outils d'IA, conseils de motivation : de vraies personnes, aucune vidéo générée par IA. Publiés depuis moins de {R["fenetre_jours"]} jours, plus de {nb(R["seuil_likes"])} j'aime. Pour chacun : le sujet, le hook, le scénario et l'appel à l'action.</p>
</header>
<main class="band">{fiches or "<p>Aucun Reel décortiqué aujourd'hui.</p>"}</main>
{f'<section class="band"><p class="lab">Aussi viraux, vidéo non récupérée</p><ul class="autres">{lignes}</ul></section>' if lignes else ""}
<footer class="band">{R["collectes"]} Reels lus sur {len(R["hashtags"])} hashtags et les comptes suivis · coût {R["cout_usd"]:.2f} $ · mise à jour chaque matin avant 8 h.</footer>
</body></html>'''
    open(os.path.join(out, "index.html"), "w").write(html)
    print(os.path.join(out, "index.html"), f"{len(html) / 1024:.0f} Ko")


if __name__ == "__main__":
    main()
