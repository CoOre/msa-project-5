#!/usr/bin/env python3
"""
Task 6: клиент, вызывающий API запуска ETL-задания Spring Batch.
Простое job-приложение: дожидается готовности сервиса и делает POST /jobs/import.
Ответ содержит traceId/spanId запущенного запроса (для сопоставления с логами в ELK).
"""
import json
import os
import time
import urllib.error
import urllib.request

BASE = os.getenv("APP_URL", "http://app:8080")
HEALTH = BASE + "/actuator/health"
TRIGGER = BASE + "/jobs/import"


def wait_for_app(timeout_s: int = 180) -> None:
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH, timeout=3) as r:
                if r.status == 200:
                    print(f"[client] сервис готов: {HEALTH}", flush=True)
                    return
        except Exception as e:  # noqa: BLE001
            print(f"[client] жду сервис... ({e})", flush=True)
        time.sleep(3)
    raise SystemExit("[client] сервис не поднялся вовремя")


def trigger_job() -> None:
    req = urllib.request.Request(TRIGGER, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            body = json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise SystemExit(f"[client] ошибка запуска: {e.code} {e.read().decode()}")
    print("[client] ETL-задание запущено через API:", flush=True)
    print(json.dumps(body, ensure_ascii=False, indent=2), flush=True)
    print(f"[client] traceId={body.get('traceId')} — ищи его в Kibana", flush=True)


if __name__ == "__main__":
    wait_for_app()
    trigger_job()
