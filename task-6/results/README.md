# Задание 6. Настройка трейсинга

Доработка приложения из Task 5: ETL-задание запускается не при старте, а по вызову HTTP-endpoint. Есть клиент, вызывающий API. Все логи в контексте запроса несут traceId, spanId и URI и отображаются в ELK.

| Требование | Реализация |
| --- | --- |
| Запуск ETL по endpoint | `spring.batch.job.enabled=false` + `JobLaunchController` (`POST /jobs/import`) |
| Клиент | `client/client.py` (сервис `client` в compose) |
| Трейсинг traceId/spanId/URI | Micrometer Tracing (bridge-brave) + `RequestTracingFilter` + JSON-логи с полями trace/span |
| Логи в ELK | Filebeat -> Logstash -> Elasticsearch -> Kibana (стек из Task 5) |
| Демонстрация | `screenshots/` |

Как работает трейсинг: Micrometer Tracing автоматически создаёт span на каждый HTTP-запрос и кладёт traceId/spanId в MDC; logback пишет их в каждую JSON-строку. RequestTracingFilter дополнительно логирует method, uri, traceId, spanId, status и длительность. JobLauncher синхронный, ETL выполняется в потоке запроса, поэтому строки процессора несут тот же traceId - в Kibana по одному traceId видна цепочка от HTTP-вызова до обработки строк.

API:

```
POST /jobs/import      # запуск importProductJob
GET  /actuator/health  # readiness (используется клиентом)
```

Ответ содержит jobExecutionId, status, traceId, spanId, uri. Ошибки запуска: 409 при JobExecutionAlreadyRunningException / JobInstanceAlreadyCompleteException, 500 - прочее; в теле всегда есть traceId для поиска в ELK.

Развитие для prod: запуск сделать асинхронным (202 Accepted + jobExecutionId, статус через GET /jobs/{id} и JobExplorer), чтобы длинная джоба не держала HTTP-соединение. Для POC синхронный вариант нагляднее.

## Запуск

```bash
cd task-6/results
docker compose up --build -d        # нужно >= 8 ГБ памяти Docker
docker compose logs client          # ответ API с traceId
```

Ручной вызов: `curl -s -X POST http://localhost:8080/jobs/import`. В Kibana (http://localhost:5601, index `filebeat-*`) фильтр `trace: "<traceId из ответа>"` показывает всю цепочку.

Лёгкая проверка без ELK: `docker compose -f docker-compose.trace-only.yml up --build`.
