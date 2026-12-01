-- =====================================================================
-- 01  Star schema: one sales fact, one exchange rate fact, four dimensions
-- =====================================================================
CREATE TABLE dim_date (
    date_key      INTEGER PRIMARY KEY,      -- yyyymmdd
    full_date     DATE NOT NULL,
    year_no       SMALLINT,
    quarter_no    SMALLINT,
    month_no      SMALLINT,
    month_name    VARCHAR,
    is_trading_day BOOLEAN                  -- at least one order that day
);

CREATE TABLE dim_customer (
    customer_key  INTEGER PRIMARY KEY,
    gender        VARCHAR,
    city          VARCHAR,
    state         VARCHAR,
    country       VARCHAR,
    continent     VARCHAR,
    birthday      DATE,
    age           SMALLINT,                 -- at 20 Feb 2021, the last order date
    age_band      VARCHAR
);

CREATE TABLE dim_product (
    product_key    INTEGER PRIMARY KEY,
    product_name   VARCHAR,
    brand          VARCHAR,
    color          VARCHAR,
    subcategory    VARCHAR,
    category       VARCHAR,
    unit_cost_usd  DECIMAL(10, 2),
    unit_price_usd DECIMAL(10, 2)
);

CREATE TABLE dim_store (
    store_key     INTEGER PRIMARY KEY,
    channel       VARCHAR,                  -- Online or Store
    country       VARCHAR,
    state         VARCHAR,
    square_meters INTEGER,
    open_date     DATE
);

CREATE TABLE fact_sales (
    order_number      INTEGER,
    line_item         SMALLINT,
    order_date_key    INTEGER REFERENCES dim_date (date_key),
    delivery_date     DATE,                 -- online orders only
    customer_key      INTEGER REFERENCES dim_customer (customer_key),
    store_key         INTEGER REFERENCES dim_store (store_key),
    product_key       INTEGER REFERENCES dim_product (product_key),
    currency_code     VARCHAR,
    quantity          SMALLINT,
    unit_price_usd    DECIMAL(10, 2),
    unit_cost_usd     DECIMAL(10, 2),
    revenue_usd       DECIMAL(12, 2),
    cost_usd          DECIMAL(12, 2),
    gross_profit_usd  DECIMAL(12, 2),
    exchange_rate     DECIMAL(10, 4),       -- local currency per USD on the order date
    revenue_local     DECIMAL(14, 2),
    delivery_days     SMALLINT,
    PRIMARY KEY (order_number, line_item)
);

CREATE TABLE fact_exchange_rate (
    date_key  INTEGER REFERENCES dim_date (date_key),
    currency  VARCHAR,
    rate      DECIMAL(10, 4),
    PRIMARY KEY (date_key, currency)
);
