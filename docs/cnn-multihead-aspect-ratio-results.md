# CNN multi-head aspect-ratio experiment

## Outcome

The selected model uses the 5-digit recognition subset of the Word-Wheel Water Meter Dataset. Keeping the input crop at the source aspect ratio (`48 × 160` height × width) improved validation exact match compared with the earlier distorted `32 × 160` input. The final candidate was trained with a 40-epoch limit and selected by postprocessed validation exact match, using validation loss to break ties.

The checkpoint and prediction files were created in the Colab project at:

- `models/cnn_multihead_strong_aspect_40ep.pt`
- `experiments/cnn_multihead_strong_aspect_40ep_val_predictions.csv`
- `experiments/cnn_multihead_strong_aspect_40ep_test_predictions.csv`

The model checkpoint is currently a Colab/Drive artifact; this report does not imply it has been added to the Git repository.

## Configuration

- Architecture: pretrained ResNet-18 CNN with five 10-class digit heads
- Input size: `48 × 160` (height × width), matching the original crop's 60:200 aspect ratio
- Training set: 10,187 images
- Validation set: 1,680 images, split by reading label so a full reading value does not appear in both train and validation
- Official test set: 2,000 images, kept out of training and checkpoint selection
- Training cap: 40 epochs; patience: 6
- Checkpoint selection: postprocessed validation exact match; validation loss breaks ties
- Preprocessing: leading zeros preserved; rollover consistency postprocessing applied

## Metrics

| Metric | Validation (1,680 images) | Official test (2,000 images) |
| --- | ---: | ---: |
| Exact reading match | 79.88% | 93.50% |
| Digit accuracy | 94.87% | 98.58% |
| CER | 5.06% | 1.38% |
| Final digit accuracy | 86.31% | 95.85% |
| Final digit within one | 91.61% | 97.15% |

Per-position accuracy:

- Validation: 98.63%, 96.49%, 97.62%, 95.30%, 86.31%
- Official test: 99.50%, 99.25%, 99.40%, 98.90%, 95.85%

The best logged validation exact match was 79.88% (epochs 33 and 37 rounded to the same percentage); epoch 37 had the lower validation loss of those two. Evaluation of the saved checkpoint reproduced 79.88% validation exact match.

## Split-integrity audit

- Train: 10,187 rows and unique image paths
- Validation: 1,680 rows and unique image paths
- Test: 2,000 rows and unique image paths
- Shared image paths: zero for every split pair
- Missing or unreadable images: zero
- Exact decoded-image duplicates across splits: zero
- Shared reading-label values: zero between train and validation; 758 between train and test; 137 between validation and test

The audit found no direct image-path overlap or exact decoded-image duplicates. Reading-label overlap is distinct from image overlap. Validation is deliberately stricter because it holds entire reading values out of training, while the official test set contains some values also seen in training. Therefore, the validation and test scores describe different split conditions; the score gap should be reported rather than treated as a like-for-like comparison.

## Interpretation and next action

The aspect-preserving input gave a large validation improvement over the earlier `32 × 160` run, supporting the choice to preserve the crop geometry. The official test result is 93.50% exact match on the provided benchmark split. Keep this checkpoint fixed and do not tune further against test results.

The Hugging Face unauthenticated-request warning did not prevent training or evaluation. The supplied 40-epoch log does not include a PyTorch device line, so this report does not claim which device ran that experiment.

## Reproduction

From the repository root, with the dataset and generated splits available:

```bash
python -m src.training.train --config configs/cnn_multihead_strong_aspect_40ep.yaml
python -m src.evaluation.evaluate --config configs/cnn_multihead_strong_aspect_40ep.yaml --weights models/cnn_multihead_strong_aspect_40ep.pt --split val
python -m src.evaluation.evaluate --config configs/cnn_multihead_strong_aspect_40ep.yaml --weights models/cnn_multihead_strong_aspect_40ep.pt --split test
```

The matching source code and run configuration are now present in the local branch. The checkpoint and prediction CSVs remain Colab/Drive artifacts; they are not present in the local `models/` or `experiments/` folders and are not included in Git. The reported metrics came from the Colab evaluation outputs supplied for this run.
