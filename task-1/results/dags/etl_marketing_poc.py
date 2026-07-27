"""
POC пайплайна пакетной обработки данных маркетингового отдела (Задание 1).

Демонстрирует ключевые требования кейса:
  1. Чтение из нескольких источников: PostgreSQL (заказы + пользователи) и файловая система (CSV статусов доставки).
  2. Анализ данных и ВЕТВЛЕНИЕ пайплайна по условию (BranchPythonOperator).
  3. Email-уведомления при УСПЕШНОМ и НЕУСПЕШНОМ завершении (EmailOperator + email_on_failure/callback).
  4. Retry-политика для шагов (default_args.retries + демонстрационный шаг "падает-один-раз-потом-успех").

Все письма перехватывает MailHog -> http://localhost:18025
"""
from __future__ import annotations

import csv
import os
from datetime import timedelta

import pendulum
from airflow import DAG
from airflow.operators.email import EmailOperator
from airflow.operators.python import BranchPythonOperator, PythonOperator
from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.utils.trigger_rule import TriggerRule

# Порог выручки, выше которого пайплайн уходит в "ветку крупных клиентов".
HIGH_VALUE_THRESHOLD = 50_000.0
CSV_PATH = "/opt/airflow/data/delivery_statuses.csv"

default_args = {
    "owner": "marketing",
    "retries": 2,                              # retry-политика для ВСЕХ шагов
    "retry_delay": timedelta(seconds=10),
    "email": ["ops@tradeware.local"],
    "email_on_failure": True,                  # авто-письмо при падении любого шага
    "email_on_retry": True,                    # письмо на каждый retry (видно в MailHog)
}


def read_orders(**context):
    """Источник №1: агрегируем оплаченные заказы из PostgreSQL."""
    hook = PostgresHook(postgres_conn_id="source_db")
    total_revenue, orders_cnt = hook.get_first(
        "SELECT COALESCE(SUM(amount), 0), COUNT(*) FROM orders WHERE status = 'PAID'"
    )
    total_revenue = float(total_revenue)
    print(f"[read_orders] paid_orders={orders_cnt}, total_revenue={total_revenue}")
    context["ti"].xcom_push(key="total_revenue", value=total_revenue)
    context["ti"].xcom_push(key="orders_cnt", value=int(orders_cnt))


def read_delivery_csv(**context):
    """Источник №2: читаем статусы доставки из CSV (файловое хранилище)."""
    with open(CSV_PATH, newline="") as f:
        rows = list(csv.DictReader(f))
    delivered = sum(1 for r in rows if r["delivery_status"] == "DELIVERED")
    problems = sum(1 for r in rows if r["delivery_status"] in ("LOST", "RETURNED"))
    print(f"[read_csv] rows={len(rows)}, delivered={delivered}, problems={problems}")
    context["ti"].xcom_push(key="problem_deliveries", value=problems)


def choose_branch(**context):
    """Анализ + ветвление: крупная выручка -> отдельная ветка обработки."""
    ti = context["ti"]
    total_revenue = ti.xcom_pull(task_ids="read_orders", key="total_revenue")
    print(f"[branch] total_revenue={total_revenue}, threshold={HIGH_VALUE_THRESHOLD}")
    if total_revenue >= HIGH_VALUE_THRESHOLD:
        return "process_high_value"
    return "process_normal"


def process_high_value(**_):
    print("[high_value] Формируем расширенный отчёт по крупным клиентам (VIP/B2B).")


def process_normal(**_):
    print("[normal] Формируем стандартный отчёт.")


def flaky_step(**context):
    """
    Демонстрация RETRY-политики: шаг падает на первой попытке и проходит на второй.
    В UI видно 'up_for_retry' -> 'success', а в MailHog приходит письмо email_on_retry.

    Реализация НЕ опирается на ti.try_number (его семантика менялась между версиями
    Airflow, напр. в 2.10+), а использует файл-маркер, привязанный к run_id: первая
    попытка создаёт маркер и падает, повторная - видит маркер и завершается успехом.
    Маркер уникален на каждый DAG Run, поэтому retry демонстрируется в каждом прогоне.
    """
    run_id = context["run_id"]
    marker = f"/opt/airflow/data/.flaky_{run_id.replace(':', '_').replace('+', '_')}"
    if not os.path.exists(marker):
        with open(marker, "w") as f:
            f.write("attempted")
        print("[flaky] Первая попытка: временная ошибка внешнего API - сработает retry.")
        raise RuntimeError("Временная ошибка внешнего API - сработает retry.")
    print("[flaky] Повторная попытка: успех.")
    os.remove(marker)


with DAG(
    dag_id="etl_marketing_poc",
    description="POC batch-пайплайна: multi-source ETL с ветвлением, retry и email",
    default_args=default_args,
    start_date=pendulum.datetime(2026, 7, 1, tz="UTC"),
    schedule="0 3 * * *",          # ежедневно в 03:00 (пакетный ночной прогон)
    catchup=False,
    tags=["poc", "marketing", "batch"],
) as dag:

    t_read_orders = PythonOperator(task_id="read_orders", python_callable=read_orders)
    t_read_csv = PythonOperator(task_id="read_delivery_csv", python_callable=read_delivery_csv)

    t_flaky = PythonOperator(task_id="flaky_external_api", python_callable=flaky_step)

    t_branch = BranchPythonOperator(task_id="analyze_and_branch", python_callable=choose_branch)

    t_high = PythonOperator(task_id="process_high_value", python_callable=process_high_value)
    t_normal = PythonOperator(task_id="process_normal", python_callable=process_normal)

    # join: выполняется, если хотя бы одна из веток прошла успешно.
    t_join = EmailOperator(
        task_id="notify_success",
        to="marketing-lead@tradeware.local",
        subject="[Airflow] ETL marketing POC — УСПЕХ",
        html_content=(
            "Пайплайн <b>etl_marketing_poc</b> завершился успешно.<br>"
            "Отчёт по остаткам/заказам сформирован и готов к рассылке."
        ),
        trigger_rule=TriggerRule.NONE_FAILED_MIN_ONE_SUCCESS,
    )

    [t_read_orders, t_read_csv] >> t_flaky >> t_branch
    t_branch >> [t_high, t_normal] >> t_join
