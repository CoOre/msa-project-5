CREATE TABLE products  (
    productId BIGINT NOT NULL PRIMARY KEY,
    productSku BIGINT NOT NULL,
    productName VARCHAR(20),
    productAmount BIGINT,
    productData VARCHAR(120)
);

CREATE TABLE loyality_data  (
    productSku BIGINT NOT NULL PRIMARY KEY,
    loyalityData VARCHAR(120)
);

-- Наполнение справочника программы лояльности (источник обогащения ETL).
-- Благодаря этим строкам обработка реально обновляет productData у товаров, чьи SKU
-- есть в справочнике: 20001, 30001 и 50001 (Loyality_off -> Loyality_on).
INSERT INTO loyality_data (productSku, loyalityData) VALUES
    (20001, 'Loyality_on'),
    (30001, 'Loyality_on'),
    (50001, 'Loyality_on');
