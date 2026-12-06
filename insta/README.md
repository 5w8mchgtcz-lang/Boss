# Signature Instagram (@nosleepinboy)

Reproduit le format de la vidéo de référence « POV: when you realize the end of social media is near » :

- **Légende POV** (optionnelle) en haut, blanche, grasse, centrée. `|` sépare les deux lignes.
- **Filigrane** : petit logo Instagram + `@NOSLEEPINBOY`, collé à la fin de la légende ;
  au milieu de la vidéo il passe à gauche (avec un éclair aux couleurs Instagram).
- **Écran de fin** (3,5 s ajoutées) : la dernière image se fige, se floute et s'assombrit,
  le logo Instagram apparaît au centre avec `@NOSLEEPINBOY`, passe au dégradé Instagram puis revient au blanc.
  Le son s'éteint en fondu.

```bash
pip install opencv-python-headless pillow numpy   # + ffmpeg
python insta/signature.py MA_VIDEO.mp4 SORTIE.mp4 --pov "POV: quand tu réalises|que la fin des réseaux approche"
```

Options : `--handle` (défaut `nosleepinboy`), `--pov-y 0.26` (hauteur de la légende : à remonter, ex. 0.115, si elle cache des éléments de la vidéo), `--switch 9.5` (seconde du saut à gauche, défaut : 55 % de la vidéo),
`--wm-y 0.73` (hauteur du filigrane à gauche, à baisser/monter si ça cache des sous-titres), `--outro 3.5`, `--crf 14`.
Contrôle rapide sans rendu : `--test 2 10 25 26` (planche d'images au lieu d'une vidéo).

Polices : Oswald et Poppins (licence OFL, `fonts/OFL.txt`).

Exemple (vidéo Shopify, `insta/demo/shopify_signature.mp4`) :
```bash
python insta/signature.py shopify_1080.mp4 insta/demo/shopify_signature.mp4 \
  --pov "POV : l'IA crée ton site Shopify|pendant que tu bois un cocktail" --pov-y 0.115 --crf 18
```

## Reel 4K (`reel4k.py`) : le montage de toutes les vidéos

**Toute nouvelle vidéo est montée avec cette méthode : voir `METHODE.md`.** Le style est validé, chaque vidéo a son plan JSON dans `plans/`.

Ce que fait le moteur (DA noir / rouge / or, vert pour l'argent) :
- sous-titres « un mot à la fois » identiques à `jarvis/soustitres2.py` (Instrument Serif, ombre douce, pop) ;
- hook d'ouverture et CTA « commente MOT » ;
- zooms d'emphase sur les mots forts, avec whoosh et hit ; 9 transitions variées (punch, whips, zoom, roll, glitch, flash, shake), jamais répétées d'affilée, chacune avec son bruitage ;
- lumière studio (key chaude sur le visage, contre-jour doré, clarté locale, bloom et reflets sur les lampes) ;
- 4K, avec agrandissement IA (Real-ESRGAN, `--sr`) quand le rush fait moins de 800 px de large ;
- voix débruitée (fontaine, vent), coupes recalées dans les silences pour ne jamais couper un mot (`qa_cuts.py` le contrôle) ;
- bruitages et musique Artlist, ducking, -14 LUFS ;
- B-rolls Artlist dans `clips/` (voir `BROLL_ARTLIST.md`) ;
- optionnel : effacement d'anciens sous-titres incrustés, mot par mot (seules les lettres, jamais la bouche).

```bash
bash insta/kit.sh $W                                              # paquets, polices, modèle IA ; sons : METHODE.md § 4
python3 insta/transcribe.py $W/rush.mp4 $W/tr                     # words.json + words.txt (indices, silences)
python3 insta/reel4k.py $W/rush.mp4 $W/tr/words.json $W/snd $W/fonts $W/out/planche.jpg --plan insta/plans/NOM.json --clips $W/clips --half --test 0.5 2 5
python3 insta/reel4k.py $W/rush.mp4 $W/tr/words.json $W/snd $W/fonts $W/out/reel_4k.mp4 --plan insta/plans/NOM.json --clips $W/clips --sr $W/sr/realesr-general-x4v3.onnx --rnn $W/sr/rnnoise.rnnn --jobs 2
python3 insta/qa_cuts.py $W/rush.mp4 $W/tr/words.json --plan insta/plans/NOM.json --rnn $W/sr/rnnoise.rnnn   # aucun mot coupé ?
```
