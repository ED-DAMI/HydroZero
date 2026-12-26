import cv2
import numpy as np
import pandas as pd
import torch

from src.data.dataset import MeterDataset
from src.models.base import reading_from_logits
from src.models.cnn_multihead import (
    CNNMultiHeadReader,
    cnn_training_image_to_tensor,
)


def test_cnn_v4_serving_preprocess_matches_dataset_rgb_resize(tmp_path):
    height, width = 67, 241
    y, x = np.mgrid[:height, :width]
    rgb = np.stack(((x * 3 + y) % 256, (y * 5 + x) % 256, (x + y * 7) % 256), axis=-1).astype(
        np.uint8
    )
    image_path = tmp_path / "meter.png"
    assert cv2.imwrite(str(image_path), cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    csv_path = tmp_path / "labels.csv"
    pd.DataFrame([{"image_path": str(image_path), "label": "00876"}]).to_csv(csv_path, index=False)

    training_tensor, label, _ = MeterDataset(csv_path, image_size=(48, 160))[0]
    serving_tensor = cnn_training_image_to_tensor(rgb, (48, 160))[0]
    serving_path_tensor = cnn_training_image_to_tensor(image_path, (48, 160))[0]

    assert label == "00876"
    torch.testing.assert_close(serving_tensor, training_tensor, rtol=0, atol=0)
    torch.testing.assert_close(serving_path_tensor, training_tensor, rtol=0, atol=0)


def test_cnn_v4_raw_rgb_prediction_matches_training_tensor_path():
    height, width = 53, 193
    generator = np.random.default_rng(42)
    rgb = generator.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
    reader = CNNMultiHeadReader(
        backbone="resnet18",
        pretrained=False,
        normalize_input=True,
        image_size=(48, 160),
    ).eval()

    training_tensor = cnn_training_image_to_tensor(rgb, (48, 160))
    serving_tensor = cnn_training_image_to_tensor(rgb, (48, 160))
    with torch.inference_mode():
        direct_logits = reader(training_tensor)
        serving_logits = reader(serving_tensor)
    torch.testing.assert_close(serving_logits, direct_logits, rtol=0, atol=0)
    assert reader.predict(rgb).text == reading_from_logits(direct_logits).text


def test_optimized_tta_matches_batched_mean_logit_inference():
    height, width = 59, 227
    generator = np.random.default_rng(7)
    rgb = generator.integers(0, 256, size=(height, width, 3), dtype=np.uint8)
    reader = CNNMultiHeadReader(
        backbone="resnet18",
        pretrained=False,
        normalize_input=True,
        image_size=(48, 160),
    ).eval()

    base = cnn_training_image_to_tensor(rgb, (48, 160))[0]
    resized_rgb = np.rint(base.permute(1, 2, 0).numpy() * 255.0).clip(0, 255).astype(np.uint8)
    views = [resized_rgb]
    for dx in (-1, 1):
        matrix = np.float32([[1, 0, dx], [0, 1, 0]])
        views.append(
            cv2.warpAffine(
                resized_rgb,
                matrix,
                (160, 48),
                flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REFLECT_101,
            )
        )
    expected_batch = (
        torch.from_numpy(np.stack(views).transpose(0, 3, 1, 2).copy()).float().div_(255.0)
    )
    with torch.inference_mode():
        expected_logits = reader(expected_batch).mean(dim=0, keepdim=True)
    expected = reading_from_logits(expected_logits)
    actual = reader.predict_optimized_horizontal_tta(rgb)

    assert actual.text == expected.text
    np.testing.assert_allclose(
        actual.digit_confidences, expected.digit_confidences, rtol=1e-6, atol=1e-7
    )
