# Stronger CNN multi-head checkpoint

## Reproduce the model

The baseline CNN recipe trained for three epochs. It was still improving at the
last epoch, and validation accuracy showed the final two digit positions were
especially weak. The stronger recipe trains for up to 15 epochs, keeps the same
official train/validation/test splits, uses the existing training augmentations,
and selects the checkpoint with the lowest validation loss.

Run from the repository root:

```powershell
.\.venv\Scripts\python.exe -m src.training.train --config configs/cnn_multihead_strong.yaml
```

This writes `models/cnn_multihead_strong.pt`. Model weights are ignored by Git;
the recipe and this report are tracked, while each developer generates the
checkpoint from the local dataset.

## Results

Metrics use five-character exact match, per-digit accuracy, character error
rate (CER), and per-position digit accuracy. Training and checkpoint selection
used the training and validation splits only. The selected checkpoint was the
epoch 14 checkpoint (zero-based metadata), with validation loss 3.45708; epoch
15 was slightly worse. The held-out test split was evaluated once after model
selection.

| Split / checkpoint | Exact reading | Digit accuracy | CER | Digit positions 1–5 |
| --- | ---: | ---: | ---: | --- |
| Validation, original 3-epoch checkpoint | 6.07% | 54.79% | 45.02% | 97.98%, 60.60%, 58.10%, 31.01%, 26.25% |
| Validation, selected strong checkpoint | 34.05% | 76.18% | 23.71% | 97.98%, 83.15%, 89.82%, 64.82%, 45.12% |
| Held-out test, selected strong checkpoint | 55.10% | 85.92% | 14.00% | 99.40%, 93.55%, 93.10%, 78.05%, 65.50% |

The validation comparison shows a substantial gain over the short baseline,
including the previously weakest final digit. The test score is reported as a
final estimate only; do not use it to tune thresholds or choose future
checkpoints.

## App behavior

The Streamlit model selector routes “CNN multi-têtes” to
`models/cnn_multihead_strong.pt` and `configs/cnn_multihead_strong.yaml`. The
interface still marks readings for review when individual digit confidence is
low; the raw model confidence has not been calibrated.

For the example `test0.jpg`, the selected model predicts `00000`, matching its
label. Its fifth-digit confidence is low, so the review warning remains
appropriate.
