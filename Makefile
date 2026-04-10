.PHONY: frontend app dmg clean dev test

PYTHON := venv/bin/python
PIP := venv/bin/pip
PYTEST := venv/bin/pytest

# ── Development ──────────────────────────────────────────
dev:
	cd frontend && npm install && npm run build
	$(PIP) install -e ".[dev]"

test:
	$(PYTEST) -q

# ── Packaging ────────────────────────────────────────────
frontend:
	cd frontend && npm install && npm run build

app: frontend
	$(PYTHON) setup_app.py py2app
	@echo ""
	@echo "Built: dist/SmoleParote.app"

dmg: app
	hdiutil create \
		-volname "SmoleParote" \
		-srcfolder dist/SmoleParote.app \
		-ov -format UDZO \
		dist/SmoleParote.dmg
	@echo ""
	@echo "Built: dist/SmoleParote.dmg"

clean:
	rm -rf dist build
