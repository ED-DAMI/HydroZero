# CNN model handover

## Frozen model identity

The scientific display name is **CNN Multi-head ResNet18 (V4)**. V4 is an internal
experiment version, not a new standardized CNN architecture. “Aspect-Preserving” refers
to the later input-geometry improvement. The frozen reader has a ResNet18 backbone and
five independent 10-class digit heads; it expects a cropped display image resized to
48 × 160 pixels (height × width). It does not detect or crop a complete water meter.

| Item | Verified value |
| --- | --- |
| Checkpoint filename | `cnn_multihead_strong_aspect_40ep.pt` |
| Repository path | `models/cnn_multihead_strong_aspect_40ep.pt` |
| File size | 44,897,987 bytes (about 42.82 MiB) |
| Matching configuration | `configs/cnn_multihead_strong_aspect_40ep.yaml` |
| Configuration input size | `[48, 160]` |
| Selected epoch | 37 of 40 (checkpoint metadata stores zero-based epoch `36`) |
| Validation exact match | 79.88% on 1,680 examples |
| Validation digit accuracy / CER | 94.87% / 5.06% |
| Recorded official test exact match | 93.50% |
| Recorded official test digit accuracy / CER | 98.58% / 1.38% |
| Expected SHA-256 | `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222` |

The SHA-256 and size were checked against the local file on 2026-12-19. The checkpoint's
embedded configuration reports the same ResNet18, five digits, ten classes, and 48 x 160
input. The embedded validation exact match is `0.7988095238`; the stored `epoch: 36` is
zero-based, so the selected human-facing epoch is 37. The canonical configuration is
tracked in Git. The exact frozen `.pt` file was published on the feature branch in commit
[`b8bd8a4`](https://github.com/ED-DAMI/HydroZero/commit/b8bd8a478e50fb31bf1824e2c7f17e2f5bba93f9)
and merged into `develop` by PR #47 on 2026-12-19. Its SHA-256 was verified before
staging and the file was not modified.

### Runtime requirements

The verified isolated runtime was Python 3.11.9. Use the project `uv.lock` rather than
installing model dependencies ad hoc. The inference path needs PyTorch, torchvision/timm,
NumPy, OpenCV (`opencv-python-headless` supplies `cv2`), and PyYAML. The checkpoint-specific
HTTP API additionally uses Pillow for bounded image validation. The `.venv-clean` setup and
locked installation procedure are documented in `docs/engineering-stabilization.md`.

## Git history and team branch status

The model architecture, training/evaluation code, YAML configuration, experiment report, and
core model tests are already on `develop`:

- PR [#31](https://github.com/ED-DAMI/HydroZero/pull/31), merged as `58e1854`, introduced
the spatial multi-head ResNet18 architecture and its tests (`src/models/cnn_multihead.py`,
`src/training/train.py`, `tests/test_cnn_multihead.py`).
- PR [#44](https://github.com/ED-DAMI/HydroZero/pull/44), merged as `c561741`, included the
stronger reader and aspect-preserving run (`80a0e43`, `b0b4079`), CNN checkpoint report
(`7aa05e5`), and checkpoint-aware inference/API work (`0c98e47`). Its source, configs,
tests, and report are tracked on `develop`.
- PR [#45](https://github.com/ED-DAMI/HydroZero/pull/45), merged as `e0c32b1`, added the
README and presentation/demo materials. It does not contain the frozen checkpoint.
- PR [#46](https://github.com/ED-DAMI/HydroZero/pull/46), merged as `67e6c27`, added UI
review assets. It does not contain the frozen checkpoint.
- The remote branch `israe-model-strength` remains at `fc54456`; at the latest fetch it is
  an ancestor of `develop`, which is 14 commits ahead. Its existing contribution is already
  contained in `develop`. The Clear Water feature branch was
  `feat/israe-clear-water-overview`; PR
  [#47](https://github.com/ED-DAMI/HydroZero/pull/47) was merged on 2026-12-19 as
  `143a702`. The remote feature branch was subsequently deleted. Its Smart Scan, lab, and
  handover additions are now part of `develop`.

The checkpoint is available as an ordinary Git blob on `develop`; team members with
repository read access can retrieve it from the default project history. The repository's
existing CRNN checkpoints are also ordinary Git blobs, and this 44,897,987-byte file is
below GitHub's 50 MiB warning threshold. The repository does not currently use Git LFS for
model files.

### Direct GitHub source paths

These links identify the actual source, tests, report, and published checkpoint available
to teammates.

**Available on `develop` (including the changes merged by PR #47):**

- [CNN multi-head ResNet18 architecture](https://github.com/ED-DAMI/HydroZero/blob/develop/src/models/cnn_multihead.py)
- [Model factory and checkpoint loading](https://github.com/ED-DAMI/HydroZero/blob/develop/src/models/factory.py)
- [Training implementation](https://github.com/ED-DAMI/HydroZero/blob/develop/src/training/train.py)
- [Evaluation implementation](https://github.com/ED-DAMI/HydroZero/blob/develop/src/evaluation/evaluate.py)
- [Aspect-preserving 40-epoch configuration](https://github.com/ED-DAMI/HydroZero/blob/develop/configs/cnn_multihead_strong_aspect_40ep.yaml)
- [CNN architecture tests](https://github.com/ED-DAMI/HydroZero/blob/develop/tests/test_cnn_multihead.py)
- [Inference pipeline tests](https://github.com/ED-DAMI/HydroZero/blob/develop/tests/test_inference_pipeline.py)
- [Verified CNN experiment report](https://github.com/ED-DAMI/HydroZero/blob/develop/docs/cnn-multihead-aspect-ratio-results.md)
- [Frozen epoch-37 checkpoint](https://github.com/ED-DAMI/HydroZero/blob/develop/models/cnn_multihead_strong_aspect_40ep.pt)
- [This handover guide](https://github.com/ED-DAMI/HydroZero/blob/develop/docs/cnn-model-handover.md)
- [Smart Scan tests](https://github.com/ED-DAMI/HydroZero/blob/develop/tests/test_smart_scan.py)
- [Laboratory model tests](https://github.com/ED-DAMI/HydroZero/blob/develop/tests/test_laboratory_models.py)
- [Clear Water frontend sources](https://github.com/ED-DAMI/HydroZero/tree/develop/app/ui)

PR #47 is merged; its merge commit is `143a702`. These source links use `develop`, which
now contains the checkpoint and related feature work.

## Reproduced scientific package

The dedicated contribution branch contains the validation-only reproduction and its
derived scientific figures in [`experiments/cnn_multihead_v4`](../experiments/cnn_multihead_v4/README.md).
The report distinguishes the reproduced 1,680-image validation results from the historical
2,000-image official-test results. The package includes the generation source, metrics,
manifest, English/French Clear Water and print variants, and no dataset images or duplicate
checkpoint. Its architecture figure uses the scientific display name above; “V4” remains
an internal experiment identifier.

To regenerate figures without rerunning validation inference, from the project root run:

```powershell
& .\.venv-clean\Scripts\python.exe experiments\cnn_multihead_v4\publication_figures.py
```

## Team distribution status

A connected Google Drive search found no current result for this checkpoint name, its
aspect-ratio stem, or the historical `HydroZero-runs` folder. An older Colab transcript
mentions a Drive copy, but the file and team permissions could not be verified there.
The verified distribution location is now `develop`, following the merge of PR #47.

A teammate with repository read access can retrieve only the checkpoint without merging:

```powershell
git fetch origin develop
git checkout origin/develop -- models/cnn_multihead_strong_aspect_40ep.pt
(Get-FileHash "models\cnn_multihead_strong_aspect_40ep.pt" -Algorithm SHA256).Hash
```

Expected SHA-256:

```text
875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222
```

The file is 44,897,987 bytes and is stored as an ordinary Git blob, consistent with the
repository's existing CRNN checkpoint convention. The project does not use Git LFS. The
broad ignore rule for `models/cnn_*.pt` remains; `.gitignore` has one narrow exception for
this exact frozen file. No intermediate CNN checkpoints were added. If the team prefers
Drive storage later, an authorized owner can upload this same verified file and separately
confirm teammate access.

## Input and preprocessing

Supply a five-digit meter-display crop. The crop should contain the complete horizontal
digit row with enough border to retain partially rotated wheels. It should not be a photo of
the whole meter: this reader has no detector configured.

The inference pipeline:

1. Converts image paths or encoded image bytes to RGB (using OpenCV to decode them).
2. Resizes the image to 48 × 160 with bilinear interpolation.
3. Scales pixel values to `[0, 1]` and applies the ResNet18 ImageNet channel normalization
   from the model's pretrained configuration.
4. Produces five independent digit-head outputs and takes the highest-scoring class in
   each position.
5. Keeps the result as a five-character string, including leading zeroes, then applies the
   project's rollover-consistency postprocessing in `MeterReadingPipeline.read`.

The values exposed as digit scores are model softmax scores, not calibrated probabilities of
being correct. Postprocessing can change the raw five-head argmax; the shared `Reading`
result contains the final text, five scores, and aggregate score.

## Load and run a real validation smoke example

Use the repository's verified isolated Python 3.11 environment, from the repository root.
The validation image is not stored in Git. Make the official dataset available under
`data/raw/Word-Wheel_Water_Meter_Dataset/` so the relative smoke-test path below resolves;
keep the downloaded archive and extracted images out of Git. The split CSVs are tracked.
The trained checkpoint is loaded without downloading pretrained weights; the existing
factory disables pretrained initialization when a checkpoint is supplied, while retaining
the expected input normalization.

```powershell
$python = ".\.venv-clean\Scripts\python.exe"
$env:HF_HUB_OFFLINE = "1"
$env:TRANSFORMERS_OFFLINE = "1"
& $python -m src.inference.pipeline `
  --config configs/cnn_multihead_strong_aspect_40ep.yaml `
  --weights models/cnn_multihead_strong_aspect_40ep.pt `
  --image data/raw/Word-Wheel_Water_Meter_Dataset/recognition/recognition_5-digit/train/5-digit_train_img/train889.jpg
```

Verified smoke record from 2026-12-19:

| Source | Split | Ground truth | Prediction | Model |
| --- | --- | --- | --- | --- |
| `train889.jpg` | Validation | `00029` | `00029` | Frozen CNN multi-head ResNet18, epoch 37 |

This was a real local inference using the checkpoint. The image belongs to the validation
CSV; it is not an official test example. The environment returned five digit scores, which
are not treated as calibrated correctness probabilities.

## API and application integration

The Streamlit Smart Scan and AI Laboratory discover the model using a same-stem pair:

```text
configs/cnn_multihead_strong_aspect_40ep.yaml
models/cnn_multihead_strong_aspect_40ep.pt
```

They load it through `src.models.factory.build_reader(..., checkpoint_loaded=True)` and
`MeterReadingPipeline`, retaining the existing frontend/API contract.

For an HTTP service that already supports this exact model ID, start the repository's
checkpoint-specific API from the project root:

```powershell
& .\.venv-clean\Scripts\python.exe -m src.inference.api
```

It serves `/health`, `/models`, and multipart `/predict` on `127.0.0.1:8000` by default.
The model ID is `cnn_multihead_strong_aspect_40ep`; send the image field `file` and that
model ID in the `model` field. The response includes the zero-padded `text`, aggregate
`confidence`, five `digit_confidences`, and measured `duration_ms`.

### Existing FastAPI catalog compatibility

The existing `app.api` catalog does **not** currently discover this checkpoint. Its generic
discovery uses the YAML's `model.name` (`cnn_multihead`) to look for
`models/cnn_multihead.pt`; its explicit filename map currently covers the CRNN checkpoints.
It does not expect a generic file named `model.pt`. Therefore, placing or renaming this
checkpoint as `model.pt` will not make that catalog load it. Do not rename the frozen file.

The separate `src.inference.api` is configured with the exact filename and was confirmed
available by its local config/checkpoint presence check; direct `MeterReadingPipeline`
inference was also run successfully. A live HTTP `/predict` request was not exercised in
this handover. A small reviewed catalog/configuration addition is still required before
Mohamed's existing `app.api` can advertise and load this final model. This handover does not
change that teammate-owned API or its request/response contract.

There is also a local ignored file `models/cnn_multihead.pt` (44,893,099 bytes, SHA-256
`993988e6ef42e9be7520cbb1d1845d133c1d7b990ddece0a5925740a1f11a466`). Its metadata is
zero-based epoch `2` and 32 x 160 input. In the current workspace, `app.api` advertises it
under the generic ID `cnn_multihead` while pairing it with the 48 x 160 aspect-ratio YAML.
That is not the frozen epoch-37 checkpoint. Recipients must confirm the exact
`cnn_multihead_strong_aspect_40ep.pt` path and SHA-256 before running the final model.
There is no generic `model.pt` filename contract in the inspected backend.
## Automated tests and scientific evidence

Relevant tracked implementation and test sources include:

- Model and preprocessing: `src/models/cnn_multihead.py`, `src/models/factory.py`,
  `src/models/base.py`, `src/data/dataset.py`, and `src/inference/pipeline.py`.
- Training/evaluation code: `src/training/train.py` and `src/evaluation/evaluate.py`.
- Model and integration tests: `tests/test_cnn_multihead.py`,
  `tests/test_app_model_config.py`, `tests/test_inference_pipeline.py`,
  `tests/test_inference_api.py`, `tests/test_smart_scan.py`, and
  `tests/test_laboratory_models.py`.
- Dedicated contribution checks on `feat/israe-cnn-multihead`:
  `tests/test_cnn_multihead_frozen_checkpoint.py` loads the pinned checkpoint and checks
  its five-head output; `tests/test_cnn_multihead_v4_artifacts.py` verifies the reproduced
  validation CSV, leading zeroes, validation-only scope, and generated-artifact hashes.
- Dataset split verification: `tests/test_splits.py` and `src/data/splits.py`.
- Experiment reports: `docs/cnn-multihead-strong.md` and
  `docs/cnn-multihead-aspect-ratio-results.md`.

Run focused software tests without evaluating the official test split:

```powershell
& .\.venv-clean\Scripts\python.exe -m pytest -q `
  tests/test_cnn_multihead.py `
  tests/test_app_model_config.py `
  tests/test_inference_pipeline.py `
  tests/test_inference_api.py `
  tests/test_smart_scan.py `
  tests/test_laboratory_models.py
```

These are automated software tests, not new scientific evaluation. The recorded full
validation metrics are documented in `docs/cnn-multihead-aspect-ratio-results.md`. The
93.50% official test exact match and 98.58% official test digit accuracy were obtained in
Colab and were **not rerun locally** for this handover.

After adding the two dedicated checks, the full `.venv-clean` regression suite passed:
198 tests. Focused Ruff, Python compilation, `uv pip check` (181 packages), and
`uv lock --check` also passed on this branch.

The older `artifacts/clear-water-phase1/capture_and_check.py` is a Phase 1 capture script,
not a current browser regression suite. It hardcodes a Chrome installation path, writes
screenshots beside itself, and expects some routes to remain Phase 1 placeholders. Moving
it unchanged into the current test suite would produce stale tests; replace it with a
maintained portable browser suite before relying on it for current UI acceptance. Its
existing screenshots remain historical Phase 1 review artifacts.

## Artifact inventory and limitations

| Artifact | Status |
| --- | --- |
| Matching YAML configuration | Tracked in Git and present on `develop` |
| Training, architecture, preprocessing, evaluation source | Tracked in Git and present on `develop` |
| Automated model and inference tests | Tracked in Git and present on `develop` |
| Frozen 40-epoch checkpoint | Tracked on `develop` via merged PR #47; remote blob SHA-256 verified |
| Older generic `models/cnn_multihead.pt` | Present locally and ignored; epoch 3 / 32 x 160; not the frozen model |
| Legacy `models/cnn_multihead_strong_aspect_40ep.yaml` copy | Present locally and ignored; differs from the canonical tracked YAML; do not use as the handover config |
| Original V4 Colab validation prediction CSV | Not found locally or in connected Drive; it remains unavailable |
| Reproduced V4 validation predictions | Newly generated on the dedicated CNN contribution branch at `experiments/cnn_multihead_v4/predictions_validation.csv`; this is not the missing original Colab export |
| Raw logs for the exact V1/V2/V3 chart runs | Unavailable; the 34.40%, 47.20%, and 64.11% summaries remain in the experiment report from supplied outputs |
| Earlier local TensorBoard runs | Ignored under `experiments/`; a different 15-epoch run peaks at 34.17% in epoch 12, and another at 33.75% in epoch 15; these do not reproduce the chart V1 run |
| Older validation predictions | Ignored CSVs for `cnn_multihead`, `cnn_lr1e3`, and `cnn_lr3e4` exist locally; they are not V4 artifacts |
| Legacy test-predictions CSV | `experiments/cnn_multihead_test_predictions.csv` exists locally but its run/checkpoint linkage was not verified; it was not opened, scored, or treated as a V4 artifact |
| Official test result | 93.50% exact match and 98.58% digit accuracy are recorded Colab metrics; the matching V4 test-prediction artifact is not verified |

Do not retrain the frozen model, alter the split files, or rerun/tune on the official test
split to recreate missing artifacts.

## Dedicated CNN contribution branch

The model-specific scientific record and a new reproducibility evaluation are organized in
[`experiments/cnn_multihead_v4/`](https://github.com/ED-DAMI/HydroZero/tree/feat/israe-cnn-multihead/experiments/cnn_multihead_v4)
on the dedicated branch `feat/israe-cnn-multihead`. The directory includes the validation
predictions with raw and postprocessed readings, per-digit softmax scores, metrics, a
manifest with source hashes, the historical experiment summary, and figures derived from
the recorded results or the reproduced validation run. It does not duplicate the checkpoint
or annotation CSV.

The reproduced CPU validation metrics are 79.88095% exact match, 94.86905% digit accuracy,
5.05952% CER, and 86.30952% fifth-digit accuracy on all 1,680 validation images. These
round to the historical recorded results. The official test score remains the previously
recorded Colab result and was not re-evaluated.

Difficulty analysis reads Asmae's `notebooks/data/tags.csv` from branch commit
`87ff44ec646f0b61ba38bfc90a695c83f6526d0c` as a pinned Git object. The validation join
matched all 1,680 filenames with exact label equality. It leaves 1,580 blank `half_digit`
annotations unknown; those rows are excluded from both positive and negative subgroup
metrics. The annotations themselves were not copied or modified.

## Historical artifact hash discrepancies

The pinned hashes in `experiments/cnn_multihead_v4/evaluation_manifest.json` are preserved as recorded. A read-only SHA-256 audit on 2026-12-24 found these tracked files do not match their historical pins:

| File | Manifest SHA-256 | Current SHA-256 |
| --- | --- | --- |
| `architecture_cnn.mmd` | `6222995e22a3e625a6d1bb2789cfd1112b8ede43deb10cf342ebf9646933536e` | `a1aa68a44294f870cbc0f704c8d060de38f3928e1dcef8b427d2cca9998e92b7` |
| `architecture_cnn_fr.mmd` | `f2f122880c116106b2fc545bd056c995623012d68172d16f8472c391ac150ae1` | `777a93b704f94480167889189347866255392dd4f862a8cc06042af65771037f` |
| `experiment_summary.csv` | `7f11488bb352180a77992d4daa91935e36f13f1dbd2a17183c6b0b70c941333e` | `db8e02b1438f257832f1ffbd88e2339d206d070b6de0acd9bdcfcdc7d074772b` |
| `predictions_validation.csv` | `e021cf010c92eba8fcc73e0f971cdb6071085217d812a319be3775f242b2b1e0` | `679af883bf736dcc66ec0ccf95177987587cb076bca5507177befa1437f437a2` |
| `publication_figures.py` | `28d95a1a56c7366bea49d12a9711df84fcd496169fce8e6b07390866bbb67b87` | `9481bae4eb1691792471c5db4ee004e81bb87eb65c8e40738ff3c79161a56a58` |
| `README.md` | `25f12cc3a54c8da7f7cac030efb3c9c3b39cf24bf9743b319b65bdf9e42e6212` | `c24cfff517a1a4c2e32d325d1904a97f9f32c496dd044aeed4d4b25f65c87a68` |
| `reproduce_validation.py` | `e9fa0ceffbc30cd1dab6e17c5e87314c187b6831de1da22a9fa7d12b1081df5e` | `dd6d7d0191ac49cea91ba553c5adfe45ef281cb852755c6443a744db83821187` |

The frozen V4 checkpoint and locked validation split hashes matched their manifest values in the same audit. The existing artifact-integrity tests remain unchanged and fail on the first observed mismatches (`architecture_cnn.mmd` and `reproduce_validation.py`); do not update expected pins or regenerate scientific outputs without the original provenance. These failures are disclosed rather than treated as a fresh reproduction or silently repaired.
