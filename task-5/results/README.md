# Задание 5. Мониторинг, оповещение и логирование

Приложение из Task 4 дополнено сбором метрик (Prometheus + Grafana) и централизованным логированием (Filebeat -> Logstash -> Elasticsearch -> Kibana).

Соответствие требованиям:

| Требование | Где |
| --- | --- |
| Доработанная C4-диаграмма | `c4/c4-observability.puml` + `c4/c4-observability.png` |
| Обоснование метрик | `docs/metrics.md` (в т.ч. почему Actuator/Micrometer, а не JMX Exporter) |
| Обоснование отправки логов и алертов | `docs/logging.md` |
| Отправка метрик приложением | Actuator + Micrometer, endpoint `/actuator/prometheus` |
| Compose с Prometheus/Grafana/ELK | `docker-compose.yml` |
| Grafana-дашборд | `grafana/provisioning/dashboards/batch-processing-dashboard.json` |
| Оповещения по метрикам | `prometheus/alert.rules.yml` |
| Сбор логов в ELK | `logback-spring.xml` (JSON) -> `filebeat/` -> `logstash/` -> ES -> Kibana |
| Демонстрация | `screenshots/` |

Алерты:

| Alert | Условие | Severity |
| --- | --- | --- |
| BatchAppInstanceDown | `up{application="batch-processing"} == 0` дольше 30s | critical |
| BatchJobFailed | `sum(spring_batch_job_seconds_count{spring_batch_job_status="FAILED"}) > 0` | warning |

Лейбл статуса именно `spring_batch_job_status` (Micrometer префиксует тег именем метрики). Доставка уведомлений в prod - Alertmanager или Grafana contact points, в POC достаточно состояния Firing в UI.

## Запуск

Стек тяжёлый, нужно >= 8 ГБ памяти Docker.

```bash
cd task-5/results
docker compose up --build -d
# подождать 1-2 минуты, пока поднимутся ES и Kibana
```

- метрики: http://localhost:8080/actuator/prometheus
- Prometheus: http://localhost:9090 (targets, alerts)
- Grafana: http://localhost:3000 (admin/admin), дашборд "Batch Processing"
- Kibana: http://localhost:5601, index pattern `filebeat-*` -> Discover

Остановка: `docker compose down -v`.
