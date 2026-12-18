# CNN multi-head aspect-ratio experiment

## Frozen model and verified results

The selected reader is a ResNet18 CNN with five 10-class digit heads, trained on the
5-digit recognition subset of the Word-Wheel Water Meter Dataset. Its input is resized to
`48 × 160` (height × width), preserving the source crop's `60:200` aspect ratio. The saved
checkpoint is frozen for this experiment; no retraining was done during local verification.

The 40-epoch run selected the checkpoint from **epoch 37 of 40** (the checkpoint stores the
zero-based epoch value `36`). Selection used postprocessed validation exact match, with
validation loss as the tie-breaker. The checkpoint metadata reports validation loss
`0.9950355893` and exact match `0.7988095238`.

| Metric | Local validation (1,680 images) | Official test (2,000 images) |
| --- | ---: | ---: |
| Exact reading match | 79.88% | 93.50% |
| Digit accuracy | 94.87% | 98.58% |
| CER | 5.06% | 1.38% |
| Final digit accuracy | 86.31% | 95.85% |
| Final digit within one | 91.61% | 97.15% |

The **full validation split was evaluated locally and reproduced the documented metrics**.
Local per-position accuracy was 98.63%, 96.49%, 97.62%, 95.30%, and 86.31%. The official
test result and its other metrics were obtained earlier in Colab; the test split was not
rerun locally.

The checkpoint loaded successfully through the shared `MeterReadingPipeline` in a fresh
local process. For the smoke test, target `00029` produced prediction `00029`. The test
suppressed the unnecessary pretrained-weight fetch while retaining the configured ResNet18
ImageNet input normalization; the saved checkpoint supplied the trained model parameters.
All **42 unit tests passed** in the local environment.

## Checkpoint installation for teammates

Obtain `cnn_multihead_strong_aspect_40ep.pt` from the team's shared model-artifact storage
(currently `HydroZero-runs/cnn_multihead_strong_aspect_40ep.pt`). Place it at this exact
repository-relative path:

```text
models/cnn_multihead_strong_aspect_40ep.pt
```

The checkpoint is intentionally ignored by Git because it is a trained binary artifact.
After copying it, verify its SHA-256 before using it:

```powershell
New-Item -ItemType Directory -Force models | Out-Null
Copy-Item "<downloaded-checkpoint-path>" "models\cnn_multihead_strong_aspect_40ep.pt"
(Get-FileHash "models\cnn_multihead_strong_aspect_40ep.pt" -Algorithm SHA256).Hash
```

```bash
mkdir -p models
cp <downloaded-checkpoint-path> models/cnn_multihead_strong_aspect_40ep.pt
sha256sum models/cnn_multihead_strong_aspect_40ep.pt
```

Expected SHA-256:

```text
875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222
```

Run evaluation from the repository root after installing the dataset and the unchanged
split files:

```bash
python -m src.evaluation.evaluate \
  --config configs/cnn_multihead_strong_aspect_40ep.yaml \
  --weights models/cnn_multihead_strong_aspect_40ep.pt \
  --split val
```

The inference configuration has no detector configured. The pipeline input must therefore
already be a cropped meter-display image. For a single-image smoke test, run:

```bash
python -m src.inference.pipeline \
  --config configs/cnn_multihead_strong_aspect_40ep.yaml \
  --weights models/cnn_multihead_strong_aspect_40ep.pt \
  --image path/to/cropped-display.jpg
```

The CLI prints a zero-padded five-digit reading and a confidence, for example
`00029 (confiance 0.991)`. Application callers receive a `Reading` with `text`, five
`digit_confidences`, and aggregate `confidence` fields.

## Configuration and split integrity

- Architecture: ResNet18 with five independent digit heads and 10 classes per head
- Input size: `48 × 160` (height × width)
- Training / validation / official test: 10,187 / 1,680 / 2,000 images
- Training cap: 40 epochs; patience: 6; checkpoint selected by postprocessed validation
  exact match, with validation loss breaking ties
- Leading zeros are retained; rollover consistency postprocessing is applied
- Validation keeps complete reading labels together; no image paths are shared between
  splits, and the audit found no missing/unreadable files or exact decoded-image duplicates
- Reading-label overlap is zero between train and validation, 758 between train and test,
  and 137 between validation and test. The validation and official test scores therefore
  describe different split conditions.

The checkpoint's embedded training config matches the current run configuration apart
from the current YAML's explicit `train.selection_metric` field. The checkpoint records
the equivalent selection metadata as `postprocessed_exact_match`.

## Environment notes and remaining limitations

The local verification used Python 3.11.9 and CPU PyTorch. The repository's `.python-version`
currently says 3.14.5, while the existing `.venv` uses 3.11.9 and has
`include-system-site-packages = true`. Do not replace the working environment until a
separate clean environment has been verified. Recommended reproducibility approach:
create a separate Python 3.11.9 environment with system packages disabled, install from the
repository's `uv.lock`, then confirm `pip check`, all unit tests, checkpoint loading, and
CPU inference before adopting it.

The current environment audit found these issues:

- `pip check` reports inherited package conflicts because the virtual environment exposes
  system packages. Reported examples include Streamlit 1.56.0 requiring Pillow below 13
  while Pillow 13.0.0 is installed. It also reports unrelated inherited conflicts among
  Airflow and its providers, Connexion, Flask-Limiter, Google API and OpenTelemetry protobuf
  packages, `limits`/`packaging`, markdown-it plugins, and `types-requests`/urllib3.
- Installed Matplotlib metadata is 3.10.1, below the project's declared `>=3.10.9`.
- Installed `opencv-python` distribution metadata is 5.0.0.93, below the declared
  `>=5.1.0.95`, although the imported `cv2` reports 5.1.0; `cv2` imports and the test
  suite passed in the current environment.
- ONNX and ONNX Runtime are not installed. They are not needed for PyTorch inference, but
  ONNX export/runtime workflows are unavailable in this environment.

The run YAML sets `model.pretrained: true`. On a fresh machine without cached ResNet18
pretrained weights, constructing the reader may try to contact the model hub before loading
the fine-tuned checkpoint. The checkpoint contains the trained model parameters, so this
initial download is unnecessary, but removing that dependency is a separate deployment
change and has not been implemented in this documentation-only update. The successful
pipeline smoke test skipped that fetch within its verification process; it did not change
the project's inference code or training behavior.

## Reproduction record

The earlier Colab run reported the official test exact match of 93.50%. That result is
preserved as a reported benchmark result and was not recomputed locally. Do not tune this
frozen checkpoint against the official test split.
