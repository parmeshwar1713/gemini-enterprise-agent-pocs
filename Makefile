VENV ?= .venv

.PHONY: install update run eval eval-all eval-retail eval-proptech eval-manufacturing \
        knowledge knowledge-cloud knowledge-cloud-deploy deploy deploy-all lint test clean tools-serve

# Assumes you've already created the venv (e.g. `python -m venv .venv`).
install:
	$(VENV)/bin/python -m pip install --upgrade pip
	$(VENV)/bin/pip install -r requirements.txt
	$(VENV)/bin/pip install -e . --no-deps

update:
	$(VENV)/bin/pip install --upgrade -r requirements.txt
	$(VENV)/bin/pip install -e . --no-deps

run:
	$(VENV)/bin/adk web agents --port 8000

tools-serve:
	$(VENV)/bin/uvicorn tools_server.main:app --port 8080 --reload

knowledge:
	$(VENV)/bin/python -m scripts.create_knowledge

knowledge-cloud:
	$(VENV)/bin/python -m scripts.create_knowledge --create-indexes

knowledge-cloud-deploy:
	$(VENV)/bin/python -m scripts.create_knowledge --create-indexes --deploy

eval-retail:
	$(VENV)/bin/python -m eval.run_eval --agent retail

eval-proptech:
	$(VENV)/bin/python -m eval.run_eval --agent proptech

eval-manufacturing:
	$(VENV)/bin/python -m eval.run_eval --agent manufacturing

eval-all: eval-retail eval-proptech eval-manufacturing

eval: eval-retail

deploy:
	$(VENV)/bin/python -m scripts.deploy --agents retail

deploy-all:
	$(VENV)/bin/python -m scripts.deploy --agents retail proptech manufacturing

lint:
	$(VENV)/bin/ruff check . && $(VENV)/bin/mypy agents

test:
	$(VENV)/bin/pytest -q

clean:
	rm -rf build dist *.egg-info __pycache__ .pytest_cache .ruff_cache .mypy_cache
