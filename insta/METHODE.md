# Méthode de montage des Reels @nosleepinboy

**Règle :** chaque vidéo que @nosleepinboy envoie est montée comme le Reel Shopify v3, qu'il a validé (« C'est magnifique »). Il n'y a pas besoin de lui redemander le style. On applique cette méthode, puis on lui envoie un aperçu.

Référence : `plans/shopify_cocktail.json`. Le rush faisait 65 s, le Reel en fait 34, découpé en 13 plans.

## 1. Le style validé (à ne pas changer sans qu'il le demande)

| Élément | Règle |
|---|---|
| DA | Noir nuit `#0B0A09`, rouge `#C8102E`, or `#C9A24A` et or clair. Le vert `#2FBF71` sert uniquement pour l'argent (marges, chiffre d'affaires). |
| Montage | Montage resserré, coupé dans les silences de la voix, avec un plan toutes les 1,5 à 3,5 s. On supprime les hésitations, les répétitions et les temps morts. Le Reel dure 25 à 40 s. |
| Sous-titres | Un mot à la fois, en Instrument Serif blanc, avec une ombre douce et un pop. C'est le rendu de `lucas_img` dans `reel4k.py` (copie exacte de `jarvis/soustitres2.py`). On ne le modifie pas. |
| Hook (0 → 3,4 s) | Un tag mono or sur fond noir (`HEURE · LIEU`, ou un chiffre). Ensuite 2 ou 3 lignes en Big Shoulders majuscules ivoire, avec le mot-clé sur un bandeau rouge. Il est accompagné d'un boom et d'un déclencheur photo. |
| CTA | « commente » / **MOT** en or géant / « je t'envoie le guide ». Il s'accompagne d'un riser, d'un boom et d'un déclencheur. Les sous-titres sont masqués pendant le CTA. |
| Signature | `@nosleepinboy` en mono or, en bas de l'image, sur toute la vidéo. |
| Zooms d'emphase | Ce qu'il aime le plus, il en veut beaucoup. Sur chaque mot fort, le cadre se resserre sec de 12 % en 2 images, avec un flou de mouvement, puis se relâche lentement. Le rythme est d'environ un zoom toutes les 2 s. Chaque zoom a son whoosh (whoosh3 et whoosh1 en alternance) et un petit hit. Il n'y en a jamais près d'une coupe ni pendant le CTA, et il faut au moins 0,7 s entre deux zooms. |
| Transitions | Elles varient à chaque coupe, jamais deux fois la même d'affilée (il a trouvé les premières trop répétitives). 9 types, chacun avec son bruitage : `punch` (zoom-blur +10 %), `whip_l`, `whip_r`, `whip_u` (filés avec flash doré), `zoom` (zoom traversant, whoosh inversé et boom), `roll` (bascule), `glitch` (séparation RVB, bandes décalées), `flash` (éclat photo), `shake` (secousse d'impact). Entre un visage et un B-roll, on tire parmi whip, zoom, glitch et roll. Un plan peut imposer la sienne avec `"tr": "glitch"` (transition qui ARRIVE sur ce plan). |
| Lumière | `studio_light` applique une key chaude sur le visage, un contre-jour doré et de la clarté locale. Le décor tombe dans le noir, avec du bloom et des reflets anamorphiques sur les lampes. Les B-rolls passent par `night_grade` (étalonnage nuit chaud). |
| Qualité | Sortie en 4K 2160x3840, x264 crf 16. Si le rush fait moins de 800 px de large, on ajoute `--sr` (agrandissement IA Real-ESRGAN et détails réinjectés en 4K). |
| Son | La voix est **débruitée** (fontaine, vent, rue : réduction spectrale, −12 dB de bruit dans les pauses, test d'intelligibilité à l'appui ; RNNoise à fond est trop agressif et abîme la voix), compressée, avec un expandeur qui ne remonte jamais le bruit des pauses. La musique Artlist (trap luxe sombre, instrumentale) est baissée sous la voix. Les bruitages sont calés sur l'image. Le mix est normalisé à -14 LUFS et -1,5 dBTP. |
| B-rolls | Il en faut 2 ou 3 par Reel, chacun de 1,4 à 2 s, sur ce qui se montre mieux que ça ne se dit : un produit, un chiffre, une page. Il veut la **banque d'images Artlist** (stock), avec des aperçus filigranés acceptés tant qu'on est en test. Il ne veut pas de génération IA. Si on n'a pas de stock, on prend les éléments déjà présents dans son compte Artlist. On ne dépense jamais de crédits sans annoncer le coût. |

## 2. Étapes pour une nouvelle vidéo

`W` désigne un dossier de travail, dans le scratchpad. `NOM` est un nom court pour la vidéo.

1. **Récupérer la vidéo.** Elle peut arriver en pièce jointe, par un lien ou par Google Drive. Copie-la en `$W/rush.mp4`. Si il donne un Reel déjà publié qui porte des sous-titres incrustés, demande-lui l'original : on peut nettoyer les sous-titres (voir `old_subs`), mais l'original est toujours meilleur.
2. **Préparer la machine :** `bash insta/kit.sh $W` installe les paquets, les polices et le modèle IA. Récupère ensuite les sons (§ 4) dans `$W/snd`.
3. **Transcrire :** `python3 insta/transcribe.py $W/rush.mp4 $W/tr` produit `words.json`, et `words.txt` avec les indices et les silences.
4. **Regarder le rush.** Fais une planche d'une image par seconde : `ffmpeg -i rush.mp4 -vf fps=1,scale=180:-1,tile=8x8 planche.jpg`, puis repère où se trouve le visage (`face`) et ce qui se passe à l'écran.
5. **Écrire `insta/plans/NOM.json`** en suivant § 3 :
   - choisis les plans, en coupant sur les silences de `words.txt` ;
   - écris le hook (§ 5) et le mot du CTA ;
   - liste 15 à 25 mots forts dans `emph` (préfixes en minuscules) ;
   - corrige la transcription dans `fix` ;
   - ajoute les bruitages de sens (`sfx`, `word_sfx`) ;
   - place les fenêtres B-roll.
6. **Contrôler les coupes (obligatoire) :** `python3 insta/qa_cuts.py $W/rush.mp4 $W/tr/words.json --plan insta/plans/NOM.json --rnn $W/sr/rnnoise.rnnn`. Chaque plan est retranscrit seul : un mot coupé au début ou à la fin ressort tronqué (`<- DÉBUT` / `<- FIN`). Les écarts sur un seul mot courant ou un chiffre viennent souvent de la retranscription courte, pas de la coupe : ne corrige que ce qui est réellement coupé. Pour un plan signalé « pas de silence » (voix enchaînée), essaie quelques valeurs de `a` ou `b` et retranscris-les.
7. **Faire un contrôle rapide** des images clés, sans rendu complet. La sortie doit être en `.jpg` :
   `python3 insta/reel4k.py $W/rush.mp4 $W/tr/words.json $W/snd $W/fonts $W/out/planche.jpg --plan insta/plans/NOM.json --clips $W/clips --rnn $W/sr/rnnoise.rnnn --half --test 0.5 2 5 ...`
   Regarde la planche et vérifie : le cadrage du visage, le hook lisible, aucun texte coupé, les B-rolls en place, le CTA. Corrige le plan et recommence.
8. **Lancer le rendu 4K** en arrière-plan. Avec `--sr`, il faut environ 1 h pour 34 s ; sans, environ 15 min.
   `SR_THREADS=2 python3 insta/reel4k.py $W/rush.mp4 $W/tr/words.json $W/snd $W/fonts $W/out/reel_4k.mp4 --plan insta/plans/NOM.json --clips $W/clips --sr $W/sr/realesr-general-x4v3.onnx --rnn $W/sr/rnnoise.rnnn --jobs 2`
9. **Vérifier et livrer :**
   - contrôle le fichier avec ffprobe (2160x3840, 30 i/s, durée attendue) ;
   - fais l'aperçu : `ffmpeg -i reel_4k.mp4 -vf scale=1080:1920:flags=lanczos -c:v libx264 -crf 18 -preset slow -c:a aac -b:a 192k -movflags +faststart reel_apercu_1080.mp4` ;
   - regarde quelques images aux moments de zoom ;
   - envoie l'aperçu ;
   - commit le plan, sans les médias, et pousse.

## 3. Le plan JSON

```jsonc
{
  "crop": [x0, y0, largeur],          // fenêtre 9:16 du mode "crop", en pixels du rush (pour sortir un élément du cadre)
  "face": [0.43, 0.64],               // visage par défaut dans le rush (fraction) ; à mesurer sur des images quadrillées
  "layout": {"sub_y": 0.765,          // hauteur des sous-titres (défaut 0.526) : sous le menton si le visage est bas
             "handle_y": 0.975,       // signature (défaut 0.828) ; le texte s'affiche environ 0,09 plus haut que cette valeur
             "key": 0.55},            // force de la key light (défaut 1) : baisser si le visage est déjà éclairé (selfie, lampadaire)
  "segs": [                           // plans, dans l'ordre du Reel
    {"a": 0.00, "b": 3.50,            // début / fin dans le rush (s), sur des silences
     "mode": "full",                  // "full" : plan entier ; "crop" : fenêtre crop ; "broll" : B-roll plein écran
     "z": 1.00,                       // zoom de base (1.06-1.10 pour resserrer)
     "w": [0, 11],                    // indices des mots dits dans ce plan (words.txt)
     "face": [0.20, 0.42],            // position du visage dans le cadre (fraction), pour la lumière et les zooms
     "clip": "produit", "still": true,// B-roll : <clips>/produit.mp4 (vidéo) ou .png (page qui flotte)
     "money": "62 %", "money_sub": "de marge",   // grand chiffre vert
     "check": true,                   // coche verte animée (« c'est envoyé »)
     "cta": 62.28,                    // instant (temps du rush) où le CTA apparaît
     "kill": [[x0, y0, x1, y1]],      // zones à effacer (logo, texte parasite), en pixels du rush
     "sfx": [{"s": "typing", "dt": 0.15, "g": 0.16, "max": 2.6},   // dt : après le début du plan
             {"s": "roulette", "t": 5.05, "g": 0.4}]}             // t : temps du rush ; align "peak" pour un whoosh
  ],
  "fix": {"22": "roulette.", "35": ""},          // corrections de la transcription ("" = fusionné avec le mot précédent)
  "hook": {"tag": "02:14 · MARSEILLE", "lines": [["UNE BOUTIQUE SHOPIFY", false], ["AVANT LA FIN DE", false], ["MON COCKTAIL", true]], "dur": 3.4},
  "cta": {"top": "commente", "word": "PROTOCOLE", "bottom": "je t'envoie le guide", "y": 0.20},   // y : hauteur du CTA (défaut 0.526), en haut si le visage est bas
  "emph": ["marseille", "cocktail", "business"], // mots forts : préfixes en minuscules
  "word_sfx": {"cocktail": {"s": "ice", "dt": 0.05, "g": 0.45}},
  "music": {"file": "music.aac", "start": 18.95, "gain": 0.26},   // start : on démarre sur le drop
  "look": "pro",                      // "pro" : rendu « filmé pro 4K » (fond flouté sombre, bokeh chaud, halo doré, liseré doré sur le sujet) ; défaut "studio". Demande --matte sr/modnet.onnx
  "plain": true, "push": 0,           // version SANS montage : prise continue, voix débruitée seule (ni zoom, transition, bruitage, musique, hook, CTA, sous-titres). push : push-in continu (défaut 0.025 ; 0 si plan segmenté)
  "subs": "sans",                     // sous-titres 1-3 mots en Montserrat gras (mot dit en or) ; défaut "serif" = Instrument Serif mot à mot
  "panels": [{"title": "Ton bilan", "y": 0.035, "t_end": 15.4,   // tableau animé en haut du cadre, une ligne par idée ; t = temps du rush où la ligne apparaît (juste après le mot)
              "rows": [{"t": 7.0, "label": "Le loyer", "val": "pas en entier", "kind": "bad"},
                       {"t": 12.95, "label": "Le ménage", "val": "à toi", "kind": "good"}]}],   // "bad" = croix rouge, "good" = coche or
  "tr_kinds": ["punch", "zoom", "whip_l"], "tr_every": 2,   // montage sobre : types autorisés, et une coupe sur 2 seulement avec transition (les autres : coupe franche)
  "retime": {"120": [32.90, 32.98]},   // corrige le temps d'un mot de la transcription (indice -> [début, fin])
  "old_subs": [{"t": [0, 10.36], "y": [0.475, 0.60], "scales": [0.46, 0.62]}]   // seulement si le rush a des sous-titres incrustés
}
```

Les clés qui commencent par `_` sont des commentaires et sont ignorées. Certains éléments sont automatiques, sans rien à écrire : boom et déclencheur à 0 s, whoosh à chaque coupe, cash et boom sur `money`, ping et cash sur `check`, riser et boom sur `cta`, whoosh et hit sur chaque zoom d'emphase.

## 4. Sons (Artlist, à récupérer dans chaque nouvelle session)

Le dépôt est public : on ne commit donc pas les sons Artlist.

Pour chacun, lance une recherche de bruitages Artlist avec la requête indiquée. Prends le résultat dont l'URL d'aperçu contient l'identifiant, puis télécharge-le avec `curl` dans `$W/snd/<nom>.aac`. Si l'hôte de l'aperçu est bloqué, ajoute-le aux hôtes autorisés de l'environnement.

| Fichier | Requête | Identifiant dans l'URL (titre) |
|---|---|---|
| whoosh1 | whoosh transition fast | `75548_575297` (Ninja Whoosh – Quick Stick Sway 02) |
| whoosh2 | whoosh transition fast | `52606_437535` (WOOSH Elastic) |
| whoosh3 | whoosh transition fast | `93801_686027` |
| boom | cinematic impact boom hit | `52892_438740` (Cinematic Transitions and Hits – boom 4) |
| hit | cinematic impact boom hit | `61402_495566` (Cinematic Impacts – Hit Trailer Drop 41) |
| ice | ice cubes glass clink cocktail | `48031_406743` (Pub Foley – Ice Glass Clink 1) |
| cash | cash register cha-ching sale | `85175_635992` (Ka Ching Cash Register 21) |
| riser | riser tension build up short | `900860_900805` (Short Riser Synthesized) |
| typing | laptop keyboard typing fast | `973200_973179` (Typing on laptop 10) |
| pop | phone notification ding soft | `962744_962665` (Pop Up 12) |
| ping | phone notification ding soft | `99172_719681` (Graphix – Bells 02) |
| shutter | camera shutter flash photo | `916547_916544` (Camera Shutter Chunky) |
| roulette | roulette wheel ball spinning | (propre au Reel Shopify) |
| music | recherche musique : « dark luxury trap night city confident », instrumentale, 80-150 BPM | « 808 », Elior Kojo Antwi, aperçu enregistré en `music.aac`. Règle `music.start` sur le drop. |

Un son propre à une vidéo (verre, moteur, foule…) s'ajoute de la même façon. Il est ensuite appelé par son nom dans `sfx` ou `word_sfx`.

## 5. Hook et CTA (formules des Reels à plus de 50 000 j'aime)

- **Hook** : un défi chronométré ou un contraste, en moins de 8 mots. Le mot-clé va sur le bandeau rouge. Exemples : « UNE BOUTIQUE SHOPIFY / AVANT LA FIN DE / MON COCKTAIL », « 0 € → 1 000 € / EN 7 JOURS », « J'AI LAISSÉ L'IA / GÉRER MON BUSINESS ». Le tag mono situe la scène, avec une heure et un lieu, ou une date et un chiffre.
- **CTA** : « commente [MOT] » et « je t'envoie le guide », avec un mot en majuscules lié à la vidéo (PROTOCOLE, GUIDE, SHOPIFY, IA…). On garde la phrase dite dans la vidéo si elle existe ; sinon on place le CTA sur ses derniers mots.
- **Les 3 premières secondes** doivent montrer l'action ou le lieu tout de suite, sans intro.

## 6. Pièges connus

- **Look « pro »** : il a été demandé quand le rendu « studio » faisait « trop naturel ». Détourage MODNet (`--matte sr/modnet.onnx`, installé par `kit.sh`), fond flouté et assombri, sujet détouré par un liseré doré. À proposer en option pour les anciens Reels. Plan modèle : `plans/menage.json` (avec montage) et `plans/menage_brut.json` (sans montage, 6 blocs contigus de 8 s pour paralléliser le rendu 4K).
- **Bruitages** : gain global `SFX_GAIN` = 0.62 (il l'a trouvé trop fort à 0.9).
- **Transcription** : `transcribe.py --model large-v3 --prompt "vocabulaire…"` ; le modèle medium se trompe sur l'argot. `--resume` du moteur reprend un rendu 4K interrompu (segments `.part.mp4`).

- **Mots coupés** : les temps de mots de whisper sont approximatifs (écart jusqu'à 0,25 s, surtout en début de mot). Le moteur recale donc chaque `a`/`b` du plan sur les silences réels de la voix (`snap_cuts`) : début 70 ms avant l'attaque, fin 70 ms après la chute, silence ≥ 90 ms avant un mot et ≥ 120 ms après (les « p », « t », « k » font des creux de 50-100 ms DANS un mot : « disci|pline »). Deux plans contigus restent contigus (son continu). Un plan peut garder ses temps avec `"nosnap": true`.
- **Fontaine / bruit de fond** : ne jamais passer RNNoise à fond sur le son du Reel (test : 6 plans sur 16 intelligibles, contre 10 sur la voix brute) ; il ne sert qu'à repérer les silences.

- On n'efface jamais une grande zone autour de la bouche. `old_subs` retrouve chaque ancien mot par sa forme exacte et n'efface que les lettres. Les rectangles `kill` sont réservés aux zones sans visage.
- La sortie de `--test` doit être un fichier `.jpg`.
- Un plan en mode `broll` sans fichier dans `clips/` affiche un fond bokeh de secours. Il vaut mieux mettre un vrai plan.
- Une vidéo de téléphone à 60 i/s, ou à cadence variable, est ramenée à 30 i/s automatiquement. La rotation des vidéos de téléphone est gérée automatiquement.
- **Selfie (visage bas dans le cadre)** : resserre les plans (`z` 1.12 à 1.26, en variant d'un plan à l'autre), place les sous-titres sous le menton (`sub_y` ≈ 0.77), le CTA en haut (`cta.y` ≈ 0.20) et baisse `key` (≈ 0.55). Modèle : `plans/lance_toi.json`.
- **Plusieurs rushs d'un même discours** : assemble-les d'abord en un seul `rush.mp4` (ffmpeg concat, 30 i/s), puis transcris le tout. Pour finir sur le CTA quand la vidéo s'arrête net, prolonge le dernier plan d'environ 1,5 s au-delà de la fin du rush : la dernière image est tenue.
- Le rush doit être vertical. Si ce n'est pas le cas, utilise `mode: "crop"` avec une fenêtre `crop` en 9:16.
- Avant publication, les sons, la musique et les B-rolls Artlist (aperçus filigranés) doivent être téléchargés sous licence.

## 7. Références mesurées (Reels business FR à 23-90 k j'aime, scrape Apify, 5 hashtags, 106 Reels)

Échantillon de 5 Reels (1 seul dépasse 50 k : 90 k ; les autres 23-40 k). Mesures : 720x1280 (la source IG, pas du 4K), -14 à -15 LUFS partout (comme nous), 0 à 22 coupes détectées en 10-70 s.
- **Le plus gros (90 k)** : un seul plan fixe, pas de coupe, pas de musique, lumière claire et neutre, **un graphique qui se construit à l'écran en suivant ce qu'il dit** (tableau « Ne dis pas / Dis plutôt », barres rouge/vert), puis sous-titres blancs gras en 1-3 mots avec ombre.
- **Les autres** : sous-titres blancs gras sans empattement, petits, centrés ; incrustations qui illustrent le propos (capture d'écran, appli Notes, tableau de bord) plutôt que des B-rolls cinéma ; une coupe toutes les 3-4 s seulement dans les formats longs (tutos).
- **Son** : voix seule, plancher très bas entre les phrases (-40 dB et moins), peu ou pas de musique, pas de série de bruitages.
- À retenir : ce qui fait la différence n'est pas le nombre d'effets, mais une **voix propre**, une **image nette** et **un visuel qui explique chaque idée forte** (tableau, chiffre, capture). Idées à proposer : incrustation « tableau qui se construit » et cartes « Notes » pour les listes, sous-titres 1-3 mots en option.

## 8. Look « pro » seulement avant un B-roll, et B-rolls = banque de stock Artlist

- Décision de l'utilisateur : le fond sombre flouté ne reste pas sur toute la vidéo. Le Reel garde le décor naturel, et `"pro_pre": 1.5` (plan) ne l'applique que dans les 1,5 s qui précèdent chaque B-roll (rampe de 0,35 s). `"look": "pro"` le remet partout (à éviter).
- B-rolls : **banque d'images/vidéos de stock Artlist**, dynamiques et liées au script. Pas de génération IA (il l'a refusée, 540 crédits le clip). La banque n'est pas interrogeable depuis la session (recherche chargée côté navigateur, derrière la connexion, aucun outil dans le connecteur) : l'utilisateur télécharge les clips (9:16 ou 16:9) et les dépose dans le Drive `broll-artlist` ; on les met dans `clips/<nom>.mp4`.
- Menage : `plans/menage_v3.json` attend `menage_cuisine.mp4` (« ménage » : mains qui nettoient un plan de travail), `canape.mp4` (« le canapé » : canapé de salon, couple, soirée) et `date_resto.mp4` (« activité / date » : dîner de couple au restaurant). Chaque clip : 2 s suffisent, mouvement de caméra visible.

## 9. Étude 2 : 10 Reels business à 110 k - 880 k j'aime (Apify) -> look « clean » (à utiliser par défaut)

Retour de l'utilisateur sur la DA sombre : « les effets visuels sont vraiment moches ». Mesures sur les 10 Reels (talking head, 100 k+ j'aime) contre notre rendu :

| | références | notre ancien rendu |
|---|---|---|
| luminosité moyenne (0-255) | 105 à 170 | 93 (le rush : 124) |
| saturation moyenne | 48 à 70 | 92 (le rush : 67) |
| vignette, bloom, grain, noirs écrasés | aucun | tous |
| transitions | coupes franches | glitch, roll, shake, flash, whip |
| sous-titres | sans-serif blanc gras, 4 à 6 mots, **seul le mot fort en jaune/rouge** | serif italique mot à mot |
| titre | texte en haut, parfois compteur ou chronomètre | bandeau rouge |

- **`"look": "clean"`** : exposition +5 %, un peu de lumière sur le visage, contraste doux, saturation naturelle, rien d'autre. C'est le défaut pour les nouveaux Reels. Le fond sombre flouté ne sert qu'avant un B-roll (`pro_pre`).
- **Montage** : coupes franches (`"tr_every": 99`), jump cuts avec zooms alternés, quelques zooms d'emphase seulement.
- **Sous-titres** : `"subs": "sans"`, `"subs_words": 4`, `"subs_hl": "emph"` (seuls les mots de `emph` en jaune).
- Modèle : `plans/menage_v4.json`. Le hook a un bandeau noir derrière la ligne blanche pour rester lisible sur un décor clair.
