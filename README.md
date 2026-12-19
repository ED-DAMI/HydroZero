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

- [État vérifié au 18 décembre 2026](#statuts)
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

| Symbole | Signification |
|---|---|
| ⬜ | **Prévu** — décrit, pas encore développé |
| 🟨 | **Développé** — code écrit, pas encore validé par des tests |
| ✅ | **Testé** — développé, testé, résultat vérifié |

Les statuts ci-dessous reflètent les preuves consignées dans ce dépôt. Les extensions non testées restent ⬜.

### État vérifié au 19 décembre 2026

- **Lecteur retenu pour la démonstration :** ResNet18 avec cinq têtes de classification, entraîné sur des recadrages de cinq roues. Le modèle redimensionne l'entrée en `48×160` et préserve les zéros initiaux sous forme de chaîne.
- **Validation locale :** 1 680 images ; exact match **79,88 %**, exactitude par chiffre **94,87 %**, CER **5,06 %**. Le meilleur checkpoint est l'époque 37 sur 40.
- **Test officiel :** exact match **93,50 %**, exactitude par chiffre **98,58 %**, CER **1,38 %**, résultats obtenus sur Colab et consignés par l'équipe ; ils n'ont pas été recalculés dans la vérification locale décrite ici.
- **Vérifications logicielles :** 196 tests passent dans l'environnement Python 3.11.9 isolé ; `pip check` ne signale aucun conflit. Ruff ciblé passe pour l'application, tandis que Ruff global signale 122 points existants à examiner. Le parcours local HTTP et le pipeline hors ligne ont prédit `00029` pour l'exemple de validation `train889.jpg`.
- **Artefact local (non versionné) :** `models/cnn_multihead_strong_aspect_40ep.pt`, SHA-256 `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222`.
- **Limites :** l'image doit être recadrée sur les cinq roues ; le détecteur n'est pas disponible. Les scores de confiance sont non calibrés. L'API HTTP est destinée au développement local, sans authentification ni TLS.

Le détail des métriques est dans [Résultats expérimentaux](#resultats), les commandes dans [Installation](#installation) et [Utilisation](#utilisation), et les preuves du parcours API dans [`docs/website-validation-log.md`](docs/website-validation-log.md).

---

<a id="presentation"></a>

## 1. Présentation et vision

**HydroZero** lit l'index d'un compteur d'eau mécanique à partir d'une photo et restitue **les cinq chiffres dans le bon ordre, zéros initiaux compris**. Il combine traitement d'images, Machine Learning, Deep Learning et estimation d'incertitude pour **assister** l'agent de relève et réduire le risque d'erreur de transcription.

> **Un système qui sait quand il sait, et qui demande de l'aide quand il ne sait pas.**

Le nom associe **Hydro** (eau) et **Zero** (préservation des zéros initiaux ; ambition de réduction des erreurs). Il ne promet ni « zéro erreur » ni « zéro gaspillage ».

### Trois principes directeurs

| Principe | Signification concrète |
|---|---|
| **Fiabilité avant couverture** | Une erreur silencieuse coûte plus qu'une vérification. Le système peut s'abstenir. |
| **Comparaison honnête** | Des méthodes de familles différentes, évaluées sur un protocole commun, sans favori décidé à l'avance. |
| **Prudence scientifique** | Aucun résultat revendiqué avant mesure ; test officiel jamais utilisé pour choisir. |

### Contrainte fondamentale : les zéros initiaux

L'index est **toujours une chaîne de 5 caractères** (fichiers, prédictions, interface, exports). Une valeur numérique peut être calculée *en plus*, jamais *à la place*.

| Vérité terrain | Prédiction | Interprétation |
|---|---|---|
| `00427` | `00427` | ✅ Exacte |
| `00427` | `427` | ❌ Invalide : zéros initiaux manquants |
| `00427` | `00428` | ❌ Incorrecte : dernier chiffre différent |

**Aucun `zfill` automatique n'est appliqué aux prédictions.** Un décodage contraint à 5 chiffres peut être étudié comme variante *explicite* et évaluée séparément.

### Traçabilité du cahier des charges

| Exigence de l'énoncé | Section | Livrable vérifiable | Statut |
|---|---|---|---|
| Lire une image recadrée et proposer l'**index complet** | [§7](#pipeline) | `src/inference/pipeline.py`, `src/inference/api.py` | ✅ |
| **Cinq chiffres**, bon ordre, **zéros initiaux** | [§1](#presentation), [§9](#confiance) | `src/postprocessing/format.py`, `src/models/base.py` | ✅ |
| Base **Word-Wheel**, sous-ensemble 5 chiffres et splits reproductibles | [§5](#donnees) | `src/data/splits.py` et commande de vérification | ✅ |
| Images déjà recadrées ; repérage = prolongement | [§4](#perimetre) | Extension E3 (YOLO) | ⬜ |
| **Mettre en œuvre et comparer** toutes les méthodes prévues | [§8](#modeles), [§10](#evaluation) | Baselines et comparaison complète en cours | 🟨 |
| **Justifier la solution retenue** par les essais | [§12](#resultats) | `docs/cnn-multihead-strong.md` | 🟨 |
| **Analyser les relevés** par difficulté | [§11](#analyse-erreurs) | `src/evaluation/error_analysis.py` | 🟨 |
| **Démo côte à côte** image ↔ index proposé, confirmation/correction | [§13](#application) | `app/streamlit_app.py` | ✅ |
| Rapport **30 pages (+2)** | [§20](#livrables) | `report/` | ⬜ |
| **Présentation orale** + démonstration | [§20](#livrables) | `report/slides/` | ⬜ |
| **Code documenté** + instructions de lancement | [§15](#installation), [§16](#utilisation) | ce README et `docs/` | 🟨 |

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

### Contributions visées *(non encore démontrées)*

- Benchmark reproductible de familles de modèles classique, OCR, convolutionnelle et séquentielle.
- Reconnaissance d'index structurés **sans perte des zéros initiaux**.
- Analyse fine des erreurs, notamment des chiffres en transition.
- Lecture sélective : confiance calibrée et validation humaine.
- Prototype démontrable avec limites opérationnelles documentées.

---

<a id="perimetre"></a>

## 4. Fonctionnalités et périmètre

### Principe : MVP d'abord

Un **MVP bout en bout** (image → lecture → contrôle de format → affichage côte à côte) est visé **dès la phase 2** du planning, même avec un modèle faible. Les modèles se raffinent ensuite *derrière la même interface*. Le périmètre P0 doit rester fonctionnel même si les extensions ne sont pas terminées.

### Modules fonctionnels

| Module | Responsabilité | Priorité |
|---|---|---|
| **HydroZero Vision** | Prétraitement, reconnaissance des 5 chiffres, comparaison des modèles | P0 |
| **HydroZero Trust** | Contrôle de format, confiance calibrée, statut, correction humaine | P0 (format, statut), P1 (calibration) |
| **HydroZero Field** | Interface Streamlit, côte à côte, correction, journal | P0 (démo), P1 (journal, export) |
| **HydroZero Analytics** | Historique simulé ou autorisé, alertes de cohérence | P2 |

### Priorisation et statuts

| Niveau | Fonctionnalité | Statut |
|---|---|---|
| **P0** | Chargement des données, splits reproductibles, **conservation des chaînes de 5 chiffres** | ⬜ |
| **P0** | **M1** HOG + SVM · **M2** OCR prêt à l'emploi · **M3** CNN multi-têtes · **M4** CRNN + CTC | ⬜ |
| **P0** | Métriques (exact match, CER, accuracy par position), évaluation sur protocole commun | ⬜ |
| **P0** | Analyse d'erreurs par tag de difficulté | ⬜ |
| **P0** | Statut `proposed` / `review_required` / `invalid`, contrôle de format | ⬜ |
| **P0** | Application Streamlit : côte à côte, confirmation / correction | ⬜ |
| **P0** | Tests essentiels, CI, rapport, soutenance | ⬜ |
| **P1** | Calibration de la confiance, courbe risque-couverture | ⬜ |
| **P1** | Banc de robustesse (dégradations synthétiques à sévérité croissante) | ⬜ |
| **P1** | Règle de cohérence des roues (expérience avec/sans) | ⬜ |
| **P1** | Journal de traçabilité, export CSV, cartes d'attention / Grad-CAM (exploratoire) | ⬜ |
| **P2** | **E1** ViT multi-têtes · **E2** TrOCR-small · **E3** YOLO (photo entière) · **E4** régression circulaire | ⬜ |
| **P2** | Export ONNX, données marocaines, historique et alertes de consommation | ⬜ |

> **Règle de gel du périmètre.** On n'ouvre une extension P2 qu'une fois M1–M4 évalués sur validation, le MVP démontrable, et au moins deux semaines de marge restantes.

### Critères de livraison du MVP

- [ ] Une image recadrée est chargée et traitée de bout en bout.
- [ ] Les prédictions valides contiennent exactement cinq chiffres, zéros inclus.
- [ ] Les sorties invalides sont signalées, **jamais corrigées silencieusement**.
- [ ] Au moins trois familles de modèles sont évaluées selon le même protocole.
- [ ] Résultats mesurés et erreurs documentés.
- [ ] Image et index proposé visibles côte à côte ; l'agent peut confirmer ou corriger.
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
- **Prolongement :** localisation de l'afficheur sur photo entière (dossier `detection`, annoté par masques de segmentation → conversion en boîtes pour YOLO).

### Informations annoncées — **à vérifier avant toute utilisation**

| Information | Valeur annoncée | Vérifiée ? |
|---|---|---|
| Images d'entraînement (5 chiffres, `rec_img`) | 11 867 | ⬜ |
| Images de test | 2 000 | ⬜ |
| Validation officielle | Aucune (à extraire du train) | ⬜ |
| Taille des images | 60 × 200 px | ⬜ |
| Origine | Tournées réelles, Hangzhou (Chine) | ⬜ |
| Fichier d'étiquettes | `rec_label.csv` (nom d'image, index, étiquettes de situation) | ⬜ |
| Licence de l'archive et du code | À consulter | ⬜ |

> **Ces chiffres sont des informations de documentation, pas une vérification du dataset.** La commande `hydrozero data verify` recalcule effectifs, en-têtes, types, doublons et dimensions sur les fichiers **réellement téléchargés**, et écrit le résultat dans `docs/data_card.md`. Toute divergence est consignée et le README est corrigé.

### Organisation attendue

```text
data/
├── raw/          # dataset d'origine (NON versionné)
├── processed/    # images prétraitées / redimensionnées (non versionné)
├── splits/       # train.csv, val.csv, test.csv + manifeste (versionnés)
└── tags.csv      # tags de difficulté (versionné)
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

### Format de `tags.csv`

| Colonne | Type | Description |
|---|---|---|
| `image_path` | str | même chemin relatif que dans les splits |
| `blur`, `glare`, `half_digit`, `low_contrast`, `aligned`, `occluded` | 0 / 1 / vide | une colonne par condition |
| `source` | str | `dataset`, `auto` ou `manual` |

- Importer **en priorité** les étiquettes officielles compatibles (ex. `half-word` → `half_digit`, *après vérification de la définition*).
- Compléter par des heuristiques (variance du Laplacien, pixels saturés, contraste). Une valeur **inconnue reste vide, pas `0`**.
- Vérifier manuellement les tags ambigus et un échantillon des tags automatiques ; **geler les règles avant l'évaluation finale**. Les groupes peuvent se chevaucher.

### Séparation train / validation / test

| Ensemble | Effectif prévu* | Rôle |
|---|---:|---|
| Train interne (85 % du train officiel) | ≈ 10 087 | Apprentissage |
| Validation (15 % du train officiel) | ≈ 1 780 | Sélection, calibration, seuils |
| **Test officiel** | 2 000 | **Évaluation finale uniquement** |

\* Indicatif, sous réserve de la vérification ci-dessus.

- Seed fixée ; **manifeste et contrôles d'intégrité** des splits.
- Si identifiants de compteur / session / doublons sont détectables : pas de recouvrement train/validation (regroupement), recouvrement avec le test **signalé**, jamais corrigé silencieusement.
- Augmentations **uniquement sur le train** ; statistiques de normalisation apprises sur le train.
- **Règle d'or : le test officiel ne sert ni à choisir un modèle, ni un hyperparamètre, ni un seuil.**
- *Validation externe (option)* : échantillon de compteurs marocains **autorisés**, index doublement vérifiés, sans données personnelles, jamais utilisé pour le réglage.

### Analyse exploratoire (`notebooks/01_eda.ipynb`)

Dimensions, ratio d'aspect, luminosité, contraste, netteté · distribution des chiffres **par position** (fréquence de `0` en tête) · étiquettes suspectes (revue d'échantillon) · galerie par situation · vérification de l'hypothèse « 5 cases de largeur régulière » (utile à M1).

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

### Structure actuelle

Le dépôt utilise les imports `src.…` et des commandes Python par module ; il
n'expose pas de CLI installée nommée `hydrozero`.

```text
HydroZero/
├── app/                 # interface Streamlit, API mobile et clients de prédiction
├── configs/             # configurations YAML des lecteurs et évaluations
├── data/                # dataset local et splits générés (non versionnés)
├── docs/                # documentation d'expérience, interface et API
├── mobile/              # client Flutter consommant le même contrat HTTP
├── models/              # checkpoints ; certains anciens poids CRNN sont déjà suivis par Git
├── notebooks/           # exploration et préparation des données
├── src/
│   ├── data/            # dataset, splits et augmentations
│   ├── detection/       # détecteur facultatif et recadrage
│   ├── evaluation/      # métriques, analyse d'erreurs et protocoles
│   ├── inference/       # MeterReadingPipeline et API HTTP
│   ├── models/          # lecteurs CNN, CRNN, ViT et TrOCR
│   ├── postprocessing/  # format, confiance et cohérence des roues
│   ├── preprocessing/   # transformations d'images
│   └── training/        # entraînement et pertes
└── tests/               # tests unitaires et d'intégration
```

Les données brutes et le checkpoint ResNet18 retenu sont locaux et ne sont pas
commités. Le dépôt contient déjà deux anciens checkpoints CRNN et l’artefact
expérimental `experiments/wheel_cnn.pt` ; ne pas ajouter de nouveaux poids
entraînés. Le chemin et checksum du CNN retenu figurent dans
[`docs/cnn-multihead-strong.md`](docs/cnn-multihead-strong.md).

---

<a id="pipeline"></a>

## 7. Pipeline d'inférence

```mermaid
flowchart TD
    A[Photo recadrée des cinq roues] --> B[Décodage RGB et redimensionnement]
    B --> C[CNN multi-têtes]
    C --> D[Format 5 chiffres et cohérence des roues]
    D --> E[Proposition + cinq scores bruts]
    E --> F[Confirmation, correction ou rejet humain]
    A -. "API multipart /predict" .-> G[Serveur HTTP local]
    G --> B
```

`MeterReadingPipeline` accepte une image RGB, la redimensionne selon le YAML,
exécute le lecteur, vérifie que la sortie contient cinq chiffres, applique la
règle prudente de transition des roues et calcule la moyenne des cinq scores.
Le champ `confidence` n'est **pas calibré** et ne représente pas la probabilité
que toute la lecture soit correcte.

Pour ce CNN, l'entrée attendue est un recadrage des cinq roues (les images
source font 60×200) ; le modèle utilise 48×160. Aucun détecteur de cadran
entraîné n'est livré. L'API HTTP partage les routes `/health`, `/models` et
`/predict` avec le client mobile ; son contrat et son lancement sont décrits
dans [`docs/frontend-prediction-adapter.md`](docs/frontend-prediction-adapter.md).

---

<a id="modeles"></a>

## 8. Modèles et méthodologie

### Familles principales et variante CNN par roue (P0)

Le choix final est **décidé par les essais**, sans favori présumé.

| ID | Famille | Principe | Intérêt / limite attendue |
|---|---|---|---|
| **M1** | **Classique** | Segmentation en 5 cases (zones fixes ou profils de projection) → HOG (± LBP) → SVM / RF / kNN | Baseline interprétable ; fragile aux transitions et reflets |
| **M2** | **OCR prêt à l'emploi** | Tesseract et/ou EasyOCR, liste blanche `0-9` | Plancher sans entraînement ; longueur de sortie non garantie |
| **M3** | **CNN multi-têtes** | Image entière → backbone (ResNet18 par défaut ; MobileNetV3 / EfficientNet-B0 en variante) → **5 têtes softmax à 10 classes** | Sortie de longueur fixe ; probabilités par position natives |
| **M3-W** | **CNN partagé par roue + orientation** | Un petit CNN partagé lit les cinq cases de 40×60 ; l’inférence compare les orientations droite et retournée de 180° | Variante expérimentale ; scores bruts non calibrés |
| **M4** | **CRNN + CTC** | CNN + BiLSTM + perte CTC, décodage glouton / beam | Sans segmentation explicite ; risque sur chiffres répétés |

*Pas de modèle « favori » avant résultats : les avantages attendus ci-dessus sont des hypothèses à confirmer ou infirmer.*

### Points de mise en œuvre

- **M1** : l'hypothèse de découpage régulier est vérifiée à l'EDA ; classifieurs comparés sur validation.
- **M2** : la sortie brute est conservée telle quelle ; pas de `zfill`. Une variante à décodage contraint à 5 chiffres, si étudiée, est un modèle **distinct** dans le benchmark.
- **M3** : perte = somme (ou moyenne) des cinq entropies croisées ; pré-entraînement ImageNet puis affinage ; ablation avec/sans pré-entraînement.
- **M4** : encoder les chiffres **sans convertir l'index en entier** ; symbole *blank* distinct des dix chiffres ; résolution temporelle suffisante pour les chiffres répétés ; tester le cas `00000`/`11111`.

### Extensions facultatives (P2, après le MVP)

| ID | Extension | Quand l'ouvrir |
|---|---|---|
| **E1** | ViT-Small multi-têtes (fine-tuning, gel progressif ou LoRA ; taille non carrée avec interpolation des positions) | Si M1–M4 sont évalués et la marge disponible |
| **E2** | TrOCR-small (tokens autorisés et longueur de séquence contrôlés) | Idem |
| **E3** | YOLO : localisation de l'afficheur sur photo entière (masques → boîtes) | Prolongement du sujet |
| **E4** | Régression circulaire `(sin θ, cos θ)` avec `θ = 2π·d/10` pour le dernier chiffre | Exploratoire ; ne donne pas un angle physique réel sans annotation adaptée |

### Règle de cohérence des roues (expérience P1)

Sur un compteur mécanique, la roue de poids faible entraîne la suivante : près d'une transition `9→0`, la roue voisine peut être entre deux chiffres. Une règle de retenue peut aider, mais **ne garantit pas** une lecture correcte (photo ambiguë, convention d'annotation des demi-chiffres). Donc :

1. **Conserver la prédiction originale** (`text`).
2. Calculer la proposition corrigée **séparément** (`alternative_text`).
3. Si les deux lectures restent ambiguës → `review_required`.
4. **Comparer avec et sans la règle** (ablation) avant de l'adopter ; toute modification est signalée, jamais silencieuse.

### Entraînement et équité de comparaison

| Élément | Choix |
|---|---|
| Optimiseur | AdamW, planificateur cosinus |
| Seeds | ≥ 3 par modèle final (moyenne ± écart-type) |
| Budget de recherche | Comparable entre modèles (même nombre d'essais d'hyperparamètres) |
| Sélection | Architecture, hyperparamètres et checkpoints **sur validation** |
| Suivi | CSV/JSON dans `experiments/` (TensorBoard optionnel) |

### Critère de choix de la solution finale

Pondérations **fixées avant les essais** (pas ajustées après coup), consignées dans `docs/adr/0001-choix-modele.md` :

| Critère | Poids |
|---|---|
| Exact match (validation) | 40 % |
| Robustesse (par tag et dégradations) | 25 % |
| Qualité de la confiance (calibration, risque-couverture) | 15 % |
| Coût (latence CPU, taille) | 10 % |
| Simplicité / explicabilité | 10 % |

---

<a id="confiance"></a>

## 9. Confiance et validation humaine

Le CNN utilisé actuellement fournit cinq scores softmax bruts et leur moyenne ;
ils ne sont pas calibrés et ne donnent pas une probabilité fiable de lire
**l'index complet** correctement. La calibration commune décrite ci-dessous
reste une étape future, à ajuster sur validation puis à geler avant le test.

### Scores bruts à étudier

| Famille | Score brut |
|---|---|
| M1 HOG-SVM | Scores de décision ou probabilités calibrées par chiffre |
| M2 OCR | Confiance du moteur si disponible, sinon absence de score → `review_required` |
| M3 CNN multi-têtes | Minimum, moyenne ou produit des probabilités des chiffres proposés |
| M4 CRNN-CTC | Probabilité de la séquence décodée (calcul CTC) ; normalisation à évaluer |

Le produit des probabilités n'est **pas** automatiquement calibré (pas d'hypothèse d'indépendance des erreurs).

### Procédure de calibration commune

1. Calculer pour chaque image de **validation** : sortie, exactitude de l'index complet (cible `1/0`), score brut selon plusieurs agrégations (min, moyenne, produit).
2. Calibrer le score vers `P(index exact)` : **régression logistique** ou **isotonique** (selon l'effectif) ; *temperature scaling* testé aussi sur les logits des modèles à têtes.
3. Choisir l'agrégation et la méthode **sur validation** (ECE, Brier au niveau de l'index).
4. Si la validation est trop petite pour séparer calibration et seuil : prédictions *out-of-fold*.
5. **Geler** méthode et seuil avant d'ouvrir le test.

### Politique de décision

| Statut | Condition | Action |
|---|---|---|
| `invalid` | Format incorrect, image inexploitable, aucune proposition | Nouvelle photo ou saisie manuelle |
| `review_required` | Format valide mais confiance < τ, score indisponible, chiffre ambigu, ou incohérence | Vérification approfondie, case douteuse surlignée |
| `proposed` | Format valide et confiance ≥ τ | Confirmation rapide par l'agent |

Le seuil τ est fixé sur validation pour un **risque sélectif cible** (valeur choisie et justifiée dans l'ADR), jamais sur le test. **Aucun statut ne correspond à une facturation automatique.**

### Cohérence métier (P2, avec historique)

Calculer une consommation uniquement à partir d'index validés et comparables. Un index décroissant peut signaler un changement de compteur, un passage à zéro ou une erreur ; une hausse inhabituelle **ne prouve pas** une fuite. Les calculs numériques ne sont réalisés qu'**après validation du format**, sans écraser l'index original.

### Traçabilité (P1)

Journal local : identifiant fictif ou pseudonymisé, date, référence de photo, **sortie brute**, index proposé, confiances, statut, décision humaine (confirmation vs correction), index final, version du modèle. La prédiction initiale n'est jamais écrasée.

---

<a id="evaluation"></a>

## 10. Protocole expérimental et métriques

Ce protocole décrit la cible méthodologique. L'expérience CNN actuellement
reproduite est un entraînement unique ; les intervalles multi-seed, calibration
et comparaison complète restent à produire.

### Protocole

1. Splits figés ([§5](#donnees)) ; mêmes images, mêmes règles d'évaluation, mêmes sorties brutes pour tous.
2. Hyperparamètres, checkpoints, calibration et seuils : **validation uniquement**.
3. Test officiel : évalué **une fois** par configuration finale gelée.
4. ≥ 3 seeds ; **IC 95 % par bootstrap** sur l'exact match.
5. Comparaison de deux systèmes : **test de McNemar** sur les décisions exact/incorrect appariées par image (version exacte si peu de discordances), systèmes et agrégation figés avant le test. Un vote multi-seeds est un **ensemble** dont on mesure le coût réel.
6. Consigner matériel, résolution, versions de bibliothèques, batch, seeds, temps d'entraînement, budget de recherche.

### Métriques principales (exigence du sujet)

| Métrique | Définition |
|---|---|
| **Exact match (EM)** — **métrique principale** | Index strictement identique / N. Sorties invalides ou absentes comptées comme erreurs. |
| **Accuracy par position** | Chiffres corrects à la position / N (sortie invalide = faux à chaque position). Rapporter aussi la moyenne des 5. |
| **CER** | Σ distances de Levenshtein / Σ longueurs des références. Sortie absente = chaîne vide. Peut dépasser 100 %. |
| **Taux de format invalide** | Sorties hors `[0-9]{5}` / N |

### Métriques de fiabilité (P1)

| Métrique | Définition |
|---|---|
| **Couverture** | Lectures `proposed` / N |
| **Risque sélectif** | Lectures incorrectes parmi les `proposed` / nombre de `proposed` (indéfini si couverture nulle) |
| **EM parmi les propositions** | Exactitude restreinte aux `proposed` |
| **Erreurs acceptées sur l'ensemble** | `proposed` incorrectes / N |
| **Taux de vérification approfondie** | 1 − couverture (invalides inclus) |
| **ECE, Brier** | Calibration au niveau de l'index ; diagramme de fiabilité |

> Ne pas confondre EM global, EM parmi les propositions et taux d'acceptation : **les rapporter ensemble**. La décision humaine finale ne masque jamais les erreurs du modèle dans le benchmark.

### Métriques secondaires d'analyse

Écart de ±1 unité (indicateur secondaire, uniquement sur formats valides ; ces erreurs restent fausses en EM) · erreur numérique absolue et erreur pondérée par position (**après** validation du format, index original conservé) · exact match par tag · coût (paramètres, taille, latence).

### Coût et latence

Même CPU, batch 1, après échauffement ; distinguer inférence seule et pipeline de bout en bout ; rapporter **médiane et p95**.

### Ablations (un facteur à la fois)

Prétraitement (brut / CLAHE / redressement) · augmentations · pré-entraînement · règle de cohérence · calibration · variante à décodage contraint.

### Banc de robustesse (P1)

Dégradations synthétiques à **sévérité croissante** sur le test (flou gaussien / de bougé, bruit, sur/sous-exposition, reflet, rotation, JPEG, réduction de résolution), appliquées de façon déterministe : courbe **EM vs sévérité** par modèle. Les modèles ne sont pas réentraînés sur ces dégradations de test.

---

<a id="analyse-erreurs"></a>

## 11. Analyse des cas difficiles

Le sujet demande d'**analyser les relevés** et de **décrire les différentes situations de lecture**. Chaque image reçoit des tags ([§5](#donnees)) ; la taxonomie est documentée dans `docs/taxonomy.md`.

### Taxonomie des situations

| Situation | Tag associé | Difficulté | Pistes |
|---|---|---|---|
| Chiffres alignés, nets | `aligned` | Cas nominal | Référence de performance |
| **Zéros initiaux** (`00xyz`) | *(dérivé du label)* | Perte du zéro en sortie | Test de format, comparaison des conventions de sortie |
| **Demi-chiffre / transition** | `half_digit` | Étiquette ambiguë, roue entre deux valeurs | Convention d'annotation, règle de retenue (alternative séparée) |
| **Reflets** | `glare` | Occultation locale | Contraste local, reflets synthétiques |
| **Flou** | `blur` | Perte de contours | Flou en augmentation |
| **Faible contraste** | `low_contrast` | Chiffres peu visibles | CLAHE, contraste |
| **Occultation** (saleté, buée) | `occluded` | Information partielle | Rejet, nouvelle photo |
| **Inclinaison / recadrage imparfait** | *(manuel)* | Désalignement | Redressement |

### Éléments à produire

- EM et **effectifs** par tag (les tags se chevauchent : **ne pas additionner** les effectifs).
- Matrices de confusion **par position** (paires attendues à vérifier : `1↔7`, `3↔8`, `5↔6`, `0↔8`).
- Par erreur : image (si autorisée), index attendu, **sortie brute**, proposition, score, tags, type d'erreur.
- Galerie de réussites et d'échecs représentatifs.
- **Erreurs de forte confiance** : combien sont silencieuses (acceptées à tort) ?
- Discussion : erreurs corrigibles (données, prétraitement) vs irréductibles (information absente).

> Les cartes d'attention / Grad-CAM, si utilisées, sont une **aide d'exploration**, pas une preuve causale de l'erreur.

---

<a id="resultats"></a>

## 12. Résultats expérimentaux

Les résultats ci-dessous concernent le checkpoint ResNet18 aspect-preserving
`cnn_multihead_strong_aspect_40ep`. Ils ne constituent pas encore un benchmark
comparatif entre toutes les méthodes.

| Split | Exemples | Exact match | Exactitude par chiffre | CER | Source / précaution |
|---|---:|---:|---:|---:|---|
| Validation | 1 680 | **79,88 %** | **94,87 %** | **5,06 %** | Reproduit localement ; meilleur checkpoint sélectionné à l'époque 37/40 sur validation |
| Test officiel | 2 000 | **93,50 %** | **98,58 %** | **1,38 %** | Résultat consigné depuis Colab ; pas recalculé lors de la validation locale décrite ici |

Le checkpoint a été sélectionné selon l'exact match de validation, avec la
perte de validation en départage. Les métriques du test officiel ont été
rapportées après le gel de cette sélection et n'ont pas servi à choisir le
checkpoint. Il s'agit d'un seul entraînement : aucun écart-type multi-seed ou
intervalle de confiance n'est revendiqué.

**Artefact :** `models/cnn_multihead_strong_aspect_40ep.pt` (local, non
versionné). SHA-256 :
`875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222`.
Voir [`docs/cnn-multihead-strong.md`](docs/cnn-multihead-strong.md) pour le
protocole et les détails de reproduction.

Les résultats par difficulté, calibration et comparaison complète des
modèles restent à établir. La lecture de l'exemple `train889.jpg` donnant
`00029` est un test d'intégration, pas une métrique de performance.

### Variante CNN partagée par roue (contribution intégrée de l’équipe)

`WheelCNNReader` segmente l’image recadrée en cinq cases, applique le même petit
CNN à chaque case et compare les lectures dans les orientations droite et
retournée. Les artefacts d’expérience consignent un exact match de validation
de **93,10 %** (meilleur des quatre rounds) et un exact match de test officiel
de **98,70 %** sur 2 000 images, dont 1 568 index vus et 432 index inédits.
Ces chiffres proviennent de `experiments/wheel_cnn.json` et
`experiments/wheel_cnn_test.json` ; ils n’ont pas été recalculés lors de la
vérification locale de cette branche et ne constituent pas une comparaison
contrôlée avec le ResNet18 ci-dessus. Le fichier `experiments/wheel_cnn.pt` est
un checkpoint suivi par Git. L’interface de démonstration et l’API continuent
de servir uniquement le ResNet18 vérifié.

---

<a id="application"></a>

## 13. Application de démonstration

```powershell
.\.venv-clean\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

### Fonctionnalités disponibles et limites

| Fonction | Priorité | Statut |
|---|---|---|
| Téléverser une photo ou choisir un exemple local | P0 | ✅ |
| Afficher photo et lecture à cinq chiffres, zéros compris | P0 | ✅ |
| Confirmer, corriger ou rejeter une proposition ; journal de session | P0 | ✅ |
| Lire via le pipeline Python local ou l'API HTTP partagée | P0 | ✅ |
| Comparer plusieurs modèles entraînés depuis l'interface | P1 | 🟨 Les modèles sans poids affichent leur indisponibilité |
| Mode lot avec export CSV | P1 | ⬜ |
| Cartes d'attention ViT | P1 | 🟨 Dépend d'un checkpoint ViT disponible |
| Localiser automatiquement le cadran d'une photo entière | P2 (E3) | ⬜ |

Le lecteur CNN présenté ici doit recevoir une image **déjà recadrée sur les
cinq roues**. Si aucun checkpoint ou service d'inférence n'est disponible,
l'application indique cette indisponibilité et n'invente aucune prédiction.
Le compteur de la page d'accueil affiche un exemple d'inférence enregistré sur
validation (`train889.jpg`, vérité terrain et prédiction `00029`), avec son modèle et
son checkpoint identifiés dans le texte alternatif ; ce n'est pas une nouvelle inférence.

### Parcours de démonstration

1. Démarrer l'API locale, puis lancer Streamlit avec `HYDROZERO_API_URL` défini.
2. Choisir une image recadrée des cinq roues et lancer la lecture.
3. Contrôler les cinq chiffres proposés et confirmer, corriger ou rejeter.
4. Expliquer que les scores sont bruts et que les photos entières ne sont pas
   localisées automatiquement.

Le contrat HTTP et le parcours de secours local sont décrits dans
[`docs/frontend-prediction-adapter.md`](docs/frontend-prediction-adapter.md).

---

<a id="impact-metier"></a>

## 14. Impact métier et scénario pilote

> **Facultatif, après le MVP.** L'objectif n'est pas de promettre un gain arbitraire mais de définir des indicateurs mesurables sur un processus **simulé ou autorisé**.

| KPI | Mesure |
|---|---|
| Temps moyen par relevé | Capture + traitement + vérification / correction + sauvegarde |
| Taux de corrections | Relevés corrigés / relevés proposés |
| Taux de vérification approfondie | Lectures `review_required` ou `invalid` / lectures traitées |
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
- Les données brutes et le checkpoint CNN sélectionné ne sont pas versionnés. Le checkpoint est identifié par SHA-256 plus haut ; les anciens fichiers CRNN suivis par Git sont hérités du dépôt.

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

- **Domaine** : compteurs à cinq chiffres ; six chiffres, compteurs numériques ou conventions différentes hors MVP.
- **Généralisation** : images collectées à Hangzhou ; aucune garantie au Maroc sans validation externe.
- **Images** : aucun algorithme ne récupère un chiffre réellement masqué ; en cas d'incertitude, nouvelle photo ou vérification humaine.
- **Images déjà recadrées** : la robustesse sur photo entière dépend de la localisation (E3).
- **Historique de consommation** : simulé tant qu'aucune donnée autorisée n'existe ; démonstration de principe seulement.
- **Calibration** : peut se dégrader sous changement de distribution.

### Éthique, vie privée, sécurité

| Sujet | Mesure |
|---|---|
| **Données personnelles** | Photos pouvant révéler adresse, identifiant, personnes : ne pas publier, supprimer les métadonnées (notamment GPS), pseudonymiser |
| **Licences** | Vérifier séparément code, données, poids pré-entraînés, bibliothèques avant toute publication |
| **Responsabilité** | Le prototype assiste la relève : n'émet aucune facture, ne valide aucun paiement, ne diagnostique aucune fuite |
| **Décision automatisée** | Les cas `review_required` / `invalid` exigent une vérification humaine |
| **Honnêteté scientifique** | Test verrouillé, IC, pas de sélection a posteriori ; données simulées toujours signalées |
| **Application** | Valider type et taille des fichiers téléversés ; ne pas conserver les images sans autorisation |
| **Déploiement réel** | Exigerait autorisations, contrôle d'accès, journalisation sécurisée, règles de conservation, validation terrain, suivi de dérive |

---

<a id="roadmap"></a>

## 19. Roadmap et organisation de l'équipe

Ce résumé suit le planning de quatre semaines du Gantt du projet. Le détail et les échéances à jour restent suivis dans le Gantt et les GitHub Issues.

| Semaine | Travaux prévus dans le Gantt |
|---|---|
| 1 | Mise en place, EDA, splits et labels, protocole de métriques, HOG-SVM et conception UX/UI |
| 2 | Tags et prétraitement, CNN/CRNN/ViT, interface web et tests de reproductibilité |
| 3 | API d'inférence, calibration, analyse des erreurs et README |
| 4 | Intégration web, évaluation test, benchmark CPU, présentation, répétition et rendu |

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
- [ ] Solution retenue **justifiée par les essais** (ADR-0001)
- [ ] Situations de lecture décrites et analysées

**Soutenance**
- [ ] Plan, résultats réels, limites, démonstration en direct + vidéo de secours
- [ ] Parole répartie entre les deux membres

**Application**
- [ ] Affichage côte à côte image ↔ index ; cinq chiffres, zéros visibles
- [ ] Fonctionne sans extension non terminée ; testée hors ligne

**Code et dépôt**
- [ ] Instructions d'installation testées sur machine propre
- [ ] Docstrings, tests exécutés et verts, CI verte
- [ ] Zéros initiaux préservés de bout en bout
- [ ] Dataset référencé, vérification documentée (`data_card.md`)
- [ ] Test officiel utilisé une seule fois par configuration finale
- [ ] Aucun statut ✅ sans preuve ; pas de licence affichée avant décision
- [ ] Dépôt propre (ni données ni poids) ; tag `v1.0`

### Compétences démontrées par le projet

| Compétence | Preuve dans le dépôt |
|---|---|
| Vision par ordinateur | Prétraitement, segmentation, HOG-SVM, CNN, CRNN |
| Data science rigoureuse | Protocole figé, IC bootstrap, McNemar, ablations, calibration |
| ML fiable | Lecture sélective, risque-couverture, erreurs silencieuses |
| Génie logiciel | Interface commune, CLI, tests, CI, reproductibilité |
| Travail d'équipe | PR, CODEOWNERS, ADR, conventions de commits |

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
