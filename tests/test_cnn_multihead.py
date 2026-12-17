import torch
from torch import nn

from src.models.cnn_multihead import CNNMultiHeadReader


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
