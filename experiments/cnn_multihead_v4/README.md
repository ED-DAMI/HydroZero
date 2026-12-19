# CNN multi-head ResNet18 — V4 scientific record

This directory contains a reproducible, validation-only evaluation of the frozen CNN
multi-head ResNet18 checkpoint and figures generated from project code, verified artifacts,
and the recorded experiment summaries. It does not contain the dataset, training images,
or the checkpoint binary; the checkpoint is already tracked at
`models/cnn_multihead_strong_aspect_40ep.pt`.

## Frozen model

- Architecture: ResNet18 spatial backbone, adaptive pooling to five horizontal positions,
  and five independent linear digit heads with 10 logits each.
- Input: RGB reading crop resized to 48 × 160 pixels (height × width). The model does not
  detect or crop a full meter.
- Checkpoint: `models/cnn_multihead_strong_aspect_40ep.pt`, 44,897,987 bytes.
- SHA-256: `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222`.
- Selected checkpoint: epoch 37 from a 40-epoch training budget, using the checkpoint
  metadata and the documented validation selection rule.
- Configuration: `configs/cnn_multihead_strong_aspect_40ep.yaml`.

The architecture picture is a diagram of the implementation, not an activation map or an
explanation generated from a particular image. The matching Mermaid source is
`architecture_cnn.mmd`.

## Recorded experiment history

| Version | Input | Epoch budget | Selected epoch | Recorded validation exact match |
| --- | ---: | ---: | ---: | ---: |
| V1 | 32 × 160 | 15 | 13 | 34.40% |
| V2 | 32 × 160 | 25 | 21 | 47.20% |
| V3 | 48 × 160 | 25 | 23 | 64.11% |
| V4 | 48 × 160 | 40 | 37 | 79.88% |

The V1–V3 values are historical aggregate results recorded from the supplied experiment
outputs. Their raw epoch logs and per-image predictions are unavailable. No loss curves or
unrecorded metrics are inferred. The V2/V3 chart is descriptive; it does not claim a
controlled causal result beyond the documented configurations.

The recorded V4 validation summary is 79.88% exact match, 94.87% digit accuracy, 5.06%
character error rate, and 86.31% fifth-digit accuracy. The recorded official test summary is
93.50% exact match and 98.58% digit accuracy on 2,000 images. The official test numbers are
historical Colab results; this directory's evaluation did not read or score the test split.

## Newly reproduced validation evaluation

`predictions_validation.csv`, `metrics.json`, `evaluation_manifest.json`, and the
validation figures are newly produced from the exact frozen checkpoint using the existing
validation split, `MeterDataset`, `eval_augmentations`, model factory, and rollover
postprocessing. They are not a recovered copy of the missing original Colab prediction
export.

Results from the local CPU reproduction:

- Exact match: 79.88095% (1,342 / 1,680 readings).
- Digit accuracy: 94.86905%.
- Character error rate: 5.05952%.
- Accuracy by position: 98.63095%, 96.48810%, 97.61905%, 95.29762%, 86.30952%.
- Rollover postprocessing changed 0 readings in this run; raw and postprocessed metrics
  are both retained in `metrics.json` and both strings are included per image.
- Difficulty subgroup exact-match rates and sample counts are included in `metrics.json`.
  These tags overlap and must not be summed as if they were exclusive categories.

The reproduced exact match rounds to the recorded 79.88%. The small difference before
rounding is `+0.00095` percentage points and reflects displaying the reproduced fraction
at full precision against a historical value recorded to two decimal places. No historical
result was replaced.

The CSV retains leading zeroes and includes the relative image path, target, raw argmax,
postprocessed reading, model softmax top-class score for each position, and aggregate
geometric-mean score. These softmax scores are not calibrated probabilities of correctness.
Image files are referenced by path but are not copied into this directory or embedded in
the figures.

## Difficulty annotations

The read-only annotation source is Asmae's `notebooks/data/tags.csv` from commit
`87ff44ec646f0b61ba38bfc90a695c83f6526d0c` on `feat/asmae-wheel-cnn`, SHA-256
`149e446b007f2c0cd589c0f91db5a75d7946a99f0f3ec1dde3efc4ac30e875fd`. The evaluation
joins on validation split, filename, and exact five-character label equality: 1,680/1,680
rows matched uniquely, with no label disagreement. No annotation file was copied or changed.

For `half_digit`, 59 validation samples are tagged true, 41 false, and 1,580 are blank and
remain unknown. Unknown rows are shown as unknown and excluded from both positive and
negative subgroup metrics. Blur, low contrast, glare, and dark tags are evaluated
independently; overlapping categories are not treated as a partition.

## Reproduction

Run from the repository root with the verified Python 3.11 `.venv-clean` environment and
the official dataset available locally at the paths used by `data/splits/val.csv`. The
script verifies the checkpoint's fixed SHA-256, checks the 1,680-row split and all image
paths, validates the tag joins, and stops if the provenance checks fail.

```powershell
git fetch origin develop
git fetch origin feat/asmae-wheel-cnn
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
$env:NO_ALBUMENTATIONS_UPDATE = "1"
& .\.venv-clean\Scripts\python.exe experiments\cnn_multihead_v4\reproduce_validation.py `
  --config configs\cnn_multihead_strong_aspect_40ep.yaml `
  --weights models\cnn_multihead_strong_aspect_40ep.pt `
  --validation-csv data\splits\val.csv `
  --out experiments\cnn_multihead_v4
```

The default tag loader reads the pinned Git object directly. If the annotation branch is not
available, fetch it as above or supply an authorized read-only local copy using `--tags`.
The offline variables prevent pretrained-weight/model-hub requests; the loaded trained
checkpoint supplies the weights. `NO_ALBUMENTATIONS_UPDATE` disables only Albumentations'
optional version check, not image preprocessing.

Automated software tests are separate from scientific evaluation. Run the focused model
tests with:

```powershell
& .\.venv-clean\Scripts\python.exe -m pytest -q `
  tests\test_cnn_multihead.py `
  tests\test_cnn_multihead_frozen_checkpoint.py `
  tests\test_cnn_multihead_v4_artifacts.py `
  tests\test_data_and_format.py `
  tests\test_consistency.py `
  tests\test_inference_pipeline.py `
  tests\test_metrics.py `
  tests\test_evaluate.py
```

Coverage includes the five-head architecture and output dimensions, checkpoint loading,
validation artifact hashes and CSV leading zeroes, dataset resizing/format handling,
rollover correction, pipeline construction, metric calculation, and prediction CSV export.
The complete suite was also run locally; its result is recorded in the branch handover.

## Files and provenance

| Artifact | Contents / source |
| --- | --- |
| `reproduce_validation.py` | Reproducible validation-only evaluation, metrics, subgroup joins, and figure generation. |
| `predictions_validation.csv` | Actual V4 outputs on all 1,680 validation rows; no test predictions. |
| `metrics.json` | Raw and postprocessed aggregate metrics, error counts, confusion matrix, subgroup metrics, and historical comparison. |
| `evaluation_manifest.json` | Timestamp, environment, command, checkpoint/config/split/tag hashes, and generated artifact hashes. |
| `experiment_summary.csv` | Recorded V1–V4 summaries; V4 reproduced metric alongside the documented value. |
| `architecture_cnn.png` / `.svg` / `.mmd` | Source-linked model architecture diagram. |
| `model_evolution.png` / `.svg` | Recorded validation exact-match summaries only; no synthetic epoch curve. |
| `aspect_ratio_comparison.png` / `.svg` | Documented V2/V3 configurations and source/crop geometry. |
| `confusion_validation.png` / `.svg` | Digit confusion matrix computed from reproduced V4 validation predictions. |
| `precision_position_validation.png` / `.svg` | Validation digit accuracy by position (not class precision). |
| `errors_validation.png` / `.svg` | Actual incorrect counts by position and the most frequent digit confusions. |
| `difficulty_analysis_validation.png` / `.svg` | Reproduced subgroup exact match with tag sample counts and unknown counts. |

## Existing source reused

- Model: `src/models/cnn_multihead.py` and `src/models/factory.py`.
- Input loading/resizing: `src/data/dataset.py` and `src/data/augmentations.py`.
- Inference and rollover: `src/inference/pipeline.py` and `src/postprocessing/consistency.py`.
- Metrics and evaluation protocol: `src/evaluation/metrics.py` and `src/evaluation/evaluate.py`.
- Training implementation: `src/training/train.py`.
- Configuration: `configs/cnn_multihead_strong_aspect_40ep.yaml`.
- Existing tests: `tests/test_cnn_multihead.py`, `tests/test_inference_pipeline.py`,
  `tests/test_metrics.py`, `tests/test_evaluate.py`, and `tests/test_splits.py`.
- Historical experiment description: `docs/cnn-multihead-aspect-ratio-results.md`.

The CNN's five-head architecture is already integrated into HydroZero. Mohamed's existing
`app.api` catalog still needs a reviewed explicit mapping from the public model ID to this
checkpoint's actual filename and matching configuration. No teammate-owned backend or API
contract is changed here.

## Limits and missing artifacts

- Original V1–V3 raw training logs and historical per-image prediction exports were not
  recovered.
- The frozen original V4 Colab validation predictions CSV remains unavailable; the new
  validation CSV above is a fresh reproducibility evaluation.
- Official test metrics are recorded historical results only and were not re-evaluated.
- No images, checkpoints, dataset archives, or private annotations are duplicated in this
  experiment directory.
