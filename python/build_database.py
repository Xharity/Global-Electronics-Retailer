"""
Build the Global Electronics retail analytics database in DuckDB.

Steps
    1. Stage the five source CSVs (dates parsed, price text such as "$12.99 " converted to numbers)
    2. Run sql/01 to sql/03: schema, load, analysis views
    3. Run sql/04: stop if a blocking check fails, log the flags
    4. Export model tables to data/model/*.csv for Power BI

Usage
    python build_database.py
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SQL = ROOT / "sql"
DB = ROOT / "data" / "retail.duckdb"
EXPORT = ROOT / "data" / "model"
MODEL_TABLES = ["fact_sales", "fact_exchange_rate", "dim_customer", "dim_product", "dim_store", "dim_date"]
log = logging.getLogger("build")


def money(col: pd.Series) -> pd.Series:
    """'$1,234.50 ' to 1234.50"""
    return col.astype(str).str.replace(r"[$,\s]", "", regex=True).astype(float)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    stg_sales = pd.read_csv(RAW / "Sales.csv")
    stg_sales.columns = ["order_number", "line_item", "order_date", "delivery_date", "customer_key", "store_key",
                         "product_key", "quantity", "currency_code"]
    stg_sales["order_date"] = pd.to_datetime(stg_sales["order_date"], format="%m/%d/%Y").dt.date
    stg_sales["delivery_date"] = pd.to_datetime(stg_sales["delivery_date"], format="%m/%d/%Y").dt.date

    stg_customers = pd.read_csv(RAW / "Customers.csv", encoding="latin-1")
    stg_customers.columns = ["customer_key", "gender", "name", "city", "state_code", "state", "zip_code", "country",
                             "continent", "birthday"]
    stg_customers["birthday"] = pd.to_datetime(stg_customers["birthday"], format="%m/%d/%Y").dt.date
    for c in ("name", "city", "state", "country", "continent"):
        stg_customers[c] = stg_customers[c].astype("string").str.strip()

    stg_products = pd.read_csv(RAW / "Products.csv")
    stg_products.columns = ["product_key", "product_name", "brand", "color", "unit_cost_usd", "unit_price_usd",
                            "subcategory_key", "subcategory", "category_key", "category"]
    stg_products["unit_cost_usd"] = money(stg_products["unit_cost_usd"])
    stg_products["unit_price_usd"] = money(stg_products["unit_price_usd"])
    for c in ("product_name", "brand", "color", "subcategory", "category"):
        stg_products[c] = stg_products[c].astype("string").str.strip()

    stg_stores = pd.read_csv(RAW / "Stores.csv")
    stg_stores.columns = ["store_key", "country", "state", "square_meters", "open_date"]
    stg_stores["open_date"] = pd.to_datetime(stg_stores["open_date"], format="%m/%d/%Y").dt.date

    stg_rates = pd.read_csv(RAW / "Exchange_Rates.csv")
    stg_rates.columns = ["rate_date", "currency", "rate"]
    stg_rates["rate_date"] = pd.to_datetime(stg_rates["rate_date"], format="%m/%d/%Y").dt.date
    log.info("Staged %s order lines, %s customers, %s products, %s stores, %s exchange rates",
             f"{len(stg_sales):,}", f"{len(stg_customers):,}", f"{len(stg_products):,}", len(stg_stores), f"{len(stg_rates):,}")

    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    for t in ("stg_sales", "stg_customers", "stg_products", "stg_stores", "stg_rates"):
        con.execute(f"CREATE TABLE {t} AS SELECT * FROM {t}")
    for f in ("01_create_schema.sql", "02_load_from_staging.sql", "03_analysis_views.sql"):
        log.info("Running %s", f)
        con.execute((SQL / f).read_text())

    checks = con.execute((SQL / "04_data_quality_checks.sql").read_text()).df()
    for r in checks.itertuples():
        log.info("DQ %-8s %-55s %s", r.level, r.check_name, r.failures)
    if checks.query("level == 'Blocking'").failures.sum() > 0:
        log.error("Blocking data quality check failed. Model not exported.")
        return 1

    EXPORT.mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{EXPORT / (t + '.csv')}' (HEADER, DELIMITER ',')")
        log.info("Exported %-20s %s rows", t, f"{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:,}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
