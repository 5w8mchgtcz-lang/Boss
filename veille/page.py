#!/usr/bin/env python3
"""Construit la page « Veille Reels » du matin à partir de :
  out/<date>/reels.json            (veille.py)
  out/<date>/analyses/<code>/      (analyse.py : analyse.json, hook.jpg, plans.jpg)
  out/<date>/idees.json            (rédigé chaque matin : résumé, idées, lecture des vidéos)
Usage : python3 veille/page.py [--date AAAA-MM-JJ]  →  out/<date>/index.html
"""
import argparse
import base64
import datetime as dt
import io
import json
import os
from html import escape as e

from PIL import Image

ICI = os.path.dirname(os.path.abspath(__file__))
JOURS = "lundi mardi mercredi jeudi vendredi samedi dimanche".split()
MOIS = "janvier février mars avril mai juin juillet août septembre octobre novembre décembre".split()
COULEURS = {"impact": "#e4002b", "whoosh": "#2b6cff", "pop": "#f2a900", "ding": "#11a36a", "swish": "#9b51e0"}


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


def image(chemin, largeur=640):
    if not chemin or not os.path.exists(chemin):
        return ""
    im = Image.open(chemin).convert("RGB")
    if im.width > largeur:
        im = im.resize((largeur, int(largeur * im.height / im.width)))
    b = io.BytesIO()
    im.save(b, "JPEG", quality=72, optimize=True)
    return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def couleur(genre):
    return next((c for k, c in COULEURS.items() if genre.startswith(k)), "#7a7a7a")


def frise(a):
    """Frise du temps : coupes (traits) et bruitages sûrs (points), positionnés en % de la durée."""
    d = a["duree"] or 1
    marques = "".join(f'<i class="cut" style="left:{c / d * 100:.2f}%" title="coupe {c:.2f} s"></i>' for c in a["coupes"])
    for s in a["sons"]:
        if s.get("confiance") != "haute":
            continue
        marques += (f'<b class="sfx" style="left:{s["t"] / d * 100:.2f}%;background:{couleur(s["genre"])}" '
                    f'title="{s["t"]:.2f} s · {e(s["genre"])}"></b>')
    graduations = "".join(f'<span style="left:{t / d * 100:.2f}%">{t:.0f}s</span>' for t in range(0, int(d) + 1, 5 if d <= 40 else 10))
    legende = "".join(f'<span><b style="background:{c}"></b>{k}</span>' for k, c in COULEURS.items())
    return f'<div class="frise">{marques}</div><div class="grad">{graduations}</div><p class="leg"><span><i></i>coupe</span>{legende}</p>'


def bloc_analyse(r, a, lecture, dossier):
    rang = a["rythme"]
    sons = [s for s in a["sons"] if s.get("confiance") == "haute"]
    lignes_sons = "".join(
        f'<tr><td class="n">{s["t"]:.2f} s</td><td>{e(s["genre"])}</td><td>{"coupe" if s["sur_coupe"] else ""}'
        f'{" · mot « " + e(s["sur_mot"]) + " »" if s.get("sur_mot") else ""}</td></tr>' for s in sons)
    tranches = "".join(f'<li><b>{t["de"]:.1f}–{t["a"]:.1f} s</b> {e(t["camera"])}{" · " + e(", ".join(t["effets"])) if t["effets"] else ""}</li>'
                       for t in a["hook"].get("tranches", []))
    l = lecture or {}
    structure = "".join(f'<li><b>{e(m.get("moment", ""))}</b> {e(m.get("quoi", ""))}<em>{e(m.get("emotion", ""))}</em></li>'
                        for m in l.get("structure", []))
    refaire = "".join(f"<li>{e(x)}</li>" for x in l.get("a_refaire", []))
    hook_img = image(os.path.join(dossier, "hook.jpg"), 720)
    plans_img = image(os.path.join(dossier, "plans.jpg"), 900)
    return f'''
<article class="ana">
  <div class="ana-img">{f'<img src="{hook_img}" alt="Les 2 premières secondes, image toutes les 0,25 s">' if hook_img else ""}</div>
  <div class="ana-txt">
    <p class="meta"><a href="{e(r["url"])}">@{e(r["compte"])}</a> · {nb(r["likes"])} j'aime · {nb(r["vues"])} vues · {a["duree"]:.0f} s</p>
    <h3>« {e(l.get("hook_phrase") or a["hook_texte"][:160])} »</h3>
    <dl>
      <dt>Visuel d'ouverture</dt><dd>{e(l.get("hook_visuel", ""))}</dd>
      <dt>Visage et action</dt><dd>{e(l.get("expression", ""))}</dd>
      <dt>Caméra (mesurée)</dt><dd><ul class="tr">{tranches}</ul>{e(l.get("camera", ""))}</dd>
      <dt>Rythme</dt><dd>{"1 seul plan, aucune coupe" if rang["plans"] == 1 else f'{rang["plans"]} plans, un toutes les {rang["duree_moyenne_plan"]} s'.replace(".", ",")} · {f'{rang["mots_par_seconde"]} mots/s'.replace(".", ",") if rang["mots_par_seconde"] else "pas de voix"} · musique ≈ {a["tempo_bpm"] or "—"} bpm · {a["lufs"] if a["lufs"] is not None else "—"} LUFS</dd>
      <dt>Son</dt><dd>{e(l.get("sons", ""))}</dd>
    </dl>
  </div>
  <div class="ana-full">
    {frise(a)}
    {f'<h4>Le scénario, moment par moment</h4><ol class="story">{structure}</ol>' if structure else ""}
    {f'<h4>À refaire dans ta vidéo</h4><ul class="todo">{refaire}</ul>' if refaire else ""}
    <details><summary>Accents sonores repérés ({len(sons)}) et l'histoire image par image</summary>
      <table><thead><tr><th>Temps</th><th>Son probable</th><th>Calé sur</th></tr></thead><tbody>{lignes_sons}</tbody></table>
      <p class="petit">Reconnaissance d'après la forme du signal ; {len(a["sons"]) - len(sons)} attaques incertaines pendant la voix ne sont pas listées.</p>
      {f'<img src="{plans_img}" alt="Une image par plan">' if plans_img else ""}
    </details>
  </div>
</article>'''


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    a = ap.parse_args()
    out = os.path.join(ICI, "out", a.date)
    R = json.load(open(os.path.join(out, "reels.json")))
    chemin_idees = os.path.join(out, "idees.json")
    I = json.load(open(chemin_idees)) if os.path.exists(chemin_idees) else {}
    j = dt.date.fromisoformat(a.date)
    jour = f"{JOURS[j.weekday()]} {j.day} {MOIS[j.month - 1]} {j.year}"
    reels = R["reels"]
    par_code = {r["code"]: r for r in reels}

    idees = "".join(f'''
<article class="idee">
  <p class="fmt">{e(i.get("format", ""))}</p>
  <h3>« {e(i.get("hook", ""))} »</h3>
  <p class="titre">{e(i.get("titre", ""))}</p>
  <ol>{"".join(f"<li>{e(x)}</li>" for x in i.get("deroule", []))}</ol>
  {f'<p class="mont"><b>Montage</b> {e(i["montage"])}</p>' if i.get("montage") else ""}
  <p class="pq">{e(i.get("pourquoi", ""))}{f' · inspiré de <a href="{e(par_code[i["inspire_par"]]["url"])}">@{e(par_code[i["inspire_par"]]["compte"])}</a>' if i.get("inspire_par") in par_code else ""}</p>
</article>''' for i in I.get("idees", []))

    analyses = ""
    for code in R.get("videos", {}):
        d = os.path.join(out, "analyses", code)
        if code in par_code and os.path.exists(os.path.join(d, "analyse.json")):
            analyses += bloc_analyse(par_code[code], json.load(open(os.path.join(d, "analyse.json"))),
                                     I.get("analyses", {}).get(code), d)

    lignes = "".join(f'''
<li><span class="big">{nb(r["likes"])}</span>
  <div><p class="who"><a href="{e(r["url"])}">@{e(r["compte"])}</a><span>{e(r["langue"])}</span><span>{nb(r["likes_par_heure"])} j'aime/h</span><span>{nb(r["vues"])} vues</span><span>{f"{r['duree']:.0f} s" if r["duree"] else ""}</span><span>il y a {r["heures"] / 24:.1f} j</span></p>
  <p class="cap">{e(r["legende"][:220])}</p></div></li>''' for r in reels[:40])

    comptes = "".join(f'<li><a href="https://www.instagram.com/{e(c["compte"])}/">@{e(c["compte"])}</a> <span>{c.get("hits", 0)} Reel{"s" if c.get("hits", 0) > 1 else ""} viral{"aux" if c.get("hits", 0) > 1 else ""} · record {nb(c.get("record"))}</span></li>'
                      for c in R.get("comptes", [])[:20])
    tendances = "".join(f"<li>{e(t)}</li>" for t in I.get("tendances", []))
    record = max((r["likes_par_heure"] or 0 for r in reels), default=0)

    html = f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Veille Reels du matin</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Archivo:wdth,wght@62..125,400..900&display=swap" rel="stylesheet">
<style>
/* VOICE: un tableau des départs du matin : net, rapide, chiffres d'abord.
   IDEA: l'affichage d'une gare suisse : chaque Reel est un départ, son nombre de j'aime en très gros.
   PICTURE: les 2 premières secondes des vidéos décortiquées, image par image, et la frise des coupes et bruitages.
   COLOUR and TYPE: blanc, noir, rouge signal #e4002b, un gris ; Archivo large et grasse.
   LAYOUT: bord gauche strict, chiffres suspendus dans une colonne gauche, filets épais en haut des sections. */
:root{{color-scheme:light dark;--bg:light-dark(#fff,#0e0e0e);--ink:light-dark(#0b0b0b,#f2f2f2);--mut:light-dark(#5f5f5f,#a3a3a3);--line:light-dark(#0b0b0b,#f2f2f2);--soft:light-dark(#f1f1f1,#1b1b1b);--red:#e4002b}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Archivo,system-ui,sans-serif;overflow-x:clip}}
a{{color:inherit;text-decoration-color:var(--red);text-underline-offset:3px}}
.band{{padding:clamp(28px,4vw,64px) max(5vw,16px);max-width:1240px;margin:0 auto}}
h1,h2,h3{{font-stretch:112%;font-weight:800;line-height:1.05;text-wrap:balance;margin:0}}
h1{{font-size:clamp(32px,5vw,52px);max-width:22ch}}
h2{{font-size:clamp(24px,3vw,32px);border-top:6px solid var(--line);padding-top:14px;margin-bottom:22px}}
h3{{font-size:clamp(20px,2.2vw,24px)}}
h4{{font-size:16px;margin:22px 0 8px}}
.date{{font-weight:700;color:var(--red);margin:0 0 10px}}
.kpi{{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:18px;margin-top:28px;border-top:6px solid var(--line);padding-top:16px}}
.kpi b{{display:block;font-size:clamp(34px,5vw,52px);font-stretch:112%;font-weight:800;line-height:1}}
.kpi span{{color:var(--mut);font-size:14px}}
.tend{{margin:18px 0 0;padding-left:1.1em;max-width:70ch}}
.idees{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,340px),1fr));gap:28px}}
.idee{{border-top:2px solid var(--line);padding-top:14px}}
.idee h3{{margin:6px 0 8px}}.fmt{{margin:0;color:var(--red);font-weight:700;font-size:14px}}
.titre{{margin:0 0 8px;font-weight:600}}.idee ol{{padding-left:1.2em;margin:8px 0}}.idee li{{margin:4px 0}}
.mont,.pq{{font-size:15px;color:var(--mut);margin:8px 0 0}}.mont b{{color:var(--ink)}}
.ana{{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,7fr);gap:28px;border-top:2px solid var(--line);padding:18px 0 34px}}
.ana-img img{{width:100%;display:block;background:#000}}
.ana-full{{grid-column:1/-1}}
.meta{{margin:0 0 8px;color:var(--mut);font-size:14px}}
dl{{margin:16px 0 0;display:grid;grid-template-columns:9.5em minmax(0,1fr);gap:8px 16px}}
dt{{font-weight:700}}dd{{margin:0}}.tr{{margin:0 0 4px;padding-left:1em}}
.frise{{position:relative;height:34px;background:var(--soft);margin-top:6px}}
.frise .cut{{position:absolute;top:0;bottom:0;width:2px;background:var(--ink)}}
.frise .sfx{{position:absolute;top:9px;width:14px;height:14px;border-radius:50%;margin-left:-7px}}
.grad{{position:relative;height:18px;font-size:13px;color:var(--mut)}}.grad span{{position:absolute;transform:translateX(-50%)}}.grad span:first-child{{transform:none}}
.leg{{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--mut);margin:6px 0 0}}
.leg b,.leg i{{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:5px}}.leg i{{width:2px;height:12px;border-radius:0;background:var(--ink)}}
.story{{padding-left:1.2em}}.story li{{margin:6px 0}}.story em{{display:block;color:var(--red);font-style:normal;font-size:14px}}
.todo li{{margin:4px 0}}
details{{margin-top:16px}}summary{{cursor:pointer;font-weight:700;min-height:44px;display:flex;align-items:center}}
details img{{width:100%;margin-top:12px}}
table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{text-align:left;padding:6px 8px;border-bottom:1px solid var(--soft)}}td.n{{text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.petit{{font-size:13px;color:var(--mut)}}
.dep{{list-style:none;margin:0;padding:0}}
.dep li{{display:grid;grid-template-columns:4.2em minmax(0,1fr);gap:18px;border-top:1px solid var(--soft);padding:14px 0}}
.big{{font-size:clamp(26px,3.4vw,38px);font-stretch:112%;font-weight:800;line-height:1;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}}
.who{{margin:0;display:flex;flex-wrap:wrap;gap:4px 14px;font-weight:700}}.who span{{font-weight:400;color:var(--mut);font-size:14px;white-space:nowrap}}
.cap{{margin:4px 0 0;color:var(--mut);font-size:15px;overflow-wrap:anywhere}}
.comptes{{columns:2 260px;padding-left:0;list-style:none}}.comptes li{{break-inside:avoid;padding:4px 0}}.comptes span{{color:var(--mut);font-size:14px}}
footer{{color:var(--mut);font-size:14px}}
@media(max-width:720px){{.ana{{grid-template-columns:1fr}}dl{{grid-template-columns:1fr}}dt{{margin-top:6px}}.dep li{{grid-template-columns:3.6em minmax(0,1fr);gap:12px}}}}
</style></head><body>
<header class="band">
  <p class="date">Veille Reels · {jour}</p>
  <h1>{e(I.get("resume") or f"{len(reels)} Reels ont dépassé {R['seuil_likes']:,} j'aime cette semaine dans ta niche".replace(",", " "))}</h1>
  {f'<ul class="tend">{tendances}</ul>' if tendances else ""}
  <div class="kpi">
    <div><b>{len(reels)}</b><span>nouveaux Reels au-dessus de {nb(R["seuil_likes"])} j'aime</span></div>
    <div><b>{nb(record)}</b><span>j'aime par heure pour le plus rapide</span></div>
    <div><b>{len(R.get("comptes", []))}</b><span>comptes viraux repérés et suivis</span></div>
    <div><b>{len(R.get("videos", {}))}</b><span>vidéos décortiquées ce matin</span></div>
  </div>
</header>
{f'<section class="band"><h2>Tes idées de Reels pour aujourd’hui</h2><div class="idees">{idees}</div></section>' if idees else ""}
{f'<section class="band"><h2>Décortiqué : ce qui fait exploser ces Reels</h2>{analyses}</section>' if analyses else ""}
<section class="band"><h2>Tous les Reels qui explosent</h2>
  {f'<ul class="dep">{lignes}</ul>' if lignes else '<p>Aucun nouveau Reel au-dessus du seuil aujourd’hui.</p>'}
</section>
{f'<section class="band"><h2>Comptes à surveiller</h2><ul class="comptes">{comptes}</ul></section>' if comptes else ""}
<footer class="band">Reels publiés depuis moins de {R["fenetre_jours"]} jours, repérés sur {len(R["hashtags"])} hashtags et les comptes suivis, classés par j'aime par heure. Chaque Reel n'apparaît qu'une fois. Collecte : {R["collectes"]} Reels lus pour {R["cout_usd"]:.2f} $. Mise à jour chaque matin à 8 h.</footer>
</body></html>'''
    open(os.path.join(out, "index.html"), "w").write(html)
    print(os.path.join(out, "index.html"), f"{len(html) / 1024:.0f} Ko")


if __name__ == "__main__":
    main()
