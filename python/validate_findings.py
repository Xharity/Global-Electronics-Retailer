"""
Recompute every figure in the brief from the raw CSVs with pandas and check it against the SQL views.
Exits 1 if any figure differs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
con = duckdb.connect(str(ROOT / "data" / "retail.duckdb"), read_only=True)
q = lambda s: float(con.execute(s).fetchone()[0])  # noqa: E731

s = pd.read_csv(RAW / "Sales.csv")
c = pd.read_csv(RAW / "Customers.csv", encoding="latin-1")
p = pd.read_csv(RAW / "Products.csv")
st = pd.read_csv(RAW / "Stores.csv")
for col in ("Unit Cost USD", "Unit Price USD"):
    p[col] = p[col].str.replace(r"[$,\s]", "", regex=True).astype(float)
s["od"] = pd.to_datetime(s["Order Date"], format="%m/%d/%Y")
s["dd"] = pd.to_datetime(s["Delivery Date"], format="%m/%d/%Y")
d = s.merge(p, on="ProductKey").merge(st[["StoreKey", "Country"]].rename(columns={"Country": "market"}), on="StoreKey")
d["rev"] = d.Quantity * d["Unit Price USD"]
d["gp"] = d.Quantity * (d["Unit Price USD"] - d["Unit Cost USD"])
d["y"], d["m"] = d.od.dt.year, d.od.dt.month
d["online"] = d.StoreKey == 0
T = d.rev.sum()
rows = []


def check(name, a, b, fmt="{:,.1f}", tol=0.051):
    rows.append((name, fmt.format(a), fmt.format(b), "OK" if abs(a - b) < tol else "MISMATCH"))


def pct(a, b):
    return 100 * (a / b - 1)


# Headline
check("Revenue ($m)", q("SELECT revenue FROM vw_headline") / 1e6, T / 1e6, "{:,.2f}", 0.005)
check("Gross profit ($m)", q("SELECT gross_profit FROM vw_headline") / 1e6, d.gp.sum() / 1e6, "{:,.2f}", 0.005)
check("Gross margin %", 100 * q("SELECT gross_margin FROM vw_headline"), 100 * d.gp.sum() / T)
check("Orders", q("SELECT orders FROM vw_headline"), s["Order Number"].nunique(), "{:,.0f}")
check("Order lines", q("SELECT order_lines FROM vw_headline"), len(s), "{:,.0f}")
check("Units per order", q("SELECT units FROM vw_headline") / q("SELECT orders FROM vw_headline"), s.Quantity.sum() / s["Order Number"].nunique(), "{:.2f}", 0.005)
check("Customers who ordered", q("SELECT customers_buying FROM vw_headline"), s.CustomerKey.nunique(), "{:,.0f}")
check("Customers on record", q("SELECT customers_total FROM vw_headline"), len(c), "{:,.0f}")
check("Customers who never ordered", q("SELECT customers_total - customers_buying FROM vw_headline"), (~c.CustomerKey.isin(s.CustomerKey)).sum(), "{:,.0f}")
check("Average order value", q("SELECT avg_order_value FROM vw_headline"), T / s["Order Number"].nunique(), "{:,.0f}", 0.51)
check("Online share of revenue %", 100 * q("SELECT online_share FROM vw_headline"), 100 * d[d.online].rev.sum() / T)
check("Physical stores with sales", q("SELECT stores_with_sales FROM vw_headline"), s[s.StoreKey > 0].StoreKey.nunique(), "{:.0f}")
check("Physical stores on record", q("SELECT COUNT(*) FROM dim_store WHERE store_key > 0"), (st.StoreKey > 0).sum(), "{:.0f}")
check("Store countries", q("SELECT COUNT(DISTINCT country) FROM dim_store WHERE store_key > 0"), st[st.StoreKey > 0].Country.nunique(), "{:.0f}")
check("Last order is 20 Feb 2021", 1, int(s.od.max() == pd.Timestamp("2021-02-20")), "{:.0f}")

# Years
yr = d.groupby("y").rev.sum()
for y_ in (2016, 2017, 2018, 2019, 2020):
    check(f"Revenue {y_} ($m)", q(f"SELECT revenue FROM vw_yearly WHERE year_no={y_}") / 1e6, yr[y_] / 1e6)
for y_ in (2017, 2018, 2019, 2020):
    check(f"Growth {y_} %", 100 * q(f"SELECT growth FROM vw_yearly WHERE year_no={y_}"), pct(yr[y_], yr[y_ - 1]), "{:.1f}")
check("2019 revenue over 2016 (times)", q("SELECT MAX(revenue) FILTER (WHERE year_no=2019) / MAX(revenue) FILTER (WHERE year_no=2016) FROM vw_yearly"),
      yr[2019] / yr[2016], "{:.2f}", 0.005)
on = d[d.online].groupby("y").rev.sum()
for y_ in (2016, 2019, 2020, 2021):
    check(f"Online share {y_} %", 100 * q(f"SELECT online_share FROM vw_yearly WHERE year_no={y_}"), 100 * on[y_] / yr[y_])
check("Online revenue change 2020 %", pct(q("SELECT online_revenue FROM vw_yearly WHERE year_no=2020"), q("SELECT online_revenue FROM vw_yearly WHERE year_no=2019")),
      pct(on[2020], on[2019]))
so = d[~d.online].groupby("y").rev.sum()
check("Store revenue change 2020 %", pct(q("SELECT revenue - online_revenue FROM vw_yearly WHERE year_no=2020"), q("SELECT revenue - online_revenue FROM vw_yearly WHERE year_no=2019")),
      pct(so[2020], so[2019]))

# Months and the 2019 against 2020 comparison
mo = d.groupby(["y", "m"]).rev.sum()
check("December 2019 revenue ($m)", q("SELECT revenue FROM vw_monthly WHERE year_no=2019 AND month_no=12") / 1e6, mo[2019, 12] / 1e6)
check("December 2019 is the highest month", 1, int(mo.idxmax() == (2019, 12)), "{:.0f}")
check("December is the best month in each year 2016 to 2019", 1, int(all(mo[y_].idxmax() == 12 for y_ in (2016, 2017, 2018, 2019))), "{:.0f}")
check("October 2020 revenue ($k)", q("SELECT revenue FROM vw_monthly WHERE year_no=2020 AND month_no=10") / 1e3, mo[2020, 10] / 1e3, "{:,.0f}", 0.51)
check("October 2020 against October 2019 %", 100 * q("SELECT change_vs_ly FROM vw_monthly WHERE year_no=2020 AND month_no=10"), pct(mo[2020, 10], mo[2019, 10]))
check("Every month May to Dec 2020 below the same month of 2019", 1,
      int(all(mo[2020, m_] < mo[2019, m_] for m_ in range(5, 13))), "{:.0f}")
jf19, jf20 = mo[2019, 1] + mo[2019, 2], mo[2020, 1] + mo[2020, 2]
md19, md20 = sum(mo[2019, m_] for m_ in range(5, 13)), sum(mo[2020, m_] for m_ in range(5, 13))
check("Jan to Feb 2019 ($m)", q("SELECT SUM(revenue_2019) FROM vw_period_compare WHERE period='January to February'") / 1e6, jf19 / 1e6)
check("Jan to Feb 2020 ($m)", q("SELECT SUM(revenue_2020) FROM vw_period_compare WHERE period='January to February'") / 1e6, jf20 / 1e6)
check("Jan to Feb 2020 against 2019 %", pct(q("SELECT SUM(revenue_2020) FROM vw_period_compare WHERE period='January to February'"),
                                          q("SELECT SUM(revenue_2019) FROM vw_period_compare WHERE period='January to February'")), pct(jf20, jf19))
check("May to Dec 2019 ($m)", q("SELECT SUM(revenue_2019) FROM vw_period_compare WHERE period='May to December'") / 1e6, md19 / 1e6)
check("May to Dec 2020 ($m)", q("SELECT SUM(revenue_2020) FROM vw_period_compare WHERE period='May to December'") / 1e6, md20 / 1e6)
check("May to Dec 2020 against 2019 %", pct(q("SELECT SUM(revenue_2020) FROM vw_period_compare WHERE period='May to December'"),
                                          q("SELECT SUM(revenue_2019) FROM vw_period_compare WHERE period='May to December'")), pct(md20, md19))
for ch, flag in (("Store", False), ("Online", True)):
    x = d[d.online == flag]
    a = x[(x.y == 2019) & (x.m >= 5)].rev.sum(); b = x[(x.y == 2020) & (x.m >= 5)].rev.sum()
    check(f"May to Dec 2020 against 2019, {ch} %", 100 * q(f"SELECT change FROM vw_period_compare WHERE period='May to December' AND channel='{ch}'"), pct(b, a))
jf21 = mo[2021, 1] + mo[2021, 2]
check("Jan to Feb 2021 against Jan to Feb 2020 %", pct(q("SELECT SUM(revenue) FROM vw_monthly WHERE year_no=2021"),
                                                     q("SELECT SUM(revenue) FROM vw_monthly WHERE year_no=2020 AND month_no<=2")), pct(jf21, jf20))
days = pd.Series(1, index=pd.to_datetime(s.od.dt.date.unique()))
alld = pd.date_range("2016-01-01", "2020-12-31")
gap = alld.difference(days.index)
ma = pd.Series(gap.month).isin([3, 4]).groupby(gap.year).sum()
check("Fewest days with no orders in March and April (2016 to 2020)",
      q("SELECT MIN(n) FROM (SELECT year_no, SUM(calendar_days - trading_days) n FROM vw_monthly WHERE month_no IN (3,4) AND year_no<=2020 GROUP BY year_no)"), ma.min(), "{:.0f}")
check("Most days with no orders in March and April (2016 to 2020)",
      q("SELECT MAX(n) FROM (SELECT year_no, SUM(calendar_days - trading_days) n FROM vw_monthly WHERE month_no IN (3,4) AND year_no<=2020 GROUP BY year_no)"), ma.max(), "{:.0f}")

# Markets
mk = d.groupby("market").rev.sum()
for m_ in ("United States", "Online", "United Kingdom"):
    check(f"{m_} revenue ($m)", q(f"SELECT revenue FROM vw_store_country WHERE market='{m_}'") / 1e6, mk[m_] / 1e6)
    check(f"{m_} share %", 100 * q(f"SELECT share FROM vw_store_country WHERE market='{m_}'"), 100 * mk[m_] / T)
check("United States and online share %", 100 * q("SELECT SUM(share) FROM vw_store_country WHERE market IN ('United States','Online')"),
      100 * (mk["United States"] + mk["Online"]) / T)
ch20 = (d[d.y == 2020].groupby("market").rev.sum() / d[d.y == 2019].groupby("market").rev.sum() - 1) * 100
check("Smallest 2020 fall among markets %", q("SELECT MAX(revenue_2020 / revenue_2019 - 1) * 100 FROM vw_store_country"), ch20.max())
check("Largest 2020 fall among markets %", q("SELECT MIN(revenue_2020 / revenue_2019 - 1) * 100 FROM vw_store_country"), ch20.min())
check("France has the smallest fall", 1, int(ch20.idxmax() == "France"), "{:.0f}")
check("Germany has the largest fall", 1, int(ch20.idxmin() == "Germany"), "{:.0f}")

# Products
ca = d.groupby("Category").agg(rev=("rev", "sum"), gp=("gp", "sum"))
check("Computers revenue ($m)", q("SELECT revenue FROM vw_category WHERE category='Computers'") / 1e6, ca.loc["Computers", "rev"] / 1e6)
check("Computers share %", 100 * q("SELECT share FROM vw_category WHERE category='Computers'"), 100 * ca.loc["Computers", "rev"] / T)
check("Lowest category margin %", 100 * q("SELECT MIN(gross_margin) FROM vw_category"), 100 * (ca.gp / ca.rev).min())
check("Highest category margin %", 100 * q("SELECT MAX(gross_margin) FROM vw_category"), 100 * (ca.gp / ca.rev).max())
sc = d.groupby("Subcategory").rev.sum()
check("Desktops revenue ($m)", q("SELECT revenue FROM vw_subcategory WHERE subcategory='Desktops'") / 1e6, sc["Desktops"] / 1e6)
check("Desktops share %", 100 * q("SELECT share FROM vw_subcategory WHERE subcategory='Desktops'"), 100 * sc["Desktops"] / T)
check("Desktops is the top subcategory", 1, int(sc.idxmax() == "Desktops"), "{:.0f}")
check("Products sold", q("SELECT products_sold FROM vw_headline"), s.ProductKey.nunique(), "{:,.0f}")

# Currencies
cu = d.groupby("Currency Code").rev.sum() / T * 100
for k in ("USD", "EUR", "GBP", "CAD", "AUD"):
    check(f"{k} share of revenue %", 100 * q(f"SELECT share FROM vw_currency WHERE currency_code='{k}'"), cu[k])
check("Revenue in currencies other than USD %", 100 * q("SELECT SUM(share) FROM vw_currency WHERE currency_code<>'USD'"), 100 - cu["USD"])

# Customers
co = d.groupby("CustomerKey").agg(o=("Order Number", "nunique"), rev=("rev", "sum"))
three = co[co.o >= 3]
check("Customers with three or more orders", q("SELECT customers FROM vw_customer_orders WHERE order_band='Three or more'"), len(three), "{:,.0f}")
check("Three or more orders: share of customers %", 100 * q("SELECT share_of_customers FROM vw_customer_orders WHERE order_band='Three or more'"), 100 * len(three) / len(co))
check("Three or more orders: share of revenue %", 100 * q("SELECT share_of_revenue FROM vw_customer_orders WHERE order_band='Three or more'"), 100 * three.rev.sum() / T)
check("Three or more orders: revenue ($m)", q("SELECT revenue FROM vw_customer_orders WHERE order_band='Three or more'") / 1e6, three.rev.sum() / 1e6)
check("Customers with one order", q("SELECT customers FROM vw_customer_orders WHERE order_band='One order'"), (co.o == 1).sum(), "{:,.0f}")
check("Customers with one order: share %", 100 * q("SELECT share_of_customers FROM vw_customer_orders WHERE order_band='One order'"), 100 * (co.o == 1).mean())

# Online delivery
o = d[d.online].groupby(["y", "Order Number"]).apply(lambda g: (g.dd - g.od).dt.days.max(), include_groups=False).groupby("y").mean()
for y_ in (2016, 2019, 2020):
    check(f"Online delivery days {y_}", q(f"SELECT avg_delivery_days FROM vw_delivery WHERE year_no={y_}"), o[y_], "{:.1f}")
check("Store order lines with no delivery date", q("SELECT COUNT(*) FROM fact_sales WHERE store_key>0 AND delivery_date IS NULL"),
      (d[~d.online].dd.isna()).sum(), "{:,.0f}")
check("Online order lines with a delivery date %", 100 * q("SELECT AVG(CASE WHEN delivery_date IS NULL THEN 0 ELSE 1 END) FROM fact_sales WHERE store_key=0"),
      100 * d[d.online].dd.notna().mean())

out = pd.DataFrame(rows, columns=["figure", "sql_view", "pandas_raw", "status"])
print(out.to_string(index=False))
bad = (out.status != "OK").sum()
print(f"\n{len(out) - bad} of {len(out)} figures match")
sys.exit(1 if bad else 0)
