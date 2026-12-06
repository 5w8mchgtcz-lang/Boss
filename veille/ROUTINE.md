# Routine du matin : veille Reels Instagram

Page à mettre à jour : artifact « Veille Reels du matin », slug `96bbae21-53e7-4b76-8ac8-0b4449d22035`.
Elle doit être publiée **avant 8 h (heure de Paris)**.

## Pour qui
Lucas, créateur qui débute sur Instagram (Reels uniquement). Il veut **uniquement** :
- des tutos sur Claude AI et les outils d'IA ;
- des conseils de motivation ;
tournés par de **vraies personnes**. **Jamais de vidéos générées par IA** (animations, personnages IA).
Il filme à l'iPhone, sans autre matériel pour l'instant (micro-cravate conseillé), lumière naturelle, export 4K.
Public francophone. Il génère aussi des images et vidéos par IA (Higgsfield, Muapi).

## Étapes
1. Code : `git fetch origin claude/gracious-lamport-uh0ur9 && git checkout -B claude/gracious-lamport-uh0ur9 FETCH_HEAD`
2. Outils : `pip install -q -r veille/requirements.txt` (si l'environnement ne l'a pas déjà fait).
3. Collecte : `python3 veille/veille.py` (≈ 10 min, ≈ 0,5–1 $ Apify ; la clé est injectée par le proxy).
4. Analyse de chaque vidéo téléchargée (liste `videos` de `veille/out/<date>/reels.json`) :
   `python3 veille/analyse.py veille/out/<date>/videos/<code>.mp4 veille/out/<date>/analyses/<code> --langue fr|en`
   (langue : champ `langue` du Reel, en minuscules ; `?` → ne pas passer l'option).
5. Pour chaque vidéo analysée, regarder vraiment `hook.jpg` et `plans.jpg` (outil Read) et lire les phrases
   de `analyse.json` en entier. Le texte écrit à l'écran prime sur la transcription.
6. Écrire `veille/out/<date>/fiches.json` sur le modèle de `veille/exemple_fiches.json`, une fiche par vidéo analysée,
   **en français**, avec seulement ces 4 éléments (Lucas veut pouvoir refaire la vidéo directement, rien de plus) :
   - `sujet` : de quoi parle la vidéo, en une phrase (préciser le format : face caméra, sketch, animation IA…) ;
   - `hook` : la phrase d'accroche traduite entre « », ou, si l'accroche est visuelle, la décrire en une phrase ;
   - `scenario` : les étapes dans l'ordre, une ligne chacune, avec le contenu réel (arguments, répliques, chute) ;
   - `cta` : l'appel à l'action exact (abonne-toi, commente, lien en bio…) ou « Aucun » s'il n'y en a pas.
   Aucun chiffre ni réplique inventés : seulement ce qui est dans la vidéo.
   Si les planches montrent une vidéo générée par IA, ou un sujet qui n'est ni un tuto IA ni un conseil de motivation,
   ne pas faire de fiche et mettre son code dans la liste `"_ecartes"` de fiches.json (il disparaît de la page).
7. Page : `python3 veille/page.py` → `veille/out/<date>/index.html`.
8. Publier : `get_artifact` sur le slug pour la version en ligne, puis `publish_files` avec
   `[{"as": "index.html", "path": "<chemin absolu>"}]`, `slug`, `base_version`, `label` = la date
   (et `shared_live` si `read` n'est pas `owner`).
9. Ne rien committer de `veille/out/`. Résumer en 3 lignes : nombre de Reels, coût, lien de la page.

Si aucune vidéo n'a pu être analysée, publier quand même la page (elle l'indique).
