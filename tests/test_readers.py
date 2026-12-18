"""Contrat commun des lecteurs, sans checkpoint ni accès réseau."""

import numpy as np
import pytest
import torch

from src.models.base import BaseReader, Reading
from src.models.classical.reader import ClassicalReader
from src.models.cnn_multihead import CNNMultiHeadReader
from src.models.crnn_ctc import CRNNCTCReader
from src.models.crnn_ctc_legacy import LegacyCRNNCTCReader
from src.models.trocr_reader import TrOCRReader
from src.models.vit_multihead import ViTMultiHeadReader
from src.models.vit_queries import ViTQueriesReader


@pytest.mark.parametrize(
    "reader",
    [
        CNNMultiHeadReader(backbone="resnet18", pretrained=False),
        CRNNCTCReader(),
        LegacyCRNNCTCReader(),
        ViTMultiHeadReader(backbone="vit_tiny_patch16_224", pretrained=False),
        ViTQueriesReader(backbone="vit_tiny_patch16_224", pretrained=False),
        TrOCRReader(pretrained=False),
        ClassicalReader(),
    ],
)
def test_readers_implement_common_contract(reader):
    assert isinstance(reader, BaseReader)
    result = reader.predict(
        np.random.default_rng(42).integers(0, 256, (64, 224, 3), dtype=np.uint8)
    )
    assert isinstance(result, Reading)
    assert isinstance(result.text, str) and len(result.text) == 5
    assert result.text.isdigit()
    assert len(result.digit_confidences) == 5
    assert all(0.0 <= value <= 1.0 for value in result.digit_confidences)


@pytest.mark.parametrize(
    "reader",
    [
        CNNMultiHeadReader(backbone="resnet18", pretrained=False),
        ViTMultiHeadReader(backbone="vit_tiny_patch16_224", pretrained=False),
        ViTQueriesReader(backbone="vit_tiny_patch16_224", pretrained=False),
    ],
)
def test_multihead_logits_have_five_positions_and_ten_classes(reader):
    with torch.inference_mode():
        logits = reader(torch.rand(1, 3, 64, 224))
    assert logits.shape == (1, 5, 10)


def test_crnn_exposes_ctc_sequence_logits():
    reader = CRNNCTCReader()
    with torch.inference_mode():
        logits = reader(torch.rand(1, 3, 64, 224))
    assert logits.ndim == 3
    assert logits.shape[1:] == (1, 11)
