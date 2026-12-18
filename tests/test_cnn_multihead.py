import sys
from types import SimpleNamespace

import torch
from torch import nn

from src.models.cnn_multihead import CNNMultiHeadReader
from src.models.factory import build_reader


def test_inference_can_normalize_without_loading_pretrained_weights(monkeypatch):
    calls = {}

    class FakeBackbone(nn.Module):
        num_features = 1
        pretrained_cfg = {"mean": (0.5, 0.4, 0.3), "std": (0.2, 0.3, 0.4)}

    def create_model(name, *, pretrained, num_classes, global_pool):
        calls["pretrained"] = pretrained
        return FakeBackbone()

    monkeypatch.setitem(sys.modules, "timm", SimpleNamespace(create_model=create_model))
    reader = CNNMultiHeadReader(pretrained=False, normalize_input=True)

    assert calls["pretrained"] is False
    assert reader.normalize_input is True
    torch.testing.assert_close(reader._input_mean.flatten(), torch.tensor([0.5, 0.4, 0.3]))
    torch.testing.assert_close(reader._input_std.flatten(), torch.tensor([0.2, 0.3, 0.4]))


def test_pretrained_training_mode_keeps_its_original_initialization(monkeypatch):
    calls = {}

    class FakeBackbone(nn.Module):
        num_features = 1
        pretrained_cfg = {"mean": (0.5, 0.4, 0.3), "std": (0.2, 0.3, 0.4)}

    def create_model(name, *, pretrained, num_classes, global_pool):
        calls["pretrained"] = pretrained
        return FakeBackbone()

    monkeypatch.setitem(sys.modules, "timm", SimpleNamespace(create_model=create_model))
    reader = CNNMultiHeadReader(pretrained=True)

    assert calls["pretrained"] is True
    assert reader.normalize_input is True


def test_factory_avoids_pretrained_download_for_checkpoint_inference(monkeypatch):
    calls = {}

    class FakeBackbone(nn.Module):
        num_features = 1
        pretrained_cfg = {"mean": (0.485, 0.456, 0.406), "std": (0.229, 0.224, 0.225)}

    def create_model(name, *, pretrained, num_classes, global_pool):
        calls["pretrained"] = pretrained
        return FakeBackbone()

    monkeypatch.setitem(sys.modules, "timm", SimpleNamespace(create_model=create_model))
    reader = build_reader(
        {
            "data": {"image_size": [48, 160]},
            "model": {"name": "cnn_multihead", "backbone": "resnet18", "pretrained": True},
        },
        checkpoint_loaded=True,
    )

    assert calls["pretrained"] is False
    assert reader.normalize_input is True


def test_multihead_heads_receive_distinct_horizontal_regions():
    reader = CNNMultiHeadReader(pretrained=False)
    reader.backbone = nn.Identity()
    reader.heads = nn.ModuleList([nn.Linear(1, 1, bias=False) for _ in range(5)])
    for head in reader.heads:
        nn.init.ones_(head.weight)

    feature_map = torch.arange(1, 6, dtype=torch.float32).view(1, 1, 1, 5)
    with torch.inference_mode():
        logits = reader(feature_map)

    assert logits.shape == (1, 5, 1)
    torch.testing.assert_close(logits.flatten(), torch.arange(1, 6, dtype=torch.float32))
