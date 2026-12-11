#!/usr/bin/env python3
"""Ads Ecom : posts visuels 4:5 dans les formats de pubs qui convertissent (style Cocoon & Cie).
Formats compatibles avec nos règles (pas de faux avis, pas de fausse rareté, pas de promesse santé, pas de lien).
Usage : python3 -I tools/formats.py   -> formats/<format>_<n>.jpg + formats/calendrier_formats.csv"""
import os, csv, random
from PIL import Image, ImageDraw, ImageFont

ORG = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ORG, "formats"); os.makedirs(OUT, exist_ok=True)
SER = os.path.join(os.path.dirname(ORG), "charte_nosleepinboy/fonts/instrument-serif-italic.ttf")
POP = os.path.join(ORG, "fonts/Poppins-SemiBold.ttf")
POPB = os.path.join(ORG, "fonts/Poppins-Bold.ttf")
W, H = 1080, 1350
ROSE, PLUM, PALE, BEIGE = (194, 77, 127), (59, 32, 53), (255, 241, 245), (250, 232, 222)
WHITE, GREY, GREEN, RED = (255, 255, 255), (120, 105, 115), (74, 160, 120), (205, 70, 90)
def F(p, s): return ImageFont.truetype(p, s)

def wrap(d, t, f, maxw):
    lines = []
    for para in t.split("\n"):
        cur = ""
        for w in para.split():
            u = (cur + " " + w).strip()
            if d.textlength(u, font=f) > maxw and cur: lines.append(cur); cur = w
            else: cur = u
        lines.append(cur)
    return lines
def para(d, t, x, y, f, fill, maxw, anchor="la", lh=1.25, cx=None):
    for l in wrap(d, t, f, maxw):
        d.text((cx if cx else x, y), l, font=f, fill=fill, anchor=anchor); y += int(f.size * lh)
    return y
def base(bg=PALE):
    im = Image.new("RGB", (W, H), bg); return im, ImageDraw.Draw(im)
def brand(d, col=PLUM): d.text((W // 2, H - 56), "@cocooncie", font=F(POP, 32), fill=col, anchor="mm")
def pill(d, t, cy, fill=ROSE, fg=WHITE, size=46, x=None):
    f = F(POP, size); w = d.textlength(t, font=f) + 100; h = size * 2.1
    cx = x or W // 2
    d.rounded_rectangle([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2], radius=h / 2, fill=fill)
    d.text((cx, cy), t, font=f, fill=fg, anchor="mm")
def mag(d, x, y, r=16, col=ROSE):
    d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=5); d.line([x + r * .7, y + r * .7, x + r * 1.7, y + r * 1.7], fill=col, width=6)
def tick(d, x, y, col, s=22):
    d.line([x - s, y, x - s / 3, y + s * .8, x + s, y - s * .8], fill=col, width=8, joint="curve")
def cross(d, x, y, col, s=18):
    d.line([x - s, y - s, x + s, y + s], fill=col, width=8); d.line([x - s, y + s, x + s, y - s], fill=col, width=8)
def card(d, box, fill=WHITE, r=44, sh=True):
    x0, y0, x1, y1 = box
    if sh: d.rounded_rectangle([x0 + 6, y0 + 12, x1 + 6, y1 + 12], radius=r, fill=(240, 220, 230))
    d.rounded_rectangle(box, radius=r, fill=fill)

# ---------- formats ----------
def mythe(c, out):
    im, d = base(); d.text((W // 2, 120), "MYTHE  vs  FAIT", font=F(POPB, 54), fill=ROSE, anchor="mm")
    card(d, (80, 200, W - 80, 640)); card(d, (80, 690, W - 80, 1180), fill=(255, 250, 252))
    pill(d, "Mythe", 250, fill=RED, size=38, x=240)
    para(d, c["mythe"], 0, 350, F(SER, 82), PLUM, 840, "ma", 1.06, cx=W // 2)
    pill(d, "Fait", 740, fill=GREEN, size=38, x=215)
    para(d, c["fait"], 0, 840, F(POP, 52), PLUM, 840, "ma", 1.3, cx=W // 2)
    brand(d); im.save(out, quality=92)

def notes(c, out):
    im, d = base((253, 248, 235)); d.text((60, 90), "‹ Notes", font=F(POP, 42), fill=(214, 160, 0), anchor="lm")
    [d.ellipse([W - 130 + i * 28, 84, W - 116 + i * 28, 98], fill=(214, 160, 0)) for i in range(3)]
    d.text((70, 210), c["titre"], font=F(POPB, 66), fill=(30, 30, 30), anchor="la")
    y = 330
    for l in c["lignes"]:
        d.ellipse([70, y + 12, 110, y + 52], outline=(214, 160, 0), width=4)
        d.line([78, y + 33, 88, y + 43, 104, y + 22], fill=(214, 160, 0), width=5) if l.startswith("+") else None
        y = para(d, l.lstrip("+ "), 135, y, F(POP, 46), (40, 40, 40), 830, lh=1.3) + 26
    brand(d, GREY); im.save(out, quality=92)

def probleme(c, out):
    im, d = base()
    d.text((W // 2, 130), "Problème / Solution", font=F(SER, 84), fill=PLUM, anchor="mm")
    card(d, (70, 240, W - 70, 700), fill=(255, 228, 232)); pill(d, "Le problème", 295, fill=RED, size=36, x=270)
    para(d, c["pb"], 0, 400, F(POP, 56), PLUM, 840, "ma", 1.3, cx=W // 2)
    card(d, (70, 760, W - 70, 1220), fill=(228, 245, 236)); pill(d, "La solution", 815, fill=GREEN, size=36, x=270)
    para(d, c["sol"], 0, 920, F(POP, 56), PLUM, 840, "ma", 1.3, cx=W // 2)
    brand(d); im.save(out, quality=92)

def nous_eux(c, out, titre=("Semelle d'origine", "Cloud 4D")):
    im, d = base()
    d.text((W // 2, 120), c.get("tt", "Nous vs eux"), font=F(SER, 88), fill=PLUM, anchor="mm")
    for i, (x0, col, ttl, rows, mark, mc) in enumerate([(60, (240, 232, 236), titre[0], c["eux"], "✗", RED), (W // 2 + 15, (255, 228, 238), titre[1], c["nous"], "✓", GREEN)]):
        card(d, (x0, 200, x0 + W // 2 - 75, 1200), fill=col)
        d.text((x0 + (W // 2 - 75) // 2, 270), ttl, font=F(POPB, 40), fill=PLUM if i else GREY, anchor="mm")
        y = 370
        for r in rows:
            (tick if mark == "✓" else cross)(d, x0 + 50, y + 28, mc, 16)
            y = para(d, r, x0 + 96, y, F(POP, 42), PLUM, W // 2 - 220, lh=1.25) + 70
    brand(d); im.save(out, quality=92)

def nouveau_ancien(c, out):
    nous_eux({"tt": "Avant / Après", "eux": c["avant"], "nous": c["apres"]}, out, ("Avant", "Après"))

def tier(c, out):
    im, d = base(); d.text((W // 2, 110), c["titre"], font=F(SER, 86), fill=PLUM, anchor="mm")
    cols = {"S": (230, 90, 120), "A": (240, 150, 120), "B": (245, 200, 130), "C": (190, 200, 150), "D": (150, 170, 190)}
    y = 210
    for k, items in c["rows"]:
        d.rounded_rectangle([60, y, 190, y + 180], radius=26, fill=cols[k]); d.text((125, y + 90), k, font=F(POPB, 90), fill=WHITE, anchor="mm")
        card(d, (210, y, W - 60, y + 180), r=26, sh=False)
        para(d, items, 240, y + 45, F(POP, 42), PLUM, 780, lh=1.25)
        y += 205
    brand(d); im.save(out, quality=92)

def google(c, out):
    im, d = base((248, 248, 250)); card(d, (60, 120, W - 60, 260), r=70)
    d.text((120, 190), c["q"], font=F(POP, 46 if len(c["q"]) < 28 else 38), fill=(40, 40, 40), anchor="lm"); mag(d, W - 140, 185)
    y = 330
    for s in c["sugg"]:
        mag(d, 105, y - 4, 11, GREY); d.text((160, y), s, font=F(POP, 42), fill=(60, 60, 60), anchor="lm"); y += 100
    card(d, (60, y + 40, W - 60, y + 520), fill=(255, 236, 244))
    d.text((W // 2, y + 130), c["rep"][0], font=F(SER, 92), fill=PLUM, anchor="mm")
    para(d, c["rep"][1], 0, y + 230, F(POP, 46), PLUM, 840, "ma", 1.3, cx=W // 2)
    brand(d); im.save(out, quality=92)

def bundle(c, out):
    im, d = base(); d.text((W // 2, 140), "Choisis ta formule", font=F(SER, 100), fill=PLUM, anchor="mm")
    rows = [("1 paire", "14,90 €", ""), ("2 paires", "24,90 €", "12,45 € la paire"), ("3 paires", "32,90 €", "10,97 € la paire")]
    y = 280
    for i, (a, b, s) in enumerate(rows):
        card(d, (80, y, W - 80, y + 230), fill=(255, 228, 238) if i == 2 else WHITE)
        d.text((140, y + 85), a, font=F(POPB, 58), fill=PLUM, anchor="lm"); d.text((W - 140, y + 85), b, font=F(POPB, 62), fill=ROSE, anchor="rm")
        if s: d.text((140, y + 160), s, font=F(POP, 36), fill=GREY, anchor="lm")
        if i == 2: pill(d, "Notre conseil", y, size=30, x=W - 270)
        y += 270
    pill(d, "Livraison offerte dès 29 €", 1180, size=40); brand(d); im.save(out, quality=92)

def hack(c, out):
    im, d = base(BEIGE); pill(d, "Astuce n°" + str(c["n"]), 180, size=46)
    para(d, c["t"], 0, 330, F(SER, 112), PLUM, 900, "ma", 1.05, cx=W // 2)
    para(d, c["s"], 0, 780, F(POP, 50), PLUM, 840, "ma", 1.35, cx=W // 2); brand(d); im.save(out, quality=92)

def raisons(c, out):
    im, d = base(); d.text((W // 2, 130), c["titre"], font=F(SER, 84), fill=PLUM, anchor="mm")
    y = 260
    for i, r in enumerate(c["l"], 1):
        d.ellipse([70, y, 160, y + 90], fill=ROSE); d.text((115, y + 45), str(i), font=F(POPB, 50), fill=WHITE, anchor="mm")
        y = max(y + 130, para(d, r, 195, y + 10, F(POP, 44), PLUM, 800, lh=1.25) + 40)
    brand(d); im.save(out, quality=92)

def sms(c, out):
    im, d = base((246, 246, 248)); d.text((W // 2, 90), c["nom"], font=F(POP, 40), fill=(40, 40, 40), anchor="mm")
    d.text((W // 2, 1225), "Conversation imaginée", font=F(POP, 28), fill=GREY, anchor="mm")
    y = 190
    for who, t in c["conv"]:
        f = F(POP, 42); lines = wrap(d, t, f, 640); h = len(lines) * 58 + 50; w = max(d.textlength(l, font=f) for l in lines) + 80
        x0 = 60 if who == "a" else W - 60 - w
        d.rounded_rectangle([x0, y, x0 + w, y + h], radius=44, fill=(228, 228, 234) if who == "a" else ROSE)
        for i, l in enumerate(lines): d.text((x0 + 40, y + 25 + i * 58), l, font=f, fill=PLUM if who == "a" else WHITE, anchor="la")
        y += h + 26
    brand(d, GREY); im.save(out, quality=92)

def sondage(c, out):
    im, d = base((255, 214, 226)); para(d, c["q"], 0, 200, F(SER, 112), PLUM, 900, "ma", 1.05, cx=W // 2)
    y = 700
    for o in c["o"]:
        card(d, (110, y, W - 110, y + 130), r=65); d.text((W // 2, y + 65), o, font=F(POPB, 50), fill=ROSE, anchor="mm"); y += 165
    d.text((W // 2, 1215), "Vote en commentaire", font=F(POP, 40), fill=PLUM, anchor="mm"); brand(d); im.save(out, quality=92)

# ---------- contenus (vrais éléments produit uniquement) ----------
C = {
 "mythe_vs_fait": (mythe, [
  {"mythe": "Pour être bien, une semelle doit être dure.", "fait": "Le confort, c'est une mousse douce qui garde la forme de ton pied.", "tx": "Mythe ou fait ? ☁️ Dis-moi en commentaire ce que tu en penses 👇"},
  {"mythe": "Il faut changer de baskets pour être plus à l'aise.", "fait": "Tu gardes tes baskets préférées et tu glisses un nuage dedans.", "tx": "Mythe ou fait ? 👟 Enregistre ce post pour plus tard 💾"},
  {"mythe": "Une semelle confort, ça se voit dans les baskets.", "fait": "Légère et discrète, elle se glisse sans que personne ne la remarque.", "tx": "Mythe ou fait ? 🌸 Partage à une amie qui hésite 💕"},
  {"mythe": "Le confort, ça coûte forcément cher.", "fait": "Dès 14,90 € la paire, et 10,97 € la paire en pack de 3.", "tx": "Mythe ou fait ? 🎀 Like si tu le savais ❤️"},
  {"mythe": "Il faut un modèle différent pour chaque paire de chaussures.", "fait": "Deux tailles, 35-39 ou 40-44, et ça se glisse dans toutes tes baskets.", "tx": "Mythe ou fait ? 👟 Ta pointure ? Dis-le-moi en commentaire 👇"},
  {"mythe": "Les semelles d'origine suffisent.", "fait": "Elles sont souvent plates. Une mousse douce change la sensation à chaque pas.", "tx": "Mythe ou fait ? ☁️ Tag une collègue debout toute la journée 🎀"},
 ]),
 "notes_iphone": (notes, [
  {"titre": "Ma journée debout", "lignes": ["+ Lever 6 h 30", "+ 10 h debout", "+ Pause midi (30 min)", "+ Glisser mes semelles nuage dans mes baskets", "+ Rentrer avec les pieds contents"], "tx": "Ma note du jour ☁️ Et toi, tu restes debout combien d'heures ? 👇"},
  {"titre": "Avant de sortir", "lignes": ["+ Clés", "+ Sac", "+ Baskets", "+ Semelles nuage dedans", "+ Bouteille d'eau"], "tx": "Ma checklist du matin 🎀 Enregistre-la 💾"},
  {"titre": "Pourquoi je les adore", "lignes": ["+ Mousse douce et légère", "+ Elles gardent la forme de mon pied", "+ Dessus respirant", "+ Elles vont dans toutes mes baskets"], "tx": "Ma petite liste ✨ Like si tu aimerais les essayer ❤️"},
 ]),
 "probleme_solution": (probleme, [
  {"pb": "Des semelles d'origine plates, qui ne donnent aucune douceur.", "sol": "Une mousse nuage douce, légère, à glisser dans tes baskets.", "tx": "Problème ➜ solution ☁️ Enregistre ce post 💾"},
  {"pb": "Des baskets que tu adores, mais pas assez confortables.", "sol": "Tu les gardes et tu ajoutes un nuage sous tes pieds.", "tx": "Tu te reconnais ? 🥹 Dis-moi en commentaire 👇"},
 ]),
 "nous_vs_eux": (nous_eux, [
  {"eux": ["Plate et fine", "Aucune douceur", "On l'oublie jusqu'au soir"], "nous": ["Mousse douce et légère", "Garde la forme du pied", "Dessus respirant"], "tx": "Semelle d'origine vs Cloud 4D ☁️ Tu choisis laquelle ? 👇"},
 ]),
 "avant_apres": (nouveau_ancien, [
  {"avant": ["Baskets plates", "Journée debout", "Pieds fatigués à 17 h"], "apres": ["Baskets + nuage", "Même journée", "Un confort doux à chaque pas"], "tx": "Avant / après ✨ Like si tu es debout toute la journée ❤️"},
 ]),
 "tier_list": (tier, [
  {"titre": "Tier list du confort", "rows": [("S", "Mousse douce + légère (Cloud 4D)"), ("A", "Garder ses baskets préférées"), ("B", "Chaussettes épaisses"), ("C", "Semelle d'origine"), ("D", "Pieds nus sur le carrelage")], "tx": "Ma tier list ☁️ Tu la changerais comment ? 👇"},
 ]),
 "recherche_google": (google, [
  {"q": "semelles confortables baskets", "sugg": ["semelles confortables baskets femme", "semelles mousse mémoire de forme", "semelles à glisser dans les baskets", "semelles légères respirantes"], "rep": ("Cloud 4D", "Mousse douce, légère, à glisser dans toutes tes baskets. Dès 14,90 €."), "tx": "Tu cherchais ça ? 🔍 Enregistre ce post 💾"},
 ]),
 "bundle": (bundle, [{"tx": "1, 2 ou 3 paires ? 🎀 Dis-moi en commentaire laquelle tu choisis 👇"}]),
 "astuce": (hack, [
  {"n": 1, "t": "Glisse la semelle dans la basket", "s": "Retire l'ancienne si tu veux, glisse la nouvelle, et c'est tout", "tx": "Astuce n°1 🎀 Enregistre-la 💾"},
  {"n": 2, "t": "Une paire par basket", "s": "Garde une paire par modèle que tu portes le plus.", "tx": "Astuce n°2 🌸 Partage à une amie 💕"},
  {"n": 3, "t": "Choisis ta taille : 35-39 ou 40-44", "s": "Deux tailles, et ça se glisse dans toutes tes baskets.", "tx": "Astuce n°3 ✨ Ta pointure ? Dis-le-moi 👇"},
 ]),
 "raisons": (raisons, [
  {"titre": "5 raisons de les adorer", "l": ["Mousse douce et légère", "Elle garde la forme de ton pied", "Dessus respirant", "Elle se glisse dans toutes tes baskets", "Dès 14,90 €, livraison offerte dès 29 €"], "tx": "5 raisons ☁️ Laquelle te plaît le plus ? 👇"},
 ]),
 "sms": (sms, [
  {"nom": "Léa", "conv": [("a", "T'es debout depuis combien d'heures ?"), ("b", "Dix. Mais là c'est mieux"), ("a", "Pourquoi ?"), ("b", "J'ai glissé un nuage dans mes baskets"), ("a", "Donne-moi le nom !")], "tx": "Conversation imaginée 😄 Tag une amie à qui tu l'enverrais 🎀"},
 ]),
 "sondage": (sondage, [
  {"q": "Tu restes debout combien d'heures par jour ?", "o": ["0 à 4 h", "4 à 8 h", "Plus de 8 h"], "tx": "Dis-moi en commentaire 👇"},
  {"q": "Ta pointure ?", "o": ["35 à 39", "40 à 44"], "tx": "Ta pointure en commentaire 🦶"},
 ]),
}

# ---------- contenus supplémentaires (même règles : rien de faux, pas de lien, pas de santé) ----------
EXTRA = {
 "notes_iphone": [
  {"titre": "Ma routine du soir", "lignes": ["+ Rentrer", "+ Retirer les baskets", "+ Thé chaud", "+ Pieds au calme sur le canapé"], "tx": "Ma routine du soir 🌸 Et la tienne ? Dis-moi en commentaire 👇"},
  {"titre": "Idées cadeau", "lignes": ["+ Bougie", "+ Plaid doux", "+ Semelles nuage pour maman", "+ Chocolat chaud"], "tx": "Ma liste cadeaux 🎁 Tag la personne à qui tu les offrirais 🎀"}],
 "probleme_solution": [
  {"pb": "Des baskets plates qui ne donnent aucune douceur à chaque pas.", "sol": "Une mousse douce et légère qui garde la forme de ton pied.", "tx": "Problème / solution ☁️ Enregistre ce post 💾"},
  {"pb": "Tu n'as pas envie de racheter des baskets.", "sol": "Glisse un nuage dans celles que tu as déjà.", "tx": "Problème / solution 👟 Partage à une amie 💕"}],
 "nous_vs_eux": [
  {"eux": ["Une seule couche plate", "Aucune mousse douce", "On n'y pense jamais"], "nous": ["Mousse nuage 4D", "Légère et discrète", "Deux tailles : 35-39 ou 40-44"], "tx": "Nous vs eux ☁️ Tu choisis laquelle ? 👇"}],
 "avant_apres": [
  {"avant": ["Baskets du quotidien", "Semelle d'origine plate", "Sensation neutre"], "apres": ["Mêmes baskets", "Mousse nuage en plus", "Un confort doux à chaque pas"], "tx": "Avant / après ✨ Enregistre ce post 💾"}],
 "tier_list": [
  {"titre": "Tier list des astuces confort", "rows": [("S", "Glisser un nuage dans ses baskets"), ("A", "Alterner deux paires de baskets"), ("B", "Chaussettes douces"), ("C", "Marcher plus vite"), ("D", "Ne rien changer")], "tx": "Ma tier list des astuces ☁️ La tienne ressemble à quoi ? 👇"}],
 "recherche_google": [
  {"q": "semelles pour baskets", "sugg": ["semelles pour baskets femme", "semelles confort légères", "semelles nuage", "semelles discrètes"], "rep": ("Cloud 4D", "Mousse douce et légère, à glisser dans tes baskets. Deux tailles : 35-39 ou 40-44."), "tx": "Tu cherchais ça ? 🔍 Like si oui ❤️"}],
 "astuce": [
  {"n": 4, "t": "Teste-les dans tes baskets préférées", "s": "Glisse la semelle dans la paire que tu portes le plus souvent.", "tx": "Astuce n°4 👟 Enregistre-la 💾"},
  {"n": 5, "t": "Offre-en une à une amie", "s": "Un petit cadeau doux, dès 14,90 € la paire.", "tx": "Astuce n°5 🎁 Tag une amie à qui l'offrir 🎀"}],
 "raisons": [
  {"titre": "4 raisons de les adorer", "l": ["Elles sont légères", "Elles sont douces", "Elles vont dans toutes tes baskets", "Dès 14,90 € la paire"], "tx": "4 raisons ☁️ Laquelle te parle le plus ? 👇"}],
 "sms": [
  {"nom": "Camille", "conv": [("a", "Tu fais quoi ce week-end ?"), ("b", "Je me repose, j'ai les pieds contents"), ("a", "Ah bon ?"), ("b", "J'ai glissé un nuage dans mes baskets"), ("a", "Donne-moi le nom !")], "tx": "Conversation imaginée 😄 Tag une amie à qui tu l'enverrais 🎀"}],
 "sondage": [
  {"q": "Tes baskets préférées ?", "o": ["Blanches", "Noires", "Colorées"], "tx": "Dis-moi en commentaire 👇"}],
}
for _k, _v in EXTRA.items(): C[_k][1].extend(_v)

# ---------- lot 2 : contenus supplémentaires pour 30 publications par jour ----------
def _m(m, f, tx): return {"mythe": m, "fait": f, "tx": tx}
EXTRA2 = {
 "mythe_vs_fait": [
  _m("Les semelles, c'est seulement pour les sportifs.", "Elle se glisse dans toutes tes baskets, pour tous les jours.", "Mythe ou fait ? 👟 Dis-moi en commentaire 👇"),
  _m("Poser une semelle, c'est compliqué.", "Tu la glisses dans ta basket, et c'est tout.", "Mythe ou fait ? ☁️ Enregistre ce post 💾"),
  _m("Il faut des outils pour changer de semelle.", "Aucun outil : tu glisses la semelle dedans.", "Mythe ou fait ? 🎀 Partage à une amie 💕"),
  _m("Le confort se joue seulement dans la chaussure.", "La semelle compte aussi : une mousse douce change la sensation.", "Mythe ou fait ? 🌸 Like si tu le savais ❤️"),
  _m("Une seule paire suffit pour toutes mes baskets.", "Avec le pack de 3, tu as une paire par basket : 10,97 € la paire.", "Mythe ou fait ? 👟 Tag une amie qui a plusieurs baskets 🎀"),
  _m("La livraison coûte toujours cher.", "Elle est offerte dès 29 € d'achat.", "Mythe ou fait ? 📦 Enregistre ce post 💾"),
  _m("On ne peut pas changer d'avis après l'achat.", "Tu as 14 jours pour retourner ta commande.", "Mythe ou fait ? ✨ Dis-moi en commentaire 👇"),
  _m("Il n'existe qu'une taille pour tout le monde.", "Il y a deux tailles : 35-39 ou 40-44.", "Mythe ou fait ? 🦶 Ta pointure en commentaire 👇"),
 ],
 "notes_iphone": [
  {"titre": "Mon week-end", "lignes": ["+ Grasse matinée", "+ Marché", "+ Balade en baskets", "+ Semelles nuage dedans"], "tx": "Mon week-end ☁️ Et toi ? Dis-moi en commentaire 👇"},
  {"titre": "Check-list rentrée", "lignes": ["+ Agenda", "+ Sac", "+ Baskets préférées", "+ Un nuage dans chaque basket"], "tx": "Ma check-list 🎀 Enregistre-la 💾"},
  {"titre": "Petits plaisirs", "lignes": ["+ Café chaud", "+ Plaid doux", "+ Playlist douce", "+ Chaussons nuage"], "tx": "Mes petits plaisirs 🌸 Et les tiens ? 👇"},
  {"titre": "À offrir à Noël", "lignes": ["+ Pour maman : semelles nuage", "+ Pour ma soeur : bougie", "+ Pour mon amie : plaid", "+ Livraison offerte dès 29 €"], "tx": "Ma liste de Noël 🎁 Tag la personne à qui tu l'offrirais 🎀"},
  {"titre": "Jours de marche", "lignes": ["+ Baskets propres", "+ Semelles nuage", "+ Eau", "+ Bonne humeur"], "tx": "Prête pour la marche 👟 Like si tu marches beaucoup ❤️"},
 ],
 "probleme_solution": [
  {"pb": "Tu changes toujours de baskets sans trouver la douceur que tu veux.", "sol": "Garde les tiennes et ajoute une mousse nuage.", "tx": "Problème / solution 👟 Dis-moi en commentaire 👇"},
  {"pb": "Une semelle d'origine plate, qu'on oublie jusqu'au soir.", "sol": "Une mousse douce et légère, dès 14,90 €.", "tx": "Problème / solution ☁️ Like si tu te reconnais ❤️"},
  {"pb": "Tu ne sais pas quoi offrir à une amie.", "sol": "Offre-lui un nuage, dès 14,90 € la paire.", "tx": "Problème / solution 🎁 Tag une amie 🎀"},
  {"pb": "Tu hésites sur ta pointure.", "sol": "Deux tailles seulement : 35-39 ou 40-44.", "tx": "Problème / solution 🦶 Ta pointure en commentaire 👇"},
 ],
 "nous_vs_eux": [
  {"eux": ["Une seule paire", "Livraison payante", "Pas le temps de choisir"], "nous": ["Pack de 1, 2 ou 3 paires", "Livraison offerte dès 29 €", "Retours sous 14 jours"], "tx": "Nous vs eux 🎀 Tu choisis laquelle ? 👇"},
  {"eux": ["Dure à glisser", "Une seule taille", "Rien de doux"], "nous": ["Se glisse en un geste", "2 tailles : 35-39 / 40-44", "Mousse douce et légère"], "tx": "Nous vs eux ☁️ Enregistre ce post 💾"},
 ],
 "avant_apres": [
  {"avant": ["Baskets neutres", "Journée debout", "Sensation plate"], "apres": ["Baskets + nuage", "Même journée", "Une douceur en plus"], "tx": "Avant / après 🌸 Partage à une amie 💕"},
  {"avant": ["Semelle d'origine", "Aucune douceur", "On n'y pense pas"], "apres": ["Mousse nuage 4D", "Garde la forme du pied", "On la sent douce"], "tx": "Avant / après ☁️ Like si tu veux essayer ❤️"},
 ],
 "tier_list": [
  {"titre": "Tier list des cadeaux doux", "rows": [("S", "Semelles nuage (dès 14,90 €)"), ("A", "Plaid doux"), ("B", "Bougie parfumée"), ("C", "Chaussettes"), ("D", "Rien du tout")], "tx": "Ma tier list de Noël 🎁 La tienne ? 👇"},
  {"titre": "Tier list de mes baskets", "rows": [("S", "Celles avec un nuage dedans"), ("A", "Les blanches"), ("B", "Les noires"), ("C", "Les neuves"), ("D", "Celles qui restent au placard")], "tx": "Ma tier list 👟 Dis-moi la tienne en commentaire 👇"},
 ],
 "recherche_google": [
  {"q": "cadeau doux pour elle", "sugg": ["cadeau doux pour elle Noël", "cadeau femme confort", "semelles confort cadeau", "cadeau utile pas cher"], "rep": ("Cloud 4D", "Un cadeau doux et léger, dès 14,90 €. Livraison offerte dès 29 €."), "tx": "Tu cherchais un cadeau ? 🎁 Enregistre ce post 💾"},
  {"q": "taille semelles 35 40", "sugg": ["taille semelles 35 à 39", "taille semelles 40 à 44", "semelles deux tailles", "semelles pour toutes baskets"], "rep": ("Cloud 4D", "Deux tailles : 35-39 ou 40-44. Elle se glisse dans toutes tes baskets."), "tx": "Ta taille ? 🦶 Dis-moi en commentaire 👇"},
 ],
 "astuce": [
  {"n": 6, "t": "Choisis le pack de 3", "s": "10,97 € la paire, une paire par basket.", "tx": "Astuce n°6 🎀 Enregistre-la 💾"},
  {"n": 7, "t": "Offre-toi un moment doux", "s": "Une mousse douce, légère, dans tes baskets préférées.", "tx": "Astuce n°7 ☁️ Like si tu en as besoin ❤️"},
  {"n": 8, "t": "Profite de la livraison offerte", "s": "Dès 29 € d'achat, la livraison ne coûte rien.", "tx": "Astuce n°8 📦 Partage à une amie 💕"},
  {"n": 9, "t": "Retourne-les si tu changes d'avis", "s": "Tu as 14 jours pour retourner ta commande.", "tx": "Astuce n°9 ✨ Enregistre-la 💾"},
 ],
 "raisons": [
  {"titre": "3 raisons de les adorer", "l": ["Mousse douce et légère", "Deux tailles : 35-39 ou 40-44", "Livraison offerte dès 29 €"], "tx": "3 raisons ☁️ Laquelle te parle ? 👇"},
  {"titre": "5 idées pour t'offrir du confort", "l": ["Un plaid doux", "Un thé chaud", "Des baskets préférées", "Des semelles nuage", "Un moment pour toi"], "tx": "5 idées 🌸 Laquelle choisis-tu ? 👇"},
 ],
 "sms": [
  {"nom": "Inès", "conv": [("a", "On marche ce week-end ?"), ("b", "Oui, j'ai mes baskets avec un nuage dedans"), ("a", "Un nuage ?"), ("b", "Des semelles toutes douces"), ("a", "Montre-moi !")], "tx": "Conversation imaginée 😄 Tag une amie 🎀"},
  {"nom": "Maman", "conv": [("a", "Je cherche une idée cadeau"), ("b", "Des semelles nuage ?"), ("a", "C'est quoi ?"), ("b", "Une mousse douce à glisser dans les baskets"), ("a", "Bonne idée !")], "tx": "Conversation imaginée 🎁 Enregistre ce post 💾"},
 ],
 "sondage": [
  {"q": "Tu préfères quel moment ?", "o": ["Le matin", "L'après-midi", "Le soir"], "tx": "Dis-moi en commentaire 👇"},
  {"q": "Un nuage dans tes baskets ?", "o": ["Oui !", "Peut-être", "Pas encore"], "tx": "Vote en commentaire 👇"},
  {"q": "Plutôt thé ou café ?", "o": ["Thé", "Café", "Chocolat chaud"], "tx": "Dis-moi en commentaire 👇"},
  {"q": "Tu marches combien par jour ?", "o": ["Moins de 5 000 pas", "5 000 à 10 000", "Plus de 10 000"], "tx": "Dis-moi en commentaire 👇"},
 ],
}
for _k, _v in EXTRA2.items(): C[_k][1].extend(_v)

def main():
    rows = []
    for fmt, (fn, items) in C.items():
        for i, c in enumerate(items, 1):
            name = f"{fmt}_{i}.jpg"; fn(c, os.path.join(OUT, name)); rows.append([fmt, name, c["tx"]])
    with open(os.path.join(OUT, "calendrier_formats.csv"), "w", newline="") as f:
        w = csv.writer(f, delimiter=";"); w.writerow(["format", "fichier", "legende"]); w.writerows(rows)
    print(len(rows), "visuels")
if __name__ == "__main__": main()
