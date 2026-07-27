"""
Демонстрация email-уведомления при НЕУСПЕШНОМ завершении пайплайна (Задание 1, п.3).

Шаг исчерпывает retry-попытки и падает -> Airflow автоматически шлёт письмо
(email_on_failure=True) на адрес из default_args. Письмо видно в MailHog (http://localhost:18025).
"""
from __future__ import annotations

from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.python import PythonOperator

default_args = {
    "owner": "marketing",
    "retries": 1,
    "retry_delay": timedelta(seconds=5),
    "email": ["ops@tradeware.local"],
    "email_on_failure": True,
    "email_on_retry": False,
}


def always_fails(**_):
    raise RuntimeError("Критическая ошибка обработки - демонстрация failure-уведомления.")


with DAG(
    dag_id="etl_failure_demo",
    description="Демонстрация email_on_failure",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 7, 1, tz="UTC"),
    schedule=None,             # запуск вручную из UI
    catchup=False,
    tags=["poc", "demo", "failure"],
) as dag:
    PythonOperator(task_id="failing_step", python_callable=always_fails)
