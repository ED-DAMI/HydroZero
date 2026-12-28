# 💧 HydroZero — Trustworthy AI for Automated Water Meter Reading

*Lecture automatique et validation humaine des index de compteurs d'eau à roues chiffrées, par vision artificielle.*

> **Every digit counts. Every drop matters.**

![Python](https://img.shields.io/badge/python-3.11-blue)
![PyTorch](https://img.shields.io/badge/PyTorch-deep%20learning-ee4c2c)
![OpenCV](https://img.shields.io/badge/OpenCV-vision-5C3EE8)
![Streamlit](https://img.shields.io/badge/demo-Streamlit-ff4b4b)
![Statut](https://img.shields.io/badge/statut-en%20d%C3%A9veloppement-orange)

`Computer Vision` · `Machine Learning` · `Deep Learning` · `OCR` · `Trustworthy AI` · `Human-in-the-Loop`

| Projet | Formation | Encadrant | Statut documentaire |
|---|---|---|---|
| Projet 12 — Apprentissage Automatique pour le traitement d'images | FST Mohammedia · IDSI3 · S5 · 2026–2027 | Pr. Adil CHAKHTOUNA | Prototype exécuté ; résultats et limites documentés ci-dessous |

> **📌 Statut de ce document.** Les sections « état vérifié », installation, utilisation et résultats décrivent le code et les essais réellement exécutés. Les sections méthodologiques et roadmap contiennent aussi des objectifs futurs ; ils sont signalés comme tels et ne doivent pas être lus comme des fonctionnalités livrées.

---

## Sommaire

- [État vérifié au 27 décembre 2026](#statuts)
1. [Présentation et vision](#presentation)
2. [Contexte métier et étude de cas](#contexte-metier)
3. [Problématique et objectifs scientifiques](#objectifs-scientifiques)
4. [Fonctionnalités et périmètre](#perimetre)
5. [Données et préparation](#donnees)
6. [Architecture du dépôt](#architecture)
7. [Pipeline d'inférence](#pipeline)
8. [Modèles et méthodologie](#modeles)
9. [Confiance et validation humaine](#confiance)
10. [Protocole expérimental et métriques](#evaluation)
11. [Analyse des cas difficiles](#analyse-erreurs)
12. [Résultats expérimentaux](#resultats)
13. [Application de démonstration](#application)
14. [Impact métier et scénario pilote](#impact-metier)
15. [Installation](#installation)
16. [Utilisation](#utilisation)
17. [Tests et reproductibilité](#tests)
18. [Limites, éthique et sécurité](#limites)
19. [Roadmap et organisation du binôme](#roadmap)
20. [Livrables et checklist finale](#livrables)
21. [Auteurs, références et licence](#references)

---

<a id="statuts"></a>

### Légende des statuts (utilisée dans tout le document)

| Statut | Signification |
|---|---|
| Implémentée | Le code correspondant existe dans le dépôt. |
| Prévue | La fonction est envisagée, mais n'est pas livrée dans le code actuel. |
| À COMPLÉTER | Un livrable ou une preuve demandée n'a pas été trouvé dans le checkout. |

Ces statuts décrivent la présence du code; ils ne signifient pas que chaque modèle dispose d'un checkpoint ou que chaque parcours a été retesté dans ce checkout.

### État vérifié au 27 décembre 2026

- **Objectif :** lire les cinq chiffres d'un compteur à roues depuis une image recadrée du Word-Wheel Water Meter Dataset.
- **Benchmark documenté :** quatre lecteurs comparés sur les 2 000 images de test à cinq chiffres. Le meilleur exact match consigné est **98,70 %** pour Wheel CNN; le tableau détaillé et les autres métriques figurent dans [Résultats expérimentaux](#resultats).
- **Application :** le dépôt comprend l'interface Streamlit, une API HTTP et un client Flutter. La disponibilité d'un lecteur dépend de la présence et de la compatibilité de son checkpoint.
- **Limites principales :** pas de détecteur entraîné livré; scores non calibrés; une graine par modèle; latences sur CPU à un thread; robustesse mesurée sur un sous-ensemble avec perturbations synthétiques. Le checkpoint ViT évalué utilise un pooling « zones », contrairement au mean pooling de `ViTMultiHeadReader`.
- **Vérifications logicielles :** la dernière exécution complète consignée dans ce README date du 19 décembre 2026 (196 tests dans l'environnement Python 3.11.9 isolé). Ce nombre n'est pas présenté comme une exécution du code actuel au 27 décembre.

Le détail des métriques est dans [Résultats expérimentaux](#resultats), les commandes dans [Installation](#installation) et [Utilisation](#utilisation), et les preuves du parcours API dans [`docs/website-validation-log.md`](docs/website-validation-log.md).

---

<a id="presentation"></a>

## 1. Présentation et vision

**HydroZero** lit l'index d'un compteur d'eau mécanique à partir d'une photo du *Word-Wheel Water Meter Dataset* et restitue **les cinq chiffres dans le bon ordre, zéros initiaux compris**. Le lecteur consomme un recadrage de l'afficheur; l'application permet de le régler avant l'inférence. Le projet combine traitement d'images et modèles de reconnaissance pour assister la lecture et permettre une vérification humaine.

> **Un système qui sait quand il sait, et qui demande de l'aide quand il ne sait pas.**

Le nom associe **Hydro** (eau) et **Zero** (préservation des zéros initiaux ; ambition de réduction des erreurs). Il ne promet ni « zéro erreur » ni « zéro gaspillage ».

### Trois principes directeurs

| Principe | Signification concrète |
|---|---|
| **Fiabilité avant couverture** | Une erreur silencieuse coûte plus qu'une vérification. Le système peut s'abstenir. |
| **Comparaison honnête** | Des méthodes de familles différentes, évaluées sur un protocole commun, sans favori décidé à l'avance. |
| **Prudence scientifique** | Aucun résultat revendiqué avant mesure ; test officiel jamais utilisé pour choisir. |

### Contrainte fondamentale : les zéros initiaux

L'index transmis par l'application est une chaîne de cinq caractères. Le pipeline appelle `format_reading`, qui complète avec des zéros à gauche une chaîne numérique de moins de cinq caractères; une valeur de plus de cinq chiffres ou non numérique est rejetée. Les modèles et fichiers de référence conservent les labels comme chaînes pour ne pas perdre les zéros.

| Vérité terrain | Prédiction | Interprétation |
|---|---|---|
| `00427` | `00427` | ✅ Exacte |
| `00427` | `427` | Complété en `00427` par la normalisation du pipeline |
| `00427` | `00428` | ❌ Incorrecte : dernier chiffre différent |

Cette normalisation de format ne prouve pas que le modèle a reconnu les zéros initiaux. Le benchmark évalue les sorties enregistrées des modèles et compte une séquence incorrecte comme une erreur.

### Traçabilité du cahier des charges

| Exigence de l'énoncé | Section | Livrable vérifiable | Statut |
|---|---|---|---|
| Lire une image recadrée et proposer l'**index complet** | [§7](#pipeline) | `src/inference/pipeline.py`, `src/inference/api.py` | Implémentée |
| **Cinq chiffres**, bon ordre, **zéros initiaux** | [§1](#presentation), [§9](#confiance) | `src/postprocessing/format.py`, `src/models/base.py` | Implémentée |
| Base **Word-Wheel**, sous-ensemble 5 chiffres et splits reproductibles | [§5](#donnees) | `src/data/splits.py`, CSV et manifeste versionnés | Implémentée |
| Repérer l'afficheur dans une photo entière | [§7](#pipeline) | Module de détection présent, poids de détecteur absents | Prévue |
| Comparer les modèles | [§8](#modeles), [§12](#resultats) | Benchmark commun de quatre lecteurs | Implémentée |
| Justifier formellement un choix de modèle | [§12](#resultats), [§20](#livrables) | Benchmark présent; ADR de décision absente | À COMPLÉTER |
| Analyser les relevés par difficulté | [§11](#analyse-erreurs) | Tags et exemples disponibles; métriques détaillées par tag absentes | À COMPLÉTER |
| **Démo côte à côte**, confirmation et correction | [§13](#application) | `app/streamlit_app.py` et application Flutter | Implémentée |
| Rapport **30 pages (+2)** | [§20](#livrables) | Le dossier `report/` contient des résultats, pas un rapport complet vérifié | À COMPLÉTER |
| **Présentation orale** + démonstration | [§20](#livrables) | Dossier `report/slides/` absent | À COMPLÉTER |
| **Code documenté** + instructions de lancement | [§15](#installation), [§16](#utilisation) | Ce README, `docs/` et commentaires/docstrings dans le code | Implémentée |

---

<a id="contexte-metier"></a>

## 2. Contexte métier et étude de cas

Lors d'une tournée de relève, un agent saisit manuellement des centaines d'index. Cette saisie est lente et source d'erreurs (inversion, chiffre oublié, zéro initial perdu), avec des conséquences en aval (factures contestées, régularisations).

> **⚠️ Étude de cas académique.** HydroZero s'inspire d'un processus de relève réel (par exemple celui d'une régie régionale comme la SRM Casablanca-Settat, dont la relève s'appuie sur une application mobile avec saisie d'index et photo, selon la [presse](https://aujourdhui.ma/economie/paiement-des-factures-la-srm-casablanca-settat-generalise-le-reglement-dans-toutes-ses-agences)). **Ce projet n'est pas réalisé en collaboration avec cette entreprise** : aucun accès à ses systèmes, données clients ou facturation ; ses performances actuelles et ses outils éventuels sont inconnus.

HydroZero se positionne comme une **brique IA complémentaire** : proposer un index à partir de la photo, signaler les lectures ambiguës, laisser l'agent confirmer, corriger ou reprendre la photo.

### Scénario pilote fictif

Une campagne de relève mensuelle dans un quartier fictif utilise des compteurs à cinq chiffres. L'agent photographie un compteur, consulte la proposition, puis confirme ou corrige. Un journal conserve la proposition initiale, la décision et l'index validé.

| Cas illustratif (fictif) | Index précédent | Proposition IA | Décision attendue |
|---|---|---|---|
| Lecture nette | `00410` | `00427` | Confirmer après contrôle visuel |
| Roue en transition | `00410` | `00428` (dernier chiffre incertain) | Vérifier ou reprendre la photo |
| Index incohérent | `00410` | `00395` | Vérifier lecture, identité du compteur, remplacement ou passage à zéro |

L'analyse de consommation (index précédent, alertes) est une **extension métier (P2)**, hors de la reconnaissance d'image. Les gains éventuels restent des **hypothèses** tant qu'ils ne sont pas mesurés ([§14](#impact-metier)).

---

<a id="objectifs-scientifiques"></a>

## 3. Problématique et objectifs scientifiques

**Question centrale.** *Comment reconnaître exactement les cinq chiffres d'un compteur d'eau mécanique dans des conditions de terrain dégradées, tout en identifiant les prédictions trop incertaines pour être proposées sans vérification approfondie ?*

| Question de recherche | Expérience | Critère |
|---|---|---|
| **RQ1** — Quelle famille de modèles est la plus fiable ? | Comparer HOG+SVM, OCR, CNN multi-têtes, CRNN+CTC | Exact match, CER, coût |
| **RQ2** — Quelles situations dégradent la lecture ? | Évaluation par tag ; ablations prétraitement / augmentations | Exact match par condition |
| **RQ3** — Peut-on détecter les erreurs avant validation ? | Calibration et politiques de rejet | Risque-couverture, erreurs acceptées |
| **RQ4** — Le modèle est-il exploitable sur poste standard ? | Latence, mémoire, taille | Latence CPU (médiane, p95) |
| **RQ5** *(option)* — Généralisation à des compteurs marocains ? | Évaluation externe sur photos locales autorisées | Exact match externe, décalage de domaine |

### Contributions et état actuel

- Benchmark commun de quatre lecteurs (CRNN, CNN multi-têtes, Wheel CNN et ViT), avec métriques, IC bootstrap et test de McNemar.
- Labels de cinq chiffres conservés comme chaînes dans les splits et le dataset; le pipeline complète les sorties numériques courtes avec des zéros à gauche.
- Galerie d'erreurs, précision par position et tags présents; analyse métrique exhaustive par tag **À COMPLÉTER**.
- Scores bruts, AURC/ECE et validation humaine implémentés; calibration probabiliste commune **prévue**.
- Applications Streamlit, API HTTP et Flutter présentes; l'afficheur doit être recadré manuellement.

---

<a id="perimetre"></a>

## 4. Fonctionnalités et périmètre

| Fonctionnalité | Statut | Portée actuelle |
|---|---|---|
| Import/capture d'une image et recadrage manuel de l'afficheur | Implémentée | Interface Streamlit et application mobile Flutter |
| Lecture de cinq chiffres, conservation du label en chaîne et validation du format | Implémentée | Plusieurs lecteurs; le pipeline complète les sorties numériques courtes avec des zéros à gauche |
| Inférence locale ou via API HTTP et catalogue dynamique de modèles disponibles | Implémentée | La disponibilité dépend des fichiers de configuration et des checkpoints présents |
| Affichage des scores bruts par chiffre et avertissement sous le seuil expérimental `0.60` | Implémentée | Le score n'est pas calibré et le seuil n'est pas présenté comme une probabilité |
| Confirmation ou correction humaine et historique | Implémentée | Historique Streamlit en mémoire de session; historique mobile local |
| Comparaison des lecteurs par évaluation et exports de prédictions | Implémentée | Résultats du benchmark enregistrés dans `report/benchmark/` |
| Calibration probabiliste commune des scores et seuil de décision validé | Prévue | AURC/ECE sont mesurés; aucune calibration commune livrée |
| Détection automatique sur photo entière | Prévue | Le module de détection existe, mais aucun checkpoint de détecteur n'est livré |
| Historique de consommation et alertes métier | Prévue | Pas de données historiques autorisées ni de module de consommation livré |

### Critères de livraison du MVP

- [x] Une image est chargée, recadrée et traitée par un lecteur disponible.
- [x] Le format de sortie de l'application est une chaîne de cinq chiffres, zéros initiaux compris.
- [ ] Les sorties numériques courtes sont actuellement complétées par le pipeline; elles ne sont pas rejetées comme invalides.
- [x] Au moins trois familles de modèles sont évaluées sur le même test commun.
- [x] Résultats, métriques et exemples d'erreurs sont enregistrés dans `report/benchmark/`.
- [x] L'application permet de vérifier et corriger une lecture.
- [ ] Commandes de lancement et tests essentiels vérifiés sur machine propre.

---

<a id="donnees"></a>

## 5. Données et préparation

### Source

- **Dataset :** *Word-Wheel Water Meter Dataset* (« A comprehensive dataset for word-wheel water meter reading under challenging conditions »).
  - Archive : <https://datadryad.org/dataset/doi:10.5061/dryad.7d7wm3860>
  - Article : [Zhao et al., *Scientific Data* 13, 479 (2026)](https://doi.org/10.1038/s41597-026-06809-z)
  - Code de validation technique des auteurs : <https://github.com/100000000Bo/water_meter_dataset_technical_validation_python_project>
- **Point de départ :** sous-ensemble à **cinq chiffres**, images recadrées sur l'afficheur, avec relevé exact.
- **Extension prévue :** localisation de l'afficheur sur photo entière. Le module de détection est présent, mais aucun checkpoint ni annotations de détection versionnés ne sont disponibles.

### Effectifs et provenance vérifiés

Le manifeste versionné indique le seed `42`, un ratio de validation de `0.15` et les effectifs suivants. Les CSV des splits contiennent les colonnes `image_path` et `label`; les labels sont lus comme chaînes de cinq chiffres.

| Split | Images | Usage |
|---|---:|---|
| Train | 10 187 | Apprentissage |
| Validation | 1 680 | Sélection et suivi pendant l'entraînement |
| Test officiel | 2 000 | Évaluation du benchmark |

Le manifeste indique qu'aucun label de train n'est partagé avec la validation et que 1 568 images de test ont un label présent dans le train officiel. Selon la définition des labels « vus », les nombres d'images de test sont différents :

| Définition d'un index vu | Vus | Inédits |
|---|---:|---:|
| Label présent dans `train.csv` seulement | 1 342 | 658 |
| Label présent dans `train.csv` ou `val.csv` (définition du rapport Wheel CNN) | 1 568 | 432 |

La seconde ligne correspond au champ `test_images_with_label_seen_in_train_official` du manifeste. Ces chiffres comptent les images de test dont le label appartient à l'ensemble indiqué.

### Organisation des données

```text
data/
├── raw/          # dataset d'origine (NON versionné)
├── processed/    # images prétraitées / redimensionnées (non versionné)
├── splits/       # train.csv, val.csv, test.csv + manifeste (versionnés)
└── ...
notebooks/
└── data/
    ├── tags.csv
    ├── tags_thresholds.json
    └── tags_distribution.csv
```

### Format des CSV de splits

| Colonne | Type | Description |
|---|---|---|
| `image_path` | str | chemin relatif de l'image |
| `label` | str | index sur 5 caractères, ex. `00427` |

> Toujours imposer `dtype={"label": str}` et valider le format. `keep_default_na=False` seul ne bloque pas l'inférence numérique.

```python
import pandas as pd

df = pd.read_csv("data/splits/train.csv", dtype={"label": str}, keep_default_na=False)
assert df["label"].str.fullmatch(r"[0-9]{5}").all()
```

### Tags de difficulté

Le fichier présent est `notebooks/data/tags.csv`; il contient `name`, `split`, `label`, `blur`, `low_contrast`, `glare`, `dark` et `half_digit`. Les seuils des tags automatiques sont consignés dans `notebooks/data/tags_thresholds.json`; la distribution par split figure dans `notebooks/data/tags_distribution.csv`.

Les tags `blur`, `low_contrast`, `glare` et `dark` sont obtenus par seuils calculés sur le train. `half_digit` est renseigné manuellement pour un échantillon de 300 images; les cases vides signifient « non annoté ». La taxonomie et ses limites sont documentées dans [`data/splits/tags.md`](data/splits/tags.md).

### Séparation train / validation / test

| Ensemble | Effectif | Rôle |
|---|---:|---|
| Train | 10 187 | Apprentissage |
| Validation | 1 680 | Sélection et suivi |
| **Test officiel** | 2 000 | **Évaluation finale uniquement** |

- Le manifeste fixe le seed à `42`, le ratio de validation à `0.15` et donne les SHA-256 des trois fichiers CSV.
- Les labels uniques de train et validation ne se recouvrent pas (`train_val_shared_labels: 0`).
- Les augmentations configurées pour l'entraînement sont appliquées aux échantillons de train; l'évaluation lit les images sans entraînement.
- **Règle d'or : le test officiel ne sert ni à choisir un modèle, ni un hyperparamètre, ni un seuil.**
- *Validation externe (option)* : échantillon de compteurs marocains **autorisés**, index doublement vérifiés, sans données personnelles, jamais utilisé pour le réglage.

### Analyse exploratoire (`notebooks/01_eda.ipynb`)

Dimensions, ratio d'aspect, luminosité, contraste, netteté · distribution des chiffres **par position** (fréquence de `0` en tête) · étiquettes suspectes (revue d'échantillon) · galerie par situation · vérification de l'hypothèse « 5 cases de largeur régulière » (utile à la baseline classique).

### Prétraitement et augmentations

| Étape | Candidats (comparés **sur validation** avant généralisation) |
|---|---|
| Redimensionnement | Taille fixe, conservation du ratio, padding |
| Contraste | Brut / CLAHE / gamma |
| Débruitage | Médian, bilatéral |
| Redressement | Estimation d'angle (Hough / moments) |
| Augmentations (train) | Flou gaussien et de bougé, reflets synthétiques, contraste, perspective, bruit JPEG |

Les augmentations **préservent le label** : pas de miroir horizontal ni de transformation changeant l'ordre de lecture.

---

<a id="architecture"></a>

## 6. Architecture du dépôt

Le dépôt utilise les imports `src.…` et des commandes Python par module; il n'expose pas de CLI installée nommée `hydrozero`.

```text
HydroZero/
├── app/                    # application Streamlit, pages UI, clients et API HTTP
│   └── ui/                 # Smart Scan, historique, laboratoires et navigation
├── artifacts/              # artefacts d'interface et de démonstration
├── configs/                # configurations YAML des lecteurs et évaluations
├── data/
│   ├── processed/          # données traitées
│   ├── raw/                # données source locales
│   └── splits/             # CSV et manifeste versionnés
├── docs/                   # documentation du modèle, API et interface
├── experiments/            # résultats et checkpoint Wheel CNN
├── mobile/
│   ├── lib/                # application Flutter et client HTTP
│   └── test/               # tests Flutter
├── models/                 # checkpoints CRNN, CNN, ViT et Wheel CNN suivis par Git
├── notebooks/              # EDA, préparation, entraînement et benchmark
│   └── data/               # tags et distributions
├── report/
│   └── benchmark/          # synthèse, prédictions, robustesse et confiance
├── src/
│   ├── data/               # dataset, splits et augmentations
│   ├── detection/          # détection facultative et recadrage
│   ├── evaluation/         # métriques, benchmark et analyse d'erreurs
│   ├── inference/          # pipeline et API HTTP
│   ├── models/             # lecteurs classiques, CNN, CRNN, ViT et TrOCR
│   ├── postprocessing/     # format, confiance et cohérence des roues
│   ├── preprocessing/      # transformations d'images
│   └── training/           # entraînement et analyses associées
└── tests/                  # 31 fichiers de tests Python unitaires et d'intégration
```

Les cinq checkpoints listés dans `models/` et `experiments/wheel_cnn.pt` sont suivis par Git. Les données brutes ne le sont pas. Les scripts d'entraînement et d'évaluation se trouvent dans `src/training/` et `src/evaluation/`; les notebooks apportent aussi des expériences qui ne sont pas toutes reproductibles par une commande CLI.

L'application Flutter comprend six fichiers de tests sous `mobile/test/`.

---

<a id="pipeline"></a>

## 7. Pipeline d'inférence

```mermaid
flowchart TD
    A[Photo ou image importée] --> B[Recadrage manuel dans l'application]
    B --> C[Décodage RGB]
    C --> D[Détecteur facultatif si configuré]
    D --> E[Prétraitement et redimensionnement du lecteur]
    E --> F[Modèle disponible]
    F --> G[Normalisation du format et cohérence des roues]
    G --> H[Lecture et scores bruts]
    H --> I[État de vérification dans l'interface]
    I --> J[Confirmation ou correction humaine]
    J --> K[Historique de session ou stockage mobile local]
    B -. "API HTTP" .-> E
```

`MeterReadingPipeline` lit l'image, applique le prétraitement configuré, exécute le lecteur, passe sa sortie par `format_reading` et applique la règle de cohérence des roues. Cette normalisation complète à gauche les chaînes numériques de moins de cinq chiffres. Le score global est la moyenne géométrique des scores par chiffre; il n'est pas calibré.

Dans Streamlit, les états enregistrés sont `pending`, `verified` et `corrected`. L'interface affiche un avertissement si le plus faible des cinq scores est inférieur à `0.60`; ce seuil est expérimental et ne constitue pas un statut probabiliste. L'application mobile conserve également la lecture et la décision localement. Le recadrage de l'afficheur est manuel; le détecteur ne peut être utilisé que s'il est configuré avec des poids, qui ne sont pas livrés.

Le modèle CNN multi-têtes évalué reçoit un recadrage RGB redimensionné en `48×160`; le Wheel CNN redimensionne en `60×200` puis découpe cinq cases. L'API de [`src/inference/api.py`](src/inference/api.py) expose `/health`, `/models` et `/predict`. L'API mobile et ses formats sont également décrits dans [`docs/frontend-prediction-adapter.md`](docs/frontend-prediction-adapter.md).

---

<a id="modeles"></a>

## 8. Modèles et méthodologie

### Modèles implémentés et évalués

| Modèle | Principe, entrée et sortie | Paramètres et fichier de poids du benchmark | Configuration et entraînement |
|---|---|---|---|
| **CRNN 5 chiffres (CTC)** | Image en niveaux de gris `32×128`; CNN puis BiLSTM; sortie séquentielle avec 10 chiffres et le symbole blank, décodage CTC en chaîne. | 8.188555 M paramètres; `32.791361` Mo. | `configs/crnn_ctc.yaml` et `uv run python -m src.training.train --config configs/crnn_ctc.yaml` entraînent le lecteur `crnn_ctc` actuel. Le benchmark utilise l'ancien checkpoint à niveaux de gris `models/CRNN_CTC_meilleur.pt`; la commande reproduisant exactement ce checkpoint est **À COMPLÉTER**. Les options `channels`, `lstm_layers` et `lstm_dropout` de ce YAML ne sont pas toutes consommées par le lecteur actuel. |
| **CNN multi-têtes (ResNet18)** | Image RGB `48×160`; ResNet18 et cinq têtes, chacune classant un chiffre parmi 10 classes; sortie de cinq chiffres. | 11.202162 M paramètres; `44.897987` Mo. | Configuration : `configs/cnn_multihead_strong_aspect_40ep.yaml`; entraînement : `uv run python -m src.training.train --config configs/cnn_multihead_strong_aspect_40ep.yaml`. |
| **Wheel CNN** | Image redimensionnée en niveaux de gris `60×200`, découpée en cinq cases `60×40`; petit CNN partagé, lecture dans les orientations normale et retournée de 180°; cinq classes de chiffre. | Largeur 16; 0.358026 M paramètres; `1.446088` Mo. | `configs/wheel_cnn.yaml` décrit l'adaptateur d'inférence. Entraînement CLI : `uv run python -m src.training.train_wheel --splits data/splits --out experiments/wheel_cnn.pt` (4 tours, 6 époques par tour, batch 128, seed 42 par défaut). Le JSON consigne 93,0952380952381 % d'exactitude de validation au meilleur tour. |
| **ViT multi-têtes (pooling zones)** | RGB `64×224`; backbone `vit_small_patch16_224`; grille de patchs agrégée en cinq zones horizontales, une tête à 10 classes par position. | 21.684914 M paramètres; `86.807781` Mo. | **À COMPLÉTER** pour la configuration et la commande reproduisant ce checkpoint avec pooling « zones ». `configs/vit_multihead.yaml` et `ViTMultiHeadReader` entraînent/utilisent le mean pooling, pas le pooling du checkpoint évalué. |

Les quatre lignes ont été évaluées sur le même test à cinq chiffres. Les lecteurs HOG-SVM, TrOCR et d'autres variantes ViT sont aussi présents dans `src/`, mais leurs résultats ne figurent pas dans ce benchmark commun. Le checkpoint ViT mesuré avec pooling « zones » ne doit pas être confondu avec le `ViTMultiHeadReader` du code d'inférence, qui fait un mean pooling des jetons de patch.

### Règle de cohérence des roues

`apply_rollover_consistency` corrige certaines séquences au voisinage d'une transition `9→0` quand les scores par chiffre satisfont les seuils codés. Le pipeline applique cette règle après `format_reading`; il ne conserve pas de champ `alternative_text` dans sa réponse. Cette règle ne garantit pas une lecture correcte et son effet dépend de la convention d'annotation.

### Entraînement et évaluation constatés

Le benchmark contient un checkpoint par architecture; il ne constitue donc pas une estimation multi-seed. Les configurations définissent les options de chaque entraînement, mais elles ne sont pas toutes identiques aux scripts/notebooks ayant produit les checkpoints du benchmark. L'architecture, le pooling et la provenance exacte doivent être distingués avant de prétendre reproduire un résultat.

---

<a id="confiance"></a>

## 9. Confiance et validation humaine

Les lecteurs produisent des scores bruts par position. Le pipeline calcule un score global par moyenne géométrique, mais ni ce score ni les scores softmax ne sont calibrés en probabilité que **l'index complet** soit correct. Le benchmark mesure leur comportement par AURC et ECE; ces diagnostics ne constituent pas une calibration appliquée.

### État de la confiance et de la décision

| Élément | Implémentation constatée |
|---|---|
| Score renvoyé | Score brut du modèle et scores par chiffre lorsque disponibles |
| Score global du pipeline | Moyenne géométrique des scores par chiffre |
| Avertissement de vérification | L'interface Streamlit avertit si le score minimum parmi les chiffres est inférieur à `0.60` |
| États de l'application | `pending`, `verified` et `corrected` |
| Calibration probabiliste commune | Prévue, non implémentée |

Le seuil `0.60` est expérimental; il n'a pas été calibré et ne donne pas une garantie de risque sélectif. L'API ne renvoie pas les états humains de Streamlit comme statut d'inférence.

### Validation humaine et traçabilité

Streamlit conserve la proposition initiale, les scores, la correction éventuelle et la décision dans l'historique en mémoire de session; l'historique est borné et perdu au redémarrage du serveur. L'application Flutter conserve son historique localement sur l'appareil. Les deux parcours permettent de confirmer ou corriger une lecture. Il n'existe pas de validation automatique pour la facturation.

### Cohérence métier

La règle codée de cohérence des roues modifie la chaîne de lecture dans le pipeline selon des seuils sur les scores. Elle ne renvoie pas simultanément la lecture brute et une alternative. L'historique de consommation et les alertes sur les index restent prévus et ne sont pas implémentés.

---

<a id="evaluation"></a>

## 10. Protocole expérimental et métriques

Le benchmark enregistré compare quatre lecteurs sur les 2 000 images du test commun à cinq chiffres. Les checkpoints comparés sont des entraînements uniques; le dépôt ne fournit pas de comparaison multi-seed.

### Protocole

1. Splits figés ([§5](#donnees)) ; mêmes images, mêmes règles d'évaluation, mêmes sorties brutes pour tous.
2. Hyperparamètres, checkpoints, calibration et seuils : **validation uniquement**.
3. Test officiel : évalué **une fois** par configuration finale gelée.
4. Les IC 95 % du rapport sont calculés par bootstrap, 10 000 tirages, seed `42`.
5. Les comparaisons appariées sont documentées dans le test de McNemar enregistré.
6. Le rapport indique CPU seul; les latences du benchmark ont été mesurées à un thread CPU, image par image après échauffement.

### Métriques principales (exigence du sujet)

| Métrique | Définition |
|---|---|
| **Exact match (EM)** — **métrique principale** | Index strictement identique / N. Sorties invalides ou absentes comptées comme erreurs. |
| **Accuracy par position** | Chiffres corrects à la position / N (sortie invalide = faux à chaque position). Rapporter aussi la moyenne des 5. |
| **CER** | Σ distances de Levenshtein / Σ longueurs des références. Sortie absente = chaîne vide. Peut dépasser 100 %. |
| **Taux de format invalide** | Sorties hors `[0-9]{5}` / N |

### Fiabilité et robustesse mesurées

Le rapport contient AURC, ECE, courbes risque-couverture/calibration et test de McNemar. La robustesse est évaluée sur 1 000 images au moyen de 10 perturbations synthétiques, chacune à trois niveaux. Il s'agit de mesures sur le test et non d'une calibration des sorties utilisée en production.

### Métriques secondaires d'analyse

Écart de ±1 unité (indicateur secondaire, uniquement sur formats valides ; ces erreurs restent fausses en EM) · erreur numérique absolue et erreur pondérée par position (**après** validation du format, index original conservé) · exact match par tag · coût (paramètres, taille, latence).

### Coût et latence

Les latences du tableau de benchmark sont des mesures CPU à un thread, une image à la fois après échauffement. Elles décrivent l'expérience enregistrée et dépendent de son environnement matériel et logiciel.

### Détails du banc de robustesse

Le fichier [`robustesse.csv`](report/benchmark/robustesse.csv) enregistre les scores par perturbation et niveau : flou, assombrissement, surexposition, contraste réduit, rotation, bruit gaussien, compression JPEG, marges ajoutées, rognage serré et basse résolution. Les perturbations sont synthétiques; ce test n'est pas une évaluation sur des photos de terrain indépendantes.

---

<a id="analyse-erreurs"></a>

## 11. Analyse des cas difficiles

Les tags d'images sont enregistrés dans `notebooks/data/tags.csv`; leurs définitions et limites sont détaillées dans [`data/splits/tags.md`](data/splits/tags.md). Les tags se chevauchent et `half_digit` n'est renseigné que sur un échantillon de 300 images.

### Taxonomie des situations

| Situation | Tag associé | Difficulté | Pistes |
|---|---|---|---|
| Chiffres nets | Aucun tag dédié | Cas nominal | Comparaison avec les images dégradées |
| **Zéros initiaux** (`00xyz`) | *(dérivé du label)* | Perte du zéro en sortie | Test de format, comparaison des conventions de sortie |
| **Chiffre partiellement visible** | `half_digit` | Annotation partielle; peut inclure chiffre coupé ou transition | Lire selon la définition prudente du tag |
| **Reflets** | `glare` | Occultation locale | Contraste local, reflets synthétiques |
| **Flou** | `blur` | Perte de contours | Flou en augmentation |
| **Faible contraste** | `low_contrast` | Chiffres peu visibles | CLAHE, contraste |
| **Image sombre** | `dark` | Faible luminosité moyenne | Comparaison selon le tag |
| **Inclinaison / recadrage imparfait** | Pas de tag présent dans le fichier | Désalignement | Non mesuré par les tags actuels |

### Artefacts d'analyse disponibles

- Les fichiers CSV de prédictions conservent la référence, la sortie, le score et le résultat par image pour chaque modèle évalué.
- [`images_difficiles.png`](report/benchmark/images_difficiles.png) fournit une galerie d'exemples difficiles; [`precision_position.png`](report/benchmark/precision_position.png) compare la précision des cinq positions.
- [`tests_mcnemar.csv`](report/benchmark/tests_mcnemar.csv) consigne les comparaisons appariées.
- Le dépôt ne contient pas de tableau de métriques complet par tag dans `report/benchmark/`; une telle analyse reste **À COMPLÉTER**.

Les images de test peuvent être soumises à des restrictions de diffusion; la galerie ne constitue pas une autorisation de republier les images du dataset.

---

<a id="resultats"></a>

## 12. Résultats expérimentaux

Le rapport daté du 22 décembre 2026 compare quatre modèles sur le test officiel commun de 2 000 images à cinq chiffres. Les intervalles à 95 % proviennent de 10 000 tirages bootstrap avec seed `42`. Les positions sont calculées depuis les CSV de prédictions; les séquences CRNN dont la longueur n'est pas cinq comptent comme incorrectes à chaque position.

| Modèle | Exactitude séquence | IC 95 % | Précision positions 1 / 2 / 3 / 4 / 5 | CER | Latence CPU (ms) | Taille fichier (Mo) |
|---|---:|---:|---|---:|---:|---:|
| Wheel CNN | 98,70 % | [98,15 %, 99,20 %] | 99,85 % / 99,75 % / 99,50 % / 99,60 % / 98,95 % | 0,42 % | 18,92022550009642 | 1,446088 |
| ViT multi-têtes | 98,35 % | [97,75 %, 98,90 %] | 99,80 % / 99,80 % / 99,80 % / 99,75 % / 98,85 % | 0,37 % | 74,98213450003277 | 86,807781 |
| CRNN 5 chiffres | 97,55 % | [96,85 %, 98,20 %] | 99,15 % / 99,10 % / 99,10 % / 99,10 % / 97,65 % | 0,51 % | 48,984685999926114 | 32,791361 |
| CNN multi-têtes | 93,50 % | [92,40 %, 94,60 %] | 99,45 % / 99,25 % / 99,40 % / 98,90 % / 95,90 % | 1,38 % | 26,875463999999738 | 44,897987 |

Sources : [`synthese.csv`](report/benchmark/synthese.csv), les quatre CSV de prédictions et le [rapport complet](report/benchmark/rapport_benchmark.md). Le benchmark mesure une graine et un checkpoint par modèle; les résultats ne donnent pas de variance inter-graine.

Pour le Wheel CNN, [`experiments/wheel_cnn.json`](experiments/wheel_cnn.json) consigne l'entraînement en quatre tours; le meilleur exact match de validation est 93,0952380952381 %. Ce résultat de validation est distinct du score de test reporté ci-dessus.

### Robustesse

Le test de robustesse utilise 1 000 images, 10 perturbations synthétiques et trois niveaux par perturbation. Les colonnes résument la précision moyenne sur les perturbations et la chute relative consignées dans [`robustesse.csv`](report/benchmark/robustesse.csv).

| Modèle | Précision moyenne perturbée | Chute relative |
|---|---:|---:|
| Wheel CNN | 83,17666666666665 % | 15,72779466396489 % |
| ViT multi-têtes | 89,29666666666667 % | 9,066530889341473 % |
| CRNN 5 chiffres | 85,84666666666666 % | 11,680384087791496 % |
| CNN multi-têtes | 74,55333333333333 % | 19,92123165055497 % |

Ces nombres décrivent un sous-ensemble soumis à des perturbations synthétiques et ne mesurent pas la robustesse sur des photos de terrain indépendantes.

### Scores de confiance

Les scores sont non calibrés. AURC et ECE évaluent les scores produits; la couverture à 99 % correspond au seuil auquel la précision sélectionnée atteint au moins 99 % selon le calcul du rapport.

| Modèle | AURC | ECE | Couverture à 99 % de précision |
|---|---:|---:|---:|
| CRNN 5 chiffres | 0,014719848725008942 | 0,010731963455676952 | 0,3195 |
| CNN multi-têtes | 0,01052617110830317 | 0,04609605340361597 | 0,744 |
| Wheel CNN | 0,0006044880481477611 | 0,041071064206957754 | 0,9935 |
| ViT multi-têtes | 0,0009834387200468413 | 0,014780167549848486 | 0,9875 |

### Analyse des erreurs

Les prédictions image par image sont dans `report/benchmark/predictions_*.csv`; la galerie et la précision par position sont dans [`images_difficiles.png`](report/benchmark/images_difficiles.png) et [`precision_position.png`](report/benchmark/precision_position.png). Le test de McNemar est dans [`tests_mcnemar.csv`](report/benchmark/tests_mcnemar.csv). Une analyse chiffrée complète par tag de difficulté reste **À COMPLÉTER**.

---

<a id="application"></a>

## 13. Application de démonstration

```powershell
.\.venv-clean\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

### Fonctionnalités présentes et prévues

| Fonction | Statut | Détail |
|---|---|---|
| Importer une image, utiliser la caméra et régler le recadrage | Implémentée | Smart Scan Streamlit; capture et outil de recadrage Flutter |
| Choisir un modèle disponible et lancer une inférence | Implémentée | Lecteur local ou API; les checkpoints absents sont signalés |
| Afficher la proposition, les scores bruts et le temps mesuré | Implémentée | Le score est non calibré |
| Confirmer ou corriger les cinq chiffres | Implémentée | La lecture initiale est conservée à côté de la décision |
| Consulter, filtrer et exporter l'historique | Implémentée | Streamlit: mémoire de session, export CSV/HTML; mobile: stockage local |
| Comparer les modèles disponibles | Implémentée | Pages d'exploration Streamlit et comparaison des modèles API dans l'application mobile |
| Détecter automatiquement l'afficheur dans une photo entière | Prévue | Le recadrage actuel est manuel; aucun poids de détecteur n'est livré |
| Calibration probabiliste commune | Prévue | AURC/ECE sont calculés dans le benchmark, mais les scores ne sont pas calibrés |

Streamlit conserve les enregistrements en mémoire de session, avec une limite de 30 par session; ce stockage n'est pas durable. L'application Flutter persiste son historique sur l'appareil. La galerie Smart Scan utilise des exemples de validation; leurs labels sont cachés avant l'inférence.

Le parcours d'inférence attend un recadrage de l'afficheur. Les pages Vision Lab, Model Arena, Stress Lab et Wheel Lab figurent dans l'application Streamlit; les modèles ou fonctions sans artefact requis sont indiqués comme indisponibles. Le compteur de la page d'accueil affiche aussi l'inférence de validation enregistrée pour `train889.jpg` (`00029`), identifiée comme exemple et non comme une nouvelle inférence.

Le contrat HTTP est décrit dans [`docs/frontend-prediction-adapter.md`](docs/frontend-prediction-adapter.md).

---

<a id="impact-metier"></a>

## 14. Impact métier et scénario pilote

> **Facultatif, après le MVP.** L'objectif n'est pas de promettre un gain arbitraire mais de définir des indicateurs mesurables sur un processus **simulé ou autorisé**.

| KPI | Mesure |
|---|---|
| Temps moyen par relevé | Capture + traitement + vérification / correction + sauvegarde |
| Taux de corrections | Relevés corrigés / relevés proposés |
| Taux de vérification approfondie | Lectures restant `pending` ou signalées par le score inférieur au seuil expérimental / lectures traitées |
| Erreurs résiduelles | Index finaux incorrects / relevés contrôlés par référence indépendante |
| Traçabilité | Relevés avec photo, version du modèle et décision enregistrées / relevés validés |

### Simulation illustrative — **hypothèses, non mesurée**

```text
gain_heures = N × (temps_manuel_s − temps_assisté_s) / 3600
```

Exemple purement hypothétique : pour N = 10 000, 45 s en manuel et 15 s en assisté (vérifications incluses) donneraient environ 83,3 h économisées. **Ces durées sont des hypothèses de calcul**, pas des observations sur une entreprise ni sur HydroZero.

Pour mesurer un gain réel : chronométrer un échantillon de tâches comparables avec et sans assistance, **inclure échecs, corrections et reprises photo**, rapporter les distributions et les erreurs, traiter les déplacements de façon identique dans les deux scénarios.

### Extension P2 : cohérence temporelle

Avec un historique **simulé (signalé comme tel)** ou autorisé : alerte si index inférieur au précédent (erreur, remplacement, passage à zéro) ou consommation hors plage. Ce sont des **alertes de vérification**, jamais un diagnostic de fuite.

---

<a id="installation"></a>

## 15. Installation

**Prérequis :** Python 3.11 recommandé (le projet requiert Python ≥3.10), Git et [uv](https://docs.astral.sh/uv/). Un GPU CUDA est recommandé pour entraîner rapidement ; l'inférence CPU a été vérifiée.

Depuis un clone propre :

```powershell
git clone https://github.com/ED-DAMI/HydroZero.git
cd HydroZero
$env:UV_PYTHON_INSTALL_DIR = "$PWD\.uv-python"
$env:UV_PROJECT_ENVIRONMENT = ".venv-clean"
uv python install 3.11
uv sync --python 3.11 --locked --group dev
uv pip check --python .venv-clean\Scripts\python.exe
uv run --python 3.11 python -m pytest -q
```

Dans chaque nouveau terminal PowerShell, sélectionnez à nouveau l'environnement avant toute
commande `uv run` ou `uv sync` :

```powershell
$env:UV_PROJECT_ENVIRONMENT = ".venv-clean"
```

Utilisez `.venv-clean` pour éviter qu'uv sélectionne un ancien `.venv` local. Le lancement
Streamlit direct depuis la racine du dépôt est
`.\.venv-clean\Scripts\python.exe -m streamlit run app/streamlit_app.py`.
Les données brutes et le checkpoint CNN 40 époques ne sont pas inclus dans Git.

Pour macOS/Linux, sélectionnez le même environnement avant de synchroniser :

```bash
export UV_PROJECT_ENVIRONMENT=.venv-clean
uv python install 3.11
uv sync --python 3.11 --locked --group dev
uv pip check --python .venv-clean/bin/python
```
Le dépôt contient deux anciens checkpoints CRNN et l’artefact expérimental
`experiments/wheel_cnn.pt` ; ne pas ajouter de nouveaux poids.

### Installation des données

Télécharger le [Word-Wheel Water Meter Dataset](https://doi.org/10.5061/dryad.7d7wm3860), décompresser l'archive dans `data/raw/`, puis appliquer l'archive de correction des étiquettes 5 chiffres. Le générateur attend notamment :

```text
data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/train/5-digit_train_img/
data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/train/5-digit_train_rec_label_CSV.csv
data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/test/5-digit_test_img/
data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/test/5-digit_test_rec_label_CSV.csv
data/raw/revisions/2026-12-04/5-digit_train_rec_label_CSV.csv
```

Dans ce checkout, les splits déjà présents sont conservés. Le générateur cherche encore le
patch à l'ancien chemin `data/raw/revised_recognition_5-digit_train_label/`; sa résolution
vers le dossier `revisions/2026-12-04/` reste à corriger avant toute régénération. Ne pas
regénérer les splits existants pendant cette correction. Vérifier les fichiers en lecture seule :

```powershell
uv run python -m src.data.splits --out data/splits --verify
```

---

<a id="utilisation"></a>

## 16. Utilisation

Les commandes sont lancées depuis la racine du dépôt avec `python -m`; il n'y a pas de CLI installée nommée `hydrozero`. Dans chaque terminal PowerShell, réappliquer `$env:UV_PROJECT_ENVIRONMENT = ".venv-clean"` avant toute commande `uv` afin de ne pas sélectionner l'ancien environnement local.

### Entraîner le CNN

```powershell
uv run python -m src.training.train --config configs/cnn_multihead_strong_aspect_40ep.yaml
```

Le YAML décrit ResNet18, l'entrée 48×160 et 40 époques maximum. Le meilleur checkpoint est sélectionné sur l'exact match de validation. L'entraînement écrit le poids sous `models/`; ces poids restent locaux et ne doivent pas être committés.

### Évaluer

Évaluer d'abord sur validation :

```powershell
uv run python -m src.evaluation.evaluate --config configs/cnn_multihead_strong_aspect_40ep.yaml --weights models/cnn_multihead_strong_aspect_40ep.pt --split val
```

N'utiliser `--split test` qu'après avoir gelé la configuration et le checkpoint final. Le score du test officiel inscrit dans ce README vient d'une exécution Colab antérieure.

### Inférence sur une image

```powershell
uv run python -m src.inference.pipeline --config configs/cnn_multihead_strong_aspect_40ep.yaml --weights models/cnn_multihead_strong_aspect_40ep.pt --image chemin/vers/recadrage.jpg
```

L'image doit cadrer les cinq roues. L'index est rendu sous forme d'une chaîne de cinq chiffres ; ne pas le convertir en entier.

### Lancer l'API et l'interface

Terminal 1 — démarrer le serveur HTTP local :

```powershell
.\.venv-clean\Scripts\python.exe -m src.inference.api --host 127.0.0.1 --port 8000
```

Terminal 2 — relier Streamlit à l'API puis lancer l'interface :

```powershell
$env:HYDROZERO_API_URL = "http://127.0.0.1:8000"
.\.venv-clean\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

L'API fournit `GET /health`, `GET /models` et `POST /predict` (multipart `file` + `model`). Sans `HYDROZERO_API_URL`, Streamlit utilise le pipeline Python local. Si le pipeline et les checkpoints locaux sont indisponibles, l'interface affiche un état d'indisponibilité au lieu d'une réponse simulée.

### Qualité

```powershell
uv run --no-sync python -m pytest -q
uv run --no-sync ruff check .
uv run --no-sync ruff format --check .
```

`--no-sync` utilise l'environnement déjà installé sans le modifier. Sur une nouvelle installation, exécuter d'abord `uv sync --locked --group dev`.

---
<a id="tests"></a>

## 17. Tests et reproductibilité

### Reproductibilité

- La seed est déclarée dans chaque YAML ; les splits sont générés de façon reproductible et contrôlés avec `manifest.json`.
- Les dépendances Python sont décrites par `pyproject.toml` et verrouillées dans `uv.lock`.
- Les données brutes ne sont pas versionnées. Les checkpoints CNN, CRNN, ViT et Wheel CNN présents dans `models/` sont suivis par Git; le checkpoint CNN est identifié par SHA-256 dans [`docs/cnn-multihead-strong.md`](docs/cnn-multihead-strong.md).

### Tests automatiques

```bash
uv run --no-sync python -m pytest -q
```

La dernière exécution complète du 19 décembre 2026 a passé **196 tests** dans
`.venv-clean` après installation verrouillée. `uv pip check` a vérifié 181 paquets sans
conflit. Un test antérieur dans l'ancien environnement n'est pas la preuve de cette
installation isolée.
Les tests couvrent notamment le format cinq chiffres, lecteurs et chargement de
checkpoint, métriques et
statistiques, cohérence des roues, splits officiels, clients de prédiction,
pipeline/API et évaluation.

Les fichiers de tests sont dans `tests/`. Le dépôt ne contient pas actuellement
de workflow GitHub Actions ; exécuter localement les tests et les contrôles Ruff
avant de proposer une Pull Request.

---

<a id="limites"></a>

## 18. Limites, éthique et sécurité

### Limites

- **Périmètre du benchmark** : les quatre résultats comparés concernent des lectures à cinq chiffres. Un modèle ViT distinct de l'API accepte cinq ou six positions, mais n'est pas le ViT à cinq têtes évalué ici.
- **Généralisation** : images collectées à Hangzhou ; aucune garantie au Maroc sans validation externe.
- **Images** : aucun algorithme ne récupère un chiffre réellement masqué ; en cas d'incertitude, nouvelle photo ou vérification humaine.
- **Recadrage** : le flux courant demande un recadrage manuel; aucun détecteur entraîné n'est livré.
- **ViT évalué** : le checkpoint du benchmark utilise un pooling « zones », alors que `ViTMultiHeadReader` fait un mean pooling. Cette différence empêche d'assimiler l'implémentation actuelle au checkpoint évalué.
- **Confiance** : les scores ne sont pas calibrés; l'avertissement Streamlit sous `0.60` est expérimental.
- **Variabilité** : une seule graine par modèle; les résultats ne mesurent pas la variance entre entraînements.
- **Latence** : mesures CPU à un thread; elles dépendent de la machine et ne représentent pas nécessairement le temps complet de l'application.
- **Robustesse** : mesurée sur 1 000 images avec perturbations synthétiques, pas sur un jeu de photos de terrain indépendantes.
- **Historique de consommation** : aucun historique métier ni alerte de consommation n'est implémenté.

### Éthique, vie privée, sécurité

| Sujet | Mesure |
|---|---|
| **Données personnelles** | Photos pouvant révéler adresse, identifiant, personnes : ne pas publier, supprimer les métadonnées (notamment GPS), pseudonymiser |
| **Licences** | Vérifier séparément code, données, poids pré-entraînés, bibliothèques avant toute publication |
| **Responsabilité** | Le prototype assiste la relève : n'émet aucune facture, ne valide aucun paiement, ne diagnostique aucune fuite |
| **Décision automatisée** | La lecture peut rester `pending`; la confirmation ou la correction humaine est une action distincte |
| **Honnêteté scientifique** | Test verrouillé, IC, pas de sélection a posteriori ; données simulées toujours signalées |
| **Application** | Valider type et taille des fichiers téléversés ; ne pas conserver les images sans autorisation |
| **Déploiement réel** | Exigerait autorisations, contrôle d'accès, journalisation sécurisée, règles de conservation, validation terrain, suivi de dérive |

---

<a id="roadmap"></a>

## 19. Roadmap et organisation de l'équipe

| Domaine | État vérifié |
|---|---|
| Splits, manifeste et tags du dataset | Implémentés et présents dans le dépôt |
| Lecteurs CRNN, CNN multi-têtes, Wheel CNN et ViT | Implémentés; quatre checkpoints évalués dans le benchmark |
| Évaluation, robustesse synthétique et mesures de confiance | Implémentées comme scripts/notebook et artefacts de résultats |
| Interface Streamlit, API HTTP et application Flutter | Implémentées; disponibilité de chaque lecteur dépend de son checkpoint |
| Détecteur de photo entière, calibration probabiliste et historique de consommation | Prévus, non livrés avec des poids ou une implémentation complète |

### Responsabilités

| Membre | Domaines suivis selon le Gantt et les issues |
|---|---|
| **Israe Yaaya** | CNN multi-têtes, UX/UI, front-end, intégration API avec Mohamed, documentation, slides et démo |
| **Asmae** | EDA, données/splits, tags, prétraitement/augmentations, baseline HOG-SVM, tests et front-end partagé |
| **Mohamed Eddami** | Setup, contrôles de labels, CRNN-CTC, API partagée, calibration et benchmark CPU |
| **Walid Kajdal** | Métriques, tags/prétraitement partagés, ViT, analyse des erreurs et évaluation finale |

### Travail collaboratif

- Les contributions passent par une branche personnelle et une Pull Request vers `develop`; `main` reste propre jusqu'à la validation de l'équipe.
- Exécuter les tests et Ruff avant la Pull Request ; documenter les résultats et limites associés à chaque changement.
- Ne pas ajouter de données brutes ni de nouveaux checkpoints au dépôt. Conserver leur provenance et, pour les artefacts utilisés, leur checksum.
- Les tâches terminées et en cours sont suivies dans les issues GitHub ; ne pas considérer ce tableau récapitulatif comme un état temps réel.

---
<a id="livrables"></a>

## 20. Livrables et checklist finale

### Plan du rapport (≈ 30 pages, +2 annexes / références)

| Partie | Pages indicatives |
|---|---|
| Résumé (FR / EN) | 1 |
| Introduction : contexte, problématique, objectifs | 3 |
| Données : jeu, vérification, EDA, découpage, tags | 4 |
| Méthodes : M1–M4, confiance, règle de cohérence | 8 |
| Protocole et métriques | 3 |
| Résultats : comparaison, par situation, fiabilité, robustesse, ablations | 8 |
| Discussion, limites, éthique | 2 |
| Conclusion et perspectives | 1 |
| **Total** | **≈ 30** (+ 2) |

### Livrables

- **Rapport** (30 pages ±2) dans `report/` : résumé, introduction, données, méthode, résultats expérimentaux, conclusion.
- **Présentation orale** avec **démonstration** de l'application.
- **Code documenté** et instructions de lancement (ce fichier).

### Checklist finale

**Rapport**
- [ ] Toutes les rubriques demandées ; 30 pages (±2) ; figures lisibles ; références citées
- [ ] Décision finale de modèle formalisée dans une ADR; le chemin cité dans l'ancienne version n'existe pas
- [ ] Analyse quantitative complète par tag de difficulté

**Soutenance**
- [ ] Plan, résultats réels, limites, démonstration en direct + vidéo de secours
- [ ] Parole répartie entre les deux membres

**Application**
- [x] Affichage de l'image et de la lecture; confirmation et correction disponibles
- [ ] Parcours complet vérifié hors ligne avec tous les checkpoints requis

**Code et dépôt**
- [ ] Instructions d'installation testées sur machine propre
- [ ] Docstrings, tests exécutés et verts, CI verte
- [x] Les CSV et le dataset sont référencés; les splits ont un manifeste versionné
- [ ] Carte de données détaillée ajoutée; `docs/data_card.md` n'existe pas dans ce checkout
- [ ] Test officiel utilisé une seule fois par configuration finale
- [x] Les données brutes ne sont pas suivies dans Git; les checkpoints du projet le sont
- [ ] Aucun statut « implémentée » sans code associé; aucune licence affichée avant décision

### Informations À COMPLÉTER

- Commande et configuration reproduisant exactement le checkpoint CRNN legacy du benchmark.
- Configuration, commande d'entraînement et provenance/checkpoint exacts du ViT entraîné avec pooling « zones ».
- Analyse de performance détaillée par tag de difficulté.
- La référence à `docs/adr/0001-choix-modele.md`, `docs/data_card.md` et `report/slides/` ne correspond à aucun fichier/dossier présent dans ce checkout.
- La section Installation affirme que le checkpoint CNN n'est pas inclus dans Git; cette affirmation contredit l'index Git actuel. Elle n'a pas été modifiée, conformément à la consigne de préserver cette section.

### Compétences démontrées par le projet

| Compétence | Preuve dans le dépôt |
|---|---|
| Vision par ordinateur | Prétraitement, segmentation, HOG-SVM, CNN, CRNN, ViT |
| Évaluation expérimentale | Splits versionnés, IC bootstrap, McNemar, robustesse synthétique |
| Mesures de confiance | Scores bruts, AURC et ECE; calibration probabiliste non livrée |
| Génie logiciel | API, interface Streamlit, application Flutter et tests présents |
| Travail d'équipe | Contributions et documentation suivies dans le dépôt |

---

<a id="references"></a>

## 21. Auteurs, références et licence

**Établissement :** Faculté des Sciences et Techniques de Mohammedia (FSTM), Université Hassan II de Casablanca.
**Formation :** 3e année Cycle Ingénieur IDSI — S5, 2026–2027.
**Module :** Apprentissage Automatique pour le traitement d'images — Projet 12.
**Encadrant :** Pr. Adil CHAKHTOUNA.

| Auteur | Rôle |
|---|---|
| Israe Yaaya (`@Uranus-rae`) | CNN, UX/UI, site web, documentation et démo |
| Asmae (`@Asmae106`) | Données, EDA, baseline classique et tests |
| Mohamed Eddami (`@ED-DAMI`) | Développement technique, CRNN et API partagée |
| Walid Kajdal (`@walidKajdal`) | Recherche, métriques et évaluation |

**Licence du code HydroZero :** à choisir et documenter avant publication ; aucune licence n'est présumée. Le dataset reste soumis à **sa propre licence**.

### Sources principales

1. Pr. A. Chakhtouna. *Projet 12 : Relevé automatique de compteurs d'eau à partir des photos*. Cahier des charges du module.
2. Zhao, S., Gao, Y., Liu, F., Zhang, Y., Li, J. (2026). *A Comprehensive Dataset for Word-Wheel Water Meter Reading Under Challenging Conditions*. Scientific Data, 13, 479. <https://doi.org/10.1038/s41597-026-06809-z>
3. Zhao et al. (2026). *Word-Wheel Water Meter Dataset*, Dryad. <https://doi.org/10.5061/dryad.7d7wm3860> · [Code de validation des auteurs](https://github.com/100000000Bo/water_meter_dataset_technical_validation_python_project)
4. Aujourd'hui le Maroc (2026). *SRM Casablanca-Settat : processus de relève et digitalisation*. Contexte de l'étude de cas uniquement, pas source de performances.

### Références méthodologiques *(à vérifier et compléter selon les méthodes réellement implémentées)*

- Shi, Bai, Yao — *An End-to-End Trainable Neural Network for Image-based Sequence Recognition* (CRNN)
- Graves et al. — *Connectionist Temporal Classification*
- Goodfellow et al. — *Multi-digit Number Recognition from Street View Imagery using Deep CNNs* (têtes multiples)
- Guo et al. — *On Calibration of Modern Neural Networks* (temperature scaling, ECE)
- Geifman, El-Yaniv — *Selective Classification for Deep Neural Networks* (risque-couverture)
- Selvaraju et al. — *Grad-CAM* (si utilisé)
- Documentation : OpenCV, PyTorch, scikit-learn, Tesseract, EasyOCR, Streamlit, uv

---

**HydroZero — Every digit counts. Every drop matters.**
