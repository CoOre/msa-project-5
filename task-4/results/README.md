# Задание 4. Реализация ETL с использованием Spring Batch

Кейс TradeWare: заменить построчную онлайн-обработку отчётов об остатках на пакетную ETL на Spring Batch.

Состав:

- `ADR.md` - обоснование решения, альтернативы, риски;
- `c4/` - C4-диаграммы (контекст и контейнеры): `c4-spring-batch.puml`, рендеры `c4-context.png`, `c4-container.png`;
- `src/` - доработанное Spring Batch-приложение (заполнены todo в BatchConfiguration и ProductItemProcessor на базе `task-4/initial`);
- `docker-compose.yml` + `Dockerfile` - PostgreSQL и приложение, сборка multi-stage внутри Docker;
- `screenshots/` - демонстрация.

Что делает ETL (`importProductJob` -> `step1`, chunk=3): FlatFileItemReader читает `product-data.csv`, ProductItemProcessor по productSku подтягивает статус из таблицы `loyality_data` (параметризованный запрос), JdbcBatchItemWriter пишет в `products` (upsert через ON CONFLICT - повторный запуск не падает).

Ожидаемый эффект по seed из `schema-all.sql`:

| SKU | В CSV | После ETL |
| --- | --- | --- |
| 20001 | Loyality_off | Loyality_on |
| 30001 | Loyality_off | Loyality_on |
| 40001 | Loyality_on | Loyality_on (нет в справочнике) |
| 50001 | Loyality_off | Loyality_on |
| 60001 | Loyality_on | Loyality_on (нет в справочнике) |

## Запуск

```bash
cd task-4/results
docker compose up --build
# проверить данные:
docker compose exec postgresdb psql -U postgres -d productsdb -c "SELECT * FROM products ORDER BY productid;"
```

Таблицы и seed создаются автоматически при инициализации БД. Остановка: `docker compose down -v`.
