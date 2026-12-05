# Routine du matin : veille Reels Instagram

Page à mettre à jour : artifact « Veille Reels du matin », slug `96bbae21-53e7-4b76-8ac8-0b4449d22035`.
Elle doit être publiée **avant 8 h (heure de Paris)**.

## Pour qui
Lucas, créateur qui débute sur Instagram (Reels uniquement), niche business en ligne, éducation, lifestyle, motivation.
Il filme à l'iPhone, sans autre matériel pour l'instant (micro-cravate conseillé), lumière naturelle, export 4K.
Public francophone. Il génère aussi des images et vidéos par IA (Higgsfield, Muapi).

## Étapes
1. Code : `git fetch origin claude/gracious-lamport-uh0ur9 && git checkout -B claude/gracious-lamport-uh0ur9 FETCH_HEAD`
2. Outils : `pip install -q -r veille/requirements.txt` (si l'environnement ne l'a pas déjà fait).
3. Collecte : `python3 veille/veille.py` (≈ 10 min, ≈ 0,5–1 $ Apify ; la clé est injectée par le proxy).
4. Analyse de chaque vidéo téléchargée (liste `videos` de `veille/out/<date>/reels.json`) :
   `python3 veille/analyse.py veille/out/<date>/videos/<code>.mp4 veille/out/<date>/analyses/<code> --langue fr|en`
   (langue : champ `langue` du Reel, en minuscules ; `?` → ne pas passer l'option).
5. Regarder vraiment `hook.jpg` et `plans.jpg` de chaque analyse (outil Read) et lire `analyse.json`
   (phrases, rythme, coupes, sons de confiance haute). Le texte écrit à l'écran prime sur la transcription.
6. Écrire `veille/out/<date>/idees.json` sur le modèle de `veille/exemple_idees.json` :
   - `resume` : le constat du jour en une phrase (avec un chiffre vrai) ;
   - `tendances` : 3–4 constats tirés des Reels du jour ;
   - `idees` : 5 idées de Reels **pour Lucas**, hook en français, déroulé seconde par seconde, montage
     (coupes, bruitages, texte), pourquoi ça marche (émotion), `inspire_par` = code d'un Reel du jour.
     Adapter, ne jamais recopier. Réalisables à l'iPhone ou en génération IA. Varier les formats.
   - `analyses` : pour chaque vidéo analysée : hook_phrase, hook_visuel, expression, camera, sons,
     structure (moment / quoi / emotion), a_refaire.
   - Aucun chiffre inventé : seulement ceux de reels.json et analyse.json.
7. Page : `python3 veille/page.py` → `veille/out/<date>/index.html`.
8. Publier : `get_artifact` sur le slug pour la version en ligne, puis `publish_files` avec
   `[{"as": "index.html", "path": "<chemin absolu>"}]`, `slug`, `base_version`, `label` = la date
   (et `shared_live` si `read` n'est pas `owner`).
9. Ne rien committer de `veille/out/`. Résumer en 3 lignes : nombre de Reels, coût, lien de la page.

Si aucun nouveau Reel ne dépasse le seuil, publier quand même la page (elle l'indique) avec des idées tirées des tendances de la semaine.
