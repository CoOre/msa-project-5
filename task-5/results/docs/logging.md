# Обоснование способа отправки логов и конфигурации оповещений (Task 5)

## 1. Способ отправки логов

Путь: JSON-логи в stdout -> Filebeat -> Logstash -> Elasticsearch -> Kibana.

- Формат - JSON (`logback-spring.xml`, `logstash-logback-encoder`): каждая запись - структурированный объект с полями `ts`, `level`, `logger`, `thread`, `msg`, `trace`/`span` (для трейсинга Task 6), `class/method/line`. Структурированные логи индексируются и фильтруются в Kibana без хрупкого grok-парсинга.
- Сбор - Filebeat читает docker stdout контейнеров (`/var/lib/docker/containers`). Приложение не знает про транспорт логов (12-factor: пишем в stdout), не нужен файловый аппендер и ротация внутри контейнера; в k8s разворачивается как DaemonSet. Filebeat декодирует JSON (`decode_json_fields`) и добавляет docker-метаданные.
- Обработка - Logstash (`beats` :5044 -> `elasticsearch`), индекс `filebeat-7.17.28-YYYY.MM.dd` - единая точка трансформации/обогащения.
- Хранение/просмотр - Elasticsearch + Kibana: полнотекстовый поиск, фильтры по уровню/трейсу.

Почему не альтернативы:
- *Прямой appender в ES из приложения* - связывает приложение с транспортом, хуже при недоступности ES.
- *Только файлы + ручной просмотр* - не централизованно, не решает задачу "свести логи и метрики в одну картину".
- *Filebeat -> напрямую в ES (без Logstash)* - проще, но теряем единую точку трансформации; при росте номенклатуры источников (планы TradeWare) Logstash полезен.

### POC-допущения по логированию
- `callerData` включён (`class/method/line/file` в каждой записи). Это удобно для отладки, но заметно нагружает logback (вычисление stack trace на каждый лог). В prod под нагрузкой - отключить `callerData` или включать только для WARN/ERROR.
- Индексы `filebeat-*` без ILM/retention - для prod настроить lifecycle-политику (rollover, удаление старых индексов).

## 2. Конфигурация оповещений

Оповещения - правила Prometheus (`prometheus/alert.rules.yml`, видны в Prometheus UI -> *Alerts*):

| Alert | Условие | Severity | Смысл |
| --- | --- | --- | --- |
| `BatchAppInstanceDown` | `up{application="batch-processing"} == 0` в течение 30s | critical | Приложение недоступно - обработка не идёт |
| `BatchJobFailed` | `sum(spring_batch_job_seconds_count{spring_batch_job_status="FAILED"}) > 0` | warning | Есть неуспешные запуски ETL - риск неактуальных данных |

Логика: покрываем два критичных класса инцидентов - "сервис лёг" (доступность) и "данные не обновились" (бизнес-корректность). Пороги не шумят: `AppDown` с задержкой 30s (исключаем рестарты), `JobFailed` - сразу при появлении FAILED.

> Важно: лейбл статуса задания - `spring_batch_job_status` (Micrometer префиксует тег именем метрики), а не `status`. Дашборд и правило используют именно его.

### Доставка уведомлений (путь до prod)
В POC достаточно срабатывания правила (состояние Firing) в Prometheus UI. Для реальной доставки нужен Alertmanager (в POC не разворачивался): Prometheus -> Alertmanager -> каналы (Slack/email/PagerDuty), с группировкой, подавлением и маршрутизацией по severity. Альтернатива - Grafana Unified Alerting с contact points (тот же результат, если центр наблюдаемости - Grafana). Продемонстрировать firing можно, остановив контейнер `app` (`docker compose stop app`) -> через 30s `BatchAppInstanceDown` перейдёт в Firing.
