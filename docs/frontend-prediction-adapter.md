# Front-end prediction adapter

The Streamlit review flow uses `PredictionClient`. Its local provider wraps the
shared `MeterReadingPipeline`; its mock provider returns a clearly labelled,
fictional sample for UI-only demonstrations.

## CNN selection and offline loading

The **CNN multi-têtes** choice loads:

- checkpoint: `models/cnn_multihead_strong_aspect_40ep.pt`
- config: `configs/cnn_multihead_strong_aspect_40ep.yaml`
- model: ResNet18, five digit heads, 48×160 input

The config records that training used ImageNet pretraining. At inference, the
app builds the same architecture without requesting pretrained weights from
the network, then loads the trained checkpoint. It keeps the same ImageNet
input normalization used during training. Training configuration and behavior
are unchanged.

## Input and result contract

The checkpoint was trained on cropped five-wheel display strips (the source
recognition images are 60×200). The current config has no trained display
detector, so the app requires users to crop the image to the five wheels before
uploading. The input must be RGB; the reader resizes it to 48×160. A full meter
or scene photo is not localized automatically.

`LocalPredictionClient.predict(image)` returns the shared `Reading` object:

- `text`: exactly five numeric characters; leading zeros remain intact
- `digit_confidences`: five per-position maximum softmax scores in `[0, 1]`
- `confidence`: arithmetic mean of those five scores

These scores are uncalibrated and are display/review signals, not probabilities
of correctness. The UI must keep its review state and must not describe them as
guarantees.

## Shared HTTP API

`src.inference.api` implements the same contract used by the mobile client:

- `GET /health` returns `{"status":"ok"}` when the frozen model files are installed.
- `GET /models` lists the validated CNN model available to serve.
- `POST /predict` accepts multipart `file` and `model` fields. It returns
  `text`, global `confidence`, per-digit `digit_confidences`, and `duration_ms`.
- Unknown model IDs return `404`; malformed/unsupported images return `415`,
  and uploads over the size limit return `413`.

The API accepts JPEG, PNG, and BMP files up to 20 MiB. The display must already
be cropped to the five wheels. Start the service and point Streamlit at it with
PowerShell:

```powershell
uv run python -m src.inference.api --host 127.0.0.1 --port 8000
$env:HYDROZERO_API_URL = "http://127.0.0.1:8000"
uv run streamlit run app/streamlit_app.py
```

When `HYDROZERO_API_URL` is set, Streamlit uses `HTTPPredictionClient` and
offers only the validated 40-epoch CNN. Without it, the app keeps the local
in-process pipeline for development. Both paths load the same checkpoint and
preserve its ImageNet normalization without requesting pretrained weights.

The API is a local development service with no authentication or TLS. It is
not configured as a public production endpoint; production hosting still needs
an HTTPS reverse proxy, access control, and deployment-level concurrency limits.

The mock result (`00427`) is illustrative only. It must not be used for model
evaluation, reported as an actual meter reading, or presented as measured
confidence.
