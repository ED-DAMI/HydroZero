"""Lecteur Hugging Face TrOCR, configurable pour un usage sans poids réseau."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import torch
from torch import nn

from src.models.base import BaseReader, Reading, image_to_tensor


class TrOCRReader(nn.Module, BaseReader):
    """Wrapper TrOCR pour fine-tuning et lecture de séquences numériques."""

    def __init__(
        self,
        checkpoint: str = "microsoft/trocr-small-printed",
        pretrained: bool = False,
        image_size: tuple[int, int] = (64, 64),
    ) -> None:
        super().__init__()
        self.image_size = image_size
        try:
            from transformers import (
                TrOCRConfig,
                ViTConfig,
                VisionEncoderDecoderConfig,
                VisionEncoderDecoderModel,
            )
        except ImportError as error:
            raise ImportError("TrOCRReader requiert le groupe runtime transformers.") from error
        if pretrained:
            self.model = VisionEncoderDecoderModel.from_pretrained(checkpoint)
            self.token_to_digit: dict[int, str] = {}
            raise ValueError(
                "Le checkpoint pré-entraîné nécessite son tokenizer pour décoder le texte; "
                "initialisez avec pretrained=False ou fournissez un tokenizer entraîné."
            )
        encoder_config = ViTConfig(
            image_size=image_size[0],
            patch_size=16,
            hidden_size=128,
            num_hidden_layers=2,
            num_attention_heads=4,
            intermediate_size=256,
        )
        decoder_config = TrOCRConfig(
            vocab_size=12,
            d_model=128,
            decoder_layers=2,
            decoder_attention_heads=4,
            decoder_ffn_dim=256,
            max_position_embeddings=32,
            pad_token_id=0,
            bos_token_id=1,
            eos_token_id=11,
        )
        config = VisionEncoderDecoderConfig.from_encoder_decoder_configs(
            encoder_config, decoder_config
        )
        config.decoder_start_token_id = 1
        config.pad_token_id = 0
        config.eos_token_id = 11
        self.model = VisionEncoderDecoderModel(config)

    def forward(self, image: torch.Tensor, **kwargs: Any) -> Any:
        """Transmet les pixels au modèle encoder-decoder."""
        return self.model(pixel_values=image, **kwargs)

    @torch.inference_mode()
    def predict(self, image: Any) -> Reading:
        """Génère jusqu'à cinq chiffres avec décodage greedy."""
        self.eval()
        tensor = image_to_tensor(image, self.image_size).to(next(self.parameters()).device)
        result = self.model.generate(
            pixel_values=tensor,
            max_new_tokens=7,
            do_sample=False,
            return_dict_in_generate=True,
            output_scores=True,
        )
        tokens = result.sequences[0].tolist()[1:]
        digits = [str((token - 2) % 10) for token in tokens if token not in (0, 1, 11)][:5]
        text = "".join(digits).zfill(5)
        probabilities = [score[0].softmax(dim=-1).max().item() for score in result.scores[:5]]
        confidences = ([0.0] * max(0, 5 - len(probabilities)) + probabilities)[:5]
        return Reading(text, confidences, float(np.mean(confidences)))

    def load(self, path: str | Path) -> None:
        """Charge un checkpoint TrOCR au format Hugging Face ou un state dict."""
        target = Path(path)
        if target.is_dir():
            from transformers import VisionEncoderDecoderModel

            self.model = VisionEncoderDecoderModel.from_pretrained(target)
            return
        state = torch.load(target, map_location="cpu", weights_only=True)
        self.load_state_dict(state.get("model", state))
