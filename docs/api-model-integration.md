# HydroZero API multi-model integration

> **Current main-based delivery update (2026-12-24):** This branch is based on
> `origin/main` at `e0ef0f9e4a1e0b0eb9336626793d615349c6db00`. The verified
> catalog now contains five variants: `cnn_multihead_strong_aspect_40ep`,
> `crnn_ctc_56`, `crnn_ctc_meilleur`, `wheel_cnn`, and
> `vit_multihead_5_6_s42`. The initial inventory and catalog snapshot below
> records an earlier integration stage; this update is authoritative for the
> current branch.
>
> The V4 checkpoint is unchanged (SHA-256
> `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222`). V4
> TTA runs the frozen OpenCV RGB resize to 48 x 160, then evaluates the
> original view and horizontal translations of -1 px and +1 px with
> `BORDER_REFLECT_101`; it averages the three logits. No horizontal flip is
> performed. The API mode label is
> `v4_horizontal_translation_tta_pm1px_mean_logits`, correcting the former
> misleading `horizontal_flip_tta_mean_logits` label without changing the
> algorithm.
>
> The recorded 1,680-row validation comparison is separate from the
> historical V4 report: baseline V4 was 79.88% exact match, 94.87% digit
> accuracy, 5.06% Levenshtein CER, and 86.31% final-position accuracy; the
> selected translation-TTA run was 80.8333%, 95.0952%, 4.8214%, and 86.7857%,
> respectively (42 corrected readings, 26 newly incorrect, 16 net additional
> exact matches). This validation-selected setting is not an official test
> result. The recorded 93.50% test exact match and 98.58% test digit accuracy
> remain historical V4 metrics; the official test set was not used for TTA.
> Scores remain uncalibrated outputs.

## Status and scope

This local integration branch is based on `origin/develop` at
`ef45d8b7db08aee56a2f280b0db7a8fd8cbde2de`. The work adds a verified V4 CNN
catalog entry and a Wheel CNN inference adapter while retaining the two CRNN
API identifiers and the existing mobile multipart contract. No checkpoint was
trained, modified, or evaluated on the official test set.

The API listens on localhost only for development:

```powershell
uvicorn app.api:app --host 127.0.0.1 --port 8000
```

`GET /health` returns `{"status":"ok"}`. `GET /models` is the source of
availability. `POST /predict` still accepts multipart fields `file` and
`model`; the response retains `text`, `confidence`, and `duration_ms` and adds
model identity, per-digit scores when supplied by the reader, and an explicit
score-semantics note. A prediction is a five-character string, so leading
zeros are preserved.

## Verified model inventory

| Owner / family | API ID | Display name | Source and artifacts | Preprocessing / decoding | Status |
|---|---|---|---|---|---|
| Israe / CNN Multi-head ResNet18 V4 | `cnn_multihead_strong_aspect_40ep` | CNN Multi-head ResNet18 (V4) | Restored scientific contribution commit `befff4db9806c0105625429d02af54b8c484f58a`; `src/models/cnn_multihead.py`, `configs/cnn_multihead_strong_aspect_40ep.yaml`, `models/cnn_multihead_strong_aspect_40ep.pt` | Configured 48 x 160 H x W RGB input; five independent ten-class heads and the existing pipeline's string/postprocessing behavior. Checkpoint SHA-256 is pinned and verified by the API catalog. | Registered; real inference passed. |
| Mohamed / CRNN + CTC | `crnn_ctc_56` | CRNN CTC 56 | Merged PR #38 (`DAMI_CRNN_CTC`, source head `13b702b1e8f349a66f7ac73719f76cfa7d1644b2`, merge `e8818f75a7c69938e0dbec310b436852daa45479`); `src/models/crnn_ctc.py`, `configs/crnn_ctc.yaml`, `models/CRNN_CTC_56.pt` | Grayscale 32 x 128, configured normalization; legacy greedy CTC collapse and five-character zero padding are retained. | Existing API variant preserved; real inference passed. |
| Mohamed / CRNN + CTC | `crnn_ctc_meilleur` | CRNN CTC (meilleur) | Same merged PR and implementation/config; `models/CRNN_CTC_meilleur.pt` | Same CRNN pipeline and legacy decoder. | Existing API variant preserved; real inference passed. |
| Asmae / Wheel CNN | `wheel_cnn` | Wheel CNN | Merged PR #42 (`feat/asmae-wheel-cnn`, source head `84d1487b9c17033b5b30ba57c486c20069514915`, merge `ee0ffbca9d690553bbd32e9c010799fa56ed7a2a`); `src/models/wheel_cnn.py`, `src/training/train_wheel.py`, `models/wheel_cnn.pt`; training record `experiments/wheel_cnn.json` | Convert RGB to gray, resize to 200 x 60 W x H, split into five 40 x 60 wheel crops, normalize each crop in the trained network, score upright and 180-degree orientations and retain the higher mean-score orientation. | Registered with an inference-only adapter config `configs/wheel_cnn.yaml`; real inference passed. |
| Walid / ViT or Transformer | Not registered | Not advertised | User-provided `D:\Documents\S5\elmt fini\vit_multihead_5_6_s42-2026.zip`; selected member `vit_multihead_5_6_s42/meilleur.pt` is 86,613,155 bytes, contains epoch metadata `34`, and has SHA-256 `98740e8d7fd3961edcacc428012c83f005bc795e5908021ce044ff79ef2160e6`. Archive SHA-256 is `8f576694bd0f0947529178932b9779f6c137ee5cf7c9b1c67af8607303e4f096`; ZIP integrity check passed. The archive has no architecture source or inference YAML. | Safe `weights_only=True` deserialization succeeded, but state has `vit.*` and `tetes.*` keys, six heads of 11 classes, and a positional tensor `(1, 57, 384)`. The current repository `src/models/vit_multihead.py` expects five heads of 10 classes and a different `encoder.*` state layout; `configs/vit_multihead.yaml` is not a match. | Checkpoint received, but incompatible with the only verified repository reader/config. Awaiting Walid's exact matching architecture implementation, inference config (input dimensions, preprocessing, decoding), and source provenance. It is not advertised and was not copied into the API branch. |

The supplied ViT archive also contains a `dernier.pt` training-state file
(259,851,695 bytes). It was not used: its matching source/configuration is
not present in the archive or verified project history, and the smaller
`meilleur.pt` checkpoint already demonstrates the same compatibility gap.
Reports and prediction CSVs in that archive were not copied into the API
branch or used to claim a new evaluation.

The API loads pipelines on demand and caches the loaded pipeline per ID. This
avoids loading every checkpoint when the service starts. The Wheel adapter
only supplies the architecture width and source input shape; training metrics
remain in the existing experiment record and are not presented as live API
performance.

### Artifact identities

| Checkpoint | Size | SHA-256 |
|---|---:|---|
| `models/cnn_multihead_strong_aspect_40ep.pt` | 44,897,987 bytes | `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222` |
| `models/CRNN_CTC_56.pt` | 32,791,361 bytes | `8e825a40cee1c7d607933b0dcc50d27ef45ce286680536ad6adf26667312516e` |
| `models/CRNN_CTC_meilleur.pt` | 32,791,361 bytes | `2653530f51e5a7c8012da48867f50406aac90aa71961ca09e60fead855cda7a1` |
| `models/wheel_cnn.pt` | 1,446,088 bytes | `c87fa951e582f2b0e28b8dfb0a22fd35b6ed4de68631f31330734b45414d56df` |

## Real inference smoke evidence

All four registered IDs were sent through the FastAPI `POST /predict`
operation using the same authorized validation image `train889.jpg`. The
validation label is `00029`. Each response returned a five-character
`00029`, with model-specific score arrays and a measured inference duration.
Different real images can of course produce different predictions; this one
sample is only a functional smoke check, not an accuracy comparison.

The actual catalog returned by `GET /models` was:

```json
{
  "models": [
    {"id": "cnn_multihead_strong_aspect_40ep", "name": "CNN Multi-head ResNet18 (V4)", "family": "CNN Multi-head ResNet18", "score_semantics": "Uncalibrated model score; not a probability of correctness."},
    {"id": "crnn_ctc_56", "name": "CRNN CTC 56", "family": "CRNN + CTC", "score_semantics": "Uncalibrated model score; not a probability of correctness."},
    {"id": "crnn_ctc_meilleur", "name": "CRNN CTC (meilleur)", "family": "CRNN + CTC", "score_semantics": "Uncalibrated model score; not a probability of correctness."},
    {"id": "wheel_cnn", "name": "Wheel CNN", "family": "Wheel CNN", "score_semantics": "Uncalibrated model score; not a probability of correctness."}
  ]
}
```

| API ID | Returned reading | Measured inference time |
|---|---:|---:|
| `cnn_multihead_strong_aspect_40ep` | `00029` | 3446.1 ms |
| `crnn_ctc_56` | `00029` | 1137.4 ms |
| `crnn_ctc_meilleur` | `00029` | 93.5 ms |
| `wheel_cnn` | `00029` | 1322.7 ms |

These durations are one local inference each after model loading and are not
benchmark results. The scalar and per-position reader scores are uncalibrated
model outputs, not probabilities that a complete reading is correct. The API
does not claim score calibration.

## Verification evidence

- `pytest -q -p no:cacheprovider`: **254 passed** (170.29 seconds). The
  isolated worktree did not contain the ignored local `data/raw` folder, so a
  temporary junction to the existing project dataset was used for this run
  and removed afterward. No dataset was copied or staged.
- Focused `ruff check app/api.py src/models/factory.py tests/test_api.py`:
  passed.
- `git diff --check`: passed.
- TCP smoke requests on `127.0.0.1:8001`: health, catalog, and four real
  `/predict` requests returned HTTP 200. The existing service on port 8000
  was not stopped or changed.

The tracked split-file hashes were unchanged:

| File | SHA-256 |
|---|---|
| `data/splits/manifest.json` | `c16c2c64fc3718cf4071d329771d0cedb46bec3cc6d9e9dfa184e5074e41ff0d` |
| `data/splits/train.csv` | `edb81730ffd1552043d8c8a84a7d972d79ffbca7c7ded0522faaaf6928a54cc9` |
| `data/splits/val.csv` | `9498ecf3e619cebe841b7c079e6e39998cf611a8fa6134863e699aa60cc8c81b` |
| `data/splits/test.csv` | `65472303c71ed96957a25550796428961043e72a326f1922707fd97ce18c32f7` |

## Validation and errors

Automated API tests cover catalog entries, response compatibility, unknown
IDs, absent or hash-mismatched V4 checkpoint withholding, and decoded images
over the 20-megapixel limit. The request path retains the 10 MiB encoded-file
limit and supported MIME types. Invalid decoding receives a clear 415; unknown
or unavailable IDs receive 404; model-artifact disappearance receives 503;
inference exceptions are logged and return 500 without exposing internal
details.

The existing Flutter client continues to send `file` and `model` and can read
the original response fields. It currently ignores the additional identity,
digit-score, and score-semantics fields, so richer score labeling in the app
requires a separately reviewed mobile change. The mobile worktree was not
modified here.

## Run and verify

From the repository root, with the project's verified Python 3.11 environment:

```powershell
uvicorn app.api:app --host 127.0.0.1 --port 8000
```

The local test command is:

```powershell
python -m pytest -q tests/test_api.py
```

Do not bind the development service to a public interface. For a phone using
ADB reverse, the device can address the host service through the forwarded
loopback port once the phone is connected and the reverse rule is active.

At the time of this integration smoke test, another process already occupied
host port 8000 and served only the two CRNN variants. It was left untouched.
The Samsung phone was not connected in ADB during this run, so integrated
physical-device verification remains outstanding. Once the existing service
owner is safely stopped by its owner, start this branch's server on port 8000,
restore `adb reverse tcp:8000 tcp:8000`, and repeat the mobile tests.

## Remaining coordination

- Ask Walid for the exact source/notebook that creates the `vit.*` encoder and
  six `tetes` output heads, plus the matching inference config (input size,
  preprocessing, five/six-digit and 11-class decoding rules), source
  branch/commit, and confirmation of which checkpoint is final. The supplied
  `meilleur.pt` is deserializable but cannot load into the current
  five-head/ten-class repository reader.
- Confirm with Asmae that the inference-only `configs/wheel_cnn.yaml` adapter
  accurately reflects the published checkpoint's architecture width and
  documented inference path.
- After Mohamed's mobile client is ready to display extended response fields,
  review a small compatibility change for model identity and uncalibrated
  score wording. The existing endpoint contract remains compatible now.
- Host port 8000 is currently occupied by an unrelated-to-this-worktree
  running service; do not terminate it without identifying its owner.

No API benchmark was rerun, no official test predictions were generated, and
no training or checkpoint changes were made.


## Walid ViT checkpoint verification

Walid confirmed that meilleur.pt is the final checkpoint and supplied the
executed training notebook. It defines six position-specific linear heads over
mean-pooled ViT patch tokens. For five-digit examples, the sixth target is the
explicit empty character _ at class index 10; it is not a general unknown
class. Six-digit readings use all six positions. The API preserves valid
six-digit readings rather than truncating them and returns all six raw classes,
raw characters, per-position scores, six-by-eleven softmax rows and logits.

Checkpoint: models/vit_multihead_5_6_s42_meilleur.pt (86,613,155 bytes),
SHA-256 98740e8d7fd3961edcacc428012c83f005bc795e5908021ce044ff79ef2160e6.
It is extracted from the supplied archive and loads with strict=True; all 162
state-dictionary tensors match. The saved epoch is 34 and a zero-input
forward pass returns (1, 6, 11).

The notebook predictions_val.csv was used only to verify decoding on three
rows, not to recompute aggregate metrics: train1491.jpg 00066, train8747.jpg
02153, and train3702.jpg 00293. The live checkpoint reproduced each archived
raw string and decoded reading. The archived metrics report 2,162 validation
images with 97.36% sequence accuracy, and 2,400 official test images with
97.46% aggregate sequence accuracy (2,000 five-digit at 99.15%, 400 six-digit
at 89.00%). Those are recorded notebook results; no official test inference
was run.

The API identifier is vit_multihead_5_6_s42. Its text response can contain
five or six digits. Mobile clients must display that length without
truncation; the complete six-position output is retained in model_output.
