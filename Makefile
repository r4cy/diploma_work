.PHONY: up up-infra down build migrate bot bot-sh \
        test test-unit test-integration test-cov test-watch \
        load-test experiment logs shell

# ============================================================
# Инфраструктура
# ============================================================

# Вся система в Docker
up:
	docker compose up --build -d

# Только инфра + backend + worker (рекомендуется на Windows)
up-infra:
	docker compose -f docker-compose.infra.yml up --build -d

down:
	docker compose down
	docker compose -f docker-compose.infra.yml down
	docker compose -f docker-compose.test.yml down -v

# Накатить миграции
migrate:
	docker compose -f docker-compose.infra.yml exec backend alembic upgrade head

# Логи backend + worker
logs:
	docker compose -f docker-compose.infra.yml logs -f backend worker

# Запуск бота локально
bot:
	run_bot_local.bat

bot-sh:
	bash run_bot_local.sh

# Интерактивная оболочка в backend-контейнере
shell:
	docker compose -f docker-compose.infra.yml exec backend bash

# ============================================================
# Тесты (все запускаются в Docker)
# ============================================================

# Собрать тестовый образ
build-test:
	docker compose -f docker-compose.test.yml build tests

# Unit-тесты (быстро, без инфраструктуры)
test-unit:
	docker compose -f docker-compose.test.yml run --rm \
	  --no-deps \
	  tests pytest tests/unit -v --tb=short

# Integration-тесты (SQLite in-memory, без PostgreSQL)
test-integration:
	docker compose -f docker-compose.test.yml run --rm \
	  --no-deps \
	  tests pytest tests/integration -v --tb=short

# Все тесты + HTML-отчёт покрытия
test:
	docker compose -f docker-compose.test.yml run --rm \
	  --no-deps \
	  tests pytest tests/unit tests/integration tests/e2e \
	  -v --tb=short \
	  --cov=app --cov-report=term-missing \
	  --cov-report=html:htmlcov

# Только покрытие (терминал)
test-cov:
	docker compose -f docker-compose.test.yml run --rm \
	  --no-deps \
	  tests pytest tests/unit tests/integration tests/e2e \
	  --cov=app --cov-report=term-missing -q

# ============================================================
# Нагрузочный тест (нужен запущенный up-infra + migrate)
# ============================================================
load-test:
	docker compose -f docker-compose.test.yml \
	  --profile loadtest run --rm locust
	python scripts/export_metrics.py

# ============================================================
# Эксперименты раздела 2.3 ВКР
# ============================================================
experiment:
	docker compose -f docker-compose.test.yml \
	  --profile experiment run --rm experiment
