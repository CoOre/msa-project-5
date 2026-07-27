# Скриншоты трейсинга (Задание 6)

Полный стек с ELK запущен локально: `docker compose up --build -d` в `task-6/results`. Клиент (`client/client.py`) вызывает API автоматически при старте. Текстовый лог прогона - `trace-demo.log`.

Все скриншоты - один запуск с traceId `6a675b5de7956e7c9c1719bc5cde5b45`.

| Файл | Что на скриншоте |
| --- | --- |
| `01_client_response.png` | `docker compose logs client`: клиент дождался `/actuator/health`, вызвал `POST /jobs/import` и получил JSON-ответ со `status: COMPLETED`, `traceId`, `spanId`, `uri` |
| `02_app_trace_logs.png` | `docker compose logs app`: JSON-логи `--> POST /jobs/import traceId=... spanId=...`, запуск job, `Transforming...`, `<-- POST /jobs/import status=200` - все строки под одним traceId |
| `03_kibana_discover.png` | Kibana Discover (`filebeat-*`): записи логов с полями `trace`, `span`, `msg`, `level`, среди них строки `RequestTracingFilter` |
| `04_kibana_by_traceId.png` | Kibana Discover, фильтр `trace: "6a675b5d..."`: сквозная цепочка одного запроса - HTTP-вызов -> запуск job -> Executing step -> Transforming productId=1..5 -> JOB FINISHED -> COMPLETED -> ответ 200 |

Ключевая демонстрация - скриншот 04: по одному `traceId` в Kibana собирается вся цепочка от HTTP-вызова до строк ETL.
