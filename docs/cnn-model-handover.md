# CNN model handover

## Frozen model identity

The frozen five-digit reader is a CNN multi-head model with a ResNet18 backbone. It has
five 10-class digit heads and expects a cropped display image resized to 48 × 160 pixels
(height × width). It does not detect or crop a complete water meter.

| Item | Verified value |
| --- | --- |
| Checkpoint filename | `cnn_multihead_strong_aspect_40ep.pt` |
| Local path | `models/cnn_multihead_strong_aspect_40ep.pt` |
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
zero-based, so the selected human-facing epoch is 37. The configuration file is tracked in
Git. The `.pt` checkpoint is intentionally excluded by `.gitignore` and must be distributed
as a model artifact.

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
README and presentation/demo materials. It does not contain the ignored `.pt` checkpoint.
- PR [#46](https://github.com/ED-DAMI/HydroZero/pull/46), merged as `67e6c27`, added UI
review assets. It does not contain the ignored `.pt` checkpoint.
- The local remote-tracking ref `origin/israe-model-strength` still points to `fc54456`,
  but a direct `git ls-remote` check found no current remote branch with that name. The
  stale local tip is already contained in `develop`, which is one commit ahead of it. The
  current Clear Water feature branch is `feat/israe-clear-water-overview`, with an open
  draft PR [#47](https://github.com/ED-DAMI/HydroZero/pull/47). Its Smart Scan, lab, and
  handover additions are available on that branch but have not yet merged to `develop`.

Git has no object for `models/cnn_multihead_strong_aspect_40ep.pt` in the inspected local
and remote refs. Team members can fetch the source and tests, but they still need the
verified checkpoint artifact through approved shared storage.

### Direct GitHub source paths

These links identify the actual source and tests available to teammates; they do not include
the ignored checkpoint file.

**Already merged into `develop`:**

- [CNN multi-head ResNet18 architecture](https://github.com/ED-DAMI/HydroZero/blob/develop/src/models/cnn_multihead.py)
- [Model factory and checkpoint loading](https://github.com/ED-DAMI/HydroZero/blob/develop/src/models/factory.py)
- [Training implementation](https://github.com/ED-DAMI/HydroZero/blob/develop/src/training/train.py)
- [Evaluation implementation](https://github.com/ED-DAMI/HydroZero/blob/develop/src/evaluation/evaluate.py)
- [Aspect-preserving 40-epoch configuration](https://github.com/ED-DAMI/HydroZero/blob/develop/configs/cnn_multihead_strong_aspect_40ep.yaml)
- [CNN architecture tests](https://github.com/ED-DAMI/HydroZero/blob/develop/tests/test_cnn_multihead.py)
- [Inference pipeline tests](https://github.com/ED-DAMI/HydroZero/blob/develop/tests/test_inference_pipeline.py)
- [Verified CNN experiment report](https://github.com/ED-DAMI/HydroZero/blob/develop/docs/cnn-multihead-aspect-ratio-results.md)

**Available on draft PR #47, not yet on `develop`:**

- [This handover guide](https://github.com/ED-DAMI/HydroZero/blob/feat/israe-clear-water-overview/docs/cnn-model-handover.md)
- [Smart Scan tests](https://github.com/ED-DAMI/HydroZero/blob/feat/israe-clear-water-overview/tests/test_smart_scan.py)
- [Laboratory model tests](https://github.com/ED-DAMI/HydroZero/blob/feat/israe-clear-water-overview/tests/test_laboratory_models.py)
- [Clear Water frontend sources](https://github.com/ED-DAMI/HydroZero/tree/feat/israe-clear-water-overview/app/ui)

The feature branch and PR #47 were verified open as a draft, targeting `develop`. The PR
head is the authoritative current revision; this document intentionally does not hard-code
a branch-tip hash that becomes stale when the handover is updated.
## Team distribution status

The connected Google Drive search found no current result for the exact checkpoint name,
the aspect-ratio checkpoint stem, or the historical `HydroZero-runs` folder name. An older
Colab transcript records a copy to
`/content/drive/MyDrive/HydroZero-runs/cnn_multihead_strong_aspect_40ep.pt`, but that is
historical evidence only: the file and team permissions could not be verified in the
currently accessible Drive. Do not treat the historical path as a confirmed team download
location.

To share the verified artifact, an owner with access to the team's approved Drive should:

1. Create or use the team-restricted `HydroZero-runs` folder.
2. Upload `models/cnn_multihead_strong_aspect_40ep.pt` without renaming it.
3. Share the file or folder with the project team using the team's normal restricted access.
4. Verify that a teammate can open/download the file, then send the Drive link and record it
   in the team artifact index. Do not enable public link access unless the team explicitly
   approves it.
5. Have each recipient compare the SHA-256 below before loading the file.

PowerShell verification after downloading:

```powershell
New-Item -ItemType Directory -Force models | Out-Null
Copy-Item "<downloaded-file>" "models\cnn_multihead_strong_aspect_40ep.pt"
(Get-FileHash "models\cnn_multihead_strong_aspect_40ep.pt" -Algorithm SHA256).Hash
```

Expected hash:

```text
875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222
```

The checkpoint is about 43 MiB and is not committed to Git or attached to this branch's
pull request. The repository's trained-weight ignore rule is intentional; do not use
`git add -f` to bypass it.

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
| Frozen 40-epoch checkpoint | Present locally; ignored by Git; shared Drive location/team permission not verified |
| Older generic `models/cnn_multihead.pt` | Present locally and ignored; epoch 3 / 32 x 160; not the frozen model |
| Legacy `models/cnn_multihead_strong_aspect_40ep.yaml` copy | Present locally and ignored; differs from the canonical tracked YAML; do not use as the handover config |
| Full V4 validation prediction CSV | Not found locally or in connected Drive; do not recreate as part of this handover |
| Raw logs for the exact V1/V2/V3 chart runs | Unavailable; the 34.40%, 47.20%, and 64.11% summaries remain in the experiment report from supplied outputs |
| Earlier local TensorBoard runs | Ignored under `experiments/`; a different 15-epoch run peaks at 34.17% in epoch 12, and another at 33.75% in epoch 15; these do not reproduce the chart V1 run |
| Older validation predictions | Ignored CSVs for `cnn_multihead`, `cnn_lr1e3`, and `cnn_lr3e4` exist locally; they are not V4 artifacts |
| Legacy test-predictions CSV | `experiments/cnn_multihead_test_predictions.csv` exists locally but its run/checkpoint linkage was not verified; it was not opened, scored, or treated as a V4 artifact |
| Official test result | 93.50% exact match and 98.58% digit accuracy are recorded Colab metrics; the matching V4 test-prediction artifact is not verified |

Do not retrain the frozen model, alter the split files, or rerun/tune on the official test
split to recreate missing artifacts.
