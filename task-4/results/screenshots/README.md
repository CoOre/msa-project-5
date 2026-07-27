# Скриншоты демонстрации Spring Batch ETL (Задание 4)

Прогон выполнен локально: `docker compose up --build` в `task-4/results`. Полный текстовый лог прогона - `demo-run.log`.

| Файл | Что на скриншоте |
| --- | --- |
| `01_build.png` | `docker compose up --build`: multi-stage сборка jar в Docker (gradle:8.10-jdk17 -> temurin:17-jre), старт PostgreSQL 16 и инициализация схемы из `schema-all.sql` |
| `02_job_logs.png` | Логи приложения: запуск `importProductJob`, строки `Transforming ... Loyality_off -> Loyality_on` для SKU 20001/30001/50001, `!!! JOB FINISHED!`, `status: [COMPLETED]`, `exited with code 0` |
| `03_products_table.png` | `docker compose exec postgresdb psql -U postgres -d productsdb -c "SELECT * FROM products ORDER BY productid;"` - таблица `products`, у обогащённых SKU `productdata = Loyality_on` |
