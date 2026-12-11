# Global Electronics Retailer Sales Analysis

## Project Overview

The objective of this project is to analyse five years of sales for a global electronics retailer and help management plan a recovery. Revenue grew every year from 2016 to 2019, then fell sharply from May 2020. I wanted to answer: when and how far did sales fall, which markets, products and currencies carried the revenue, how much depended on repeat buyers, and where the recovery should start.

The data covers 62,884 order lines from January 2016 to February 2021: $55.8m in revenue, 26,326 orders and 11,887 buyers across 8 countries and an online store.

![Dashboard](images/report_page1.png)

[Download the report as an editable PowerPoint file](report/Global%20Electronics%20Retailer%20Dashboard.pptx)

## Scope of the Project

### Data Collection

The dataset is five CSV files: sales, customers, products, stores and daily exchange rates. Each sales row is one product on an order, with the order and delivery dates, customer, store, quantity and order currency.

### Tools and Technologies

Data Source: Five CSV files

ETL Tools: Power Query, SQL (DuckDB) and Python for data preparation

Data Modelling: Star schema with a Sales fact table linked to Customers, Products, Stores, Date and Exchange Rates

Visualization Tool: Power BI project (PBIP), with an editable PowerPoint version of the report

### Data Cleaning and Transformation

1. Removed the dollar signs, commas and spaces from product unit cost and unit price, then set them as currency values.
2. Removed extra spaces from product names, brands, categories and customer locations.
3. Read the customer file with the correct text encoding so accented city and state names load cleanly.
4. Changed the order and delivery dates from US format text to dates, and added delivery time in days.
5. Treated store 0 as the online store and added a Channel column (Store or Online).
6. Added customer age, age band, order count and order band (one order, two orders, three or more, no orders).
7. Built a date table from January 2016 to December 2021, with a period column (January and February, March and April, May to December) for fair comparisons between years.
8. Ran 11 data quality checks before building the report. Six must pass: order lines match the source, no duplicate lines, every line has a product, customer and store, every order has an exchange rate, no product is priced below cost, and no delivery comes before the order date.
9. Five things are flagged for the reader: 49,719 store order lines with no delivery date (collected in store), 237 days with no orders, 3,379 customers with no orders, and 14 stores with no orders after February 2020.

### Analysis Areas

How did revenue change by month and year, and how far did it fall from May 2020?

Did stores and online fall by the same amount in the same months?

Which markets, product categories and order currencies carry the revenue?

How much revenue comes from customers who order more than once?

How has online delivery time changed?

### Key Metrics

Revenue, cost, gross profit and margin

Orders, average order value and buyers

Revenue last year and year on year change

The May to December fall

Online revenue and online share

Average delivery days

### Power BI Features I Used

Power Query: one DataFolder parameter loads and cleans the five files, so the report refreshes from any computer.

Data Modelling: star schema with Sales at the centre and five related tables. I switched off auto date and time and used a proper date table instead.

DAX: 19 measures, including revenue, gross profit and margin, orders, average order value, share of revenue, revenue last year and year on year change, online share, peak month, revenue in local currency, average delivery days and buyers.

Report Design: three pages, with the data set name at the top of every page, a KPI strip with icons, and each visual in its own glass panel with the insight written under it.

![Data model](images/model_powerbi_view.png)

To open the report: open `powerbi/project/GlobalElectronics.pbip` in Power BI Desktop, set the DataFolder parameter to this repository's `data/raw/` folder, then click Refresh.

## Insights

1. The decline became clear in May 2020. Revenue peaked at $2.5m in December 2019, and by October 2020 monthly revenue was down 84% to $246k.
2. Revenue reached $18.3m in 2019, after growth of 72% in 2018 and 43% in 2019, then fell 49% to $9.3m in 2020.
3. Both channels lost about two thirds of revenue from May to December: $13.2m in 2019 against $4.1m in 2020. Stores were down 70% and online 67%.
4. Online took a larger share even as its revenue fell, from 16.8% of revenue in 2016 to 22.3% in 2020.

![Markets, products and customers](images/report_page2.png)

5. US stores were the largest source of revenue at 43% of the total. Online brought $11.4m and UK stores $5.7m. Every market fell in 2020, from 33% in France to 59% in Germany.
6. Computers brought in 35% of revenue, and desktops alone $9.9m (18%). Gross margins ranged from 55% to 61% by category.
7. Nearly half of revenue came from orders in currencies other than US dollars: euros 20%, British pounds 13%, Canadian dollars 8% and Australian dollars 5%.
8. One third of buyers generated more than half of revenue. 3,862 customers with three or more orders spent $31.3m, while 4,615 ordered only once.
9. Average online delivery time fell from 7.2 days to 4.0 days (4.1 in 2019 and 4.0 in 2020).

## Recommendations

These are proposals for management to consider.

1. Start with US stores. Break down the decline by category, order volume and average order value, then set monthly recovery targets based on the largest gaps.
2. Track online revenue and orders alongside delivery time. Use revenue and order growth to judge recovery, with online share showing how the channel mix is changing.
3. Test a reorder or loyalty offer with a chosen group of customers, and track repeat orders and gross profit after the cost of the offer.
4. Review the 3,379 customer profiles with no recorded order. Confirm which ones can be reached, then test a first purchase offer and measure how many buy.
5. Check store opening calendars and order records for March and April before using those months to set seasonal targets.

![Findings and proposed actions](images/report_page3.png)

## How I Checked the Numbers

I built the same star schema in DuckDB and wrote 13 SQL views, one for each question, using CTEs and window functions. I then wrote a Python script that recalculates 84 reported figures from the raw files and compares them with the SQL results. All 84 matched before any number went on the report. I also checked the main figures in Power BI against SQL: revenue $55,755,479.59, gross profit $32.66m, 26,326 orders and 11,887 buyers.

To run it:

```bash
pip install duckdb pandas pillow
cd python
python build_database.py        # builds the database, runs the quality checks, exports data/model/*.csv
python validate_findings.py     # checks 84 figures and stops on any mismatch
python build_semantic_model.py  # Power BI semantic model
python build_report.py          # Power BI report pages
python build_pptx_spec.py
node build_pptx_pbi.js          # editable PowerPoint version
```

## Notes

Revenue and gross profit use US dollar list prices and unit costs. Discounts are not in the data.

Delivery time covers online orders with a recorded delivery date. Store orders are collected in store.

The sales records run to 20 February 2021, so yearly views stop at 2020.

Buyers count customers with at least one order. 3,379 customer profiles have none.
