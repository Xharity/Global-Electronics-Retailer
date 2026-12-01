-- =====================================================================
-- 04  Data quality checks. Blocking checks must return 0 or the build stops.
-- =====================================================================
SELECT 'Blocking' AS level, 'Order lines match staging' AS check_name,
       ABS((SELECT COUNT(*) FROM fact_sales) - (SELECT COUNT(*) FROM stg_sales)) AS failures
UNION ALL SELECT 'Blocking', 'Duplicate order lines',
       (SELECT COUNT(*) - COUNT(DISTINCT (order_number, line_item)) FROM fact_sales)
UNION ALL SELECT 'Blocking', 'Order lines with no product, customer or store',
       (SELECT COUNT(*) FROM stg_sales s WHERE s.product_key NOT IN (SELECT product_key FROM dim_product)
           OR s.customer_key NOT IN (SELECT customer_key FROM dim_customer) OR s.store_key NOT IN (SELECT store_key FROM dim_store))
UNION ALL SELECT 'Blocking', 'Order lines with no exchange rate for the order date',
       (SELECT COUNT(*) FROM fact_sales WHERE exchange_rate IS NULL)
UNION ALL SELECT 'Blocking', 'Products priced below cost',
       (SELECT COUNT(*) FROM dim_product WHERE unit_price_usd < unit_cost_usd)
UNION ALL SELECT 'Blocking', 'Delivered before ordered',
       (SELECT COUNT(*) FROM fact_sales WHERE delivery_days < 0)
UNION ALL SELECT 'Flag', 'Store orders with no delivery date (collected in store)',
       (SELECT COUNT(*) FROM fact_sales WHERE store_key > 0 AND delivery_date IS NULL)
UNION ALL SELECT 'Flag', 'Online orders with no delivery date',
       (SELECT COUNT(*) FROM fact_sales WHERE store_key = 0 AND delivery_date IS NULL)
UNION ALL SELECT 'Flag', 'Days between Jan 2016 and Feb 2021 with no orders',
       (SELECT COUNT(*) FROM dim_date WHERE full_date BETWEEN DATE '2016-01-01' AND DATE '2021-02-20' AND NOT is_trading_day)
UNION ALL SELECT 'Flag', 'Customers with no orders',
       (SELECT COUNT(*) FROM dim_customer WHERE customer_key NOT IN (SELECT customer_key FROM fact_sales))
UNION ALL SELECT 'Flag', 'Stores with no orders after February 2020',
       (SELECT COUNT(*) FROM dim_store s WHERE s.store_key > 0 AND s.store_key NOT IN
           (SELECT store_key FROM fact_sales WHERE order_date_key >= 20200301));
