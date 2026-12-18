"""Model selection wiring for the Streamlit app."""

from pathlib import Path

from app.streamlit_app import MODEL_NAMES, _reader_for


def test_cnn_selector_loads_the_stronger_local_checkpoint(monkeypatch):
    """The UI must use the longer-trained checkpoint and its matching config."""
    expected_weights = Path("models/cnn_multihead_strong_aspect_40ep.pt")
    original_is_file = Path.is_file

    def is_file(path):
        return path == expected_weights or original_is_file(path)

    monkeypatch.setattr(Path, "is_file", is_file)

    class StubReader:
        loaded_path = None
        checkpoint_loaded = False
        config = None

        def load(self, path):
            self.loaded_path = Path(path)

    stub = StubReader()

    def build_stub(config, *, checkpoint_loaded=False):
        stub.checkpoint_loaded = checkpoint_loaded
        stub.config = config
        return stub

    monkeypatch.setattr("src.models.factory.build_reader", build_stub)

    reader, error = _reader_for("CNN multi-têtes")

    assert error == ""
    assert reader is stub
    assert stub.loaded_path == expected_weights
    assert stub.checkpoint_loaded is True
    assert MODEL_NAMES["CNN multi-têtes"] == "cnn_multihead_strong_aspect_40ep"
    assert stub.config["data"]["image_size"] == [48, 160]
    assert stub.config["model"]["pretrained"] is True
