-- Инициализация БД-источника для POC (создаётся автоматически при первом старте postgres).
CREATE DATABASE source;

\connect source;

-- Таблица заказов (источник №1 - PostgreSQL).
CREATE TABLE orders (
    order_id     SERIAL PRIMARY KEY,
    user_id      INTEGER      NOT NULL,
    amount       NUMERIC(12,2) NOT NULL,
    status       VARCHAR(32)  NOT NULL,
    created_at   TIMESTAMP    NOT NULL DEFAULT now()
);

-- Расширенные данные о пользователях (источник №2 - PostgreSQL).
CREATE TABLE users_ext (
    user_id   INTEGER PRIMARY KEY,
    segment   VARCHAR(32) NOT NULL,
    region    VARCHAR(64) NOT NULL
);

INSERT INTO users_ext (user_id, segment, region) VALUES
    (1, 'b2b',    'Center'),
    (2, 'b2c',    'North'),
    (3, 'b2b',    'South'),
    (4, 'vip',    'Center'),
    (5, 'b2c',    'East');

INSERT INTO orders (user_id, amount, status) VALUES
    (1, 15000.00, 'PAID'),
    (2,  2300.50, 'PAID'),
    (3,  8700.00, 'PAID'),
    (4, 42000.00, 'PAID'),
    (5,  1200.00, 'REFUNDED'),
    (1,  9800.00, 'PAID'),
    (4, 31000.00, 'PAID'),
    (2,   540.00, 'PAID');
