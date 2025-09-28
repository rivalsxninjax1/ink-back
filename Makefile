.PHONY: fmt lint test dev-setup

dev-setup:
	python -m pip install -r requirements.txt
	python -m pip install -r requirements/dev.txt

fmt:
	black . && isort .

lint:
	ruff check .

test:
	pytest

