#!/usr/bin/env python3
"""Lot de 7 jours pour Meta Business Suite : 5 publications par jour (3 Reels + 2 visuels 4:5).
Usage (depuis video_cloud4d/organique) :
  python3 -I tools/lot7.py specs     # écrit les specs + visuels + légendes + calendrier (rapide)
  python3 -I tools/lot7.py render N  # rend les Reels (N processus en parallèle), recompresse pour Instagram
Règles : aucun lien, aucun code promo, un seul appel à l'action simple par publication, tailles 35-39 / 40-44,
pas de découpe, pas de promesse de santé, voix seule (pas de musique) : on ajoute un son tendance dans l'appli.
"""
import csv, json, os, random, subprocess, sys, datetime
from concurrent.futures import ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont

ORG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOT = os.path.join(ORG, "lot7")
SPECS = os.path.join(LOT, "specs")
SRC = os.path.join(ORG, "stat_src")
SER = os.path.join(os.path.dirname(ORG), "charte_nosleepinboy/fonts/instrument-serif-italic.ttf")
INT = os.path.join(ORG, "fonts/Poppins-SemiBold.ttf")
VT = 1.25
START = datetime.date(2026, 12, 12)
JOURS = ["lundi", "mardi", "mercredi", "jeudi", "vendredi", "samedi", "dimanche"]
SLOTS = [("08:43", "reel"), ("11:43", "visuel"), ("14:43", "reel"), ("17:43", "visuel"), ("20:43", "reel")]

def clen(c):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 os.path.join(ORG, "clips", c + ".mp4")], capture_output=True, text=True).stdout)
CL = {}
def clip_len(c):
    if c not in CL: CL[c] = clen(c)
    return CL[c]
def wlen(f):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                 os.path.join(ORG, f)], capture_output=True, text=True).stdout)

# ---------- appels à l'action (un seul par publication) ----------
CTA = {
 "profil":   ("Clique sur mon profil {1f495}", "Clique sur mon profil pour découvrir la Cloud 4D ☁️", "clique sur mon profil"),
 "pointure": ("Dis-moi ta pointure en commentaire {1f9b6}", "Ta pointure, c'est 35-39 ou 40-44 ? Dis-le-moi en commentaire 👇", "ta pointure en commentaire"),
 "save":     ("Enregistre pour plus tard {2728}", "Enregistre ce post pour t'en souvenir 🔖", "enregistre pour plus tard"),
 "share":    ("Envoie à une amie qui est debout toute la journée {1f495}", "Envoie-le à celle qui est debout toute la journée 💕", "envoie à une amie"),
 "follow":   ("Abonne-toi pour plus de confort {2601}", "Abonne-toi pour d'autres idées de confort au quotidien ☁️", "abonne-toi"),
 "like":     ("Like si tu es debout toute la journée {1f90d}", "Un ❤️ si tu es debout toute la journée !", "like si tu es debout toute la journée"),
 "tag":      ("Tag ta collègue debout toute la journée {1f380}", "Tag ta collègue qui est debout toute la journée 🎀", "tag ta collègue"),
}
HASH = "#semelles #confort #pieds #baskets #cocooncie"

# ---------- phrases Céline (texte à l'écran = phrase dite) ----------
PH = {
 "s02": ("J'ai glissé un nuage dans mes baskets. {2601}", "classic", ["ugc/U6_basket", "hf/g_shoe", "v3/V1_chaussure", "ugc/U7_marche"]),
 "s03": ("Une mousse douce et légère, qui garde la forme de mon pied. {1f495}", "classic", ["mu/G3_mousse", "ugc/U4_mousse", "ugc/U3_massage", "mu/G1_plie"]),
 "s04": ("Le dessus est respirant, et on ne le sent presque pas. {1f338}", "classic", ["mu/G4_maille", "mu/S5_marche_ville", "ugc/U7_marche", "fem/marche"]),
 "s05": ("Elle se glisse dans toutes mes baskets. {1f45f}", "classic", ["hf/g_shoe", "ugc/U6_basket", "v3/V2_produit", "v3/V1_chaussure"]),
 "s06": ("Et le soir, mes pieds me disent merci! {1f979}", "classic", ["v3/V3_affale", "fem/pensive", "fem/terrasse", "fem/dos"]),
 "s07": ("Il y a deux tailles : du 35 au 39, ou du 40 au 44. {1f380}", "pill", ["ugc/U1_hook", "ugc/U2_carton", "ugc/U5_pied", "fem/terrasse"]),
 "s08": ("10,97 € la paire, en pack de 3. {1f380}", "pill", ["mu/G5_lot3", "hf/g_pair", "ugc/U2_carton", "ugc/U1_hook"]),
 "s09": ("Et la livraison est offerte dès 29 €! {1f380}", "pill", ["fem/terrasse", "hf/s_hook", "fem/marche", "ugc/U2_carton"]),
 "s10": ("Clique sur mon profil, et offre-toi un nuage! {1f495}", "big", ["fem/nuages", "fem/dos", "fem/marche", "fem/pensive"]),
}
VOICE_REELS = [  # (hook, [phrases], cta_caption)
 ("s01", ["s02", "s03", "s04", "s06", "s09", "s10"], "profil"),
 ("POV : tu glisses un nuage dans tes baskets {2601}", ["s05", "s03", "s08", "s09", "s10"], "profil"),
 ("s01", ["s02", "s05", "s06", "s07", "s10"], "pointure"),
 ("Tu reconnais ? {1f979}", ["s02", "s04", "s06", "s08", "s09", "s10"], "profil"),
 ("s01", ["s03", "s04", "s05", "s08", "s10"], "profil"),
 ("Le petit secret des journées debout {1f380}", ["s02", "s03", "s06", "s07", "s09", "s10"], "profil"),
 ("s01", ["s02", "s04", "s05", "s06", "s07", "s08", "s09", "s10"], "profil"),
 ("Mes pieds après 10 h debout {1f62a}", ["s02", "s03", "s05", "s06", "s08", "s09", "s10"], "profil"),
]
# ---------- Reels sans voix (texte seul) ----------
HOOKS = [  # (texte(s), clip)
 (["Moi après 10 h debout {1f62e-200d-1f4a8}{1f9b6}", "Mes pieds {2601}{1f9b6}"], "ugc/U5_pied"),
 (["POV : tu as changé ta semelle {2601}"], "ugc/U6_basket"),
 (["Tu reconnais ? {1f979}"], "fem/pensive"),
 (["Mes pieds après 10 h debout {1f62a}"], "mu/S1_debout"),
 (["Le petit secret des journées debout {1f380}"], "fem/dos"),
 (["Si tes pieds crient à 17 h… {1f62a}"], "mu/S6_marche_travail"),
 (["Dis-moi que tu connais ça {1f631}"], "ugc/U1_hook"),
 (["Mes baskets ont un nouveau secret {1f45f}"], "hf/g_shoe"),
 (["Journée debout, version nuage {2601}"], "fem/marche"),
 (["Pour celles qui sont debout toute la journée {1f495}"], "fem/terrasse"),
 (["Un nuage dans mes baskets {2601}"], "v3/V1_chaussure"),
 (["Avant / après ma semelle nuage {2728}"], "mu/G1_plie"),
 (["Ce petit détail change mes journées {1f338}"], "ugc/U4_mousse"),
]
BEATS = [  # (texte, mode, clips)
 ("souple, légère, douce {1f495}", "classic", ["mu/G1_plie", "ugc/U3_massage"]),
 ("mousse nuage 4D {2728}", "classic", ["mu/G3_mousse", "ugc/U4_mousse"]),
 ("elle garde la forme de ton pied {2601}", "classic", ["ugc/U4_mousse", "mu/G2_talon"]),
 ("dessus respirant {1f338}", "classic", ["mu/G4_maille"]),
 ("elle se glisse dans toutes tes baskets {1f45f}", "classic", ["ugc/U6_basket", "hf/g_shoe", "v3/V1_chaussure"]),
 ("comme marcher sur un nuage {2601}", "classic", ["mu/S3_nuage", "fem/marche", "ugc/U7_marche"]),
 ("on ne la sent presque pas {1f90d}", "classic", ["mu/S5_marche_ville", "fem/marche"]),
 ("parfaite pour les journées debout {1f4a4}", "classic", ["mu/S6_marche_travail", "mu/S1_debout"]),
 ("le soir, tes pieds disent merci {1f979}", "classic", ["v3/V3_affale", "fem/pensive"]),
]
PRICE = [
 ("2 tailles : 35-39 ou 40-44 {1f380}", ["hf/g_pair", "ugc/U1_hook", "mu/S3_nuage"]),
 ("10,97 € la paire en pack de 3 {1f380}", ["mu/G5_lot3", "hf/g_pair"]),
 ("LIVRAISON OFFERTE DÈS 29 € {1f380}", ["hf/s_hook", "fem/terrasse", "mu/G5_lot3"]),
]
CTA_ROT = ["pointure", "save", "share", "follow", "like", "tag", "profil", "pointure", "save", "share", "follow", "like", "tag"]

def txt(t, mode="classic", y=None, **kw):
    d = {"text": t, "x": 0.5, "size": 44, "maxw": 0.8, "y": 0.3}
    if mode == "pill": d.update({"y": 0.58, "size": 36, "mode": "pill", "bold": True, "maxw": 0.86})
    if mode == "big": d.update({"y": 0.45, "size": 52})
    if y: d["y"] = y
    d.update(kw); return d

def fit_clip(opts, dur, used):
    for c in opts:
        if c not in used and clip_len(c) >= dur + 0.4: return c
    for c in opts:
        if clip_len(c) >= dur + 0.4: return c
    for c in ["ugc/U2_carton", "ugc/U7_marche", "ugc/U3_massage"]:
        if clip_len(c) >= dur + 0.4: return c

def voice_spec(i, rot):
    hook, phs, ctak = VOICE_REELS[i]
    shots, used = [], set()
    if hook == "s01":
        d = wlen("voix/celine/s01.wav") / VT + 0.22
        shots.append({"clip": "ugc/U5_pied", "ss": 0.4 + 0.5 * (i % 4), "dur": round(d, 2), "voicefile": "voix/celine/s01.wav", "texts": [
            {"text": "Toi après 10 h debout {1f62e-200d-1f4a8}{1f9b6}", "x": 0.3, "y": 0.34, "size": 40, "maxw": 0.42},
            {"text": "Et moi {2601}{1f9b6}", "x": 0.73, "y": 0.34, "size": 40, "maxw": 0.34, "at": round(d * 0.55, 2)}]})
        used.add("ugc/U5_pied")
    else:
        c = HOOKS_V.get(hook, "fem/pensive")
        shots.append({"clip": c, "ss": 0.3, "dur": 1.5, "texts": [txt(hook)]}); used.add(c)
    for p in phs:
        t, mode, opts = PH[p]
        d = round(wlen(f"voix/celine/{p}.wav") / VT + 0.22, 2)
        opts = opts[rot % len(opts):] + opts[:rot % len(opts)]
        c = fit_clip(opts, d, used); used.add(c)
        shots.append({"clip": c, "ss": 0.2, "dur": d, "voicefile": f"voix/celine/{p}.wav", "texts": [txt(t, mode, **({"size": 31} if mode == "pill" else {}))]})
    return {"name": f"voix{i+1}", "pops": False, "speed": 1.0, "vtempo": VT, "shots": shots}, ctak

HOOKS_V = {"POV : tu glisses un nuage dans tes baskets {2601}": "hf/g_shoe", "Tu reconnais ? {1f979}": "fem/pensive",
           "Le petit secret des journées debout {1f380}": "fem/dos", "Mes pieds après 10 h debout {1f62a}": "mu/S1_debout"}

def text_spec(i, rng):
    htxt, hclip = HOOKS[i]
    shots, used = [], {hclip}
    if len(htxt) == 2:
        shots.append({"clip": hclip, "ss": 0.3, "dur": 2.6, "texts": [
            {"text": htxt[0], "x": 0.3, "y": 0.34, "size": 40, "maxw": 0.42},
            {"text": htxt[1], "x": 0.73, "y": 0.34, "size": 40, "maxw": 0.34, "at": 1.3}]})
    else:
        shots.append({"clip": hclip, "ss": 0.3, "dur": 2.2, "texts": [txt(htxt[0])]})
    for t, mode, opts in rng.sample(BEATS, 4):
        c = fit_clip(opts, 1.9, used); used.add(c)
        shots.append({"clip": c, "ss": 0.2 + rng.random() * 0.8 if clip_len(c) > 3 else 0.1, "dur": 1.8, "texts": [txt(t, mode)]})
    pt, popts = PRICE[i % 3]
    c = fit_clip(popts, 2.3, used); used.add(c)
    shots.append({"clip": c, "ss": 0.2, "dur": 2.3, "texts": [txt(pt, "pill")]})
    cta = CTA_ROT[i]
    c = fit_clip(["fem/nuages", "fem/dos", "fem/marche", "fem/pensive"], 2.6, used)
    shots.append({"clip": c, "ss": 0.2, "dur": 2.6, "texts": [txt(CTA[cta][0], "big")]})
    return {"name": f"texte{i+1}", "pops": False, "speed": 1.0, "vtempo": 1.0, "shots": shots}, cta

# ---------- visuels 4:5 ----------
W, H = 1080, 1350
ROSE, PLUM = (194, 77, 127), (59, 32, 53)
VIS = [  # titre, sous-titre, pastille, cta, fond
 ("Après 10 h debout,\noffre-toi un nuage.", "Cloud 4D · mousse à mémoire de forme", "Dès 14,90 €", "save", "pensive.jpg"),
 ("Tu restes debout\ncombien d'heures\npar jour ?", "", "Dis-le en commentaire", "like", "nuages.jpg"),
 ("Ta pointure ?", "35 – 39  ou  40 – 44", "Réponds en commentaire", "pointure", "pied.jpg"),
 ("Un nuage\nsous chaque pas", "pour tes journées debout", "Enregistre pour plus tard", "save", "nuages2.jpg"),
 ("Souple.\nLégère.\nDouce.", "mousse nuage 4D", "Like si tu la veux", "like", "mousse.jpg"),
 ("Elle se glisse dans\ntoutes tes baskets", "", "Envoie à une amie", "share", "marche.jpg"),
 ("Le soir, tes pieds\nte disent merci.", "", "Partage à une amie", "share", "dos.jpg"),
 ("10,97 € la paire", "en pack de 3 · livraison offerte dès 29 €", "Clique sur mon profil", "profil", "mer.jpg"),
 ("Une mousse qui garde\nla forme de ton pied", "mémoire de forme · mousse nuage 4D", "Enregistre pour plus tard", "save", "mousse.jpg"),
 ("Respirante.\nLégère.\nDiscrète.", "le dessus respire", "Like si tu aimes", "like", "pied.jpg"),
 ("Tag la collègue\nqui est debout\ntoute la journée", "", "Tag-la en commentaire", "tag", "pensive.jpg"),
 ("Offre un nuage\nà une amie", "dès 14,90 € la paire", "Partage ce post", "share", "nuages2.jpg"),
 ("1 paire 14,90 €\n2 paires 24,90 €\n3 paires 32,90 €", "livraison offerte dès 29 €", "Clique sur mon profil", "profil", "mer.jpg"),
 ("Plus de confort\nà chaque pas", "abonne-toi pour d'autres idées", "Abonne-toi", "follow", "marche.jpg"),
]
def cover(p):
    im = Image.open(os.path.join(SRC, p)).convert("RGB"); s = max(W / im.width, H / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1)); x = (im.width - W) // 2; y = (im.height - H) // 2
    return im.crop((x, y, x + W, y + H))
def title(d, t, y, size, maxw=900):
    f = ImageFont.truetype(SER, size); lines = []
    for para in t.split("\n"):
        cur = ""
        for w in para.split():
            u = (cur + " " + w).strip()
            if d.textlength(u, font=f) > maxw: lines.append(cur); cur = w
            else: cur = u
        lines.append(cur)
    for l in lines:
        d.text((W // 2, y), l, font=f, fill=PLUM, anchor="ma"); y += int(size * 1.1)
    return y
def visuel(k, out):
    t, sub, pill, cta, bg = VIS[k]
    im = Image.blend(cover(bg), Image.new("RGB", (W, H), (255, 236, 244)), 0.40); d = ImageDraw.Draw(im)
    size = 118 if t.count("\n") < 2 else 100
    y = title(d, t, 250 if t.count("\n") < 2 else 210, size)
    if sub: d.text((W // 2, y + 30), sub, font=ImageFont.truetype(INT, 40), fill=PLUM, anchor="ma")
    f = ImageFont.truetype(INT, 52); w = d.textlength(pill, font=f) + 108; h = 112; cy = int(H * 0.83)
    d.rounded_rectangle([W / 2 - w / 2, cy - h / 2, W / 2 + w / 2, cy + h / 2], radius=h / 2, fill=ROSE)
    d.text((W // 2, cy), pill, font=f, fill=(255, 255, 255), anchor="mm")
    d.text((W // 2, H - 70), "@cocooncie", font=ImageFont.truetype(INT, 34), fill=PLUM, anchor="mm")
    im.save(out, quality=92)
    return cta

def caption(kind, topic, cta):
    c = CTA[cta]
    return f"{topic}\n\n{c[1]}\n\n{HASH}", f"{topic} {c[2]} #semelles #confort #pieds"[:150]

TOPICS_V = ["Toi après 10 h debout… et moi ☁️", "POV : tu glisses un nuage dans tes baskets ☁️", "Tu reconnais ? 🥹 Une mousse douce, légère, qui garde la forme du pied.",
            "Le soir, tes pieds te disent merci 🥹☁️", "Le petit secret des journées debout 🎀", "Mes pieds après 10 h debout… puis la mousse nuage ☁️",
            "Journée debout, version nuage ☁️", "Une mousse douce et légère, à glisser dans tes baskets 👟"]
TOPICS_T = ["Moi après 10 h debout, mes pieds… ☁️", "POV : tu as changé ta semelle ☁️", "Tu reconnais ? 🥹", "Mes pieds après 10 h debout 😪", "Le petit secret des journées debout 🎀",
            "Si tes pieds crient à 17 h… 😪", "Dis-moi que tu connais ça 😱", "Mes baskets ont un nouveau secret 👟", "Journée debout, version nuage ☁️",
            "Pour celles qui sont debout toute la journée 💕", "Un nuage dans mes baskets ☁️", "Avant / après ma semelle nuage ✨", "Ce petit détail change mes journées 🌸"]
TOPICS_IMG = ["Après 10 h debout, offre-toi un nuage ☁️ Cloud 4D, dès 14,90 €.", "Tu restes debout combien d'heures par jour ? ⏱️", "Ta pointure ? 35-39 ou 40-44 🦶",
              "Un nuage sous chaque pas ☁️", "Souple, légère, douce ☁️ mousse nuage 4D.", "Elle se glisse dans toutes tes baskets 👟", "Le soir, tes pieds te disent merci 🥹",
              "10,97 € la paire en pack de 3, livraison offerte dès 29 € 🎀", "Une mousse qui garde la forme de ton pied 💕", "Respirante, légère, discrète 🌸",
              "Tag la collègue qui est debout toute la journée 🎀", "Offre un nuage à une amie 🎁 dès 14,90 € la paire.", "1 paire 14,90 € · 2 paires 24,90 € · 3 paires 32,90 € 🎀", "Plus de confort à chaque pas ☁️"]

def plan():
    rows, jobs = [], []
    ri = vi = ti = 0
    rng = random.Random(7)
    for dj in range(7):
        date = START + datetime.timedelta(days=dj)
        folder = os.path.join(LOT, f"j{dj+1:02d}_{JOURS[date.weekday()]}_{date.strftime('%d-%m')}")
        os.makedirs(folder, exist_ok=True)
        rc = 0
        for hh, kind in SLOTS:
            tag = hh.replace(":", "")
            if kind == "reel":
                is_voice = (rc == 0) or (dj == 3 and rc == 2)
                if is_voice:
                    vidx = dj if rc == 0 else 7
                    spec, cta = voice_spec(vidx, vidx)
                    topic = TOPICS_V[vidx]; name = f"j{dj+1:02d}_{tag}_reel_voix.mp4"
                else:
                    spec, cta = text_spec(ti, rng)
                    topic = TOPICS_T[ti]; name = f"j{dj+1:02d}_{tag}_reel.mp4"; ti += 1
                sp = os.path.join(SPECS, name.replace(".mp4", ".json")); os.makedirs(SPECS, exist_ok=True)
                json.dump(spec, open(sp, "w"), ensure_ascii=False, indent=1)
                jobs.append((sp, os.path.join(folder, name)))
                ig, tt = caption("reel", topic, cta)
                rows.append([date.isoformat(), hh, JOURS[date.weekday()], "Reel", os.path.relpath(os.path.join(folder, name), LOT), ig, tt])
                rc += 1
            else:
                name = f"j{dj+1:02d}_{tag}_visuel.jpg"
                cta = visuel(vi, os.path.join(folder, name))
                ig, _ = caption("visuel", TOPICS_IMG[vi], cta)
                rows.append([date.isoformat(), hh, JOURS[date.weekday()], "Visuel 4:5", os.path.relpath(os.path.join(folder, name), LOT), ig, ""])
                vi += 1
    return rows, jobs

def render_one(job):
    sp, out = job
    if os.path.exists(out): return out
    tmp = out + ".raw.mp4"
    subprocess.run([sys.executable, "-I", os.path.join(ORG, "tools/tt_native.py"), sp, tmp], check=True, capture_output=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "6M", "-bufsize", "12M",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", out], check=True)
    os.remove(tmp); print("ok", os.path.basename(out), flush=True); return out

if __name__ == "__main__":
    os.makedirs(LOT, exist_ok=True)
    rows, jobs = plan()
    with open(os.path.join(LOT, "calendrier.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["date", "heure (Paris)", "jour", "type", "fichier", "légende Instagram + Facebook", "légende TikTok (150 max)"]); w.writerows(rows)
    if sys.argv[1] == "render":
        n = int(sys.argv[2]) if len(sys.argv) > 2 else 2
        with ThreadPoolExecutor(n) as ex: list(ex.map(render_one, jobs))
        print("ALLDONE")
    else:
        print(len(rows), "publications planifiées,", len(jobs), "Reels à rendre")
