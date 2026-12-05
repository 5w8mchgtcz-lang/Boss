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
