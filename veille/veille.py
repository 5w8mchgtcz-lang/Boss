#!/usr/bin/env python3
"""Veille quotidienne des Reels Instagram qui explosent (niche business en ligne, éducation, lifestyle, motivation).

Étapes :
  1. Reels récents des hashtags de config.json (Apify « instagram-hashtag-scraper »).
  2. Derniers Reels des comptes suivis (manuels + repérés automatiquement les jours précédents).
  3. Filtre : publié il y a moins de `fenetre_jours`, au moins `min_likes` j'aime, jamais signalé avant.
  4. Classement par vitesse (j'aime par heure depuis la publication).
  5. Téléchargement des `videos_a_analyser` meilleures vidéos (pour analyse.py).

La clé Apify est injectée par le proxy de l'environnement : aucune variable à définir.
La mémoire (Reels déjà vus, comptes suivis) est gardée dans le stockage clé-valeur Apify « veille-reels ».

Usage : python3 veille/veille.py [--date AAAA-MM-JJ] [--sans-video]
Sortie : veille/out/<date>/reels.json et veille/out/<date>/videos/<shortCode>.mp4
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import time

import requests

ICI = os.path.dirname(os.path.abspath(__file__))
API = "https://api.apify.com/v2"
STORE = "veille-reels"
HDR = {"Authorization": "Bearer proxy-injected", "Content-Type": "application/json"}

MOTS_FR = set("le la les un une des du de et est pas pour que qui tu ton ta tes je mon ma mes vous nous avec dans sur ce cette ça plus comment pourquoi argent gagner".split())


def api(method, path, **kw):
    for essai in range(4):
        try:
            r = requests.request(method, API + path, headers=HDR, timeout=120, **kw)
            if r.status_code < 500:
                return r
        except requests.RequestException as e:
            print("  réseau :", e, file=sys.stderr)
        time.sleep(2 ** essai * 3)
    raise SystemExit(f"Apify ne répond pas : {method} {path}")


def lancer(acteur, entree, budget):
    """Lance un acteur Apify, attend la fin, renvoie (items, coût en $)."""
    r = api("POST", f"/acts/{acteur}/runs", params={"maxTotalChargeUsd": round(budget, 3)}, json=entree)
    if r.status_code >= 400:
        print("  échec du lancement :", r.text[:300], file=sys.stderr)
        return [], 0.0
    run = r.json()["data"]
    while run["status"] in ("READY", "RUNNING"):
        time.sleep(5)
        run = api("GET", f"/actor-runs/{run['id']}", params={"waitForFinish": 60}).json()["data"]
    items = api("GET", f"/datasets/{run['defaultDatasetId']}/items", params={"clean": "true", "format": "json"}).json()
    cout = run.get("usageTotalUsd") or 0.0
    items = [x for x in items if isinstance(x, dict) and not x.get("error")]
    print(f"  {acteur} : {len(items)} résultats, statut {run['status']}, {cout:.3f} $")
    return items, cout


def store_id():
    return api("POST", "/key-value-stores", params={"name": STORE}).json()["data"]["id"]


def lire_memoire(sid):
    r = api("GET", f"/key-value-stores/{sid}/records/memoire")
    return r.json() if r.status_code == 200 else {"vus": {}, "comptes": {}}


def ecrire_memoire(sid, mem):
    api("PUT", f"/key-value-stores/{sid}/records/memoire", data=json.dumps(mem))


def langue(texte):
    mots = re.findall(r"[a-zàâçéèêëîïôûùüÿœ']+", (texte or "").lower())
    if not mots:
        return "?"
    return "FR" if sum(m in MOTS_FR for m in mots) / len(mots) > 0.08 else "EN"


THEME = "tutos-ia-et-motivation"
# Thèmes voulus : tutos sur Claude / les outils d'IA, ou conseils de motivation, par de vraies personnes.
GENERE_PAR_IA = re.compile(r"ai ?animation|ai ?art\b|ai ?generated|g[ée]n[ée]r[ée]e? (par|avec) (l'?)?ia|ai ?video|ai ?film|ai ?short|ai ?story|ai ?character|"
                           r"#animation|#3danimation|midjourney|higgsfield|kling|#sora|veo ?3|runway|hailuo|seedance|made with ai", re.I)
THEME_IA = re.compile(r"\b(claude ?(ai|code)|anthropic|chat ?gpt|gpt|openai|gemini|copilot|perplexity|prompts?|(?-i:IA|AI)|#ia|#ai|intelligence artificielle|"
                      r"artificial intelligence|automatisation|automation|n8n|agent ia|ai agent|aitools|outilsia|chatgpttips|claudeai)\b", re.I)
THEME_MOTIV = re.compile(r"motivation|mindset|discipline|d[ée]veloppement ?personnel|self ?improvement|personal ?development|conseils?|habitudes?|"
                         r"\bhabits?\b|succ[eè]s|success|r[ée]ussi|confiance|procrastin|objectifs?|\bgoals?\b|mental|grind|ambition", re.I)


def categorie(x):
    texte = (x.get("caption") or "") + " " + " ".join("#" + h for h in (x.get("hashtags") or []))
    if GENERE_PAR_IA.search(texte):
        return None
    if THEME_IA.search(texte):
        return "Tuto IA"
    if THEME_MOTIV.search(texte):
        return "Motivation"
    return None


def normaliser(x, source):
    ts = x.get("timestamp")
    if not ts:
        return None
    pub = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    heures = max((dt.datetime.now(dt.timezone.utc) - pub).total_seconds() / 3600, 1)
    likes = x.get("likesCount")
    likes = None if likes is None or likes < 0 else likes
    vues = x.get("videoPlayCount") or x.get("videoViewCount")
    return {
        "code": x.get("shortCode"),
        "url": x.get("url") or f"https://www.instagram.com/reel/{x.get('shortCode')}/",
        "compte": x.get("ownerUsername"),
        "nom": x.get("ownerFullName"),
        "type": x.get("type"),
        "publie": ts,
        "heures": round(heures, 1),
        "likes": likes,
        "vues": vues,
        "commentaires": x.get("commentsCount"),
        "duree": round(x.get("videoDuration") or 0, 1) or None,
        "legende": (x.get("caption") or "")[:600],
        "hashtags": (x.get("hashtags") or [])[:12],
        "musique": (x.get("musicInfo") or {}).get("song_name") or (x.get("musicInfo") or {}).get("artist_name"),
        "langue": langue(x.get("caption")),
        "likes_par_heure": round(likes / heures) if likes else None,
        "source": source,
        "categorie": categorie(x),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", default=dt.date.today().isoformat())
    ap.add_argument("--sans-video", action="store_true")
    ap.add_argument("--dataset", help="réutiliser les résultats d'une collecte de hashtags déjà faite (tests, sans frais)")
    a = ap.parse_args()
    cfg = json.load(open(os.path.join(ICI, "config.json")))
    out = os.path.join(ICI, "out", a.date)
    os.makedirs(os.path.join(out, "videos"), exist_ok=True)
    budget = cfg["budget_max_usd_par_jour"]
    depense = 0.0

    sid = store_id()
    mem = lire_memoire(sid)
    if mem.get("theme") != THEME:  # thème changé : on repart de zéro sur les comptes suivis
        mem["comptes"], mem["theme"] = {}, THEME
    depuis = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=cfg["fenetre_jours"]))

    # 1. Hashtags
    print("1. Hashtags")
    if a.dataset:
        items, c = api("GET", f"/datasets/{a.dataset}/items", params={"clean": "true"}).json(), 0.0
    else:
        items, c = lancer("apify~instagram-hashtag-scraper",
                          {"hashtags": cfg["hashtags"], "resultsType": "reels", "resultsLimit": cfg["reels_par_hashtag"]},
                          budget * 0.6)
    depense += c
    tous = {}
    for x in items:
        n = normaliser(x, "hashtag")
        if n and n["code"]:
            tous[n["code"]] = n

    # 2. Comptes suivis : les manuels, puis les comptes viraux repérés, ceux scannés il y a le plus longtemps d'abord
    meilleurs = sorted(mem["comptes"].items(), key=lambda kv: kv[1].get("record", 0), reverse=True)[:80]
    auto = sorted(meilleurs, key=lambda kv: (kv[1].get("scan", ""), -kv[1].get("record", 0)))
    suivis = list(dict.fromkeys(cfg["comptes_manuels"] + [k for k, _ in auto]))[: cfg["comptes_suivis_max"]]
    recents = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=cfg["comptes_recents_jours"])
    if suivis:
        print(f"2. Comptes suivis ({len(suivis)})")
        for u in suivis:
            mem["comptes"].setdefault(u, {"hits": 0, "record": 0})["scan"] = dt.date.today().isoformat()
        items, c = lancer("apify~instagram-reel-scraper",
                          {"username": suivis, "resultsLimit": cfg["reels_par_compte"], "skipPinnedPosts": True,
                           "onlyPostsNewerThan": recents.strftime("%Y-%m-%d")},
                          max(min(budget - depense, budget * 0.3), 0.05))
        depense += c
        for x in items:
            n = normaliser(x, "compte suivi")
            if n and n["code"] and n["code"] not in tous:
                tous[n["code"]] = n

    # 3. Filtre
    def explose(r):
        if not r.get("categorie") or r["compte"] in cfg.get("comptes_exclus", []):
            return False
        if dt.datetime.fromisoformat(r["publie"].replace("Z", "+00:00")) < depuis or r["type"] not in ("Video", None):
            return False
        if r["likes"] is not None:
            return r["likes"] >= cfg["min_likes"]
        return (r["vues"] or 0) >= cfg["min_vues_si_likes_caches"]

    hits = [r for r in tous.values() if explose(r)]
    nouveaux = [r for r in hits if r["code"] not in mem["vus"]]
    nouveaux.sort(key=lambda r: r["likes_par_heure"] or (r["vues"] or 0) / 50 / r["heures"], reverse=True)
    print(f"3. {len(tous)} Reels collectés, {len(hits)} au-dessus du seuil, {len(nouveaux)} nouveaux")

    # Mémoire : comptes repérés (tout Reel au-dessus du seuil depuis un an) et Reels signalés
    aujourd = dt.date.today().isoformat()
    un_an = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=365)
    for r in tous.values():
        if (r["likes"] or 0) >= cfg["min_likes"] and dt.datetime.fromisoformat(r["publie"].replace("Z", "+00:00")) > un_an:
            cpt = mem["comptes"].setdefault(r["compte"], {"hits": 0, "record": 0})
            cpt["record"] = max(cpt.get("record", 0), r["likes"])
    for r in hits:
        cpt = mem["comptes"].setdefault(r["compte"], {"hits": 0, "record": 0})
        if r["code"] not in mem["vus"]:
            cpt["hits"] += 1
        cpt["dernier"] = aujourd
        cpt["record"] = max(cpt.get("record", 0), r["likes"] or 0)
    for r in nouveaux:
        mem["vus"][r["code"]] = aujourd
    limite = (dt.date.today() - dt.timedelta(days=60)).isoformat()
    mem["vus"] = {k: v for k, v in mem["vus"].items() if v >= limite}

    # 4. Vidéos des meilleurs Reels
    videos = {}
    if not a.sans_video:
        print("4. Téléchargement des vidéos à analyser")
        # Un Reel introuvable dans l'onglet Reels du compte (collab, post vidéo) : on passe au suivant.
        for r in nouveaux[: cfg["videos_a_analyser"] + 5]:
            if len(videos) >= cfg["videos_a_analyser"]:
                break
            if budget - depense < 0.05:
                print("  budget du jour atteint")
                break
            pub = dt.datetime.fromisoformat(r["publie"].replace("Z", "+00:00"))
            items, c = lancer("apify~instagram-reel-scraper",
                              # heure exacte de publication (moins 1 min) : seuls ce Reel et les plus récents sont repris.
                              # Plafond large : s'il est atteint, Apify arrête tout et ne rend aucune vidéo.
                              {"username": [r["compte"]], "resultsLimit": 12, "includeDownloadedVideo": True,
                               "onlyPostsNewerThan": (pub - dt.timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")},
                              min(budget - depense, 0.4))
            depense += c
            for x in items:
                if x.get("shortCode") == r["code"] and x.get("downloadedVideo"):
                    chemin = os.path.join(out, "videos", r["code"] + ".mp4")
                    v = requests.get(x["downloadedVideo"], timeout=180)
                    if v.ok:
                        open(chemin, "wb").write(v.content)
                        videos[r["code"]] = os.path.relpath(chemin, ICI)
                        print(f"  {r['code']} ({r['compte']}) téléchargé")

    ecrire_memoire(sid, mem)
    comptes = sorted(({"compte": k, **v} for k, v in mem["comptes"].items()),
                     key=lambda c: (c.get("hits", 0), c.get("record", 0)), reverse=True)[:25]
    res = {"date": a.date, "genere": dt.datetime.now(dt.timezone.utc).isoformat(timespec="minutes"),
           "collectes": len(tous), "au_dessus_du_seuil": len(hits), "cout_usd": round(depense, 3),
           "seuil_likes": cfg["min_likes"], "fenetre_jours": cfg["fenetre_jours"],
           "hashtags": cfg["hashtags"], "reels": nouveaux, "videos": videos, "comptes": comptes}
    json.dump(res, open(os.path.join(out, "reels.json"), "w"), ensure_ascii=False, indent=1)
    print(f"Terminé : {os.path.join(out, 'reels.json')} — coût du jour {depense:.3f} $")


if __name__ == "__main__":
    main()
