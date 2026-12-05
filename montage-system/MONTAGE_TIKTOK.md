# MONTAGE TIKTOK « MOTIVATION » — système de montage reproductible

Fichier de référence pour refaire une vidéo **de la même façon** : mêmes coupes dynamiques, même voix naturelle,
même lumière, mêmes sous-titres, même qualité 4K. Les scripts qui ont produit `tiktok_motivation_4k_v3.mp4`
sont dans `scripts/`. À lire en entier avant de commencer, puis suivre les étapes dans l'ordre.

> Statut honnête : tout ce qui est marqué ✅ a été fait et vérifié sur la vidéo v3.
> Ce qui est marqué 🧪 est une recette **pas encore testée** dans ce montage (musique, bruitages, call-to-action).

---------------------------------------------------------------------------------------------------

## 0. Ce que veut l'utilisateur (préférences apprises — à ne pas rediscuter)

Langue : français. Format : vertical TikTok 9:16, **2160×3840, 30 fps**, H.264, audio AAC −14 LUFS.

1. **Garder uniquement les moments forts.** Aucun blanc, aucun mot « bateau » (« Ah », « Les gars », « euh »),
   aucune phrase floue/incomplète. Mieux vaut une phrase en moins qu'une phrase douteuse.
2. **Ne jamais couper un mot.** Les coupes tombent dans un silence entre deux mots (voir §3).
3. **Voix naturelle**, jamais « robotique » (pas de RNNoise), peu de bruit de fond, rien d'autre que la voix.
4. **Pas de zones noires** : l'image remplit tout l'écran (plein cadre, pas de carte arrondie).
5. **Filtre alterné par « momentum »** : noir & blanc (réflexion / constat) ↔ rouge (action / urgence).
6. **Image éclairée tout du long**, « comme une lumière pro derrière la caméra » : luminosité du visage constante.
7. **Dynamique** : zoom d'entrée/sortie différent à chaque plan, léger tremblement, flash lumineux à chaque coupe.
8. **Sous-titres** : un mot à la fois. Style = celui de la vidéo de référence « copier-coller » (§6).
   Version « 3D blanc façon Apple derrière la tête » existe aussi (§6-B) mais **le dernier choix = style référence, devant la personne**.
9. Qualité : améliorer l'image (débruitage léger, netteté, grain film, bloom), sortie 4K.
10. Musique, bruitages, call-to-action : à ajouter **seulement après accord explicite sur le coût en crédits** (§8).
11. Toujours dire à l'utilisateur : les mots incertains, que la 4K est upscalée depuis du 720p, ce qui n'a pas été fait.

---------------------------------------------------------------------------------------------------

## 1. Pré-requis

Environnement cloud : le réseau par défaut bloque HuggingFace. Basculer sur un environnement qui autorise
`huggingface.co`, `fonts.googleapis.com`, `fonts.gstatic.com` (le GitHub des releases n'est pas toujours accessible).

```bash
pip install faster-whisper noisereduce opencv-python-headless onnxruntime pyrnnoise scipy pillow numpy
# ffmpeg >= 6 requis (filtres: hqdn3d, lutyuv, colorchannelmixer, blend, alphamerge, eq eval=frame)
```

Modèles / polices à télécharger (curl, `-L`) :

| Besoin | Source | Fichier |
|---|---|---|
| Transcription mot à mot | HF `Systran/faster-whisper-medium` (tout le dépôt) | `models/fw-medium/` |
| Détourage personne (matte) | `https://huggingface.co/Xenova/modnet/resolve/main/onnx/model.onnx` (26 Mo) | `models/matte/modnet.onnx` |
| Police sous-titres référence | Google Fonts « Newsreader » : `curl -A "Mozilla/5.0 Chrome/120" "https://fonts.googleapis.com/css2?family=Newsreader"` puis télécharger l'URL `.ttf` | `fonts/Newsreader.ttf` |
| Police 3D (option) | système : `/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf` | — |

Entrées attendues : un ou plusieurs clips « face caméra » (iPhone .mov, 720×1280 ou plus). Les scripts
supposent 2 clips nommés `a` et `b` (dossiers `a/a.wav`, `b/b.wav` = audio 16 kHz mono extrait de chaque clip).
Chemins des .mov : à éditer en haut de `scripts/assemble.py` et `scripts/mksrc.py` (`SRC`).

⚠️ Les scripts sont des **scripts de travail** : chemins relatifs au dossier courant (`HERE`), sous-dossier
`out5/` pour les sorties, liste de coupes `KEEP` écrite à la main pour *cette* vidéo (voir §3). Pour une nouvelle
vidéo, copier `scripts/` dans un dossier de travail, refaire `words.json`, réécrire `KEEP`.

---------------------------------------------------------------------------------------------------

## 2. Vue d'ensemble du pipeline

```
clips .mov ──► (1) words.py ──► words.json (mot, début, fin, confiance)
              (2) choix des moments forts (humain/Claude) ──► KEEP dans timeline2.py
              (3) timeline2.py ──► out5/timeline.json  (coupes sur silences, calées sur 30 fps)
              (4) assemble.py ──► out5/raw48.wav (voix brute assemblée)   + verify.py (aucun mot coupé ?)
              (5) voice.py ──► out5/voice_nat.wav
              (6) mksrc.py ──► out5/src5.mp4 (vidéo assemblée 720p, image-par-image alignée avec la timeline)
              (7) prep.py ──► matte5.mkv, face_center.npy   (silhouette)   [+ première lumière, remplacée par 7c]
              (7b) skin.py src5.mp4 ──► skin_src5.mp4.npy   (luminosité de la peau, image par image)
              (7c) relight2.py ──► out5/src5_lit3.mp4        (lumière constante)
              (8) sub6.py ──► out5/subs6/%05d.png            (sous-titres, 1 PNG RGBA par image)
              (9) build6.py ──► out5/graph6.txt ; ffmpeg ──► picture6.mp4 (4K gradé + sous-titres)
              (10) mux voix ──► final_4k.mp4 ; (11) vérifications ; (12) commit + aperçu
```

Durées mesurées (CPU cloud, 28,7 s de vidéo) : matte ≈ 5 min, sous-titres ≈ 1–7 min, rendu 4K ≈ 10 min.
Toute commande > 2 min : la lancer en arrière-plan (`nohup … &`) et attendre un fichier-drapeau.

---------------------------------------------------------------------------------------------------

## 3. Choix des moments forts et coupes (étapes 1–4)

**Transcription** : `scripts/words.py` → `words.json` avec `word_timestamps=True`, `language='fr'`, beam 5,
`vad_filter=False`, `condition_on_previous_text=False`. Passer un **tableau numpy float32 16 kHz**
(passer un chemin plante avec une erreur `metadata_errors`). Whisper découpe les apostrophes en jetons
(`T` + `'as`) : `timeline2.py` les recolle (`'`/`-` collés au mot précédent) et fusionne « chaque »+« GPT » → « ChatGPT ».

**Sélection** (le jugement éditorial) — règles :
- Garder : accroche forte, question qui pique, constat, ordre d'action (« Lance-toi », « C'est maintenant »), chute.
- Jeter : amorces (« Ah », « Les gars »), répétitions molles, phrases coupées, tout mot avec probabilité faible
  (< 0.6) **dans le cœur d'une phrase** → vérifier à l'oreille/relecture ; en cas de doute, supprimer la phrase.
- Ordonner : accroche → problème → action → conséquence → appel final. Durée cible 20–35 s.
- Écrire `KEEP = [(clip, premier_mot_idx, dernier_mot_idx, 'bw'|'red'), …]` dans `timeline2.py`
  (indices de `words.json`). Alterner `bw`/`red` selon le momentum (constat = bw, ordre/urgence = red).

**Coupes sans casser les mots** (`timeline2.py`) :
- Les mots contigus (écart < 0,26 s) d'un même clip forment un groupe = une coupe ; un écart plus grand ⇒ le silence est supprimé.
- Début de coupe : milieu du dernier silence (≥ 25 ms, énergie < 15 % du 95ᵉ percentile) avant le premier mot,
  à ≤ 0,45 s ; sinon `début_mot − 0,03 s`. Fin de coupe : début du premier silence après le dernier mot (+ ≤ 50 ms) ; sinon `fin_mot + 0,06 s`.
- Durée arrondie **au-dessus** à l'image (30 fps) ⇒ timeline alignée à l'image.
- Fondu audio de 8 ms aux bords (`assemble.py`) pour éviter les clics.

**Contrôle obligatoire** : `python3 verify.py out5/raw48.wav` (re-transcrit l'audio assemblé). Le texte doit être la
phrase attendue, sans mot tronqué. Une probabilité basse sur le tout premier mot d'une coupe est normale ; un mot
*changé* (« de temps » → « d'autres fois ») doit être revérifié sur le clip d'origine (`words.json`, probabilité 0,99 = OK).

---------------------------------------------------------------------------------------------------

## 4. Voix (étape 5) — `scripts/voice.py`

Chaîne retenue (naturelle) :
1. Réduction de bruit **stationnaire** `noisereduce` : profil = 1/40ᵉ des trames de 50 ms les plus silencieuses,
   `prop_decrease=0.9`, `n_fft=2048`, `hop=512`, `time_mask_smooth_ms=60`, `freq_mask_smooth_hz=400`.
2. `highpass 70 Hz`, EQ doux : +1,2 dB @200 Hz (corps), +1,8 dB @3,2 kHz (présence), +2 dB shelf @9 kHz (air).
3. `acompressor` ratio 2:1, seuil −24 dB, attaque 12 ms, relâche 200 ms, makeup 1 ; `alimiter 0.89`.
4. Au mixage final : `loudnorm=I=-14:TP=-1.5:LRA=7`.

**À ne pas faire** (testé, mauvais) : RNNoise/`pyrnnoise` (coupe tout > 6 kHz de −16 dB ⇒ « robotique »,
même mélangé à 50 %), `afftdn`, `loudnorm` en mode dynamique avant traitement (remonte le bruit), noise gate agressif,
double passe de débruitage. Mesure : SNR 14 → ~16,6 dB, parole conservée dans toutes les bandes (écart uniforme ≈ −3 dB avant gain).

---------------------------------------------------------------------------------------------------

## 5. Image : source, détourage, lumière constante, grade, dynamique

### 5.1 Source assemblée (`mksrc.py`) → `src5.mp4`
Une seule vidéo 720p (CRF 10) = concaténation des coupes (`trim`+`fps=30`+`trim=end_frame=n`). Chaque image de
`src5.mp4` correspond à la même image du son assemblé.

### 5.2 Détourage (`prep.py`)
MODNet ONNX, entrée 384×672 normalisée [−1,1], sortie redimensionnée 720×1280. Nettoyage : `smoothstep((a−0.30)/0.45)`,
plus grande composante connexe seulement (supprime les statues/passants), EMA temporelle 0,55/0,45 (remise à zéro à chaque coupe).
Sorties : `matte5.mkv` (gris, ffv1) et `face_center.npy` (centre du visage lissé par coupe).

### 5.3 Lumière « pro derrière la caméra » (`skin.py` + `relight2.py`)
⚠️ Ne pas mesurer la luminosité avec la médiane de tous les pixels `>55` du masque : biais (les cheveux entrent/sortent du seuil).
Mesure fiable = **médiane de luminance de la peau** : cœur du masque (`alpha>230`), 30 % supérieurs de la silhouette (tête),
pixels « chair » (`R > B+15`) et `Y > 60`.
- Gain par image = `165 / peau_lissée` (gaussienne σ=6 images **dans chaque coupe**), borné [0,85 ; 1,5] ; genou doux > 0,78 (tanh) pour ne pas cramer.
- Lumière frontale : gaussienne centrée sur `face_center` (σx = 0,55·L, σy = 0,60·L), force `0,05 + 0,07·alpha`, teinte chaude (B 0,91 / G 0,97 / R 1,0), écran (`1−(1−x)(1−k)`).
- Remontée des ombres : `x += 0,05·(1−x)³`.
Résultat v3 : luminosité peau moyenne par coupe 169–173 (écart ≤ 3 %), contre 145–163 avant.

### 5.4 Grade 4K (`build6.py` / `build5.py` → `graph6.txt`)
Chaîne par plan (découpé à chaque nouveau mot ≥ 36 images après le précédent, et à chaque coupe) :
`trim` → `hqdn3d=1.6:1.6:4:4` → `scale` (zoom animé, `eval=frame`, lanczos) → `crop 2160×3840` (tremblement amorti) → mode.

- **Zoom** : z₀ alterne 1,04 / 1,14 d'un plan à l'autre, `+0,05·t/durée` (push-in lent) ⇒ chaque coupe a un cadrage différent.
- **Tremblement à l'impact** : `x += 22·sin(53t)·exp(−9t)`, `y += 22·cos(41t)·exp(−9t)` (px, 4K).
- **Mode `bw`** : `format=yuv444p` + `LIFT` + chroma neutre (`u=v=128`).
- **Mode `red`** : même `LIFT` puis `colorchannelmixer=rr=1.38:gg=0.07:bb=0.11` (rouge dominant, bleu/vert résiduels).
- `LIFT = lutyuv=y='clip(128+(16+219*pow(clip((val-16)/219,0,1),0.86)-128)*1.12+2,16,235)'` (gamma 0,86, contraste ×1,12).
- **Flash de coupe** : `eq=brightness=0.12*Σ exp(−11(t−tᵢ))` (eval=frame) à chaque début de plan.
- **Bloom / lumière film** : copie 1/4 résolution, `curves 0/0 0.5/0 0.8/0.6 1/1`, `gblur σ=9`, remise à l'échelle, `blend screen 0.26`.
- **Grain** : `noise=alls=9:allf=t+u`.
- ⚠️ `blend` : forcer `format=gbrp` sur **les deux** entrées (sinon dérive magenta). Pas de vignette lourde (visage jaune/brûlé).
- Pas de zones noires : plein cadre, la source 9:16 est zoomée ≥ 1,04.

Rendu : `ffmpeg -i src5_lit3.mp4 -i matte5.mkv -framerate 30 -i subs6/%05d.png -filter_complex_script graph6.txt -map '[vout]' -t <durée> -c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p -r 30 picture6.mp4`
(le matte n'est pas utilisé avec le style référence ; il sert au style 3D « derrière la tête » de `build5.py`).

---------------------------------------------------------------------------------------------------

## 6. Sous-titres

### A. Style de référence « copier-coller » ✅ (choix final) — `scripts/sub6.py`
Copié de la vidéo de référence de l'utilisateur :
- **un seul mot à la fois**, minuscules telles que dites + ponctuation de Whisper (`demain,` `agir.`), apostrophe typographique ’ ;
- **blanc** (255,253,251), serif éditorial resserré : **Newsreader** (plus proche trouvée ; la police exacte du modèle est inconnue),
  taille calée pour que « produit » = 28 % de la largeur (≈ 203 px en 2160 de large), **crénage −0,035 em**,
  léger épaississement (`stroke ≈ taille/150`) ;
- **ombre très légère** : flou 0,018 em, décalage 0,012 em vers le bas, opacité 0,42 ;
- **position** : centre à **49 % de la hauteur**, centré horizontalement, **devant** la personne (pas de masque) ;
- **apparition en coupe franche**, sans animation ; le mot reste jusqu'au suivant (ou +0,3 s si pause > 0,45 s) ; démarre 30 ms avant la voix ;
- PNG RGBA en séquence (bande 2160×700) + liens physiques pour les images identiques ⇒ rapide.
À signaler à l'utilisateur : à 49 % le texte tombe sur le front/la bouche (comme dans le modèle) ; proposer de le déplacer.

### B. Style « 3D blanc façon Apple derrière la tête » ✅ (alternative) — `scripts/sub3d.py` + `build5.py`
Mots regroupés par 2 si ≤ 3 lettres ; police InterDisplay-ExtraBold (casse normale), blanc pur (jamais gris/chrome),
extrusion claire 250→206 vers le bas-droite (profondeur ≈ 8,5 % de la taille), halo blanc doux, ombre portée, reflet
(glint) diagonal à l'apparition, pop 0,78→1 en 4 images. Placé à 34–40 % de la hauteur ; la silhouette détourée repasse
**par-dessus** (`alphamerge` + `overlay`). L'utilisateur a rejeté le chrome gris → toujours blanc.

---------------------------------------------------------------------------------------------------

## 7. Mixage final et vérifications

```bash
ffmpeg -y -i picture6.mp4 -i voice_nat.wav -af loudnorm=I=-14:TP=-1.5:LRA=7 -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 23 -pix_fmt yuv420p -c:a aac -b:a 192k -ar 48000 -shortest -movflags +faststart final_4k.mp4
```
Contrôles à faire à chaque fois :
- `ffprobe` : 2160×3840, 861 images pour 28,7 s (= somme des `n` de `timeline.json`).
- Planche-contact (9 images réparties) : sous-titres lisibles, pas de dérive de couleur, pas de bandes noires, alternance bw/red conforme.
- Loudness ≈ −14 LUFS, crête ≈ −1,4 dBFS.
- `verify.py` sur la voix finale : même texte que prévu.
- Aperçu 1080p (≤ 32 Mo) : `ffmpeg -i final_4k.mp4 -vf scale=1080:1920 -c:v libx264 -crf 24 -c:a copy` → artefact ; livrer aussi le 4K en fichier.
- Livraison : copier dans le dépôt (nom versionné `tiktok_motivation_4k_vN.mp4`), commit avec les lignes d'attribution, push sur la branche de développement. **Ne pas créer de PR sans demande.**

---------------------------------------------------------------------------------------------------

## 8. Musique, bruitages, call-to-action 🧪 (recettes non testées dans la v3)

**Règle d'or : aucune dépense de crédits sans accord explicite** (afficher le coût avec `get_generation_cost` avant).

- **Musique** (Artlist) : `generate_music` (modèle Lyria 3 Pro, instrumental) ≈ **300 crédits** pour un titre ; ou `search_music`
  (catalogue existant). Le téléchargement des pistes du catalogue renvoyait 403 depuis le conteneur : préférer une
  génération (`download_generation`) ou demander à l'utilisateur de fournir le fichier. Style conseillé : cinématique/trap
  sombre, ~90–110 BPM, montée sur la partie rouge. Mixage : musique à −24 LUFS sous la voix, **ducking** avec
  `sidechaincompress` (voix = side-chain, seuil 0,03, ratio 8, attaque 5 ms, relâche 250 ms), coupure nette à la fin (fade 0,4 s).
  ⚠️ Ne jamais détourner l'accès (UA/référent usurpé) — refusé par l'environnement, inutile.
- **Bruitages** (`search_sfx`, clips du catalogue, pas de génération) : un *whoosh/hit* court (80–250 ms, −18 LUFS)
  sur **chaque coupe** (instants `flash.json`/`timeline.json`, c'est le même instant que le flash lumineux), un *riser*
  (1–2 s) avant le passage en rouge, un *impact* grave sur le mot-clé final. Cumuler au maximum 1 effet par coupe pour
  ne pas ajouter de « fonds sonores autres que la voix » (reproche déjà fait par l'utilisateur) ; faible niveau.
- **Call-to-action** (si détecté) : repérer dans `words.json` des formules type « abonne-toi », « lien en bio »,
  « commente », « suis-moi », « envoie », « partage », « rejoins ». Si présent : garder la phrase comme **dernière coupe**,
  mode `red`, mot-clé en sous-titre agrandi (+20 %), un *hit* SFX, et sur l'image finale ajouter un bandeau/pictogramme
  (flèche ↓, bouton « S'abonner ») dans la zone sûre TikTok. Si absent : ne rien inventer ; proposer à l'utilisateur une phrase.
- **Zones sûres TikTok** (1080×1920) : colonne de boutons à droite x ≳ 940, y ≈ 700–1420 ; légende à partir de ~75 % de la
  hauteur ; barre de recherche en haut ~12 %. Éviter tout texte ajouté dans ces zones.

---------------------------------------------------------------------------------------------------

## 9. Pièges connus (déjà rencontrés)

- `blend` en YUV ⇒ image magenta : toujours `gbrp` des deux côtés.
- Chaînes de filtres longues : utiliser `-filter_complex_script` (évite l'échappement shell).
- Une branche de `split` non consommée ⇒ « unconnected output » : la terminer par `nullsink`.
- Whisper : chemin de fichier ⇒ erreur ; fournir un tableau numpy. Chemin de modèle **absolu** dans `verify.py` (variable `FW_MODEL`).
- Rendu 4K : prévoir ~10 min ; utiliser `-preset veryfast`, `-crf 17`, puis remux final `slow -crf 23`.
- Les scripts de travail précédents (`build.py`, `build4k.py`, `build4k2.py`) ne sont plus utilisés (cartes arrondies, sous-titres serif Liberation, zones noires).
- La luminosité du visage doit être mesurée sur la peau, pas sur toute la silhouette (§5.3).
- Réseau : GitHub bloqué dans certains environnements → HuggingFace/Google Fonts à la place.
- La 4K est un agrandissement de sources 720p : améliorer par IA (Topaz/Flux upscaler via Artlist/Higgsfield) = coût inconnu à chiffrer avant ; le dire à l'utilisateur.

---------------------------------------------------------------------------------------------------

## 10. Utilisation rapide avec Claude

« Lis `montage-system/MONTAGE_TIKTOK.md`, puis monte ces clips comme la vidéo v3 : même coupes dynamiques, même voix,
même lumière, sous-titres style référence devant moi. » Claude doit alors : (1) installer les pré-requis §1,
(2) transcrire, (3) proposer la sélection des moments forts + alternance bw/red **avant** les longs rendus,
(4) suivre §3→§7, (5) faire les contrôles §7, (6) lister les doutes (mots incertains, upscale 720p, éléments 🧪 non faits).
Les paramètres à ajuster selon la demande : `KEEP`, `MODES`, `CENTER_Y`/`TRACK` des sous-titres, `T` (luminosité cible
de la peau, 165), `LIFT`, intensité du rouge (`rr=1.38`).
