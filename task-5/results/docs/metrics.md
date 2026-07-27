# Обоснование выбранных для отправки метрик (Task 5)

## Способ отправки метрик: почему Actuator/Micrometer (pull), а не JMX Exporter / Prometheus Agent

В задании предлагался Prometheus JMX Exporter или Prometheus Agent. Выбран pull через Spring Boot Actuator + Micrometer (`/actuator/prometheus`). Обоснование:

- Нативность для Spring. Micrometer - штатный слой метрик Spring Boot. Метрики Spring Batch (`spring.batch.*`), JVM, CPU, HTTP собираются автоматически, без внешнего агента и без ручного маппинга MBean'ов.
- Богаче бизнес-метрики. JMX Exporter публикует только то, что выставлено как JMX MBeans; метрики шагов/чанков/элементов Spring Batch и кастомные бизнес-счётчики удобнее отдавать через Micrometer, чем городить MBeans.
- Меньше движущихся частей. JMX Exporter - это дополнительный javaagent (jar + конфиг маппинга) на каждом инстансе; Prometheus Agent - отдельный режим сбора для remote-write. Для локального POC и последующего k8s достаточно endpoint'а `/actuator/prometheus`, который Prometheus скрейпит стандартно (`ServiceMonitor`/статический таргет).
- Единый инструмент. Micrometer позже даёт мост в трейсинг (Task 6, `micrometer-tracing`) - один стек наблюдаемости вместо разнородных агентов.

Когда уместнее JMX Exporter: легаси-JVM без Spring Boot/Micrometer, где менять код нельзя, но есть готовые MBeans. Для Prometheus Agent mode (remote-write в центральный Prometheus/Thanos/Mimir) - при переезде в облако с центральным long-term storage; это надстройка над тем же endpoint'ом, менять приложение не требуется.

## Выбранные метрики

Подход RED (Rate/Errors/Duration) для задания + USE (Utilization) для ресурсов.

| Метрика (Prometheus) | Класс | Зачем |
| --- | --- | --- |
| `up{application="batch-processing"}` | доступность | Живость инстанса - база алерта |
| `spring_batch_job_seconds_count{spring_batch_job_status}` / `_sum` / `_max` | Errors/Duration | Число, статусы (COMPLETED/FAILED) и длительность запусков Job - надёжность и SLA (2000 строк <= 30 c) |
| `spring_batch_step_seconds_*` | Duration | Длительность шагов - узкие места ETL |
| `spring_batch_item_read_seconds_count`, `spring_batch_chunk_write_seconds_count` | Rate | Объём обработанных элементов (read/write) - пропускная способность |
| `process_cpu_usage`, `system_cpu_usage` | Utilization | Загрузка CPU - деградация под нагрузкой |
| `jvm_memory_used_bytes{area}` | Utilization | Память heap/nonheap - риск OOM на пиках |
| `jvm_threads_live_threads` | Utilization | Потоки - утечки/пул |
| `http_server_requests_seconds_count` | Rate | Обращения к API (актуально для Task 6 - запуск Job по endpoint) |

Логика: отвечаем на вопросы "успевает ли обработка в SLA" (Duration), "не падают ли задания" (Errors), "какой объём проходит" (Rate), "хватает ли ресурсов" (Utilization).

## Важно: имена лейблов Micrometer

Micrometer в этой версии префиксует теги именем метрики. Реальный лейбл статуса задания - `spring_batch_job_status` (НЕ `status`). Дашборд (`grafana/.../batch-processing-dashboard.json`) и правило (`prometheus/alert.rules.yml`) используют именно `spring_batch_job_status`.
