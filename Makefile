.PHONY: setup test demo eval lint format clean

setup:
	uv sync --extra dev

test:
	uv run pytest tests/ -v

demo:
	uv run python src/conductor.py

eval:
	uv run python eval/scorer.py

lint:
	uv run ruff check .

format:
	uv run ruff format .

clean:
	rm -rf .pytest_cache runs/*.jsonl
