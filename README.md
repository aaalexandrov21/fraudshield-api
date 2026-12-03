# FraudShield API

REST-сервис антифрод-скоринга платёжных транзакций в реальном времени с полным DevOps-циклом: CI/CD, статический анализ, сканирование уязвимостей контейнеров, Docker Compose, мониторинг Prometheus + Grafana и нагрузочное тестирование JMeter.

## Архитектура и стек

* **Приложение:** Python 3.13, FastAPI, Uvicorn, Pydantic.
* **Хранилище состояния:** Redis 7 (подсчёт частоты операций `velocity` за последнюю минуту с автоматическим fallback в память при локальных тестах).
* **Тестирование и статический анализ:** `pytest`, `httpx`, `Ruff` (`pyproject.toml`).
* **CI/CD и безопасность:** GitHub Actions (`.github/workflows/ci.yml`, `.github/workflows/docker-publish.yml`), Trivy (сканирование Docker-образа), GitHub Container Registry (GHCR).
* **Мониторинг:** `prometheus-fastapi-instrumentator`, Prometheus, Grafana с автоматическим provisioning дашборда.
* **Нагрузочное тестирование:** Apache JMeter 5.5 (`load_tests/load_test.jmx`).

## Конфигурация (переменные окружения)

Все параметры задаются через переменные окружения (шаблон в `.env.example`, секреты в репозитории не хранятся):

| Переменная | Значение по умолчанию | Описание |
| :--- | :--- | :--- |
| `APP_PORT` | `8000` | Внешний порт API |
| `APP_VERSION` | `1.1.0` | Версия сервиса в `/health` |
| `HIGH_AMOUNT_THRESHOLD` | `10000` | Порог крупной суммы (`+40` баллов риска) |
| `MAX_TX_PER_MINUTE` | `5` | Лимит транзакций в минуту на пользователя (`+50` баллов) |
| `RISKY_COUNTRIES` | `KP,IR,SY,CU` | Список рисковых стран (`+35` баллов) |
| `REDIS_URL` | `redis://redis:6379/0` | Адрес Redis (в Docker Compose задаётся автоматически) |
| `GRAFANA_ADMIN_USER` | `admin` | Логин Grafana |
| `GRAFANA_ADMIN_PASSWORD` | `admin` | Пароль Grafana |

## Быстрый запуск через Docker Compose

```bash
git clone [https://github.com/aaalexandrov21/fraudshield-api.git](https://github.com/aaalexandrov21/fraudshield-api.git)
cd fraudshield-api
docker compose up -d --build
```
*(Для устаревшей версии утилиты: `docker-compose up -d --build`.)*

После запуска доступны:
* **FraudShield API и Swagger UI:** `http://localhost:8000/docs`
* **Prometheus:** `http://localhost:9090` (таргет `fraudshield-api` во вкладке `Status → Targets`)
* **Grafana:** `http://localhost:3000` (логин/пароль `admin` / `admin` → `Dashboards → FraudShield API Monitoring`)

Остановка и повторный запуск:
```bash
docker compose down
docker compose up -d
```

## Запуск из опубликованного образа GHCR

```bash
docker pull ghcr.io/aaalexandrov21/fraudshield-api:v1.1.0
docker run -d --name fraudshield -p 8000:8000 ghcr.io/aaalexandrov21/fraudshield-api:v1.1.0
```

## Проверка HTTP-эндпоинтов (`curl`)

### 1. Проверка работоспособности (`GET /health`)
```bash
curl http://localhost:8000/health
```
Ожидаемый ответ:
```json
{"status":"ok","version":"1.1.0","storage":"redis_connected"}
```

### 2. Получение активных правил (`GET /api/v1/rules`)
```bash
curl http://localhost:8000/api/v1/rules
```
Ожидаемый ответ:
```json
{"high_amount_threshold":10000.0,"max_tx_per_minute":5,"risky_countries":["KP","IR","SY","CU"]}
```

### 3. Проверка транзакции (`POST /api/v1/check`)
```bash
curl -X POST http://localhost:8000/api/v1/check \
  -H "Content-Type: application/json" \
  -d '{"user_id":"vip_1","amount":25000,"currency":"USD","country":"KP"}'
```
Ожидаемый ответ:
```json
{
  "user_id": "vip_1",
  "risk_score": 75,
  "verdict": "BLOCK",
  "triggered_rules": ["HIGH_AMOUNT", "RISKY_COUNTRY"],
  "tx_count_last_minute": 1
}
```

### 4. Метрики Prometheus (`GET /metrics`)
```bash
curl http://localhost:8000/metrics
```

## Локальный запуск и тесты (без Docker)

```bash
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
ruff check .
pytest -v
uvicorn app.main:app --reload
```

## CI/CD и версионирование

* **CI (`.github/workflows/ci.yml`):** запускается при каждом `push` и `Pull Request` в `main`. Выполняет статический анализ `Ruff` с аннотациями в PR, проверяет зависимости (`pip check`), прогоняет `pytest` и сохраняет отчёты (`ruff-report`, `pytest-report`) в артефактах.
* **Docker Build, Security & Publish (`.github/workflows/docker-publish.yml`):** собирает образ, сканирует его сканером **Trivy** (`CRITICAL,HIGH`) с сохранением артефакта `trivy-security-report`, а при пуше в `main` или создании Git-тега `v*.*.*` публикует версионированный образ в GHCR с тегами `vX.Y.Z`, `sha-<commit>` и `latest`.

## Нагрузочное тестирование

Запуск сценария JMeter против поднятого Docker Compose стека:

```bash
docker run --rm -v "$(pwd)/load_tests:/tests" justb4/jmeter:5.5 \
  -n -t /tests/load_test.jmx -Jhost=host.docker.internal -Jport=8000 \
  -l /tests/results.jtl -e -o /tests/report
```

Подробные результаты и анализ приведены в [`load_tests/LOAD_TEST_REPORT.md`](load_tests/LOAD_TEST_REPORT.md) и [`REPORT.md`](REPORT.md).

## Известные проблемы и способы устранения

* **PowerShell 5.1 (Windows) разрывает JSON в `curl.exe` и аргументы с точкой в `docker run`:** оборачивать JSON-тело и флаги вида `'-Jhost=host.docker.internal'` в одинарные кавычки либо использовать `Invoke-RestMethod`.
* **Ошибка `Empty reply from server` сразу после `docker run -d`:** Uvicorn требует 2–3 секунды на инициализацию; перед проверкой `/health` сделать паузу 3 секунды.
* **Недоступность стороннего экшена `aquasecurity/trivy-action` в CI:** заменено на запуск официального Docker-образа `aquasec/trivy:latest` напрямую в workflow.
* **Разница `p95 Latency` между JMeter (~15 мс) и Grafana (~95 мс):** вызвана линейной интерполяцией функции `histogram_quantile` внутри стандартного нижнего бакета `0.1s` у `prometheus-fastapi-instrumentator`.