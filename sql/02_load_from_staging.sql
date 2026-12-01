-- =====================================================================
-- 02  Load the star schema from staging (stg_sales, stg_customers, stg_products, stg_stores, stg_rates)
-- =====================================================================
INSERT INTO dim_date
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER), d, year(d), quarter(d), month(d), strftime(d, '%b'),
       d IN (SELECT order_date FROM stg_sales)
FROM (SELECT CAST(r AS DATE) AS d FROM range(DATE '2015-01-01', DATE '2021-12-31', INTERVAL 1 DAY) t(r)) c;

INSERT INTO dim_customer
SELECT customer_key, gender, city, state, country, continent, birthday,
       CAST(FLOOR(date_diff('day', birthday, DATE '2021-02-20') / 365.25) AS SMALLINT) AS age,
       CASE WHEN date_diff('day', birthday, DATE '2021-02-20') / 365.25 < 35 THEN '18 to 34'
            WHEN date_diff('day', birthday, DATE '2021-02-20') / 365.25 < 50 THEN '35 to 49'
            WHEN date_diff('day', birthday, DATE '2021-02-20') / 365.25 < 65 THEN '50 to 64'
            ELSE '65 plus' END
FROM stg_customers;

INSERT INTO dim_product
SELECT product_key, product_name, brand, color, subcategory, category, unit_cost_usd, unit_price_usd
FROM stg_products;

INSERT INTO dim_store
SELECT store_key, CASE WHEN store_key = 0 THEN 'Online' ELSE 'Store' END, country, state,
       CAST(square_meters AS INTEGER), open_date
FROM stg_stores;

INSERT INTO fact_exchange_rate
SELECT CAST(strftime(rate_date, '%Y%m%d') AS INTEGER), currency, rate FROM stg_rates;

INSERT INTO fact_sales
SELECT s.order_number, s.line_item, CAST(strftime(s.order_date, '%Y%m%d') AS INTEGER), s.delivery_date,
       s.customer_key, s.store_key, s.product_key, s.currency_code, s.quantity,
       p.unit_price_usd, p.unit_cost_usd,
       s.quantity * p.unit_price_usd,
       s.quantity * p.unit_cost_usd,
       s.quantity * (p.unit_price_usd - p.unit_cost_usd),
       r.rate,
       ROUND(s.quantity * p.unit_price_usd * r.rate, 2),
       date_diff('day', s.order_date, s.delivery_date)
FROM stg_sales s
JOIN stg_products p ON p.product_key = s.product_key
LEFT JOIN stg_rates r ON r.rate_date = s.order_date AND r.currency = s.currency_code;
