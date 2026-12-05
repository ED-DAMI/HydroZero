# Relevé automatique de compteurs d'eau à partir de photos

> **Projet 12** – Apprentissage Automatique pour le traitement d'images
> **Formation :** 3ème année Cycle Ingénieur IDSI – S5
> **Établissement :** Faculté des Sciences et Techniques de Mohammedia (FSTM) – Université Hassan II de Casablanca
> **Encadrant :** Claude + Gemini +Copilot

---

## Table des matières

1. [Présentation](#1-présentation)
2. [Fonctionnalités](#2-fonctionnalités)
3. [Données](#3-données)
4. [Architecture du projet](#4-architecture-du-projet)
5. [Pipeline d'inférence](#5-pipeline-dinférence)
6. [Modèles comparés](#6-modèles-comparés)
7. [Installation](#7-installation)
8. [Utilisation](#8-utilisation)
9. [Évaluation](#9-évaluation)
10. [Analyse des cas difficiles](#10-analyse-des-cas-difficiles)
11. [Application de démonstration](#11-application-de-démonstration)
12. [Reproductibilité](#12-reproductibilité)
13. [Tests](#13-tests)
14. [Plan de travail](#14-plan-de-travail)
15. [Résultats](#15-résultats)
16. [Livrables](#16-livrables)
17. [Auteurs et licence](#17-auteurs-et-licence)

---

## 1. Présentation

Lors d'une tournée de relevé, un agent doit saisir l'index affiché sur chaque compteur d'eau. Ce projet automatise cette lecture : à partir d'une image, le système propose l'**index complet**, à valider ou corriger par l'agent.

**Contrainte centrale : conserver les zéros initiaux.** Si le compteur affiche `00427`, la sortie doit être exactement `00427`. Pour cela, l'index est manipulé partout comme une chaîne de caractères (`str`) de longueur 5, jamais comme un entier.

Le projet adopte une démarche expérimentale :

1. mise en œuvre et comparaison de plusieurs familles de méthodes (classiques, CNN, CRNN, Transformers) ;
2. justification du choix final à partir des résultats ;
3. analyse des situations de lecture (chiffres alignés, demi-chiffres/transitions, reflets, flou, faible contraste).

## 2. Fonctionnalités

- Lecture d'un index à 5 chiffres avec zéros initiaux préservés.
- Plusieurs modèles interchangeables derrière une interface commune (`BaseReader`).
- Prétraitement classique (CLAHE, redressement, binarisation) et augmentations de données.
- Score de confiance par chiffre et global, avec **rejet des cas incertains** (« à vérifier manuellement »).
- Règles de cohérence entre roues (retenue) en post-traitement.
- Détection optionnelle de l'afficheur sur une photo entière (YOLO).
- Évaluation complète : exact match, accuracy par position, CER, calibration, coût, résultats par tag de difficulté.
- Application de démonstration affichant **côte à côte** l'image soumise et l'index prédit.

## 3. Données

- **Dataset principal :** *Word-Wheel Water Meter Dataset*.
- **Point de départ :** sous-ensemble à **cinq chiffres**, images déjà recadrées sur l'afficheur, avec leur relevé exact.
- **Prolongement :** détection et localisation de l'afficheur sur une photo entière.

### Organisation attendue

```text
data/
├── raw/            # Dataset d'origine (non versionné)
├── processed/      # Images prétraitées / redimensionnées
├── splits/         # train.csv, val.csv, test.csv (seed fixée)
└── tags.csv        # Tags de difficulté : blur, glare, half_digit, low_contrast...
```

### Format des fichiers CSV

| colonne | type | description |
|---|---|---|
| `image_path` | str | chemin relatif de l'image |
| `label` | str | index sur 5 caractères, ex. `00427` |

> ⚠️ Toujours lire les CSV avec `dtype={"label": str}` (ou `keep_default_na=False`) : un chargement par défaut transformerait `00427` en `427`.

```python
import pandas as pd
df = pd.read_csv("data/splits/train.csv", dtype={"label": str})
```

### Préparation des données

```bash
# 1. Placer le dataset dans data/raw/
# 2. Générer les splits (seed fixée) et le fichier de tags
uv run python -m src.data.splits --raw data/raw --out data/splits --seed 42
uv run python -m src.evaluation.error_analysis --make-tags --out data/tags.csv
```

> Les licences et conditions d'utilisation du dataset doivent être consultées auprès de sa source avant toute redistribution. Les données brutes ne sont pas versionnées dans ce dépôt.

## 4. Architecture du projet

```text
├── configs/                      # 1 fichier YAML par expérience
│   ├── baseline_hog_svm.yaml
│   ├── cnn_multihead.yaml
│   ├── crnn_ctc.yaml
│   ├── vit_multihead.yaml
│   ├── vit_queries.yaml
│   ├── trocr_small.yaml
│   └── detector_yolo.yaml
├── data/                         # Données, splits, tags
├── notebooks/
│   ├── 01_eda.ipynb
│   ├── 02_preprocessing.ipynb
│   ├── 03_baselines.ipynb
│   ├── 04_deep_models.ipynb
│   ├── 05_transformers.ipynb
│   └── 06_error_analysis.ipynb
├── src/
│   ├── data/                     # dataset.py, augmentations.py, splits.py
│   ├── preprocessing/            # classical.py, normalize.py
│   ├── detection/                # yolo_detector.py, cropper.py
│   ├── models/                   # base.py + un fichier par famille de modèles
│   ├── postprocessing/           # format.py, consistency.py, confidence.py
│   ├── training/                 # train.py, losses.py, schedulers.py
│   ├── evaluation/               # metrics.py, evaluate.py, error_analysis.py, benchmark.py
│   ├── inference/                # pipeline.py (MeterReadingPipeline)
│   └── utils/
├── app/                          # streamlit_app.py, components.py
├── models/                       # Poids entraînés (.pt, .onnx)
├── experiments/                  # Logs, matrices de confusion, CSV de résultats
├── tests/                        # Tests unitaires
├── report/                       # Rapport (~30 pages) et présentation
├── pyproject.toml
├── uv.lock
├── .python-version
├── Makefile
└── README.md
```

### Principes de conception

- **Modularité :** détection, recadrage, prétraitement, lecture et post-traitement sont des étages indépendants.
- **Interface commune :** tous les modèles implémentent `BaseReader`, ce qui permet de les comparer sans modifier l'évaluation ni l'interface.
- **Configuration YAML :** chaque expérience est décrite par un fichier, donc reproductible.
- **Analyse d'erreurs intégrée :** les images sont étiquetées par condition de difficulté.

## 5. Pipeline d'inférence

```text
Photo entière ──► [Détecteur d'afficheur] ──► Recadrage ──► Prétraitement ──► [Modèle de lecture] ──► Post-traitement ──► "00427" + confiance
   (option)         YOLO / RT-DETR          + redressement   CLAHE, resize        interchangeable      format + cohérence
Image déjà recadrée ─────────────────────────────────────►
```

Interface commune :

```python
# src/models/base.py
from abc import ABC, abstractmethod
from dataclasses import dataclass

@dataclass
class Reading:
    text: str               # ex. "00427" (toujours une str de 5 caractères)
    digit_confidences: list # confiance par chiffre
    confidence: float       # confiance globale

class BaseReader(ABC):
    @abstractmethod
    def predict(self, image) -> Reading: ...
    @abstractmethod
    def load(self, path: str): ...
```

Exemple d'utilisation en Python :

```python
from src.inference.pipeline import MeterReadingPipeline

pipe = MeterReadingPipeline.from_config("configs/vit_multihead.yaml",
                                        weights="models/vit_multihead.pt")
reading = pipe.read("exemple.jpg")
print(reading.text, reading.confidence)   # 00427 0.97
```

## 6. Modèles comparés

| Famille | Modèle | Sortie | Intérêt |
|---|---|---|---|
| **Classique** | Segmentation en 5 cases + HOG/LBP + SVM / RF / kNN | 5 classes indépendantes | Baseline ; limites face aux transitions et reflets |
| **CNN** | ResNet18 / EfficientNet-B0 / MobileNetV3, 5 têtes softmax (10 classes) | 5 chiffres en parallèle | Baseline profonde simple |
| **CRNN + CTC** | CNN + BiLSTM + CTC | Séquence | Pas de segmentation, longueur flexible |
| **ViT multi-têtes** | ViT-Tiny/Small, DeiT, Swin-T pré-entraînés, 5 têtes | 5 chiffres | Attention globale, bon en fine-tuning |
| **ViT + requêtes (DETR-like)** | 5 requêtes apprenables en cross-attention sur les patchs | 5 chiffres | Une requête par roue, cartes d'attention interprétables |
| **Encodeur-décodeur** | TrOCR-small (alternative : PARSeq) | Texte | OCR moderne, fine-tuning avec peu de données |
| **Détection** (prolongement) | YOLOv8/11 ou RT-DETR | Boîte de l'afficheur | Passer de l'image recadrée à la photo entière |

### Stratégie Transformers avec peu de données

- Fine-tuning de modèles pré-entraînés, avec gel progressif des couches ou LoRA.
- Augmentations fortes : flou gaussien et de bougé, reflets synthétiques, contraste, perspective, bruit JPEG.
- Redimensionnement non carré (ex. 64×224) avec interpolation des embeddings de position.
- Ablations : avec/sans pré-entraînement, taille du modèle, taille des patchs.

## 7. Installation

**Prérequis :** Python 3.10+ et [uv](https://docs.astral.sh/uv/). Un GPU (CUDA) est recommandé pour l'entraînement des Transformers ; l'inférence fonctionne sur CPU.

```bash
git clone <url-du-depot>
cd <nom-du-depot>

uv sync
```

Pour installer également les outils de développement et les dépendances optionnelles :

```bash
uv sync --all-groups
# Détection YOLO seule, en plus de l'environnement par défaut :
uv sync --group detection
# LoRA :
uv sync --group lora
```

Les dépendances et leurs versions résolues sont déclarées dans `pyproject.toml` et verrouillées par `uv.lock`. PyTorch est installé en version CPU par défaut ; l'exemple d'index CUDA est documenté et désactivé dans `pyproject.toml`.

## 8. Utilisation

Un `Makefile` fournit des raccourcis ; les commandes complètes sont données à titre de référence.

### Entraînement

```bash
# Baseline classique
uv run python -m src.training.train --config configs/baseline_hog_svm.yaml

# CNN multi-têtes
uv run python -m src.training.train --config configs/cnn_multihead.yaml

# CRNN + CTC
uv run python -m src.training.train --config configs/crnn_ctc.yaml

# Transformers
uv run python -m src.training.train --config configs/vit_multihead.yaml
uv run python -m src.training.train --config configs/vit_queries.yaml
uv run python -m src.training.train --config configs/trocr_small.yaml

# Détecteur d'afficheur (prolongement)
uv run --group detection python -m src.training.train --config configs/detector_yolo.yaml
```

Exemple de configuration :

```yaml
# configs/vit_multihead.yaml
seed: 42
data:
  train: data/splits/train.csv
  val: data/splits/val.csv
  test: data/splits/test.csv
  image_size: [64, 224]
model:
  name: vit_multihead
  backbone: vit_small_patch16_224
  pretrained: true
  n_digits: 5
  n_classes: 10
train:
  epochs: 50
  batch_size: 64
  lr: 3.0e-4
  weight_decay: 0.05
  scheduler: cosine
  freeze_epochs: 3
augmentations:
  blur: true
  glare: true
  contrast: true
  perspective: true
  jpeg_noise: true
```

### Évaluation

```bash
uv run python -m src.evaluation.evaluate --config configs/vit_multihead.yaml \
       --weights models/vit_multihead.pt --split test

# Analyse par tag de difficulté
uv run python -m src.evaluation.error_analysis --config configs/vit_multihead.yaml \
       --weights models/vit_multihead.pt

# Coût : paramètres, latence CPU/GPU, taille
uv run python -m src.evaluation.benchmark --config configs/vit_multihead.yaml
```

### Inférence en ligne de commande

```bash
uv run python -m src.inference.pipeline --config configs/vit_multihead.yaml \
       --weights models/vit_multihead.pt --image chemin/vers/image.jpg
```

### Export ONNX

```bash
uv run python -m src.inference.pipeline --export-onnx \
       --config configs/vit_multihead.yaml \
       --weights models/vit_multihead.pt \
       --out models/vit_multihead.onnx
```

### Raccourcis Makefile

```bash
uv run make train CONFIG=configs/vit_multihead.yaml
uv run make eval CONFIG=configs/vit_multihead.yaml
uv run make app
uv run make test
```

## 9. Évaluation

Les métriques suivantes sont calculées pour chaque modèle (`src/evaluation/metrics.py`) :

| Métrique | Description |
|---|---|
| **Exact match** | Index complet correct (métrique principale) |
| **Accuracy par chiffre / par position** | Unités, dizaines, centaines, etc. |
| **CER** | Distance d'édition normalisée |
| **Erreur ±1 sur le dernier chiffre** | Erreurs tolérables ou dues aux transitions |
| **Calibration** | Confiance vs exactitude ; courbe couverture/précision avec rejet |
| **Coût** | Nombre de paramètres, latence CPU/GPU, taille du modèle |
| **Résultats par tag** | Exact match sur `blur`, `glare`, `half_digit`, `low_contrast`... |

**Protocole de comparaison :** mêmes splits pour tous les modèles, plusieurs seeds (moyenne ± écart-type), test de McNemar entre les deux meilleurs modèles.

## 10. Analyse des cas difficiles

| Situation | Difficulté | Pistes explorées |
|---|---|---|
| **Chiffres alignés** | Cas nominal | Référence de performance |
| **Demi-chiffres / transitions** | Étiquette ambiguë, roue entre deux valeurs | Règle de retenue (`consistency.py`), régression circulaire `(sin θ, cos θ)` |
| **Reflets** | Occultation locale | CLAHE, reflets synthétiques en augmentation |
| **Flou** | Perte de contours | Flou gaussien / de bougé en augmentation |
| **Faible contraste** | Chiffres peu visibles | CLAHE, augmentations de contraste |
| **Incertitude** | Risque d'erreur silencieuse | Seuil de confiance, rejet « à vérifier manuellement » |

## 11. Application de démonstration

```bash
uv run streamlit run app/streamlit_app.py
```

Fonctionnalités :

- téléversement d'une image ou choix d'un exemple du jeu de test ;
- affichage **côte à côte** : image soumise (avec la boîte détectée pour une photo entière) et **index prédit** avec la confiance par chiffre ;
- sélecteur de modèle (CNN, CRNN, ViT, TrOCR) pour comparer les prédictions sur la même image ;
- avertissement « à vérifier manuellement » lorsque la confiance est faible ;
- option : cartes d'attention du ViT superposées à l'image.

## 12. Reproductibilité

- Seeds fixées (`random`, `numpy`, `torch`) via le champ `seed` de chaque configuration.
- Splits figés dans `data/splits/`.
- Un fichier YAML par expérience ; les logs (TensorBoard) et CSV de résultats sont dans `experiments/`.
- Versions des dépendances verrouillées dans `uv.lock`.

## 13. Tests

```bash
uv run pytest tests/ -v
```

Tests unitaires principaux :

- `"00427"` reste `"00427"` de bout en bout (lecture CSV, format, sortie) ;
- validation du format `^\d{5}$` et padding via `zfill(5)` ;
- exactitude des métriques (exact match, CER, accuracy par position) ;
- règles de cohérence de retenue ;
- interface `BaseReader` respectée par chaque modèle.

## 14. Plan de travail

| Phase | Contenu |
|---|---|
| 1 | EDA, splits, tags de difficulté, baseline classique |
| 2 | CNN multi-têtes et CRNN, premiers résultats |
| 3 | ViT multi-têtes, ViT-queries, TrOCR |
| 4 | Ablations, analyse d'erreurs, post-traitement par cohérence |
| 5 | Détection de l'afficheur (YOLO), pipeline complet |
| 6 | Application, rapport, présentation |

## 15. Résultats

> À compléter après les expérimentations.

| Modèle | Exact match | Acc. / chiffre | CER | Paramètres | Latence CPU (ms) |
|---|---|---|---|---|---|
| HOG + SVM | – | – | – | – | – |
| CNN multi-têtes | – | – | – | – | – |
| CRNN + CTC | – | – | – | – | – |
| ViT multi-têtes | – | – | – | – | – |
| ViT + requêtes | – | – | – | – | – |
| TrOCR-small | – | – | – | – | – |

Résultats par condition de difficulté :

| Modèle | Alignés | Demi-chiffres | Reflets | Flou | Faible contraste |
|---|---|---|---|---|---|
| … | – | – | – | – | – |

## 16. Livrables

- **Rapport** (~30 pages ± 2) dans `report/` : résumé, introduction, données, méthode, résultats expérimentaux, conclusion.
- **Présentation orale** et **démonstration** de l'application.
- **Code documenté** et instructions de lancement (ce fichier).

## 17. Auteurs et licence

- **Auteur(s) :** *à compléter*
- **Encadrant :** Pr. Adil CHAKHTOUNA
- **Licence :** *à compléter* (vérifier la compatibilité avec la licence du dataset)
