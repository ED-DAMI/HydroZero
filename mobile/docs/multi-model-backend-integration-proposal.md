# HydroZero mobile multi-model integration proposal

**Status:** frontend compatibility implemented; backend changes proposed for owner review only.
**Evidence checked:** local `feat/israe-mobile-ui` worktree plus refreshed GitHub references on 2026-12-20. The current `origin/develop` tip is `e15cb88658ea04ce1f7d9e4277b5c17125a03741`; the refreshed `origin/vit_multihead_walid` tip is `7169e4a2463c51b2142e2874eace7e6e49730202`. A matching Asmae/Wheel branch was not listed by the live remote-head query; its previously cached local reference is not treated as a current remote branch.

## Current API evidence

The local FastAPI application was queried with `TestClient`:

```text
GET /models -> HTTP 200
{
  "models": [
    {"id": "crnn_ctc_56", "name": "CRNN CTC 56"},
    {"id": "crnn_ctc_meilleur", "name": "CRNN CTC (meilleur)"}
  ]
}
```

These are the only models currently selectable by the mobile client. The mobile UI gets availability from this response; it does not add an architecture to the catalog based on local files or display an inference result for an unavailable model.

| Team contribution | Evidence in this checkout | Usable through current API? | Missing integration evidence |
| --- | --- | --- | --- |
| Mohamed — CRNN + CTC | `configs/crnn_ctc.yaml`, `src/models/crnn_ctc_legacy.py`, `models/CRNN_CTC_56.pt`, `models/CRNN_CTC_meilleur.pt`; both IDs are explicit in `app/api.py::CHECKPOINT_MODELS` | **Yes:** `crnn_ctc_56`, `crnn_ctc_meilleur` | None for listing and prediction in this API snapshot |
| Israe — CNN Multi-head ResNet18 (V4) | `configs/cnn_multihead_strong_aspect_40ep.yaml`, `src/models/cnn_multihead.py`, `models/cnn_multihead_strong_aspect_40ep.pt`; checkpoint is 44,897,987 bytes and has SHA-256 `875d4b12b1d7a7b9086df373dfb8169d0d8d8ac6b56e15b3489c959446937222` | **No** | The API catalog has no explicit final V4 entry. Generic discovery uses the YAML's `model.name` (`cnn_multihead`) and looks for `models/cnn_multihead.pt`, which is a different, absent file in this checkout. The existing generic CNN checkpoint must not be substituted. |
| Asmae — Wheel CNN | `src/models/wheel_cnn.py`, tracked `models/wheel_cnn.pt`; the formerly cached local `origin/feat/asmae-wheel-cnn` ref was `f9595b9ec73716848adac74d2da8ab04afb5cd7b` | **No** | The refreshed remote-head query returned no branch matching `asmae` or `wheel`. No `wheel_cnn` configuration is present in this checkout, and `src/models/factory.py::build_reader` has no `wheel_cnn` case. A checkpoint alone is not enough to establish the preprocessing and reader contract. |
| Walid — ViT variants | `src/models/vit_multihead.py`, `src/models/vit_queries.py`, `configs/vit_multihead.yaml`, and `configs/vit_queries.yaml`; refreshed `origin/vit_multihead_walid` tip is `7169e4a2463c51b2142e2874eace7e6e49730202` | **No** | Neither `models/vit_multihead.pt` nor `models/vit_queries.pt` is present in the refreshed branch tree. Walid should identify the intended variant and provide its matching verified checkpoint before it is advertised as available. |

The API source has reader-factory support for `cnn_multihead`, `vit_multihead`, and `vit_queries`, but support in the factory does not by itself make a model available: the catalog must resolve a matching configuration and checkpoint, and the chosen ID must load successfully.

## Proposed backend owner changes

These are a proposal for Mohamed and the relevant model owners. No backend file was changed as part of the mobile task.

### 1. Register the frozen V4 checkpoint explicitly

Add this catalog mapping in `app/api.py`:

```python
"cnn_multihead_strong_aspect_40ep": (
    "cnn_multihead_strong_aspect_40ep.yaml",
    "cnn_multihead_strong_aspect_40ep.pt",
    "CNN Multi-head ResNet18 (V4)",
),
```

The existing non-CRNN path in `_pipeline_for` should then pass the matching YAML and exact checkpoint to `MeterReadingPipeline.from_config`. Verify the loaded model reports five digit heads and uses the configured 48 × 160 input. Do not map the ID to `models/cnn_multihead.pt` or alter the frozen file.

Suggested owner verification: assert that `GET /models` includes the exact ID only when both files exist; then run one approved validation-image request and confirm its five-character response preserves leading zeros. Keep the historical official-test metrics as recorded results; this mapping does not authorize a new official test evaluation.

### 2. Register Wheel CNN with Asmae

Ask Asmae to confirm the authoritative checkpoint, its SHA-256, input geometry, color/channel and normalization behavior, and whether `models/wheel_cnn.pt` is the artifact intended for deployment. Add an owner-reviewed config and a `wheel_cnn` reader-factory path that uses the actual implementation and preprocessing. Only then add a stable API ID/catalog entry. Do not infer a deployable API model solely from the presence of the checkpoint.

### 3. Resolve Walid's ViT artifact

Ask Walid to nominate `vit_multihead` or `vit_queries`, and provide the exact matching checkpoint, checksum, config, preprocessing, supported runtime dependencies, and recorded evaluation protocol. Existing factory support is present, but no matching checkpoint was found in the checked-out `models/` directory or cached branch tree. Once an authorized artifact is installed and loading is verified, expose only that specific ID.

## API response compatibility

Current contracts observed in `app/api.py`:

- `GET /models`: `{"models": [{"id": string, "name": string}]}`.
- `POST /predict`: multipart fields `file` and `model`; response includes `text`, `confidence`, and `duration_ms`.
- `confidence` is produced from model digit scores by the existing backend confidence function. It is a model score, not a calibrated probability that the reading is correct.

The mobile client now accepts optional `architecture` and `capabilities` in catalog items and optional `confidence` and `duration_ms` in prediction responses. It sends the exact ID received from `/models`; it does not derive or rename identifiers. Missing score or timing values are displayed as unavailable. Comparison keeps successful outputs when another model fails, lists the failed model, and offers a retry.

For a future additive response enhancement, the backend may attach verified `architecture` and capability metadata to catalog records, and may echo `model_id` in prediction responses. Per-digit scores should only be returned if the chosen reader actually provides them; document their semantics and do not call them calibrated probabilities. Existing fields and clients should remain valid.

## Image safety review proposal

The current endpoint already limits compressed request data to 10 MiB, checks an image MIME type, calls `cv2.imdecode`, and rejects a failed decode. It does not appear to impose a decoded width, height, or total-pixel limit. Compressed-size limits alone do not cap decoded memory use.

Propose an owner-reviewed maximum dimension/pixel policy. Check image dimensions from a safely parsed header before full decode where practical, then validate the decoded shape before inference. The exact limits should be selected against supported camera/gallery images and model preprocessing. Retain the existing byte and MIME checks, and return a clear client error for oversized decoded images. Also consider request concurrency/timeouts so a large dynamic model catalog cannot cause unbounded simultaneous model loading. The mobile compare action now issues model requests sequentially to avoid that client-side burst.

## Mobile implementation and test coverage

The mobile client uses the live catalog without assuming a fixed number of models. It accepts optional metadata, preserves IDs, rejects duplicate catalog IDs to avoid ambiguous dropdown selection, keeps leading-zero strings, and tolerates absent model score/timing fields. Tests use controlled HTTP fixtures only inside automated tests. Runtime results still come exclusively from actual API responses.

Focused files:

- `mobile/lib/models.dart` — model metadata, ID-based selection helper, optional prediction fields, history compatibility, comparison disagreement helper.
- `mobile/lib/api_client.dart` — catalog schema, unchanged backend IDs, multipart request, optional score/timing parsing, error mapping.
- `mobile/lib/main.dart` — dynamic selector metadata, sequential comparison, partial failure display and retry.
- `mobile/test/api_client_test.dart` and `mobile/test/models_test.dart` — dynamic/empty/duplicate catalogs, ID selection and request preservation, optional response fields, unavailable/server/network errors, leading-zero history and disagreement logic.

## Remote-state notes

The remote connection was intermittent during this check. A read-only fetch later refreshed `develop` and `vit_multihead_walid`, and the branch tree was inspected at the hashes recorded above. The live head query showed no matching Asmae/Wheel branch name. Recheck connectivity and confirm Asmae's intended source branch with her before a backend integration change.
