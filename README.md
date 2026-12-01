# Global Electronics Retailer Sales Analytics

**Charity Umoh, Business Analyst | Business Intelligence**

**Power BI | Power Query | DAX | SQL | Python**

A review of **62,884 order lines** from a global electronics retailer, January 2016 to February 2021: **$55.8m in revenue**, **26,326 orders** and **11,887 buyers** across 8 countries and an online store. I prepared the data in Power Query, built a star schema semantic model with 19 DAX measures, and designed a three page Power BI report that tells the story from the sales decline to the recovery plan. I answered each question in SQL and recalculated every reported figure in Python before it went on a page. The report is also delivered as an editable PowerPoint file.

**The questions:** when and how far did sales fall, which markets, products and currencies carried the revenue, how much depended on repeat buyers, and where should the recovery start.

![Power BI report, page 1: Sales performance](images/report_page1.png)

[Download the report as an editable PowerPoint file](report/Global%20Electronics%20Retailer%20Dashboard.pptx)

---

## Project overview

Revenue grew every year from 2016 to 2019, then fell sharply from May 2020. Management needed to know how deep the fall was, whether stores and online were hit equally, and which markets, product categories and customers to focus on first to bring sales back.

## Tools and technologies

| Stage | Tools |
|---|---|
| Data source | Five CSV files: sales, customers, products, stores and daily exchange rates |
| Data cleaning and preparation | Power Query, SQL, Python (pandas) |
| Data model | Star schema: Sales fact table with Customers, Products, Stores, Date and Exchange Rates |
| Measures | 19 DAX measures |
| Visualisation | Power BI project (PBIP) with a custom theme, three report pages and an editable PowerPoint version |
| Validation | SQL data quality checks and a Python script that recalculates 84 reported figures |

## Data cleaning and preparation

1. Removed the dollar signs, commas and spaces from product unit cost and unit price, then set them as currency values.
2. Trimmed extra spaces from product names, brands, categories and customer locations.
3. Read the customer file with the correct text encoding so accented city and state names load cleanly.
4. Converted order and delivery dates from US format text to dates and added delivery time in days.
5. Treated store 0 as the online store and added a Channel column (Store or Online).
6. Added customer age, age band, order count and order band (one order, two orders, three or more, no orders).
7. Built a date table from January 2016 to December 2021 with month start and a period column (January and February, March and April, May to December) for like for like comparisons.
8. Ran 11 data quality checks before building the report. Six must pass: order lines match the source, no duplicate lines, every line has a product, customer and store, every order has an exchange rate, no product priced below cost and no delivery before the order date. Five are flagged for the reader: 49,719 store order lines with no delivery date (collected in store), 237 days with no orders, 3,379 customers with no orders and 14 stores with no orders after February 2020.

## Power BI

| Part | What I built | Files |
|---|---|---|
| Power Query | Loads and cleans the five source files through one folder parameter, `DataFolder` | [`powerbi/project/`](powerbi/project/) |
| Data model | Star schema with Sales at the centre and five related tables; auto date and time switched off in favour of a proper date table | [`images/model_powerbi_view.png`](images/model_powerbi_view.png) |
| DAX measures | Revenue, cost, gross profit and margin, orders, average order value, share of revenue, revenue last year and year on year change, the May to December fall, online revenue and share, peak month, revenue in local currency, average delivery days, buyers and share of buyers | [`powerbi/measures.dax`](powerbi/measures.dax) |
| Report | Three pages: sales performance, markets, products and customers, then findings and proposed actions. Each page carries the data set name at the top, a KPI strip with icons, and each visual in its own glass panel with the insight below it | [`powerbi/project/GlobalElectronics.Report/`](powerbi/project/GlobalElectronics.Report/) |
| Theme | Light translucent glass panels on a soft violet background, with one violet shade for the data and a darker shade to highlight the key bar | [`powerbi/theme_retail_glass.json`](powerbi/theme_retail_glass.json) |

![Data model](images/model_powerbi_view.png)

### Open the report

1. Open `powerbi/project/GlobalElectronics.pbip` in Power BI Desktop.
2. In Transform data, set the `DataFolder` parameter to the full path of this repository's `data/raw/` folder, ending with a backslash.
3. Refresh.

## Analysis areas

1. Revenue by month and year, and the fall from May 2020.
2. Store and online revenue for the same months of 2019 and 2020, and the online share by year.
3. Revenue by market, product category and order currency.
4. Buyers and revenue by number of orders.
5. Online delivery time by year.

## What the data shows

**Sales performance**

| Visual | Finding | Evidence |
|---|---|---|
| Monthly trend | The decline became clear in May 2020 | Revenue peaked at $2.5m in December 2019; by October 2020 monthly revenue was down 84% to $246k |
| Yearly revenue | Revenue reached $18.3m in 2019, then nearly halved | Growth of 72% in 2018 and 43% in 2019, then a 49% fall to $9.3m in 2020 |
| Same months, two years | Both channels lost about two thirds of revenue from May to December | $13.2m in 2019 against $4.1m in 2020; stores down 70%, online down 67% |
| Online share | Online took a larger share even as its revenue fell | 16.8% of revenue in 2016, 22.3% in 2020 |

![Power BI report, page 2: Markets, products and customers](images/report_page2.png)

**Markets, products and customers**

| Visual | Finding | Evidence |
|---|---|---|
| Markets | US stores were the largest source of revenue | 43% of total revenue; online $11.4m, UK stores $5.7m; every market fell in 2020, from 33% in France to 59% in Germany |
| Categories | Computers brought in 35% of revenue | Desktops alone $9.9m, 18% of total; gross margins ranged from 55% to 61% by category |
| Currencies | Nearly half of revenue came from orders in currencies other than US dollars | Euros 20%, British pounds 13%, Canadian dollars 8%, Australian dollars 5% |
| Repeat buyers | One third of buyers generated more than half of revenue | 3,862 customers with three or more orders spent $31.3m; 4,615 ordered once |
| Delivery | Average online delivery time fell from 7.2 to 4.0 days | 4.1 days in 2019 and 4.0 days in 2020 |

## Proposed actions

1. **Start with US stores.** Break down the decline by category, order volume and average order value, then set monthly recovery targets based on the largest gaps.
2. **Track online revenue and orders alongside delivery time.** Use revenue and order growth to judge recovery, with online share showing how the channel mix is changing.
3. **Test a reorder or loyalty offer with a defined customer group.** Track repeat orders and gross profit after the cost of the offer.
4. **Review the 3,379 customer profiles with no recorded order.** Confirm which are reachable prospects, then test a first purchase offer and measure conversion.
5. **Check store opening calendars and order records for March and April** before using those months to set seasonal targets.

![Power BI report, page 3: Findings and proposed actions](images/report_page3.png)

---

## How I validated it

| Layer | What it does | Files |
|---|---|---|
| **Database** | Star schema in DuckDB: `fact_sales` (62,884 rows), `dim_customer` (15,266), `dim_product` (2,517), `dim_store` (67 including online), `dim_date` and `fact_exchange_rate` | [`sql/01_create_schema.sql`](sql/01_create_schema.sql), [`sql/02_load_from_staging.sql`](sql/02_load_from_staging.sql) |
| **SQL** | 13 views, one per question, using CTEs and window functions | [`sql/03_analysis_views.sql`](sql/03_analysis_views.sql) |
| **Data quality** | 11 checks: 6 blocking, 5 flags | [`sql/04_data_quality_checks.sql`](sql/04_data_quality_checks.sql) |
| **Python** | Recalculates 84 reported figures from the raw files and matches them to the SQL views; also generates the Power BI project files and the PowerPoint version | [`python/`](python/) |
| **DAX** | The KPI figures were checked in Power BI against the SQL results: revenue $55,755,479.59, gross profit $32.66m, 26,326 orders and 11,887 buyers | [`powerbi/measures.dax`](powerbi/measures.dax) |

### Run it

```bash
pip install duckdb pandas pillow
cd python
python build_database.py        # builds data/retail.duckdb, runs the quality checks, exports data/model/*.csv
python validate_findings.py     # 84 figures; exits 1 on any mismatch
python build_semantic_model.py  # Power BI semantic model (TMDL)
python build_report.py          # Power BI report pages (PBIR)
python build_pptx_spec.py
node build_pptx_pbi.js          # editable PowerPoint version (needs pptxgenjs and jszip)
```

### Reporting notes

- Revenue and gross profit use US dollar list prices and unit costs. Discounts are not in the data.
- Delivery time covers online orders with a recorded delivery date. Store orders are collected in store.
- The sales records run through 20 February 2021, so yearly views stop at 2020.
- Buyers count customers with at least one order; 3,379 customer profiles have none.
