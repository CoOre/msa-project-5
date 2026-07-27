#!/usr/bin/env python3
"""
Простой экспорт данных ОДНОЙ таблицы из PostgreSQL в CSV (Задание 3).

Кейс: онлайн-платформа грузоперевозок ежедневно в 20:00 выгружает данные
в хранилище для аналитиков. Демонстрируем экспорт таблицы `shipments`.

Параметры берутся из переменных окружения (задаются через k8s Secret/ConfigMap):
  PG_HOST, PG_PORT, PG_DB, PG_USER, PG_PASSWORD
  EXPORT_TABLE   - какую таблицу выгружать (по умолчанию shipments)
  EXPORT_DIR     - куда писать CSV (по умолчанию /data)
"""
import csv
import os
import sys
from datetime import datetime, timezone

import psycopg2

PG_HOST = os.getenv("PG_HOST", "postgres")
PG_PORT = int(os.getenv("PG_PORT", "5432"))
PG_DB = os.getenv("PG_DB", "logistics")
PG_USER = os.getenv("PG_USER", "analytics")
# Пароль НЕ имеет дефолта: секрет должен приходить из окружения (k8s Secret).
# При его отсутствии - падаем явно, а не работаем со случайным дефолтом.
PG_PASSWORD = os.environ.get("PG_PASSWORD")
EXPORT_TABLE = os.getenv("EXPORT_TABLE", "shipments")
EXPORT_DIR = os.getenv("EXPORT_DIR", "/data")

# Белый список таблиц - защита от SQL-инъекции через имя таблицы.
ALLOWED_TABLES = {"shipments", "shipment_events", "drivers", "vehicles", "clients"}


def log(msg: str) -> None:
    print(f"{datetime.now(timezone.utc).isoformat()} [export] {msg}", flush=True)


def main() -> int:
    if not PG_PASSWORD:
        log("ОШИБКА: не задан PG_PASSWORD (ожидается из k8s Secret)")
        return 3
    if EXPORT_TABLE not in ALLOWED_TABLES:
        log(f"ОШИБКА: таблица '{EXPORT_TABLE}' не разрешена к экспорту")
        return 2

    log(f"Старт экспорта таблицы '{EXPORT_TABLE}' из {PG_HOST}:{PG_PORT}/{PG_DB}")
    try:
        conn = psycopg2.connect(
            host=PG_HOST, port=PG_PORT, dbname=PG_DB,
            user=PG_USER, password=PG_PASSWORD, connect_timeout=10,
        )
    except Exception as e:  # noqa: BLE001
        log(f"ОШИБКА подключения к БД: {e}")
        return 1

    os.makedirs(EXPORT_DIR, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    out_path = os.path.join(EXPORT_DIR, f"{EXPORT_TABLE}_{stamp}.csv")

    rows = 0
    with conn, conn.cursor() as cur:
        cur.execute(f"SELECT * FROM {EXPORT_TABLE} ORDER BY 1")  # noqa: S608 (имя из белого списка)
        headers = [d[0] for d in cur.description]
        with open(out_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(headers)
            for row in cur:
                writer.writerow(row)
                rows += 1
    conn.close()

    log(f"Готово: выгружено строк = {rows}, файл = {out_path}")
    log("---- превью первых строк CSV ----")
    with open(out_path) as f:
        for i, line in enumerate(f):
            if i > 5:
                break
            print(f"    {line.rstrip()}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
