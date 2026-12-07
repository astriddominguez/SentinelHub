.DEFAULT_GOAL := help

COMPOSE      := docker compose
DEPENDENCIES := database cache mongodb
ADMIN_TOOLS  := database-admin cache-admin

# Colors (printf works the same in every shell, echo does not)
CYAN   := \033[36m
YELLOW := \033[1;33m
TITLE  := \033[1;36m
RESET  := \033[0m

##@ Ayuda

.PHONY: help
help: ## Muestra todos los comandos disponibles
	@printf "\n$(TITLE) SentinelHub - Development Commands$(RESET)\n"
	@printf "$(TITLE) =====================================$(RESET)\n"
	@awk 'BEGIN {FS = ":.*## "} \
		/^##@/ { printf "\n$(YELLOW) %s$(RESET)\n", substr($$0, 5) } \
		/^[a-zA-Z_-]+:.*## / { printf "  $(CYAN)%-24s$(RESET) %s\n", $$1, $$2 }' $(MAKEFILE_LIST)
	@printf "\n"

##@ Configuración

.PHONY: install
install: ## Instala las dependencias y los hooks de pre-commit
	uv sync --all-extras --dev
	uv run pre-commit install

##@ Docker

.PHONY: start
start: ## Arranca todos los servicios y muestra sus logs
	$(COMPOSE) up -d --build --remove-orphans
	$(COMPOSE) logs -f

.PHONY: start-silent
start-silent: ## Arranca todos los servicios en segundo plano
	$(COMPOSE) up -d --build --remove-orphans

.PHONY: stop
stop: ## Detiene los servicios sin eliminar los volúmenes
	$(COMPOSE) down --remove-orphans

.PHONY: delete
delete: ## Detiene los servicios y BORRA los volúmenes (pide confirmación)
	@printf "Se borrarán TODOS los datos de PostgreSQL, MongoDB y Redis. ¿Continuar? [s/N] " && \
		read answer && [ "$$answer" = "s" ] || { echo "Cancelado."; exit 1; }
	$(COMPOSE) down -v --remove-orphans

.PHONY: dependencies-up
dependencies-up: ## Arranca PostgreSQL, Redis y MongoDB y muestra sus logs
	$(COMPOSE) up -d --remove-orphans $(DEPENDENCIES)
	$(COMPOSE) logs -f $(DEPENDENCIES)

.PHONY: dependencies-up-silent
dependencies-up-silent: ## Arranca PostgreSQL, Redis y MongoDB en segundo plano
	$(COMPOSE) up -d --remove-orphans $(DEPENDENCIES)

.PHONY: dependencies-down
dependencies-down: ## Detiene solo PostgreSQL, Redis y MongoDB
	$(COMPOSE) stop $(DEPENDENCIES)

.PHONY: admin-tools
admin-tools: ## Arranca pgAdmin y RedisInsight
	$(COMPOSE) up -d $(ADMIN_TOOLS)

.PHONY: logs
logs: ## Muestra los logs (uso: make logs, o make logs s=api)
	$(COMPOSE) logs -f $(s)

.PHONY: ps
ps: ## Muestra el estado de los servicios del proyecto
	$(COMPOSE) ps

##@ Desarrollo

.PHONY: dev
dev: ## Arranca FastAPI en modo desarrollo (recarga automática)
	uv run uvicorn app.app:app --reload

.PHONY: module
module: ## Crea un módulo DDD con sus 4 capas (uso: make module name=event)
	@test -n "$(name)" || { echo 'Falta el nombre: make module name=event'; exit 1; }
	uv run python -c "import sys; sys.path.insert(0, 'scripts'); from create_module import create_module; create_module('$(name)')"

.PHONY: clean
clean: ## Elimina cachés y archivos temporales de Python
	find . -type d \( \
		-name "__pycache__" \
		-o -name ".pytest_cache" \
		-o -name ".mypy_cache" \
		-o -name ".ruff_cache" \
	\) -not -path "./.venv/*" -prune -exec rm -rf {} +
	find . -type f \( -name "*.pyc" -o -name "*.pyo" \) -not -path "./.venv/*" -delete

##@ Calidad de código y tests

.PHONY: lint
lint: ## Analiza el código con Ruff
	uv run ruff check .

.PHONY: fix
fix: ## Corrige con Ruff todo lo que se pueda arreglar solo y formatea
	uv run ruff check --fix .
	uv run ruff format .

.PHONY: format
format: ## Formatea automáticamente el código con Ruff
	uv run ruff format .

.PHONY: format-check
format-check: ## Comprueba el formato sin modificar archivos
	uv run ruff format --check .

.PHONY: typecheck
typecheck: ## Comprueba los tipos estáticos con mypy
	uv run mypy .

.PHONY: test
test: ## Ejecuta todos los tests con pytest
	uv run pytest

.PHONY: check
check: lint format-check typecheck test ## Lo mismo que el CI: de lo más rápido a lo más lento

.PHONY: pre-commit
pre-commit: ## Ejecuta manualmente todos los hooks de pre-commit
	uv run pre-commit run --all-files

##@ Base de datos y migraciones

.PHONY: migrate
migrate: ## Aplica todas las migraciones pendientes
	uv run alembic upgrade head

.PHONY: migration
migration: ## Genera una migración (uso: make migration m="add events table")
	@test -n "$(m)" || { echo 'Falta la descripción: make migration m="add events table"'; exit 1; }
	uv run alembic revision --autogenerate -m "$(m)"

.PHONY: downgrade
downgrade: ## Revierte la última migración
	uv run alembic downgrade -1

.PHONY: migration-status
migration-status: ## Muestra la migración actual y comprueba si los modelos coinciden
	uv run alembic current
	uv run alembic check

##@ Git y convenciones

.PHONY: commit-help
commit-help: ## Muestra la guía de Conventional Commits
	@echo ""
	@echo "Conventional Commits - SentinelHub"
	@echo "-----------------------------------"
	@echo "feat:      Nueva funcionalidad"
	@echo "fix:       Corrección de errores"
	@echo "refactor:  Reestructuración del código"
	@echo "test:      Añadir o modificar tests"
	@echo "docs:      Cambios en documentación"
	@echo "style:     Formato del código"
	@echo "build:     Dependencias y configuración"
	@echo "ci:        Cambios en CI/CD"
	@echo "chore:     Tareas de mantenimiento"
	@echo "perf:      Mejoras de rendimiento"
	@echo ""
	@echo "Formato: tipo(ámbito): descripción"
	@echo ""
	@echo "Ejemplos:"
	@echo "  feat(auth): add JWT authentication"
	@echo "  fix(mongodb): handle connection errors"
	@echo "  test(events): add repository tests"
	@echo "  refactor(settings): simplify configuration"
	@echo ""

.PHONY: branch-help
branch-help: ## Muestra la convención para nombrar ramas
	@echo ""
	@echo "Branch naming - SentinelHub"
	@echo "---------------------------"
	@echo "feat/<nombre>      Nueva funcionalidad"
	@echo "fix/<nombre>       Corrección de errores"
	@echo "refactor/<nombre>  Refactorización"
	@echo "test/<nombre>      Tests"
	@echo "docs/<nombre>      Documentación"
	@echo "build/<nombre>     Dependencias, Docker y herramientas"
	@echo "ci/<nombre>        CI/CD"
	@echo "chore/<nombre>     Mantenimiento"
	@echo "hotfix/<nombre>    Corrección urgente"
	@echo ""
	@echo "Ejemplos:"
	@echo "  feat/event-module"
	@echo "  fix/mongodb-connection"
	@echo "  test/authentication"
	@echo "  build/makefile"
	@echo ""
	@echo "Formato: tipo/descripcion-en-kebab-case (mismo tipo que el commit)"
	@echo ""
