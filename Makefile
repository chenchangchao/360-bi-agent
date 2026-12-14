export UV_CACHE_DIR := $(CURDIR)/.cache/uv
export BUN_INSTALL_CACHE_DIR := $(CURDIR)/.cache/bun
export NEXT_TELEMETRY_DISABLED := 1
.PHONY: install structure
install:
	bun install --frozen-lockfile
	uv sync --frozen
structure:
	python3 -B scripts/structure.py

PY := .venv/bin/python
.PHONY: db secrets stop migrate db-check docker-db
db secrets stop migrate db-check:
	$(PY) scripts/local.py $@
docker-db: secrets
	docker compose --env-file .runtime/local.env up -d --wait db

SOURCE ?= csv
.PHONY: etl integration
etl:
	$(PY) -m apps.worker.pipeline --source $(SOURCE)
integration:
	BI_INTEGRATION=1 $(PY) -m pytest -q tests/test_database.py

SIZE ?= small
SEED ?= 360
.PHONY: simulate
simulate:
	$(PY) -m apps.worker.simulate --size $(SIZE) --seed $(SEED)

.PHONY: web api agent start verify
web api agent start verify:
	$(PY) scripts/serve.py $@

export RUFF_CACHE_DIR := $(CURDIR)/.cache/ruff
.PHONY: lint typecheck test build check
lint:
	.venv/bin/ruff check apps scripts tests
	bun run lint
typecheck:
	bun run typecheck
test:
	$(PY) -m pytest -q tests/test_business.py tests/test_simulation.py
	bun test tests
build:
	bun run build
check: structure lint typecheck test build

.PHONY: audit proxy
audit:
	$(PY) scripts/audit.py
proxy:
	mkdir -p .runtime/nginx/logs
	nginx -p "$(CURDIR)/.runtime/nginx/" -c "$(CURDIR)/infrastructure/nginx.conf" -g 'daemon off;'
