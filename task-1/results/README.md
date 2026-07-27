# Задание 1. Выбор и реализация решения для пакетной обработки данных

Выбранное решение - Apache Airflow: оркестратор пакетных пайплайнов (DAG на Python). Закрывает требования кейса штатными средствами, ниже по пунктам.

## Обоснование

### Интеграция с BigQuery, Redshift, Kafka, Spark

Интеграции подключаются готовыми провайдерами (`apache-airflow-providers-*`), писать с нуля ничего не нужно:

| Система | Модуль | Операторы |
| --- | --- | --- |
| BigQuery | providers-google | BigQueryInsertJobOperator, GCSToBigQueryOperator |
| Redshift | providers-amazon | RedshiftDataOperator, S3ToRedshiftOperator |
| Kafka | providers-apache-kafka | ConsumeFromTopicOperator, AwaitMessageSensor |
| Spark | providers-apache-spark | SparkSubmitOperator, LivyOperator |

### Ветвление, условия, event-triggers

Есть из коробки: BranchPythonOperator / @task.branch (ветвление, есть в POC), ShortCircuitOperator и trigger_rule (условия и join-логика), Sensors и Dataset-триггеры (запуск по событию: сообщение в Kafka, появление файла), запуск извне через REST API.

### Fallback, retry, email

- retry: `retries` / `retry_delay` на уровне задачи или DAG (в POC retries=2, шаг `flaky_external_api` проходит через fail -> retry -> success);
- fallback: trigger_rule=all_failed/one_failed для компенсирующих задач, on_failure_callback;
- email: `email_on_failure` / `email_on_retry` в default_args + EmailOperator. В POC настроены письма и об успехе, и о неуспехе (SMTP - MailHog).

### Развёртывание в облаке

Локальный compose переносится без переписывания DAG: managed-варианты - Cloud Composer (GCP), MWAA (AWS); self-managed - официальный Helm-chart + KubernetesExecutor (каждая задача в отдельном pod, горизонтальное масштабирование под ~1 млн записей). Мониторинг - встроенные метрики StatsD/Prometheus и UI.

## POC

Стек в `docker-compose.yaml`: airflow (webserver :18080, scheduler), postgres (метабаза + БД-источник `source`), mailhog (:18025). Порты 18080/18025 - стандартные заняты локально.

Пайплайн `dags/etl_marketing_poc.py`:

1. чтение из двух источников: `read_orders` (PostgreSQL) и `read_delivery_csv` (файл `data/delivery_statuses.csv`);
2. `analyze_and_branch` (BranchPythonOperator) сравнивает выручку с порогом 50 000 и выбирает ветку `process_high_value` / `process_normal`;
3. email при успехе (`notify_success`), при неуспехе (`email_on_failure`, отдельный DAG `etl_failure_demo`) и на retry;
4. retry-политика: retries=2, retry_delay=10s; шаг `flaky_external_api` демонстрирует срабатывание.

## Запуск

```bash
cd task-1/results
docker compose up -d
curl -s localhost:18080/health   # дождаться healthy

docker compose exec airflow-scheduler airflow dags trigger etl_marketing_poc
docker compose exec airflow-scheduler airflow dags trigger etl_failure_demo
```

Airflow UI: http://localhost:18080 (admin/admin из `.env`), MailHog: http://localhost:18025. Остановка: `docker compose down -v`.

Демонстрация - в `screenshots/` (список DAG, ветвление, retry, письма в MailHog).
