from src.inference.pipeline import MeterReadingPipeline


def test_pipeline_marks_existing_checkpoint_for_offline_reader_build(monkeypatch, tmp_path):
    checkpoint = tmp_path / "trained.pt"
    checkpoint.write_bytes(b"local checkpoint placeholder")
    calls = {}

    class StubReader:
        loaded_path = None

        def load(self, path):
            self.loaded_path = path

    stub = StubReader()

    def build_stub(config, *, checkpoint_loaded=False):
        calls["checkpoint_loaded"] = checkpoint_loaded
        return stub

    monkeypatch.setattr("src.inference.pipeline.build_reader", build_stub)
    config = {
        "data": {"image_size": [48, 160]},
        "model": {"name": "cnn_multihead", "pretrained": True},
    }

    pipeline = MeterReadingPipeline.from_config(config, weights=checkpoint)

    assert pipeline.reader is stub
    assert stub.loaded_path == checkpoint
    assert calls["checkpoint_loaded"] is True
    assert config["model"]["pretrained"] is True
