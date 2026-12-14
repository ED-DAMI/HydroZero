# Protocole d'évaluation HydroZero

>  Responsable : Walid

## 1. Principes

1. **Une seule règle pour tous** : mêmes images, mêmes sorties brutes, mêmes métriques, même code (`src/evaluation/`).
2. **L'index est une chaîne de 5 caractères.** Aucun `zfill`, aucune conversion en entier avant le contrôle de format.
3. **Règle d'or : le test officiel ne sert ni à choisir un modèle, ni un hyperparamètre, ni un seuil, ni une calibration.** Il est évalué une seule fois par configuration figée.
4. **Les erreurs ne sont jamais masquées** : une sortie invalide ou absente compte comme une erreur. La correction humaine n'entre pas dans le benchmark.

## 2. Jeux de données

| Ensemble | Rôle | Utilisation autorisée |
|---|---|---|
| Train (≈ 85 % du train officiel) | Apprentissage | Entraînement, statistiques de normalisation |
| Validation (≈ 15 % du train officiel) | Sélection | Architecture, hyperparamètres, checkpoints, calibration, seuil τ, choix d'agrégation |
| Test officiel (2 000 images) | Évaluation finale | **Une fois**, configuration gelée |



## 3. Format des entrées

- **Référence** (`ref`) : chaîne qui respecte `[0-9]{5}`. Une référence invalide est un **bug de données** : l'évaluation s'arrête avec une `ValueError`.
- **Prédiction** (`pred`) : sortie brute du modèle, jamais modifiée. `None` si le modèle ne produit aucune sortie.
- Les CSV se lisent avec `dtype=str` et `keep_default_na=False`. Les prédictions s'écrivent et se relisent via `save_predictions_csv` et `load_predictions_csv` (cellule vide = `None`).
- Les listes `refs`, `preds` et `tags` sont **alignées ligne à ligne** sur le même ordre d'images. Vérifier `image_path` avant d'évaluer.

## 4. Métriques principales

| Métrique | Définition exacte | Cas particuliers |
|---|---|---|
| **Exact match (EM)** *(principale)* | Nombre d'index strictement identiques / N | Sortie invalide ou `None` = erreur |
| **Accuracy par position** | Pour chaque position 1 à 5 : chiffres corrects / N. La moyenne des 5 est rapportée aussi (`acc_mean`) | Sortie invalide ou `None` = faux **à chaque position** |
| **CER** | Σ distances de Levenshtein / Σ longueurs des références | `None` = chaîne vide (distance 5). Peut dépasser 1 |
| **Taux de format invalide** | Sorties hors `[0-9]{5}` (`None` inclus) / N | |

Levenshtein : insertion, suppression et substitution coûtent 1.

## 5. Métriques secondaires

| Métrique | Définition | Remarque |
|---|---|---|
| **Écart ±1** (`off_by_one`) | Images dont la prédiction, de **format valide**, diffère de la référence d'exactement 1 unité numérique / **N** | Le dénominateur est N (toutes les images). Ces lectures restent **fausses** en EM. `int()` n'est appelé qu'après validation du format. |
| **EM par tag** | EM sur les images où le tag vaut 1, avec l'effectif `n` du groupe | Voir §6 |

## 6. Analyse par tag de difficulté

- Tags : `blur`, `glare`, `half_digit`, `low_contrast`, `aligned`, `occluded` (`data/tags.csv`).
- Valeur **vide = inconnue** : l'image est exclue du groupe. Ce n'est pas un 0.
- Un groupe = les images dont le tag vaut 1. Les tags se chevauchent : **ne jamais additionner les effectifs** de plusieurs tags.
- EM d'un groupe vide : `None`.
- Les règles de tagging (importés, heuristiques, seuils) sont **gelées avant l'évaluation finale**.

## 7. Incertitude et comparaison de modèles

### 7.1 Intervalle de confiance (bootstrap)

- IC à 95 % par **bootstrap percentile** sur l'EM, 10 000 rééchantillonnages, seed 42.
- Pour des indicateurs 0/1, le nombre de succès d'un rééchantillon de taille n suit une loi Binomiale(n, p̂). L'implémentation tire directement cette loi : c'est équivalent au rééchantillonnage des images avec remise.
- L'IC mesure l'incertitude liée à **l'échantillon d'images**, pour un modèle donné.

### 7.2 Variabilité entre seeds d'entraînement

- Au moins **3 seeds** par modèle final.
- Rapport : **moyenne ± écart-type d'échantillon** (n − 1) sur les seeds (`aggregate_seeds`), pour EM, `acc_mean`, CER et taux invalide.
- Les rapports agrégés doivent avoir le même split et le même effectif.
- Un vote entre seeds est un **ensemble** : on le déclare comme tel et on mesure son coût réel.

### 7.3 Test de McNemar

- Compare deux systèmes sur les **mêmes images**, à partir des décisions exact / incorrect.
- `b` = A exact et B faux ; `c` = A faux et B exact.
- Si b + c < 25 : **test binomial exact bilatéral**. Sinon : **χ² avec correction de continuité**, (|b − c| − 1)² / (b + c), 1 degré de liberté.
- Si b + c = 0 : p = 1, méthode `none`.
- Les systèmes, l'agrégation et le seuil 25 sont **figés avant l'ouverture du test**.
- Fournir `ids_a` et `ids_b` (`image_path`) pour vérifier l'appariement.

## 8. Cycle d'évaluation

1. **Validation** : sélection de l'architecture, des hyperparamètres et des checkpoints. Évaluer autant que nécessaire (`--split val`).
2. **Gel** : architecture, poids, prétraitement, calibration, seuil τ, agrégation. Rien ne change ensuite.
3. **Test** : une exécution par configuration gelée.
4. **Rapport** : tableaux et figures issus **uniquement** des JSON de `experiments/`.

## 9. Garde-fou du test officiel

Sur `--split test`, `run_evaluation` exige `config_path` et exécute, dans cet ordre :

1. calcul de l'empreinte SHA-256 de la configuration (YAML + poids + `extra`) ;
2. `assert_test_allowed` : refus (`OfficialTestAlreadyUsedError`) si cette empreinte est déjà `completed` ;
3. évaluation et écriture de `AAAAMMJJ_modèle_test.json` (jamais écrasé) ;
4. `mark_test_completed` : verrouillage.

Conséquences :

- Un plantage **avant l'écriture** ne verrouille pas la configuration. La tentative reste tracée (`attempts`).
- Une exécution **terminée** verrouille la configuration, même si le résultat déçoit.
- Changer le seuil τ, les poids ou le YAML donne une **nouvelle empreinte**. Le garde-fou ne l'empêche pas : le registre garde la trace de **toutes** les configurations testées, et **le rapport doit les déclarer**.
- `experiments/test_runs.json` et les JSON de test sont **versionnés**. En cas de conflit de merge, garder les deux entrées.
- Le garde-fou est un filet de sécurité technique : il ne remplace pas la discipline de l'équipe.

## 10. Métriques de fiabilité *(à venir, P1, `selective.py`)*

| Métrique | Définition |
|---|---|
| Couverture | Lectures `proposed` / N |
| Risque sélectif | Incorrectes parmi les `proposed` / nombre de `proposed` (indéfini si couverture nulle) |
| EM parmi les propositions | Exactitude restreinte aux `proposed` |
| Erreurs acceptées sur N | `proposed` incorrectes / N |
| Taux de vérification approfondie | 1 − couverture |
| ECE, Brier | Calibration au niveau de l'index |

Les rapporter **ensemble** : EM global, EM parmi les propositions et couverture ne se substituent pas. Le seuil τ est fixé **sur validation**.

## 11. Coût et latence *(à venir, T19)*

Même CPU pour tous, batch 1, après échauffement. Distinguer inférence seule et pipeline de bout en bout. Rapporter **médiane et p95**, ainsi que le nombre de paramètres et la taille du fichier de poids. Consigner le matériel (CPU, RAM, OS) et les versions de bibliothèques.

## 12. Traçabilité à consigner pour chaque run

Seed, résolution d'entrée, batch, versions (Python, PyTorch, bibliothèques), matériel, temps d'entraînement, nombre d'essais d'hyperparamètres (budget **comparable** entre modèles), empreinte de configuration.

