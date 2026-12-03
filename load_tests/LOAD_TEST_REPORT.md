# Отчёт о нагрузочном тестировании FraudShield API

## 1. Параметры тестового прогона

* **Инструмент:** Apache JMeter 5.5 (контейнер `justb4/jmeter:5.5`)
* **Сценарий:** [`load_tests/load_test.jmx`](./load_test.jmx)
* **Тестируемое окружение:** локальный стек Docker Compose (`api` + `redis` + `prometheus` + `grafana`)
* **Профиль нагрузки:** 20 виртуальных пользователей (threads), ramp-up 10 секунд, длительность 60 секунд, задержка между итерациями (Think Time) 100 мс
* **Сценарии запросов:**
  1. `GET /health` — проверка доступности API и Redis.
  2. `POST /api/v1/check (APPROVE)` — обычная транзакция (`amount=250`, `country=US`).
  3. `POST /api/v1/check (REVIEW)` — крупная сумма (`amount=15000`, `country=DE`).
  4. `POST /api/v1/check (BLOCK)` — крупная сумма + рисковая страна (`amount=25000`, `country=KP`).

## 2. Результаты JMeter

| Сценарий | Запросов | Ошибок | % ошибок | Среднее время (мс) | p95 (мс) | Throughput (req/s) |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| `GET /health` | 2 565 | 0 | 0.00% | 6.80 | 13.00 | 42.95 |
| `POST /api/v1/check (APPROVE)` | 2 564 | 0 | 0.00% | 8.00 | 15.75 | 42.96 |
| `POST /api/v1/check (REVIEW)` | 2 553 | 0 | 0.00% | 7.90 | 15.00 | 42.88 |
| `POST /api/v1/check (BLOCK)` | 2 550 | 0 | 0.00% | 7.98 | 16.00 | 42.90 |
| **Total** | **10 232** | **0** | **0.00%** | **7.67** | **15.00** | **171.03** |

## 3. Сопоставление с метриками Prometheus и Grafana

Во время теста наблюдалась полная корреляция между отчётом JMeter и дашбордом `FraudShield API Monitoring` (`docs/grafana-dashboard.jpeg`):

* **Доступность (`Service Availability`):** стабильно `UP` (100%) на протяжении всего теста.
* **Интенсивность (`Requests per Second`):** зафиксирован пик ~130 req/s на `POST /api/v1/check` (сумма трёх сценариев `APPROVE`, `REVIEW`, `BLOCK` по ~43 req/s) и ~43 req/s на `GET /health`, что совпадает с данными JMeter.
* **Бизнес-метрики (`Anti-Fraud Verdicts`):** счётчики `APPROVE`, `REVIEW` и `BLOCK` синхронно выросли примерно до 2 550 вердиктов каждого типа.
* **Ошибки (`HTTP Errors Rate`):** 0 req/s (отсутствие ответов 4xx и 5xx).
* **Время ответа (`p95 Latency`):** в JMeter фактический p95 составил 15 мс; в Grafana значение ~95 мс объясняется линейной интерполяцией `histogram_quantile` внутри стандартного нижнего бакета `0.1s` библиотеки `prometheus-fastapi-instrumentator`.

## 4. Выводы

Сервис стабильно обрабатывает свыше 170 запросов в секунду при взаимодействии с Redis без деградации времени ответа и без единой ошибки.