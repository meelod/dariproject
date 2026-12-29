.PHONY: setup lint type test check mock
setup:
	uv sync --all-packages
lint:
	uv run ruff check . && uv run ruff format --check .
type:
	uv run mypy
test:
	uv run pytest --cov --cov-report=term
check: lint type test
	uv run darikit validate-lexicon
	uv run dariaccess validate-data datasets/benchmark/pilot_v0.1.0.jsonl
mock:
	uv run dariaccess run --config experiments/configs/mock.yaml
