# Отчёт по итоговому проекту DevOps — FraudShield API

## Чек-лист выполнения обязательных требований

| № | Требование | Доказательство / ссылка |
| :---: | :--- | :--- |
| 1 | Исходный код в публичном Git-репозитории | [Репозиторий `aaalexandrov21/fraudshield-api`](https://github.com/aaalexandrov21/fraudshield-api) |
| 2 | Отсутствие секретов в репозитории | [`.gitignore`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/.gitignore), [`.env.example`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/.env.example) и скриншот `Settings → Secrets` ниже |
| 3 | Документация `README.md` с инструкцией по запуску | [`README.md` — Быстрый запуск](https://github.com/aaalexandrov21/fraudshield-api/blob/main/README.md#%D0%B1%D1%8B%D1%81%D1%82%D1%80%D1%8B%D0%B9-%D0%B7%D0%B0%D0%BF%D1%83%D1%81%D0%BA-%D1%87%D0%B5%D1%80%D0%B5%D0%B7-docker-compose) |
| 4 | Минимум два HTTP-эндпоинта, включая `/health` | [`README.md` — Примеры `curl`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/README.md#%D0%BF%D1%80%D0%BE%D0%B2%D0%B5%D1%80%D0%BA%D0%B0-http-%D1%8D%D0%BD%D0%B4%D0%BF%D0%BE%D0%B8%D0%BD%D1%82%D0%BE%D0%B2-curl) (`/health`, `/api/v1/rules`, `/api/v1/check`, `/metrics`) |
| 5 | Настроен CI при push/PR в основную ветку | [Вкладка GitHub Actions](https://github.com/aaalexandrov21/fraudshield-api/actions) и [`.github/workflows/ci.yml`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/.github/workflows/ci.yml) |
| 6 | Подключён статический анализ кода | [Конфиг Ruff `pyproject.toml`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/pyproject.toml) и [PR #1 с демонстрацией срабатывания и фикса Ruff/pytest](https://github.com/aaalexandrov21/fraudshield-api/pull/1) |
| 7 | Запуск одной командой через Docker Compose | [`docker-compose.yml`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/docker-compose.yml) (`docker compose up -d` / `docker-compose up -d`) |
| 8 | Версионированный и опубликованный Docker-образ | [Пакет GHCR `fraudshield-api`](https://github.com/aaalexandrov21/fraudshield-api/pkgs/container/fraudshield-api) с тегами `v1.0.0`, `v1.1.0`, `latest`, `sha-*` |
| 9 | Мониторинг Prometheus и дашборд Grafana | [`prometheus/prometheus.yml`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/prometheus/prometheus.yml), [`grafana/dashboards`](https://github.com/aaalexandrov21/fraudshield-api/tree/main/grafana/dashboards) и скриншот дашборда ниже |
| 10 | Нагрузочное тестирование с отчётом | [Сценарий `load_tests/load_test.jmx`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/load_tests/load_test.jmx), [подробный отчёт](https://github.com/aaalexandrov21/fraudshield-api/blob/main/load_tests/LOAD_TEST_REPORT.md) и сводная таблица ниже |

---

## Дополнительные расширения (раздел 5 ТЗ)

* **5.2. Расширение CI/CD:** автоматическая сборка и публикация версионированного образа в GHCR при создании Git-тега `v*.*.*` ([`.github/workflows/docker-publish.yml`](https://github.com/aaalexandrov21/fraudshield-api/blob/main/.github/workflows/docker-publish.yml)).
* **5.3. Расширенный анализ и безопасность:** автоматическое сканирование Docker-образа сканером уязвимостей **Trivy** (`CRITICAL,HIGH`) в каждом запуске CI с публикацией отчёта `trivy-security-report` в Artifacts.

---

## Подтверждение отсутствия секретов (`Settings → Secrets`)

Для публикации образов используется встроенный временный `GITHUB_TOKEN`, секреты и ключи в коде и истории коммитов отсутствуют.

![GitHub Secrets](docs/github-secrets.png)

---

## Мониторинг (Prometheus + Grafana)

Дашборд `FraudShield API Monitoring` автоматически загружается через provisioning и отображает доступность (`up`), бизнес-метрику вердиктов (`APPROVE`, `REVIEW`, `BLOCK`), RPS по эндпоинтам, время ответа (`p95`) и частоту ошибок `4xx/5xx`.

![Grafana Dashboard](docs/grafana-dashboard.jpeg)

---

## Результаты нагрузочного тестирования (Apache JMeter 5.5)

Профиль: 20 виртуальных пользователей, ramp-up 10 с, длительность 60 с, Think Time 100 мс.

| Сценарий | Запросов | Ошибок | % ошибок | Среднее время (мс) | p95 (мс) | Throughput (req/s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `GET /health` | 2 565 | 0 | 0.00% | 6.80 | 13.00 | 42.95 |
| `POST /api/v1/check (APPROVE)` | 2 564 | 0 | 0.00% | 8.00 | 15.75 | 42.96 |
| `POST /api/v1/check (REVIEW)` | 2 553 | 0 | 0.00% | 7.90 | 15.00 | 42.88 |
| `POST /api/v1/check (BLOCK)` | 2 550 | 0 | 0.00% | 7.98 | 16.00 | 42.90 |
| **Total** | **10 232** | **0** | **0.00%** | **7.67** | **15.00** | **171.03** |