# Marche à suivre : créer une vidéo TikTok dynamique comme la vidéo « testostérone »

Ce guide décrit, étape par étape, comment la vidéo testostérone (V9/V10, 1080×1920, 30 fps, ~24 s) a été fabriquée à partir d'une vidéo face caméra, et comment refaire la même chose pour n'importe quelle autre vidéo.
Les scripts sont dans le dépôt GitHub, dossier `video_v9/` (prep, timing, audio, render).

---

## 0. L'idée en une phrase

On garde ta voix et ton image, on les **découpe dans les silences** pour garder un rythme rapide, on **détoure ta silhouette**, on met derrière elle des fonds animés / des plans B-roll, on ajoute des **sous-titres en majuscules avec mots clés en jaune**, des **effets de montage** (zoom, glitch, flash) et des **vrais bruitages** posés pile sur les mots clés, avec de la musique qui baisse quand tu parles.

Ce qui rend la vidéo « dynamique » :

| Levier | Comment |
|---|---|
| Rythme | coupes dans les silences, plans très courts (2 à 7 s), jamais plus de 2-3 s sans changement visuel |
| Mots clés | sous-titre 1 à 4 mots maximum, une seule ligne, mot clé en jaune, petit « pop » à chaque apparition |
| Impact | sur un mot clé : plan plein écran (zoom + séparation RVB + flash + bruitage) |
| Profondeur | silhouette détourée devant un fond animé ou un plan B-roll |
| Son | voix nettoyée, musique funk avec « ducking », whoosh / impact / pop / glitch calés sur les mots |
| Finition | léger grain, contraste, loudness -14 LUFS |

---

## 1. Deux façons de procéder

### A. Tu me confies le travail (le plus simple)
Tu m'envoies : la vidéo source + ce qui est demandé dans le « modèle de brief » de la section 9. Je lance tout dans mon environnement, je te montre un aperçu (images clés), tu choisis, puis je produis la version finale. Tu n'as rien à installer.

### B. Tu le fais toi-même sur ton PC
Il faut Python 3.10+, ffmpeg et les bibliothèques de la section 2, puis tu suis les étapes 3 à 8.

---

## 2. Matériel et outils

- **ffmpeg** (montage, encodage, mixage final).
- **Python 3.10+** avec : `numpy`, `scipy`, `opencv-python`, `pillow`, `onnxruntime`, `huggingface_hub`, `faster-whisper`.
- **Police** Inter ExtraBold (`Inter-ExtraBold.otf`). Les scripts pointent vers `/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf` : sur Windows ou Mac, change le chemin `FB` en haut de `render.py`.
- **Détourage** : modèle MODNet (téléchargé tout seul par `prep.py` via Hugging Face), tourne sur CPU.
- **Sons et clips** : abonnement Artlist (musique, bruitages, plans B-roll). Les aperçus du catalogue servent aux tests ; pour publier, télécharge les fichiers sous licence depuis ton compte.
- **Puissance** : le rendu est en CPU, ~4 processus en parallèle. Compte quelques minutes à une dizaine de minutes pour 24 s de vidéo.

---

## 3. Étape 1 : préparer la vidéo source

1. Filme en **vertical**, de face, bonne lumière, voix claire, peu de bruit de fond.
2. Parle avec des **pauses nettes** entre les phrases : ce sont elles qui servent de points de coupe.
3. Le **hook** (première phrase) doit être dans les 2 premières secondes et dire directement le bénéfice ou la promesse.
4. Garde un cadre **pas trop serré** (retour de Lucas sur la V8 : les plans trop serrés coupent le visage et les mains).

Convertis la vidéo en 30 fps si besoin :
```
ffmpeg -i source.mp4 -r 30 -c:v libx264 -crf 14 -c:a aac source30.mp4
```

---

## 4. Étape 2 : choisir les plans et détourer (`prep.py`)

1. **Repère les silences** pour couper : mesure l'énergie de la voix (ou ouvre la vidéo et note les temps). Une coupe tombe toujours dans un silence, jamais au milieu d'un mot.
2. Note chaque plan retenu : `(début en secondes, nombre d'images à 30 fps)`. Exemple de la V9 :
   `SEGS = [(1.78, 200), (23.12, 203), (35.78, 60), (38.21, 81), (41.08, 176)]`
   Ces plans sont mis bout à bout : la vidéo finale fait la somme (ici 720 images = 24 s).
3. Lance le détourage, qui extrait les images et calcule le masque de ta silhouette pour chaque image :
```
python3 -I prep.py source30.mp4 travail/
```
Résultat : `travail/frames/` (images) et `travail/matte.npy` (masques).

---

## 5. Étape 3 : transcription et sous-titres (`timing.py`)

1. **Transcris avec les mots horodatés** (faster-whisper) et enregistre `words.json`, une liste `[début, fin, mot]` :
```python
from faster_whisper import WhisperModel
import json
m = WhisperModel("small")
segs, _ = m.transcribe("source30.mp4", language="fr", word_timestamps=True)
json.dump([[w.start, w.end, w.word.strip()] for s in segs for w in s.words], open("words.json", "w"))
```
2. **Écris le texte corrigé** (Whisper se trompe sur les mots rares) et découpe-le en sous-titres de 1 à 4 mots, en MAJUSCULES, sur une seule ligne. C'est la liste `G` dans `timing.py` : pour chaque groupe de phrase, `(début réel de la voix, fin réelle, fenêtre whisper, texte, découpe)`.
3. **Recale sur la voix réelle** : Whisper dérive d'environ 0,3 s ; le script recale chaque groupe sur le début et la fin mesurés dans l'audio, puis répartit les mots (mélange du timing Whisper et d'une répartition au nombre de lettres).
4. **Déclare les événements sur mots clés** (ex. `add("plan1", "TA TESTOSTÉRONE", "TESTOSTÉRONE", dur=1.05)`). Types utilisés : `plan1` / `plan2` (plans plein écran), `ultime`, `check` (carte ✓), `porcs` (glitch), `toi` (petit zoom).
```
python3 -I timing.py words.json travail/timing.json
```
Résultat : `timing.json` avec les sous-titres, les mots et les événements.

Règles de sous-titres retenues : une seule ligne, 1 à 4 mots, majuscules, blanc avec gros contour noir, mots clés en jaune, apparition en « pop » (petit zoom de 0,17 s).

---

## 6. Étape 4 : le son (`audio.py`)

Le script fabrique toute la bande-son :
1. **Voix** : plans collés avec un fondu de 12 ms, filtre passe-haut (90 Hz), compression douce pour une voix présente.
2. **Musique** : un morceau funk Artlist (début du morceau, ~105 bpm) à faible volume, avec **ducking** : elle baisse de 60 % sous ta voix.
3. **Bruitages réels** posés pile sur les mots clés (le pic du son tombe sur le mot) : whoosh + impact sur les plans plein écran, whoosh long sur « ULTIME », pop (de plus en plus aigu) sur chaque carte ✓, glitch sur « PORCS », froissement de papier sur « TOI ».
4. **Loudness** : normalisation à -14 LUFS, -1,5 dBTP (niveau TikTok/Instagram).

Prépare un dossier avec les fichiers sons Artlist (`whoosh_xxx.aac`, `impact_xxx.aac`, `pop_xxx.aac`, `glitch_xxx.aac`, `paper_xxx.aac`, `funk_xxx.aac`), puis :
```
python3 -I audio.py source30.mp4 travail/timing.json travail/audio.wav travail/tmp dossier_sons_artlist/
```

Leçon : les premiers bruitages étaient **trop « cartoon »**. Choisis des sons réalistes (whoosh d'air, impact sourd, glitch discret) et garde-les à un volume bas (0,25 à 0,65).

---

## 7. Étape 5 : le rendu visuel (`render.py`)

Le rendu image par image fait, dans cet ordre :
1. **Ta silhouette** (masque flouté, bord net) devant un **fond** : soit ton fond d'origine, soit un plan B-roll Artlist (`sport`, `eau`, `fumer`, `boire`, `fastfood`…) placé derrière toi uniquement pendant le mot clé correspondant.
2. **Plans plein écran** sur les mots clés forts : zoom avant rapide (« pre »), arrivée avec zoom-flou + séparation RVB + tranches glitch + flash blanc, sortie avec un dernier glitch.
3. **Cartes ✓** (SPORT, BOIRE DE L'EAU…) qui apparaissent en haut avec un petit rebond.
4. **Sous-titres** en bas (y ≈ 1390), puis **flash** éventuel, puis **grain léger**.
5. **Micro-glitch** à chaque coupe entre deux plans.

Pour faire tes propres B-rolls, mets les clips Artlist (1080×1920 ou recadrables) dans `travail/clips/` avec les noms attendus, ou définis le dossier avec `CLIPS_DIR=...`.

Test rapide (quelques images en PNG pour vérifier le look avant de lancer le rendu complet) :
```
python3 -I render.py travail/ travail/timing.json out.mp4 150 160 2
```
Rendu complet (4 processus en parallèle) :
```
python3 -I render.py travail/ travail/timing.json travail/video_sans_son.mp4
```

---

## 8. Étape 6 : assemblage et export

```
ffmpeg -i travail/video_sans_son.mp4 -i travail/audio.wav -c:v copy -c:a aac -b:a 192k -shortest -movflags +faststart video_finale.mp4
```

**Checklist avant d'envoyer** :
- [ ] Chaque coupe tombe dans un silence (aucun mot coupé).
- [ ] Les sous-titres arrivent pile sur la voix (pas de décalage perceptible).
- [ ] Une seule ligne par sous-titre, rien ne dépasse de l'écran.
- [ ] Les bruitages tombent sur le mot clé, la musique baisse sous la voix.
- [ ] Niveau sonore autour de -14 LUFS, pas de saturation.
- [ ] Rythme : un changement visuel au moins toutes les 2 à 3 s.
- [ ] Les 2 premières secondes donnent envie de rester (hook).
- [ ] Aucune légende ni logo qui chevauche l'interface TikTok (bas et côté droit).

---

## 9. Modèle de brief à me copier-coller pour une nouvelle vidéo

```
Vidéo source : (pièce jointe)
Sujet / promesse du hook : ...
Durée visée : ... s (max 60 s)
Mots clés à mettre en jaune : ...
Moments à mettre en plein écran (3 max) : ... (ex. un chiffre, un mot fort)
Cartes ✓ ou illustrations à afficher : ...
B-rolls (Artlist ou générés) derrière moi : ...
Style : (sombre/rouge, néon, propre/blanc, ...)
Musique : (funk, trap, lo-fi, ...)
À éviter : plans trop serrés, bruitages cartoon, fond trop chargé
Budget max : ... $
```

Je te réponds avec : les images clés du rendu, le coût annoncé avant toute dépense, puis la vidéo.

---

## 10. Adapter les scripts à une autre vidéo

| Fichier | Ce qu'il faut changer |
|---|---|
| `prep.py` et `timing.py` | la liste `SEGS` (plans retenus) |
| `timing.py` | la liste `G` (texte corrigé, découpe des sous-titres) et les `add(...)` (événements) |
| `audio.py` | les noms des fichiers sons Artlist et la liste d'événements |
| `render.py` | `KEY` (mots clés en jaune), `SC` (couleurs/mots des fonds animés), `CLIPWIN` (B-rolls derrière toi), textes de `plan1` / `plan2` |

Limite actuelle : ces scripts sont écrits pour la vidéo testostérone (les plans et le texte sont dans le code). La prochaine amélioration utile est d'en faire un **outil générique** : un seul fichier de configuration (plans, texte, mots clés, événements) et une seule commande qui fait tout. Je peux le construire si tu veux.

---

## 11. Erreurs à ne plus refaire (retours de Lucas)

1. Plans trop serrés : garder un cadrage large.
2. Bruitages trop cartoon : sons réalistes uniquement.
3. Fond trop chargé qui bouffe la silhouette : fond plus calme, silhouette bien lisible.
4. Rythme trop lent : plus de coupes, plus de changements d'image.
5. Image qui ne change pas sur un bruitage : chaque whoosh doit correspondre à un changement d'image.
6. Toujours annoncer le coût avant de dépenser et montrer les choix (styles, qualités) quand il y a un doute.

---

## 12. Rappels de publication

- Format 1080×1920, 30 fps, ≤ 60 s pour un format court, loudness -14 LUFS.
- Pour les contenus générés par IA, active l'étiquette « contenu généré par l'IA » sur TikTok / Instagram / YouTube quand la plateforme le demande.
- N'utilise pas d'images générées ou de chiffres inventés comme « preuve » de résultats dans une publicité.
- Pour publier, utilise les musiques et sons téléchargés sous licence depuis ton compte Artlist (pas les aperçus avec filigrane).
