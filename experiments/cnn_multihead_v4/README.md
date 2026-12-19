# CNN Multi-head ResNet18 (V4) — scientific record

V4 is the project's internal experiment version label, not a new standardized CNN
architecture. “Aspect-Preserving” describes the input-geometry improvement in the later
experiments.

This directory contains a reproducible, validation-only evaluation of the frozen CNN
multi-head ResNet18 checkpoint and figures generated from project code, verified artifacts,
and the recorded experiment summaries. It does not contain the dataset, training images,
or the checkpoint binary; the checkpoint is already tracked at
`models/cnn_multihead_strong_aspect_40ep.pt`.

## Frozen model

- Scientific display name: **CNN Multi-head ResNet18 (V4)**.
- Architecture: ResNet18 spatial backbone, adaptive pooling to five horizontal positions,
  and five independent linear digit heads with 10 logits each. V4 is an experiment identifier.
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
- Derived from the same CSV: 1,342 readings have zero wrong digit positions, 264 have one,
  58 have two, 13 have three, 3 have four, and none have five. D5 contributes 230/431
  (53.36%) of all digit-position errors. This concentration does not establish a mechanical
  cause for every D5 error.
- Among confirmed `half_digit=true` validation rows, 14/59 have a D5 error (23.73%); among
  confirmed false rows, 4/41 do (9.76%). The 1,580 unknown annotations remain separate; of
  those, 212/1,580 have a D5 error (13.42%). These are descriptive associations with nominal
  Wilson intervals, not causal estimates.
- Recorded official-test exact match is 13.62 percentage points above reproduced validation.
  The official-test metrics are prior Colab records, not reproduced here. The earlier audit
  found no shared paths or exact decoded-image duplicates, but cannot exclude every leakage
  source or dataset-distribution difference.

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

## Publication-quality figures

`publication_figures.py` regenerates the figures from the committed validation prediction
CSV and `metrics.json`; it does **not** rerun validation inference. A single zero-valued
forward pass through the frozen model verifies architecture tensor shapes only, and its
values are discarded. The manifest records the measured shapes:

- Input: `[1, 3, 48, 160]`.
- ResNet18 layer 4 map: `[1, 512, 2, 5]`.
- Adaptive average pool: `[1, 512, 1, 5]`.
- Five position vectors: `[1, 5, 512]`.
- Stacked model logits: `[1, 5, 10]`.

The model's RGB normalization is ImageNet mean `(0.485, 0.456, 0.406)` and standard
deviation `(0.229, 0.224, 0.225)`. The architecture diagram shows actual ResNet18 stages,
measured dimensions, five connected linear heads, per-head softmax and argmax, five-digit
concatenation, leading-zero preservation, and rollover consistency. It is an implementation
diagram, not a feature map or image explanation.

The figure set includes absolute-count, row-normalized, and off-diagonal confusion matrices;
per-position accuracy and error counts; the 0–5 incorrect-position reading distribution;
difficulty subgroup results with nominal two-sided 95% Wilson score intervals; half-digit
coverage and D5 error rates; and a protocol-separated validation/test summary. Confusion
rows are normalized to 100% and show actual-digit support. Tags can overlap, intervals are
nominal binomial intervals, and subgroup comparisons are descriptive rather than causal.
The official-test values are recorded results only and were not rerun.

Figures are exported at 300 dpi as PNG and vector SVG in Clear Water and white print styles,
in English and French. `architecture_cnn.mmd` and `architecture_cnn_fr.mmd` are editable
Mermaid diagrams. Derived counts and shape measurements are recorded in `metrics.json`, and
the generated-file hashes are refreshed in `evaluation_manifest.json`.

Regenerate the figures without inference:

```powershell
& .\.venv-clean\Scripts\python.exe experiments\cnn_multihead_v4\publication_figures.py
```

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
| `reproduce_validation.py` | Reproducible validation-only evaluation and annotation joins; also supports `--figures-only`. |
| `publication_figures.py` | Reproducible Clear Water/print figures from existing validation artifacts; probes the frozen model's output shapes. |
| `predictions_validation.csv` | Actual V4 outputs on all 1,680 validation rows; no test predictions. |
| `metrics.json` | Raw and postprocessed aggregate metrics, error counts, confusion matrix, subgroup metrics, and historical comparison. |
| `evaluation_manifest.json` | Timestamp, environment, command, checkpoint/config/split/tag hashes, and generated artifact hashes. |
| `experiment_summary.csv` | Recorded V1–V4 summaries; V4 reproduced metric alongside the documented value. |
| `architecture_cnn.*` | Measured architecture diagram (PNG/SVG, Clear Water/print, EN/FR) and editable Mermaid sources. |
| `model_evolution.*` | Four recorded summaries and successive gains; no synthetic epoch curve. |
| `aspect_ratio_comparison.*` | Proportional H×W geometry, V2/V3 results, and the non-causal comparison note. |
| `confusion_validation.*` | Absolute validation digit counts and actual-digit supports. |
| `confusion_normalized_validation.*` | Row-normalized matrix, supports, and principal off-diagonal highlights. |
| `confusion_off_diagonal_validation.*` | Supplementary distribution of actual-digit errors. |
| `precision_position_validation.*` | Validation accuracy by position, errors, and D5 error share. |
| `errors_validation.*` | Genuine 0–5 wrong-position counts, position errors, and top digit confusions. |
| `difficulty_analysis_validation.*` | Subgroup counts, Wilson intervals, overall reference, and percentage-point differences. |
| `half_digit_annotation_coverage.*` | True/false/unknown counts and separate D5 error rates, including unknowns. |
| `performance_summary.*` | Reproduced validation and previously recorded official-test protocol. |
| `confusion_validation_counts.csv` | Machine-readable absolute-count validation confusion matrix. |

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
