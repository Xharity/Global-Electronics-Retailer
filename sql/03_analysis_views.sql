-- =====================================================================
-- 03  Analysis views, one per question. Revenue and cost are in USD at list price.
-- =====================================================================

-- Headline figures for the whole period
CREATE OR REPLACE VIEW vw_headline AS
SELECT SUM(f.revenue_usd)                                        AS revenue,
       SUM(f.cost_usd)                                           AS cost,
       SUM(f.gross_profit_usd)                                   AS gross_profit,
       SUM(f.gross_profit_usd) / SUM(f.revenue_usd)              AS gross_margin,
       COUNT(DISTINCT f.order_number)                            AS orders,
       COUNT(*)                                                  AS order_lines,
       SUM(f.quantity)                                           AS units,
       COUNT(DISTINCT f.customer_key)                            AS customers_buying,
       (SELECT COUNT(*) FROM dim_customer)                       AS customers_total,
       COUNT(DISTINCT f.product_key)                             AS products_sold,
       COUNT(DISTINCT f.store_key) FILTER (WHERE f.store_key > 0) AS stores_with_sales,
       SUM(f.revenue_usd) / COUNT(DISTINCT f.order_number)       AS avg_order_value,
       SUM(f.revenue_usd) FILTER (WHERE s.channel = 'Online') / SUM(f.revenue_usd) AS online_share,
       MIN(d.full_date) AS first_order, MAX(d.full_date) AS last_order
FROM fact_sales f
JOIN dim_store s USING (store_key)
JOIN dim_date d ON d.date_key = f.order_date_key;

-- Revenue by year with growth on the year before
CREATE OR REPLACE VIEW vw_yearly AS
WITH y AS (
    SELECT d.year_no, SUM(f.revenue_usd) AS revenue, SUM(f.gross_profit_usd) AS gross_profit,
           COUNT(DISTINCT f.order_number) AS orders, COUNT(DISTINCT f.customer_key) AS customers,
           SUM(f.revenue_usd) FILTER (WHERE f.store_key = 0) AS online_revenue
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.year_no)
SELECT *, revenue / LAG(revenue) OVER (ORDER BY year_no) - 1 AS growth,
       online_revenue / revenue AS online_share,
       revenue / orders AS avg_order_value
FROM y;

-- Revenue by month, with the same month a year earlier
CREATE OR REPLACE VIEW vw_monthly AS
WITH m AS (
    SELECT d.year_no, d.month_no, SUM(f.revenue_usd) AS revenue, COUNT(DISTINCT f.order_number) AS orders,
           SUM(f.revenue_usd) FILTER (WHERE f.store_key = 0) AS online_revenue,
           SUM(f.revenue_usd) FILTER (WHERE f.store_key > 0) AS store_revenue
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    GROUP BY d.year_no, d.month_no),
td AS (
    SELECT year_no, month_no, COUNT(*) FILTER (WHERE is_trading_day) AS trading_days, COUNT(*) AS calendar_days
    FROM dim_date GROUP BY year_no, month_no)
SELECT m.*, td.trading_days, td.calendar_days,
       ly.revenue AS revenue_ly,
       m.revenue / ly.revenue - 1 AS change_vs_ly
FROM m
JOIN td USING (year_no, month_no)
LEFT JOIN m ly ON ly.year_no = m.year_no - 1 AND ly.month_no = m.month_no;

-- The same months compared across 2019 and 2020: before and after the downturn
CREATE OR REPLACE VIEW vw_period_compare AS
SELECT CASE WHEN d.month_no <= 2 THEN 'January to February' WHEN d.month_no <= 4 THEN 'March to April'
            ELSE 'May to December' END AS period,
       s.channel,
       SUM(f.revenue_usd) FILTER (WHERE d.year_no = 2019) AS revenue_2019,
       SUM(f.revenue_usd) FILTER (WHERE d.year_no = 2020) AS revenue_2020,
       SUM(f.revenue_usd) FILTER (WHERE d.year_no = 2020) / SUM(f.revenue_usd) FILTER (WHERE d.year_no = 2019) - 1 AS change
FROM fact_sales f
JOIN dim_date d ON d.date_key = f.order_date_key
JOIN dim_store s USING (store_key)
WHERE d.year_no IN (2019, 2020)
GROUP BY ALL;

-- Online share of revenue by year
CREATE OR REPLACE VIEW vw_channel_year AS
SELECT d.year_no, s.channel, SUM(f.revenue_usd) AS revenue,
       SUM(f.revenue_usd) / SUM(SUM(f.revenue_usd)) OVER (PARTITION BY d.year_no) AS share
FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key JOIN dim_store s USING (store_key)
GROUP BY d.year_no, s.channel;

-- Revenue by store country (Online counted as its own market)
CREATE OR REPLACE VIEW vw_store_country AS
SELECT s.country AS market, COUNT(DISTINCT s.store_key) AS stores,
       SUM(f.revenue_usd) AS revenue, SUM(f.gross_profit_usd) AS gross_profit,
       SUM(f.revenue_usd) / SUM(SUM(f.revenue_usd)) OVER () AS share,
       SUM(f.revenue_usd) FILTER (WHERE d.year_no = 2019) AS revenue_2019,
       SUM(f.revenue_usd) FILTER (WHERE d.year_no = 2020) AS revenue_2020,
       RANK() OVER (ORDER BY SUM(f.revenue_usd) DESC) AS market_rank
FROM fact_sales f JOIN dim_store s USING (store_key) JOIN dim_date d ON d.date_key = f.order_date_key
GROUP BY s.country;

-- Category revenue, profit and margin
CREATE OR REPLACE VIEW vw_category AS
SELECT p.category, SUM(f.quantity) AS units, SUM(f.revenue_usd) AS revenue, SUM(f.gross_profit_usd) AS gross_profit,
       SUM(f.gross_profit_usd) / SUM(f.revenue_usd) AS gross_margin,
       SUM(f.revenue_usd) / SUM(SUM(f.revenue_usd)) OVER () AS share,
       RANK() OVER (ORDER BY SUM(f.revenue_usd) DESC) AS category_rank
FROM fact_sales f JOIN dim_product p USING (product_key)
GROUP BY p.category;

-- Subcategories ranked by revenue
CREATE OR REPLACE VIEW vw_subcategory AS
SELECT p.category, p.subcategory, SUM(f.revenue_usd) AS revenue, SUM(f.gross_profit_usd) AS gross_profit,
       SUM(f.revenue_usd) / SUM(SUM(f.revenue_usd)) OVER () AS share,
       RANK() OVER (ORDER BY SUM(f.revenue_usd) DESC) AS subcategory_rank
FROM fact_sales f JOIN dim_product p USING (product_key)
GROUP BY p.category, p.subcategory;

-- Brands ranked by revenue
CREATE OR REPLACE VIEW vw_brand AS
SELECT p.brand, SUM(f.revenue_usd) AS revenue, SUM(f.gross_profit_usd) / SUM(f.revenue_usd) AS gross_margin,
       SUM(f.revenue_usd) / SUM(SUM(f.revenue_usd)) OVER () AS share,
       RANK() OVER (ORDER BY SUM(f.revenue_usd) DESC) AS brand_rank
FROM fact_sales f JOIN dim_product p USING (product_key)
GROUP BY p.brand;

-- Revenue by currency, in USD and in the local currency at the daily rate
CREATE OR REPLACE VIEW vw_currency AS
SELECT currency_code, COUNT(DISTINCT order_number) AS orders, SUM(revenue_usd) AS revenue_usd,
       SUM(revenue_local) AS revenue_local, SUM(revenue_usd) / SUM(SUM(revenue_usd)) OVER () AS share
FROM fact_sales GROUP BY currency_code;

-- Online delivery time by year (stores record no delivery date)
CREATE OR REPLACE VIEW vw_delivery AS
WITH o AS (
    SELECT d.year_no, f.order_number, MAX(f.delivery_days) AS delivery_days
    FROM fact_sales f JOIN dim_date d ON d.date_key = f.order_date_key
    WHERE f.store_key = 0 GROUP BY d.year_no, f.order_number)
SELECT year_no, COUNT(*) AS online_orders, AVG(delivery_days) AS avg_delivery_days,
       MEDIAN(delivery_days) AS median_delivery_days
FROM o GROUP BY year_no;

-- Customers and revenue by age band
CREATE OR REPLACE VIEW vw_customer_age AS
SELECT c.age_band, COUNT(DISTINCT f.customer_key) AS customers, SUM(f.revenue_usd) AS revenue,
       SUM(f.revenue_usd) / SUM(SUM(f.revenue_usd)) OVER () AS share,
       SUM(f.revenue_usd) / COUNT(DISTINCT f.order_number) AS avg_order_value
FROM fact_sales f JOIN dim_customer c USING (customer_key)
GROUP BY c.age_band;

-- Repeat buying: customers by number of orders
CREATE OR REPLACE VIEW vw_customer_orders AS
WITH c AS (SELECT customer_key, COUNT(DISTINCT order_number) AS orders, SUM(revenue_usd) AS revenue
           FROM fact_sales GROUP BY customer_key)
SELECT CASE WHEN orders = 1 THEN 'One order' WHEN orders = 2 THEN 'Two orders' ELSE 'Three or more' END AS order_band,
       COUNT(*) AS customers, SUM(revenue) AS revenue,
       COUNT(*) / SUM(COUNT(*)) OVER () AS share_of_customers,
       SUM(revenue) / SUM(SUM(revenue)) OVER () AS share_of_revenue
FROM c GROUP BY 1;
