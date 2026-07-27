# Скриншоты мониторинга/логирования (Задание 5)

Стек запущен локально: `docker compose up --build -d` в `task-5/results` (Prometheus - :9090, Grafana - :3000, Kibana - :5601).

| Файл | Что на скриншоте |
| --- | --- |
| `01_actuator_prometheus_CPU.png` | `http://localhost:8080/actuator/prometheus`: метрики приложения с тегом `application="batch-processing"` (`process_cpu_usage`, `jvm_threads_*`, `logback_events_total`) |
| `01_actuator_prometheus_spring_batch.png` | Тот же endpoint, блок `spring_batch_*`: `spring_batch_job_seconds` (status COMPLETED), `spring_batch_item_read/process`, `spring_batch_chunk_write`, step-метрики `importProductJob`/`step1` |
| `02_prometheus_targets.png` | Prometheus -> Targets: пул `batch-processing` (`http://app:8080/actuator/prometheus`) в состоянии UP |
| `03_prometheus_alerts.png` | Prometheus -> Alerts: загружены правила `BatchAppInstanceDown` (critical) и `BatchJobFailed` (warning), оба Inactive |
| `04_grafana_dashboard.png` | Grafana-дашборд "Batch Processing - метрики приложения": UP, длительность Job, COMPLETED/FAILED, прочитано/записано элементов, CPU, JVM Memory/Threads, HTTP-запросы |
| `05_alert_firing.png` | Prometheus -> Alerts после `docker compose stop app`: `BatchAppInstanceDown` в состоянии FIRING (instance `app:8080`, severity critical) |
| `06_kibana_logs.png` | Kibana Discover (index `filebeat-*`, фильтр `app: "batch-processing"`): JSON-логи Spring Batch (запуск job, `Transformed <Product...>`, `JOB FINISHED`, COMPLETED) с полями `msg`/`level`/`logger`/`trace`/`span` |
