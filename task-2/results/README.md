# Задание 2. Дизайн модуля пакетной обработки данных

Кейс: каждое утро в 06:00 генерировать CSV/XLS-прайс-листы для B2B-клиентов из PostgreSQL (5-10 тыс. строк на выгрузку, логики обработки почти нет). Инфраструктура - микросервисы в облаке (Kubernetes).

## 1. Обоснование выбора

Оценка по 5-балльной шкале, 5 - лучше всего подходит под кейс.

| Критерий | Spring Batch | Apache Airflow | K8s Job (CronJob) | Spark |
| --- | :---: | :---: | :---: | :---: |
| Конфигурация CRON-расписания | 3 - нужен планировщик (@Scheduled/Quartz) в постоянно работающем приложении | 5 - schedule в DAG из коробки | 5 - CronJob.spec.schedule нативно | 2 - планировщика нет, нужен внешний |
| Сложность реализации логики обработки | 4 - мощный ETL-фреймворк, но избыточен, когда логики нет | 3 - поднимать оркестратор ради одной задачи | 5 - простой скрипт SQL -> файл | 2 - распределённый движок ради 10к строк |
| Ресурсоёмкость | 2 - JVM-сервис работает 24/7 | 2 - scheduler+webserver+worker+metaDB постоянно | 5 - pod живёт минуты в 06:00, вне окна ресурсы = 0 | 1 - кластер драйвер+executor'ы |
| Масштабируемость и сложность её реализации | 3 - remote/partitioned steps, настройка нетривиальна | 4 - KubernetesExecutor, но сложнее в поддержке | 4 - parallelism/completions; для 10к строк избыточно, но доступно | 5 - масштабируется на терабайты, здесь не нужно |
| Развёртывание в облаке, интеграция с микросервисами | 3 - ещё один долгоживущий сервис | 3 - отдельная тяжёлая платформа | 5 - нативный ресурс k8s, деплой = один YAML | 2 - отдельный Spark-кластер/оператор |
| Интеграция с логированием и мониторингом | 4 - Micrometer/Actuator | 4 - свои метрики + UI | 5 - stdout в общий сборщик, метрики Job/Pod уже в Prometheus | 3 - Spark UI + свои экспортёры |
| Итог | 19 | 21 | 29 | 15 |

Выбор - Kubernetes CronJob:

- задача - простой периодический экспорт без логики, тяжёлые ETL-платформы и оркестратор избыточны;
- CronJob нативен для запуска по расписанию: `schedule: "0 6 * * *"`;
- минимальная ресурсоёмкость: pod живёт только на время выгрузки;
- деплой в уже существующий кластер одним манифестом, без отдельной платформы;
- логи и метрики сразу попадают в общий контур наблюдаемости кластера.

Spring Batch станет разумной альтернативой, если появится сложная многошаговая обработка (кейс TradeWare, Task 4); Airflow - когда пайплайнов станет много и появятся зависимости между ними; Spark - при объёмах в сотни млн строк.

## 2. C4-диаграмма контекста (To-Be)

Файлы: `c4-context-to-be.puml` (исходник), `c4-context-to-be.png` (рендер). Уровень L1: сервис генерации прайс-листов показан одним блоком, вокруг - акторы и существующие системы; внутреннее устройство (CronJob -> pod) - уровень L2, описано текстом ниже.

```mermaid
C4Context
    title To-Be (System Context, L1): сервис генерации B2B прайс-листов

    Person(b2b, "B2B-клиент", "Скачивает актуальный прайс-лист (CSV/XLS)")
    Person(devops, "DevOps-инженер", "Настраивает расписание и шаблоны (GitOps/kubectl)")

    System(pricegen, "Сервис генерации прайс-листов", "Ежедневно в 06:00 соединяет данные и выгружает CSV/XLS. Реализация - Kubernetes CronJob.")

    SystemDb_Ext(pg, "PostgreSQL", "Существующая БД: products, categories, clients, client_prices")
    System_Ext(storage, "Object Storage", "S3/GCS - хранилище готовых прайс-листов")
    System_Ext(portal, "B2B-портал", "Существующий микросервис: отдаёт файлы клиентам")
    System_Ext(obs, "Observability", "Prometheus + Grafana + ELK")

    Rel(devops, pricegen, "Управляет расписанием/шаблонами", "GitOps/kubectl")
    Rel(pricegen, pg, "Читает данные (SELECT JOIN)", "JDBC/SQL")
    Rel(pricegen, storage, "Сохраняет прайс-листы", "S3/GCS API")
    Rel(pricegen, obs, "Логи и метрики")
    Rel(portal, storage, "Читает файлы для скачивания")
    Rel(b2b, portal, "Скачивает прайс-лист", "HTTPS")

    UpdateLayoutConfig($c4ShapeInRow="2", $c4BoundaryInRow="1")
```

Как работает решение:

1. CronJob по `schedule: "0 6 * * *"` создаёт Job.
2. Job поднимает pod с экспортёром; от наложений защищает `concurrencyPolicy: Forbid`, от зависаний - `activeDeadlineSeconds` и `backoffLimit`.
3. Контейнер выполняет JOIN (products x categories x client_prices x clients) и формирует персональный прайс-лист по каждому клиенту.
4. Файлы сохраняются в Object Storage (или PVC).
5. B2B-портал отдаёт файлы клиентам по HTTPS.
6. stdout собирается в ELK, метрики Job/Pod - в Prometheus/Grafana, на сбои настроены алерты.
7. DevOps-инженер управляет расписанием и шаблонами через GitOps.

## 3. План конфигурации и имплементации

Этап 1. Приложение-экспортёр
1. Компактный сервис (Python/Go/Java): подключение к PostgreSQL (креды из Secret), параметризованный SQL-JOIN, рендер CSV/XLS, запись в Object Storage, логи в stdout, ненулевой exit-code при ошибке.
2. Базовые тесты (корректность JOIN, формат файла).

Этап 2. Контейнеризация
3. Dockerfile (slim-образ), сборка, публикация в реестр.
4. Прогон образа локально с тестовой БД.

Этап 3. Kubernetes
5. Secret - креды PostgreSQL и Object Storage.
6. ConfigMap - параметры (пути, форматы).
7. CronJob: `schedule: "0 6 * * *"` + timeZone, concurrencyPolicy: Forbid, startingDeadlineSeconds/activeDeadlineSeconds/backoffLimit, restartPolicy: OnFailure, history limits, resources.
8. Деплой в тот же кластер (kubectl apply / GitOps).

Этап 4. Наблюдаемость
9. Логи stdout -> Fluent Bit/Filebeat -> ELK.
10. Метрики Job/Pod через kube-state-metrics в Prometheus.
11. Алерты: "Job не завершился к 06:15", "длительность > N мин", "0 файлов сформировано".

Этап 5. Эксплуатация
12. Ручной запуск при инциденте: `kubectl create job --from=cronjob/price-list-export manual-run`.
13. Runbook: где файлы, как перезапустить, где логи/метрики.
14. При росте объёмов - шардирование по категориям/клиентам (parallelism/completions).
