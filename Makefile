.PHONY: install dev test lint run preview card

install:
	pip install -e .

dev:
	pip install -e .[dev] Pillow

test:
	pytest -q

lint:
	ruff check .

run:
	distillr run

preview:
	distillr preview

card:
	distillr run --card --deliver file
