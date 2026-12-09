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
| Projet 12 — Apprentissage Automatique pour le traitement d'images | FST Mohammedia · IDSI3 · S5 · 2026–2027 | Pr. Adil CHAKHTOUNA | Plan de développement ; résultats à compléter |

> **📌 Statut de ce document.** Ce README est la **référence de travail** du projet. Il décrit le système **à construire**. Aucune fonctionnalité n'y est déclarée terminée tant qu'elle n'est pas développée *et* testée (voir la [légende des statuts](#statuts)). Les résultats expérimentaux restent vides (`–`) jusqu'à exécution réelle du protocole.

---

## Sommaire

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

*Aucun élément n'est ✅ à ce jour. Les statuts sont mis à jour dans les Pull Requests qui les font évoluer.*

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
| Lire l'image, proposer l'**index complet** | [§7](#pipeline) | `hydrozero predict` | ⬜ |
| **Cinq chiffres**, bon ordre, **zéros initiaux** | [§1](#presentation), [§9](#confiance) | `tests/test_format.py` | ⬜ |
| Base **Word-Wheel**, sous-ensemble 5 chiffres | [§5](#donnees) | `hydrozero data prepare` | ⬜ |
| Images déjà recadrées ; repérage = prolongement | [§4](#perimetre) | Extension E3 (YOLO) | ⬜ |
| **Mettre en œuvre et comparer** les méthodes | [§8](#modeles), [§10](#evaluation) | `hydrozero benchmark` | ⬜ |
| **Justifier la solution retenue** par les essais | [§12](#resultats) | `docs/adr/0001-choix-modele.md` | ⬜ |
| **Analyser les relevés**, décrire les situations de lecture | [§11](#analyse-erreurs) | `hydrozero error-analysis` | ⬜ |
| **Démo côte à côte** image ↔ index proposé | [§13](#application) | `app/streamlit_app.py` | ⬜ |
| Rapport **30 pages (+2)** | [§20](#livrables) | `report/` | ⬜ |
| **Présentation orale** + démonstration | [§20](#livrables) | `report/slides/` | ⬜ |
| **Code documenté** + instructions de lancement | [§15](#installation), [§16](#utilisation) | docstrings, ce README | ⬜ |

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

### Conventions figées (une seule fois, pour tout le projet)

| Sujet | Décision |
|---|---|
| Paquet Python | `src/hydrozero/` (**un seul** chemin d'import : `hydrozero.…`) |
| Version de Python | **3.11** (fixée dans `.python-version` et `pyproject.toml`) |
| Gestionnaire | **uv** (`uv.lock` versionné) |
| Point d'entrée | CLI `hydrozero` (sous-commandes, voir [§16](#utilisation)) |
| Licence du code | **À choisir** — aucun badge ni mention de licence avant décision |
| Statuts d'une lecture | `proposed` / `review_required` / `invalid` |

### Structure cible

Légende : **[MVP]** à construire en premier · **[ext]** ajouté seulement après le MVP. L'arborescence est une **cible**, pas une liste de fichiers existants.

```text
hydrozero-ai/
├── pyproject.toml · uv.lock · .python-version · Makefile · .gitignore · README.md
├── .github/
│   ├── CODEOWNERS · PULL_REQUEST_TEMPLATE.md
│   └── workflows/ci.yml                 # lint + tests à chaque PR
├── configs/                             # 1 YAML par expérience
│   ├── data.yaml                        # [MVP]
│   ├── hog_svm.yaml · ocr.yaml          # [MVP]
│   ├── cnn_multihead.yaml · crnn_ctc.yaml   # [MVP]
│   ├── confidence.yaml                  # [MVP→P1]
│   └── vit_multihead.yaml · trocr_small.yaml · detector_yolo.yaml   # [ext]
├── data/                                # raw/ processed/ splits/ tags.csv
├── src/hydrozero/
│   ├── data/            # dataset.py · splits.py · tags.py · augmentations.py
│   ├── preprocessing/   # classical.py
│   ├── models/          # base.py ★ · hog_svm.py · ocr_baseline.py · cnn_multihead.py · crnn_ctc.py
│   │                    # [ext] vit_multihead.py · trocr.py
│   ├── postprocessing/  # format.py · confidence.py · consistency.py
│   ├── training/        # train.py
│   ├── evaluation/      # metrics.py · evaluate.py · error_analysis.py · benchmark.py · robustness.py
│   ├── inference/       # pipeline.py (MeterReadingPipeline)
│   ├── detection/       # [ext] cropper.py · yolo_detector.py
│   ├── utils/           # seed.py · io.py
│   └── cli.py
├── app/                 # streamlit_app.py · components.py
├── tests/
├── notebooks/           # 01_eda · 02_baselines · 03_deep_models · 04_error_analysis (exploration seulement)
├── experiments/         # logs, CSV de résultats, matrices de confusion
├── models/              # poids entraînés (NON versionnés) ≠ src/hydrozero/models/ (code)
├── report/              # rapport (~30 p.), sections/, slides/
├── docs/                # adr/ · data_card.md · model_card.md · taxonomy.md
└── assets/              # captures de la démo (à créer)
```

### Principes de conception

- **Modularité** : détection (ext), prétraitement, lecture, post-traitement et décision sont des étages indépendants.
- **Interface commune** : tous les modèles implémentent `BaseReader` ([§7](#pipeline)) ; évaluation et application ne changent pas quand on ajoute un modèle.
- **Configuration YAML** : une expérience = un fichier = un commit.
- **Pas d'architecture prématurée** : un dossier ou un fichier [ext] n'est créé que le jour où on en a besoin.

---

<a id="pipeline"></a>

## 7. Pipeline d'inférence

```mermaid
flowchart TD
    A[Image du compteur] --> B{Photo entière ?}
    B -->|Oui - extension E3| C[Localisation et recadrage]
    B -->|Non - cas MVP| D[Prétraitement]
    C --> D
    D --> E[Modèle de lecture interchangeable M1..M4]
    E --> F[Contrôle du format sur la sortie brute]
    F --> G[Confiance calibrée + cohérence des roues]
    G --> H{Statut}
    H -->|proposed| I[Proposition à confirmer rapidement]
    H -->|review_required| J[Vérification approfondie / nouvelle photo]
    H -->|invalid| J
    I --> K[Validation ou correction humaine]
    J --> K
    K --> L[Journal : sortie brute, proposition, décision, index final]
```

### Contrat d'interface commun

Fusion des deux contrats : **sortie brute conservée**, **raisons explicites**, **scores optionnels**, **confiance brute distincte de la confiance calibrée**.

```python
# src/hydrozero/models/base.py — interface cible (gelée après la phase 2)
from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal
import numpy as np


@dataclass(frozen=True)
class Reading:
    raw_output: str                              # sortie brute du modèle, JAMAIS modifiée
    text: str | None                             # index normalisé si format valide, sinon None
    digit_probs: np.ndarray | None               # (5, 10) si disponible et fiable, sinon None
    raw_confidence: float | None                 # score brut du modèle
    calibrated_confidence: float | None          # après calibration (voir §9)
    status: Literal["proposed", "review_required", "invalid"]
    reasons: tuple[str, ...]                     # ex. ("format_invalide", "confiance_faible")
    alternative_text: str | None                 # proposition issue de la règle de cohérence, séparée
    model_name: str
    model_version: str


class BaseReader(ABC):
    @abstractmethod
    def predict(self, image: np.ndarray) -> Reading: ...

    @abstractmethod
    def load(self, path: str) -> None: ...
```

- `text` n'est renseigné que si `re.fullmatch(r"[0-9]{5}", raw_output)`. Une sortie `427`, `000427`, `00A27` ou vide donne `text=None` et `status="invalid"`.
- Un modèle sans probabilités fiables (OCR externe, SVM non calibré) met `digit_probs=None` ; il est alors `review_required` ou évalué avec un adaptateur de calibration documenté.

Exemple d'API cible (après implémentation et entraînement) :

```python
from hydrozero.inference.pipeline import MeterReadingPipeline

pipe = MeterReadingPipeline.from_config(
    "configs/cnn_multihead.yaml", weights="models/cnn_multihead.pt"
)
reading = pipe.read("exemple.png")
print(reading.text, reading.calibrated_confidence, reading.status)
# Exemple fictif : 00427 0.97 proposed
```

---

<a id="modeles"></a>

## 8. Modèles et méthodologie

### Quatre méthodes principales (P0)

Le choix final est **décidé par les essais**, sans favori présumé.

| ID | Famille | Principe | Intérêt / limite attendue |
|---|---|---|---|
| **M1** | **Classique** | Segmentation en 5 cases (zones fixes ou profils de projection) → HOG (± LBP) → SVM / RF / kNN | Baseline interprétable ; fragile aux transitions et reflets |
| **M2** | **OCR prêt à l'emploi** | Tesseract et/ou EasyOCR, liste blanche `0-9` | Plancher sans entraînement ; longueur de sortie non garantie |
| **M3** | **CNN multi-têtes** | Image entière → backbone (ResNet18 par défaut ; MobileNetV3 / EfficientNet-B0 en variante) → **5 têtes softmax à 10 classes** | Sortie de longueur fixe ; probabilités par position natives |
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

La confiance brute d'un modèle n'est pas une probabilité fiable de lire **l'index complet** correctement. La stratégie : un score au niveau du relevé, **calibré sur la validation**, avec **une méthode commune** appliquée à tous les modèles pour une comparaison équitable.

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

> **À compléter uniquement avec des mesures réelles**, après gel du protocole. Un tiret (`–`) signifie « non mesuré ». **Aucun résultat n'est revendiqué à ce stade.**

### Comparaison sur le test officiel (moyenne ± écart-type sur 3 seeds ; IC 95 %)

| Modèle | EM | Acc. / chiffre | CER | Format invalide | Paramètres | Latence CPU méd. / p95 (ms) |
|---|---|---|---|---|---|---|
| M1 HOG + SVM | – | – | – | – | – | – |
| M2 OCR prêt à l'emploi | – | – | – | – | – | – |
| M3 CNN multi-têtes | – | – | – | – | – | – |
| M4 CRNN + CTC | – | – | – | – | – | – |
| *[ext]* E1 ViT · E2 TrOCR | – | – | – | – | – | – |

### Par condition de difficulté (EM et effectif)

| Modèle | Aligné | Demi-chiffre | Reflet | Flou | Faible contraste | Occulté |
|---|---|---|---|---|---|---|
| … | – | – | – | – | – | – |

### Fiabilité (seuil figé sur validation)

| Modèle | τ | Couverture | EM parmi propositions | Risque sélectif | Erreurs acceptées / N | ECE |
|---|---:|---:|---:|---:|---:|---:|
| Modèle retenu | – | – | – | – | – | – |

### Figures attendues (`report/figures/`)

Comparaison des méthodes avec IC · courbes d'apprentissage · matrices de confusion par position · EM par tag · EM vs sévérité de dégradation · risque-couverture et diagramme de fiabilité · ablations · galerie d'erreurs.

### Solution retenue

*À rédiger après les expériences* : modèle retenu, justification par la matrice de décision ([§8](#modeles)), compromis couverture / risque assumés (ADR-0001). **Ne pas conclure avant la réalisation des expériences.**

---

<a id="application"></a>

## 13. Application de démonstration

```bash
uv run streamlit run app/streamlit_app.py
```

### Fonctionnalités prévues

| Fonction | Priorité | Statut |
|---|---|---|
| Téléversement d'image ou choix d'un exemple du jeu de test | P0 | ⬜ |
| **Affichage côte à côte** : image soumise ↔ **index proposé** (5 cases, zéros visibles) | P0 | ⬜ |
| Badge de statut (`proposed` / `review_required` / `invalid`) et confiance | P0 | ⬜ |
| Confirmation ou **correction** de l'index, sans écraser la prédiction initiale | P0 | ⬜ |
| Sélecteur de modèle (M1–M4 avec poids disponibles) pour comparer sur la même image | P0 | ⬜ |
| Mode lot (dossier) avec export CSV | P1 | ⬜ |
| Journal des décisions | P1 | ⬜ |
| Cartes d'attention / Grad-CAM (exploratoire) | P1 | ⬜ |
| Boîte de localisation sur photo entière | P2 (E3) | ⬜ |

L'application charge une image recadrée **sans dépendre de YOLO**. Si les poids sont absents, elle affiche un **message explicite** plutôt qu'une prédiction simulée présentée comme réelle.

### Écran cible (maquette textuelle, données fictives)

```text
HYDROZERO | Field Operations
Compteur : DEMO-001                     Modèle : CNN multi-têtes
+---------------------------+    +------------------------------+
|                           |    | INDEX PROPOSÉ                |
|    PHOTO DU COMPTEUR      |    |     0   0   4   2   7        |
|                           |    | Confiance : (exemple fictif) |
+---------------------------+    | Statut : proposed            |
                                 +------------------------------+
[ Confirmer ]  [ Corriger l'index ]  [ Nouvelle photo ]
```

*À remplacer par une capture réelle après développement.*

### Scénario de démonstration orale (≈ 5 min)

1. **Lecture nette** avec zéros initiaux → les cinq chiffres restitués.
2. **Lecture difficile** (demi-chiffre, flou ou reflet) → `review_required`, case douteuse surlignée.
3. **Même image lue par deux modèles** → comparaison visible.
4. **Correction humaine** d'un index ; journal si implémenté.
5. **Résultats réels** du benchmark, choix argumenté, limites.

*Prévoir une vidéo de secours et un test hors ligne.*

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

> Les commandes des sections Installation et Utilisation sont le **contrat de lancement** à implémenter et vérifier. Aucune n'a été exécutée à ce jour. Statut : ⬜.

**Prérequis :** Python **3.11**, [uv](https://docs.astral.sh/uv/), Git. GPU CUDA recommandé pour l'entraînement ; l'inférence fonctionne sur CPU. Tesseract installé sur la machine si M2 l'utilise.

```bash
git clone <URL_DU_DEPOT>
cd hydrozero-ai

uv sync                      # environnement par défaut
uv sync --all-groups         # + outils de développement et groupes optionnels
pre-commit install           # hooks de qualité (obligatoire pour contribuer)
```

Groupes optionnels déclarés dans `pyproject.toml` : `detection` (YOLO, E3), `lora` (E1).

La build de PyTorch (CPU ou CUDA) dépend de la plateforme : adapter la section d'index commentée de `pyproject.toml`, puis relancer `uv sync`.

Vérification :

```bash
uv run python --version
uv run python -c "import torch; print(torch.cuda.is_available())"
```

Remplacer `<URL_DU_DEPOT>` par l'URL réelle. Sous Windows, utiliser les commandes directes si `make` n'est pas installé ; les commandes multiligne ci-dessous utilisent la syntaxe Bash (PowerShell : une seule ligne ou accent grave).

---

<a id="utilisation"></a>

## 16. Utilisation

Toutes les commandes passent par la CLI `hydrozero` (`src/hydrozero/cli.py`). Le `Makefile` ne fournit que des raccourcis ; **les commandes directes font référence**.

| Commande | Module appelé | Rôle |
|---|---|---|
| `hydrozero data verify` | `data/splits.py` | Contrôle le dataset réel, écrit `docs/data_card.md` |
| `hydrozero data prepare` | `data/splits.py` | Génère train / val / test et manifeste (seed fixée) |
| `hydrozero data tags` | `data/tags.py` | Importe / calcule `tags.csv` |
| `hydrozero train` | `training/train.py` | Entraîne depuis un YAML |
| `hydrozero evaluate` | `evaluation/evaluate.py` | Évalue sur `val` ou `test` |
| `hydrozero error-analysis` | `evaluation/error_analysis.py` | Résultats par tag, confusions |
| `hydrozero benchmark` | `evaluation/benchmark.py` | Coût, latence, comparaison |
| `hydrozero robustness` | `evaluation/robustness.py` | EM vs sévérité de dégradation |
| `hydrozero predict` | `inference/pipeline.py` | Lecture d'une image ou d'un dossier |

### Préparation des données

```bash
# 1. Placer le dataset dans data/raw/ (voir §5, vérifier la licence)
uv run hydrozero data verify  --raw data/raw
uv run hydrozero data prepare --raw data/raw --out data/splits --seed 42
uv run hydrozero data tags    --raw data/raw --splits data/splits --out data/tags.csv
```

### Entraînement

```bash
uv run hydrozero train --config configs/hog_svm.yaml
uv run hydrozero train --config configs/cnn_multihead.yaml
uv run hydrozero train --config configs/crnn_ctc.yaml
# M2 (OCR) : pas d'entraînement, évalué directement via configs/ocr.yaml
# Extensions, si ouvertes :
uv run hydrozero train --config configs/vit_multihead.yaml
uv run --group detection hydrozero train --config configs/detector_yolo.yaml
```

Exemple de configuration (valeurs initiales, à ajuster **sur validation**) :

```yaml
# configs/cnn_multihead.yaml
seed: 42
data:
  train: data/splits/train.csv
  val: data/splits/val.csv
  test: data/splits/test.csv
  tags: data/tags.csv
  image_size: [64, 224]
model:
  name: cnn_multihead
  backbone: resnet18
  pretrained: true
  n_digits: 5
  n_classes: 10
train:
  epochs: 50
  batch_size: 64
  lr: 3.0e-4
  weight_decay: 0.05
  scheduler: cosine
augmentations:
  blur: true
  glare: true
  contrast: true
  perspective: true
  jpeg_noise: true
```

### Évaluation

```bash
# Sélection et réglages : validation
uv run hydrozero evaluate --config configs/cnn_multihead.yaml \
       --weights models/cnn_multihead.pt --split val

# Évaluation finale : UNIQUEMENT après gel de la configuration, du seuil et de la calibration
uv run hydrozero evaluate --config configs/cnn_multihead.yaml \
       --weights models/cnn_multihead.pt --split test

uv run hydrozero error-analysis --config configs/cnn_multihead.yaml \
       --weights models/cnn_multihead.pt
uv run hydrozero benchmark --config configs/cnn_multihead.yaml
uv run hydrozero robustness --config configs/cnn_multihead.yaml \
       --weights models/cnn_multihead.pt
```

### Inférence

```bash
uv run hydrozero predict --config configs/cnn_multihead.yaml \
       --weights models/cnn_multihead.pt --image chemin/vers/image.png
```

Sortie cible (exemple fictif) :

```text
image.png -> 00427   confiance=0.97   statut=proposed
```

### Raccourcis Makefile (si disponible)

```bash
make data | make train CONFIG=configs/cnn_multihead.yaml | make eval CONFIG=... | make app | make test
```

---

<a id="tests"></a>

## 17. Tests et reproductibilité

### Reproductibilité

- Seeds fixées (`random`, `numpy`, `torch`) via le champ `seed` de chaque configuration ; limites de déterminisme CPU/GPU documentées.
- Splits figés dans `data/splits/` avec manifeste ; contrôle d'intégrité.
- **Une expérience = un YAML + un commit** ; sorties nommées `AAAAMMJJ_modèle_tag` dans `experiments/`.
- Versions verrouillées par `uv.lock` ; versions des modèles pré-entraînés et paramètres d'augmentation documentés.
- **Versionner** : configs, petits manifestes autorisés, résultats synthétiques. **Ne pas versionner** : données brutes, secrets, poids (stockés séparément avec version et checksum).

### Tests automatiques

```bash
uv run pytest tests/ -v
```

| Catégorie | Vérifie |
|---|---|
| **Format** | `"00427"` reste `"00427"` de bout en bout (lecture CSV, écriture CSV, JSON, sortie) ; `re.fullmatch(r"[0-9]{5}", text)` rejette `427`, `000427`, `00A27`, vide |
| **Contrat** | Chaque modèle respecte `BaseReader` et renvoie un `Reading` valide |
| **Métriques** | EM, CER, accuracy par position sur cas calculés à la main ; couverture nulle ; risque sélectif indéfini |
| **Splits** | Pas de recouvrement train/validation ; test officiel intact ; identique au manifeste |
| **CTC** | Chiffres répétés (`00000`), longueurs invalides |
| **Cohérence** | Règle de retenue : cas `9→0` ; la prédiction originale est conservée, l'alternative est séparée |
| **Décision** | Seuils → statuts attendus |
| **Correction humaine** | Conserve sortie brute et statut initial |
| **Intégration** | Image autorisée → prédiction → interface / validation |

Un test n'est ✅ qu'après **exécution et vérification** de son résultat. La CI (`.github/workflows/ci.yml`) lance lint + tests à chaque Pull Request.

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

## 19. Roadmap et organisation du binôme

### Planning par jalons (cadre indicatif de 10 semaines dont 2 de marge)

À ajuster à la date de rendu réelle. Chaque jalon livre un **résultat vérifiable** avant de passer au suivant.

| Jalon | Semaines | Travail | Critère de fin |
|---|---|---|---|
| **M0 — Setup** | S1 | Dépôt, uv, CI, conventions, `base.py`, `data verify` | Installation reproductible, test de format vert |
| **M1 — Données** | S1–S2 | EDA, splits, manifeste, tags, `data_card.md` | Dataset contrôlé, validation séparée |
| **M2 — MVP bout en bout** | S2–S3 | M1 (HOG-SVM) + pipeline + Streamlit côte à côte | **Démo MVP fonctionnelle**, interface gelée |
| **M3 — Baselines** | S3–S4 | M2 (OCR) + premières mesures sur validation | Deux baselines comparées |
| **M4 — Deep learning** | S4–S6 | M3 (CNN multi-têtes), M4 (CRNN-CTC) | Quatre familles comparables |
| **M5 — Fiabilité** | S6–S7 | Calibration, seuil, statuts, règle de cohérence, robustesse | Seuil et méthode **gelés** |
| **M6 — Évaluation finale** | S7–S8 | Test officiel, benchmark CPU, analyse d'erreurs, ADR-0001 | Tableaux réels, choix argumenté |
| **Marge** | S9 | Rattrapage, tests, nettoyage ; **extensions P2 seulement si tout est à jour** | Aucun jalon en retard |
| **M7 — Rendu** | S10 | Rapport, soutenance, répétition, tag `v1.0` | Livrables complets |

### Plan B (si le temps manque)

Conserver **M1, M2, M3, MVP Streamlit, statuts, rapport**. Reléguer en premier : M4, robustesse, règle de cohérence, extensions P2.

### Répartition proposée (à valider ensemble)

| Domaine | Pilote | Relecture |
|---|---|---|
| Données, EDA, tags, M1 (classique), M2 (OCR) | Membre A | Membre B |
| M3 (CNN), M4 (CRNN), entraînement | Membre B | Membre A |
| Métriques, calibration, analyse d'erreurs, robustesse | Membre A | Membre B |
| Pipeline, Streamlit, CLI, tests d'intégration | Membre B | Membre A |
| Rapport, benchmark final, soutenance | Les deux | Les deux |

Chaque membre doit comprendre **l'ensemble** de la démarche et pouvoir expliquer chaque modèle à l'oral.

### Conventions d'équipe (éviter les conflits)

**Propriété par module** (`.github/CODEOWNERS`) : un pilote écrit, l'autre relit. Pour modifier un fichier de l'autre : issue + PR.

**Gel des contrats** : `models/base.py`, `configs/data.yaml`, `data/splits/` et le format de `tags.csv` **ne changent plus après M2**, sauf accord explicite des deux membres via un ADR.

**Git**
- `main` protégée : pas de push direct ; merge par Pull Request validée par l'autre membre.
- Branches courtes : `feat/<module>-<sujet>`, `fix/…`, `exp/<modèle>-<idée>`, `docs/…`.
- Rebase sur `main` avant la PR ; *squash merge* ; PR petites (idéalement < 400 lignes), une idée par PR.
- Commits conventionnels : `feat(models): …`, `fix(data): préserve les zéros initiaux`, `exp(cnn): label smoothing 0.1`, `docs(readme): …`.

**Règles anti-conflit**

| Règle | Raison |
|---|---|
| Aucune logique dans les notebooks (`nbstripout` en hook) | Conflits illisibles |
| Hyperparamètres dans `configs/`, pas dans le code | Un essai ne modifie pas le code |
| Données brutes et poids jamais commités | Poids du dépôt, licences |
| Rapport en sections séparées (`report/sections/`) | Pas de conflit sur un fichier unique |
| Statut ⬜ → 🟨 → ✅ mis à jour **dans la PR** qui le justifie | README toujours honnête |

**Definition of Done d'une PR** : code documenté et typé · tests ajoutés, CI verte · config versionnée · résultat consigné dans `experiments/` · décision notable → ADR · relue par l'autre membre.

**Rituels** : point de 15 min deux fois par semaine (avancement, blocages, décisions) · suivi par Issues + tableau Kanban (À faire / En cours / En revue / Fait) · registre `docs/adr/` (0001 choix du modèle, 0002 calibration et seuil, 0003 stratégie de découpage).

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
| *Membre A* — à compléter avec le nom exact | Voir [§19](#roadmap) |
| *Membre B* — à compléter avec le nom exact | Voir [§19](#roadmap) |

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
