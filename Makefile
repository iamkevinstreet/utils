########################################################################
#                                                                      #
#                               Makefile                               #
#                                                                      #
########################################################################
# Author:            Kevin Street
# Created on:        2026-10-29
# Last modified on:  2026-12-24
#
# One command for each routine task; CI runs the same targets, so local
# and CI checks match.
#
# The Python to run tools with: the project's .venv locally, `PY=python` in CI.

PY ?= .venv/bin/python
PACKAGES := -p kds.args -p kds.settings -p kds.logs -p kds.llm -p kds.evals -p kds.synthetic \
            -p kds.standards -p kds.diagrams -p kds.pipelines
# Pillow 13.0.0, which only reportlab asks for: ImageMath's integer divide or modulo of INT32_MIN
# by -1 crashes the process (GHSA-rr9w-vmjp-9cg9), and no release mends it yet. Only ImageMath
# reaches that code, and no package locked here imports it: reportlab takes Image and ImageChops.
# Drop this once a mended Pillow is out.
AUDIT_IGNORES := CVE-2026-137940

.PHONY: install check test audit diagrams

install:  ## Create .venv from the hashed lockfile
	uv venv --python 3.12
	uv pip install --require-hashes -r requirements-dev.txt

check:  ## Lint, format, strict types and the code standard
	$(PY) -m ruff check .
	$(PY) -m ruff format --check .
	$(PY) -m mypy $(PACKAGES)
	PYTHONPATH=standards:args $(PY) -m kds.standards.cli check .

test:  ## Every package's tests, offline, warnings as errors
	$(PY) -m pytest -W error

audit:  ## Known vulnerabilities in every locked dependency
	$(PY) -m pip_audit --strict -r requirements-dev.txt --require-hashes --disable-pip \
		$(addprefix --ignore-vuln ,$(AUDIT_IGNORES))

diagrams:  ## Redraw docs/architecture.svg and docs/flow.svg
	PYTHONPATH=diagrams:args $(PY) -m kds.diagrams docs/diagrams.toml
