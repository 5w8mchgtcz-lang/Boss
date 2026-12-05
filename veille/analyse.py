#!/usr/bin/env python3
"""Décortique une vidéo virale pour pouvoir la refaire.

Mesure, sans intervention :
  - les 2 premières secondes image par image : zoom, panoramique, tremblement, flou, flash (planche hook.jpg) ;
  - chaque coupe (plans, durée moyenne, rythme) avec une image par plan (planche plans.jpg) ;
  - les bruitages probables (whoosh, impact, pop, ding...) avec leur instant, et s'ils tombent sur une coupe ou un mot ;
  - le tempo de la musique, le volume (LUFS) ;
  - le texte parlé mot à mot avec ses temps (faster-whisper), donc le hook et le script.

L'expression du visage, le texte à l'écran et les émotions se lisent ensuite sur les planches.
Les bruitages sont reconnus d'après la forme du signal : c'est une estimation, à confirmer à l'écoute.

Usage : python3 veille/analyse.py VIDEO.mp4 DOSSIER_SORTIE [--fin] [--modele small]
  --fin : planche du hook à 10 images/seconde au lieu de 4.
"""
import argparse
import json
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

POLICE = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"


def police(t):
    try:
        return ImageFont.truetype(POLICE, t)
    except OSError:
        return ImageFont.load_default()


def sonde(v):
    o = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", v]))
    vs = next(s for s in o["streams"] if s["codec_type"] == "video")
    n, d = vs["r_frame_rate"].split("/")
    return {"duree": float(o["format"]["duration"]), "fps": float(n) / float(d), "largeur": vs["width"], "hauteur": vs["height"],
            "audio": any(s["codec_type"] == "audio" for s in o["streams"])}


# ---------- Image ----------

def mesures_image(v, info):
    """Une passe sur toutes les images : différence (coupes), luminosité, netteté, mouvement."""
    cap = cv2.VideoCapture(v)
    fps = info["fps"]
    prec = None
    rows = []
    i = 0
    while True:
        ok, f = cap.read()
        if not ok:
            break
        petit = cv2.resize(f, (144, int(144 * f.shape[0] / f.shape[1])))
        gris = cv2.cvtColor(petit, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(petit, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1], None, [16, 8], [0, 180, 0, 256])
        hist = cv2.normalize(hist, hist).flatten()
        r = {"t": i / fps, "lum": float(gris.mean()), "net": float(cv2.Laplacian(gris, cv2.CV_64F).var())}
        if prec is not None:
            r["diff"] = float(cv2.compareHist(prec["hist"], hist, cv2.HISTCMP_BHATTACHARYYA))
            flux = cv2.calcOpticalFlowFarneback(prec["gris"], gris, None, 0.5, 2, 9, 2, 5, 1.1, 0)
            h, w = gris.shape
            ys, xs = np.mgrid[0:h, 0:w]
            rx, ry = xs - w / 2, ys - h / 2
            norme = np.sqrt(rx ** 2 + ry ** 2) + 1e-6
            r["dx"] = float(flux[..., 0].mean() / w * fps)  # largeurs d'image par seconde
            r["dy"] = float(flux[..., 1].mean() / h * fps)
            r["zoom"] = float(((flux[..., 0] * rx + flux[..., 1] * ry) / norme).mean() / (w / 2) * fps)  # >0 : zoom avant
            r["agit"] = float(np.abs(flux).mean() / w * fps)
        else:
            r.update(diff=0.0, dx=0.0, dy=0.0, zoom=0.0, agit=0.0)
        prec = {"hist": hist, "gris": gris}
        rows.append(r)
        i += 1
    cap.release()
    return rows


def coupes(rows):
    d = np.array([r["diff"] for r in rows])
    if len(d) < 3:
        return []
    seuil = max(0.35, float(np.median(d)) * 6)
    res = []
    for i in range(1, len(d) - 1):
        if d[i] > seuil and d[i] >= d[i - 1] and d[i] >= d[i + 1]:
            if not res or rows[i]["t"] - res[-1] > 0.25:
                res.append(round(rows[i]["t"], 2))
    return res


def decrire_mouvement(seg):
    z = np.mean([r["zoom"] for r in seg]); dx = np.mean([r["dx"] for r in seg]); dy = np.mean([r["dy"] for r in seg])
    ag = np.mean([r["agit"] for r in seg])
    mots = []
    if z > 0.08: mots.append(f"zoom avant {'rapide' if z > 0.35 else 'lent'}")
    if z < -0.08: mots.append(f"zoom arrière {'rapide' if z < -0.35 else 'lent'}")
    if abs(dx) > 0.08: mots.append(f"panoramique vers la {'droite' if dx < 0 else 'gauche'}")
    if abs(dy) > 0.08: mots.append(f"mouvement {'vers le haut' if dy < 0 else 'vers le bas'}")
    if ag > 0.25 and not mots: mots.append("caméra agitée / tremblement")
    return ", ".join(mots) or ("quasi fixe" if ag < 0.06 else "léger mouvement à la main")


def analyse_hook(rows, cuts, fps):
    seg2 = [r for r in rows if r["t"] < 2.0]
    if not seg2:
        return {}
    net = np.array([r["net"] for r in rows])
    ref_net = float(np.median(net)) or 1
    lum = np.array([r["lum"] for r in rows])
    ref_lum = float(np.median(lum))
    tranches = []
    for a in np.arange(0, 2.0, 0.5):
        s = [r for r in seg2 if a <= r["t"] < a + 0.5]
        if not s:
            continue
        effets = []
        if min(r["net"] for r in s) < ref_net * 0.35: effets.append("flou (net → flou ou flou → net)")
        if max(r["lum"] for r in s) > ref_lum + 45: effets.append("flash / éclat blanc")
        if any(a <= c < a + 0.5 for c in cuts): effets.append("coupe")
        if max(r["agit"] for r in s) > 0.6: effets.append("secousse / rebond")
        tranches.append({"de": round(float(a), 2), "a": round(float(a) + 0.5, 2), "camera": decrire_mouvement(s), "effets": effets})
    return {"coupes_avant_2s": [c for c in cuts if c < 2.0], "tranches": tranches}


def planche(v, temps, chemin, colonnes, largeur=300):
    cap = cv2.VideoCapture(v)
    vignettes = []
    for t in temps:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, f = cap.read()
        if not ok:
            continue
        im = Image.fromarray(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
        im = im.resize((largeur, int(largeur * im.height / im.width)))
        d = ImageDraw.Draw(im)
        txt = f"{t:.2f}s"
        d.rectangle([0, 0, 12 + 13 * len(txt), 34], fill=(0, 0, 0))
        d.text((6, 4), txt, font=police(22), fill=(255, 230, 0))
        vignettes.append(im)
    cap.release()
    if not vignettes:
        return None
    w, h = vignettes[0].size
    lignes = (len(vignettes) + colonnes - 1) // colonnes
    p = Image.new("RGB", (colonnes * w + (colonnes - 1) * 4, lignes * h + (lignes - 1) * 4), (20, 20, 20))
    for i, im in enumerate(vignettes):
        p.paste(im.resize((w, h)), ((i % colonnes) * (w + 4), (i // colonnes) * (h + 4)))
    p.save(chemin, quality=82)
    return os.path.basename(chemin)


# ---------- Son ----------

def charger_audio(v, sr=22050):
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", v, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True).stdout
    return np.frombuffer(pcm, np.int16).astype(np.float32) / 32768, sr


def loudness(v):
    e = subprocess.run(["ffmpeg", "-hide_banner", "-i", v, "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    try:
        j = json.loads(e[e.rindex("{"):e.rindex("}") + 1])
        return float(j["input_i"])
    except (ValueError, KeyError):
        return None


def evenements_sonores(x, sr, cuts, mots):
    """Repère les attaques hors de la bande de la voix (graves < 150 Hz, aigus > 4 kHz) et les classe."""
    if len(x) < sr:
        return [], None
    n, hop = 2048, 512
    fen = np.hanning(n)
    trames = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * fen
    S = np.abs(np.fft.rfft(trames, axis=1)) + 1e-9
    f = np.fft.rfftfreq(n, 1 / sr)
    dbs = 20 * np.log10(S)
    t = np.arange(len(S)) * hop / sr
    bas, haut, voix = f < 150, f > 4000, (f > 150) & (f < 4000)
    flux = lambda m: np.maximum(np.diff(dbs[:, m], axis=0), 0).mean(axis=1)
    fl = np.concatenate([[0], flux(bas) + flux(haut)])
    tot = 10 * np.log10((S ** 2).sum(axis=1))
    # tempo à partir des graves
    fb = np.concatenate([[0], flux(bas)])
    fb = fb - fb.mean()
    ac = np.correlate(fb, fb, "full")[len(fb) - 1:]
    lags = np.arange(len(ac)) * hop / sr
    plage = (lags > 60 / 180) & (lags < 60 / 70)
    bpm = round(60 / lags[plage][np.argmax(ac[plage])]) if plage.any() and ac[0] > 0 else None

    # énergie hors de la bande de la voix, en dB
    E = 10 * np.log10((S[:, bas | haut] ** 2).sum(axis=1) + 1e-9)
    dt_ = hop / sr
    av, apres = int(0.3 / dt_), int(1.5 / dt_)
    evs = []
    i = av
    while i < len(E) - 2:
        fond = float(np.median(E[i - av:i - 2]))
        saut = E[i + 1] - fond
        if saut < 9 or E[i + 1] - E[i - 1] < 4:
            i += 1
            continue
        b = min(i + apres, len(E))
        ic = i + int(np.argmax(E[i:min(i + int(0.6 / dt_), b)]))
        fin = ic
        while fin < b - 1 and E[fin] > fond + 4:
            fin += 1
        debut = i
        while debut > i - 4 and E[debut - 1] < E[debut] - 1:
            debut -= 1
        attaque = (ic - debut) * dt_ * 1000
        duree = (fin - debut) * dt_ * 1000
        spec = S[debut:fin + 1].mean(axis=0) ** 2
        centro = float((f * spec).sum() / spec.sum())
        platitude = float(np.exp(np.log(spec).mean()) / spec.mean())
        part_bas = float(spec[bas].sum() / spec.sum())
        part_haut = float(spec[haut].sum() / spec.sum())
        if part_bas > 0.4 and attaque < 60:
            genre = "impact / boom grave"
        elif attaque >= 90 and part_haut > 0.08:
            genre = "whoosh / riser (souffle qui monte)"
        elif duree < 140:
            genre = "pop / clic"
        elif platitude < 0.02 and centro > 1200 and duree > 200:
            genre = "ding / note (son tonal)"
        elif part_haut > 0.25:
            genre = "swish / bruit aigu (glitch, papier, trait)"
        else:
            genre = "accent / bruitage"
        tc = float(t[debut])
        evs.append({
            "t": round(tc, 2), "genre": genre, "attaque_ms": round(attaque), "duree_ms": round(duree),
            "centre_hz": round(centro), "force": round(float(saut), 1),
            "sur_coupe": any(abs(tc - c) < 0.12 for c in cuts),
            "sur_mot": next((m["mot"] for m in mots if abs(m["debut"] - tc) < 0.1), None),
        })
        parole = any(m["debut"] - 0.04 <= tc <= m["fin"] + 0.04 for m in mots)
        evs[-1]["pendant_la_voix"] = parole
        # pendant la voix, une consonne (s, ch, p, t) ressemble à un clic : on ne garde avec confiance
        # que ce qui ne peut pas venir de la voix (boom grave, saut très fort, ou hors parole)
        evs[-1]["confiance"] = "haute" if (not parole or genre.startswith("impact") or saut >= 16 or evs[-1]["sur_coupe"]) else "faible"
        i = max(ic, i + int(0.15 / dt_)) + 1
    # événements réguliers au tempo : probablement la batterie de la musique
    if bpm:
        per = 60 / bpm
        ts = [e["t"] for e in evs]
        for e in evs:
            proches = sum(1 for u in ts if u != e["t"] and abs(u - e["t"]) < 4 * per and
                          abs((abs(u - e["t"]) / per) - round(abs(u - e["t"]) / per)) < 0.08)
            e["temps_musique"] = proches >= 3
    evs.sort(key=lambda e: -e["force"])
    evs = sorted(evs[:60], key=lambda e: e["t"])
    return evs, bpm


HALLUCINATIONS = ("thank you for watching", "thanks for watching", "merci d'avoir regardé", "sous-titrage", "sous-titres réalisés", "abonnez-vous")


def transcrire(v, modele, langue=None):
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        print("faster-whisper absent : pip install faster-whisper", file=sys.stderr)
        return None, [], []
    m = WhisperModel(modele, device="cpu", compute_type="int8")
    audio16, _ = charger_audio(v, 16000)  # décodage par ffmpeg (évite les soucis de version de PyAV)
    segs, info = m.transcribe(audio16, word_timestamps=True, vad_filter=True, beam_size=5, language=langue)
    phrases, mots = [], []
    for s in segs:
        # musique sans voix : Whisper invente parfois une phrase (« Thank you for watching! ») : on l'écarte
        if (s.no_speech_prob > 0.6 and s.avg_logprob < -0.7) or any(h in s.text.lower() for h in HALLUCINATIONS):
            continue
        phrases.append({"debut": round(s.start, 2), "fin": round(s.end, 2), "texte": s.text.strip()})
        for w in s.words or []:
            mots.append({"debut": round(w.start, 2), "fin": round(w.end, 2), "mot": w.word.strip()})
    return info.language, phrases, mots


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("sortie")
    ap.add_argument("--fin", action="store_true")
    ap.add_argument("--modele", default="medium")
    ap.add_argument("--langue", help="fr, en... (sinon détection automatique)")
    a = ap.parse_args()
    os.makedirs(a.sortie, exist_ok=True)
    info = sonde(a.video)
    print(f"{a.video} : {info['duree']:.1f} s, {info['largeur']}x{info['hauteur']}, {info['fps']:.0f} i/s")

    rows = mesures_image(a.video, info)
    cuts = coupes(rows)
    bornes = [0.0] + cuts + [info["duree"]]
    plans = [{"debut": round(bornes[i], 2), "fin": round(bornes[i + 1], 2)} for i in range(len(bornes) - 1)]
    for p in plans:
        seg = [r for r in rows if p["debut"] <= r["t"] < p["fin"]]
        p["camera"] = decrire_mouvement(seg) if seg else ""

    pas = 0.1 if a.fin else 0.25
    hook_img = planche(a.video, list(np.round(np.arange(0, 2.0 + 1e-6, pas), 2)), os.path.join(a.sortie, "hook.jpg"),
                       colonnes=7 if a.fin else 3, largeur=220 if a.fin else 300)
    milieux = [(p["debut"] + p["fin"]) / 2 for p in plans]
    if len(milieux) < 12:  # peu de coupes (animation, plan fixe) : une image à intervalles réguliers pour suivre l'histoire
        milieux = list(np.round(np.linspace(0.5, info["duree"] - 0.5, 18), 2))
    if len(milieux) > 24:
        milieux = [milieux[int(i)] for i in np.linspace(0, len(milieux) - 1, 24)]
    plans_img = planche(a.video, milieux, os.path.join(a.sortie, "plans.jpg"), colonnes=6, largeur=200)

    langue, phrases, mots = transcrire(a.video, a.modele, a.langue) if info["audio"] else (None, [], [])
    evs, bpm = evenements_sonores(*charger_audio(a.video), cuts, mots) if info["audio"] else ([], None)
    parle = sum(m["fin"] - m["debut"] for m in mots)
    res = {
        "video": os.path.basename(a.video), **info,
        "hook": analyse_hook(rows, cuts, info["fps"]),
        "hook_texte": " ".join(p["texte"] for p in phrases if p["debut"] < 6)[:400],
        "rythme": {"plans": len(plans), "duree_moyenne_plan": round(info["duree"] / len(plans), 2),
                   "coupes_par_10s": round(len(cuts) / info["duree"] * 10, 1),
                   "mots_par_seconde": round(len(mots) / parle, 1) if parle else None},
        "coupes": cuts, "plans": plans,
        "sons": evs, "tempo_bpm": bpm, "lufs": loudness(a.video) if info["audio"] else None,
        "langue": langue, "voix": bool(mots), "phrases": phrases, "mots": mots,
        "images": {"hook": hook_img, "plans": plans_img},
    }
    json.dump(res, open(os.path.join(a.sortie, "analyse.json"), "w"), ensure_ascii=False, indent=1)
    r = res["rythme"]
    print(f"{r['plans']} plans (≈{r['duree_moyenne_plan']} s chacun), {sum(e['confiance'] == 'haute' for e in evs)} bruitages sûrs + {sum(e['confiance'] == 'faible' for e in evs)} incertains, tempo {bpm} bpm, {res['lufs']} LUFS")
    print("Hook :", res["hook_texte"][:160])


if __name__ == "__main__":
    main()
