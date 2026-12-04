CONFIG ?= configs/cnn_multihead.yaml

.PHONY: sync train eval app test lint

sync:
	uv sync

train:
	uv run python -m src.training.train --config $(CONFIG)

eval:
	uv run python -m src.evaluation.evaluate --config $(CONFIG) --weights models/$(notdir $(basename $(CONFIG))).pt --split test

app:
	uv run streamlit run app/streamlit_app.py

test:
	uv run pytest

lint:
	uv run ruff check . && uv run ruff format --check .
