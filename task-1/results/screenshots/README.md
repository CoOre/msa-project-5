# Скриншоты POC (Задание 1)

Стек запущен локально: `docker compose up -d` в `task-1/results`, Airflow UI - http://localhost:18080, MailHog - http://localhost:18025.

| Файл | Что на скриншоте |
| --- | --- |
| `01_dags_list.png` | Список DAG в Airflow 2.9.3: `etl_marketing_poc` (2 успешных запуска, schedule `0 3 * * *`) и `etl_failure_demo` (намеренно падающий, 1 failed run), оба включены |
| `02_grid.png` | Grid-вид `etl_marketing_poc`: успешные раны; задачи `read_orders`, `read_delivery_csv`, `flaky_external_api`, `analyze_and_branch`, `process_high_value`, `process_normal` (skipped - не выбрана веткой), `notify_success` |
| `03_graph.png` | Граф пайплайна: `read_orders` + `read_delivery_csv` -> `flaky_external_api` -> `analyze_and_branch` (BranchPythonOperator) -> ветки `process_high_value` (success) / `process_normal` (skipped) -> `notify_success` (EmailOperator) |
| `04_flaky_retry.png` | Логи задачи `flaky_external_api`: две попытки (attempt 1 - намеренный сбой, attempt 2 - "Повторная попытка: успех") - retry-политика сработала |
| `05_mailhog.png` | Входящие в MailHog: 2 письма "ETL marketing POC — УСПЕХ", alert о падении `etl_failure_demo.failing_step` и 2 alert-письма о retry `flaky_external_api` - уведомления и об успехе, и о неуспехе |
