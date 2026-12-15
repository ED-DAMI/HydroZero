# Tags de difficulté

Fichier : `notebooks/data/tags.csv` (une ligne par image, 13 867 images : 10 187 train, 1 680 val, 2 000 test).
Colonnes : `name, split, label, blur, low_contrast, glare, dark, half_digit`.
Génération : `notebooks/00_prepartion_data.ipynb`, cellule 7. Seuils : `notebooks/data/tags_thresholds.json`.
Distribution : `notebooks/data/tags_distribution.csv`.

Les labels (`label`) viennent des CSV de `data/splits` (étiquettes révisées du 04/12/2026) ; ils sont relus avec `dtype={"label": str}` pour garder les zéros initiaux.

## Taxonomie

| Tag | Définition | Mesure | Seuil (calculé sur le train) |
|---|---|---|---|
| `blur` | image floue | variance du Laplacien (niveaux de gris) | ≤ 107,78 (10 % les plus bas du train) |
| `low_contrast` | image peu contrastée | écart-type des niveaux de gris | ≤ 22,49 (10 % les plus bas) |
| `glare` | reflets | part de pixels saturés (niveau ≥ 250) | ≥ 0,02 (max entre le 95e centile et 0,02) |
| `dark` | image sombre | luminosité moyenne | ≤ 131,28 (5 % les plus bas) |
| `half_digit` | chiffre partiellement visible | annotation manuelle | sans objet |

Les seuils sont des percentiles du **train uniquement**, appliqués ensuite à val et test. Les proportions de val et test diffèrent donc de celles du train, et cet écart est une information.

## Distribution (en % des images de chaque split)

| split | blur | low_contrast | glare | dark | images |
|---|---|---|---|---|---|
| train | 10,0 | 10,0 | 3,6 | 5,0 | 10 187 |
| val | 10,4 | 10,5 | 3,8 | 4,3 | 1 680 |
| test | 3,2 | 3,5 | 1,0 | 4,6 | 2 000 |
| all | 9,1 | 9,1 | 3,2 | 4,9 | 13 867 |

Le test contient nettement moins d'images floues, peu contrastées ou avec reflets que le train. Le score sur le test peut donc être plus optimiste que sur des images réelles. En effectifs, le test compte environ 64 images `blur`, 70 `low_contrast` et 20 `glare` : les précisions par tag sur le test sont bruitées, il faut toujours donner les effectifs.

## `half_digit` : annotation manuelle

Seul un échantillon de **300 images** est annoté (100 par split, tirées au hasard avec `SEED = 42`). Les autres lignes restent vides, ce qui signifie « non annoté » et non « absence de demi-chiffre ».

Résultat : 61 / 100 (train), 59 / 100 (val), 58 / 100 (test).

Limite connue : la règle appliquée pendant l'annotation était « un chiffre est partiellement visible ». Elle regroupe deux situations : une roue entre deux positions, et un chiffre coupé par le bord de l'image. Quelques cas d'une roue clairement entre deux positions ont aussi été notés « normal ». Le tag doit donc être lu comme « chiffre partiellement visible » et pas comme « roue en rotation » ; son taux (environ 59 %) est une estimation sur 300 images, pas une mesure exacte.
Une première version du fichier d'annotation est `half_digit_manual.csv`.

## Remarque : images retournées

Plusieurs images du dataset sont retournées de 180° (observé sur environ 5 images sur 16 dans une galerie de contrôle). Ce n'est pas encore un tag. À prendre en compte dans les augmentations et dans l'analyse d'erreurs.

## Reproduire

1. Générer les splits : `uv run python -m src.data.splits --raw data/raw --out data/splits --seed 42`.
2. Exécuter les cellules 0 à 7 du notebook (la cellule 7 écrit `tags.csv`, les seuils et la distribution).
3. Exécuter la cellule d'annotation puis la cellule de fusion pour remplir `half_digit`. Attention : la cellule 7 remet `half_digit` à vide ; il faut relancer la fusion ensuite.
