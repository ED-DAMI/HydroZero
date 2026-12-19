# Website integration validation log

**Date:** 2026-12-18 · **Branch:** `israe-model-strength`
**Integration path:** Streamlit → `HTTPPredictionClient` → HTTP API → `MeterReadingPipeline` → CNN reader

## Frozen CNN artifact used

- Config: `configs/cnn_multihead_strong_aspect_40ep.yaml`
- Checkpoint: `models/cnn_multihead_strong_aspect_40ep.pt`
- SHA-256: `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222`
- Architecture/input: ResNet18 multi-head, five digit positions, 48×160 reader input
- Initialization: inference creates the architecture with pretrained downloads disabled; ImageNet input normalization remains enabled as in training

## Checks performed

| Check | Evidence | Result |
| --- | --- | --- |
| Streamlit startup | Started on an unused local port in headless mode; `GET /` returned HTTP 200 and the Streamlit app shell. | Pass |
| UI model selection | The CNN selector resolves to the aspect-preserving checkpoint and matching 48×160 config. | Pass |
| Offline model loading | Loaded the local checkpoint with `uv run --no-sync --offline`; `HF_HUB_OFFLINE=1` and `TRANSFORMERS_OFFLINE=1` were set. No pretrained weights were requested. | Pass |
| API health and model catalog | Live local server returned `200` from `GET /health` and listed only `cnn_multihead_strong_aspect_40ep` from `GET /models`. | Pass |
| HTTP prediction | Validation image `train889.jpg` (60×200 RGB crop, target `00029`) was JPEG-encoded by `HTTPPredictionClient` and sent as multipart to `POST /predict`. The server loaded the local checkpoint and returned `00029` on CPU. | Pass |
| API input errors | A malformed image returned `415`; requesting an unlisted model returned `404`. | Pass |
| Leading-zero/output contract | `text` remained the five-character string `00029`; the response included five digit scores, global confidence `0.9540`, and non-negative `duration_ms`. | Pass |
| Test suite | `uv run --no-sync --offline python -m pytest -q` with the Hugging Face offline flags. | 135 passed |
| Crop requirement | UI help and upload hint now state that the five-wheel display must be cropped before upload. | Pass |

The confidence values above are uncalibrated softmax scores. They are not a
probability that the complete reading is correct. The single validation-image
check is an integration smoke check, not a new model evaluation. JPEG
re-encoding changes the returned confidence relative to local array inference;
it did not change this example's reading. The UI shell was smoke-tested over
HTTP; file selection and button interaction were not browser-automated.

## Current boundary

The API follows the existing mobile contract and serves only the verified CNN
checkpoint. The local development server has no authentication or TLS and is
not ready for public production hosting. The trained display detector is also
not available; whole-scene meter photos are therefore not supported by this CNN
path. Production hosting still needs HTTPS, access control, and deployment
limits appropriate to the target environment.
