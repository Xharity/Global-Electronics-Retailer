"""
Read the Power BI report definition (positions, text, glass panels, chart titles) and the DuckDB views (chart data),
and write report/pptx_spec.json so the PowerPoint mirrors the Power BI pages with native, editable charts and text.
"""
import glob
import json
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
PAGES = ROOT / "powerbi" / "project" / "GlobalElectronics.Report" / "definition" / "pages"
con = duckdb.connect(str(ROOT / "data" / "retail.duckdb"), read_only=True)
def q(sql):
    """Fetch rows with decimals turned into floats."""
    from decimal import Decimal
    return [tuple(float(x) if isinstance(x, Decimal) else x for x in r) for r in con.execute(sql).fetchall()]


def lit(o):
    return o["expr"]["Literal"]["Value"]


def unq(v):
    return v.strip("'").replace("''", "'") if isinstance(v, str) else v


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
monthly = q("select year_no, month_no, revenue from vw_monthly order by year_no, month_no")
peak = max(monthly, key=lambda r: r[2])
yearly = {r[0]: r for r in q("select year_no, revenue, online_share from vw_yearly order by year_no")}
period = q("""select period, sum(revenue_2019), sum(revenue_2020) from vw_period_compare group by period
              order by case period when 'January to February' then 1 when 'March to April' then 2 else 3 end""")
markets = q("select market, revenue from vw_store_country order by revenue desc")
cats = q("select category, revenue from vw_category order by revenue desc")
curr = q("select currency_code, share from vw_currency order by share desc")
bands = {r[0]: r for r in q("select order_band, share_of_customers, share_of_revenue from vw_customer_orders")}
deliv = q("select year_no, avg_delivery_days from vw_delivery order by year_no")
head = q("select * from vw_headline")[0]
hcols = [d[0] for d in con.description]
H = dict(zip(hcols, head))

CHARTS = {
    "The sales decline became": {"kind": "line", "labels": [str(y) if m == 1 else "" for y, m, _ in monthly],
                        "series": [{"name": "Revenue", "values": [round(v) for _, _, v in monthly]}],
                        "peak": {"index": monthly.index(peak), "label": f"${peak[2]/1e6:.1f}M"}, "fmt": "money_m", "max": 3_000_000, "step": 1_000_000},
    "Revenue reached": {"kind": "col", "labels": [str(y) for y in range(2016, 2021)],
                         "series": [{"name": "Revenue", "values": [round(yearly[y][1]) for y in range(2016, 2021)]}],
                         "highlight": "2019", "fmt": "money_m", "step": 5_000_000},
    "Both channels": {"kind": "col", "labels": [p for p, _, _ in period],
                        "series": [{"name": "2019", "values": [round(a) for _, a, _ in period]},
                                   {"name": "2020", "values": [round(b) for _, _, b in period]}], "fmt": "money_m", "legend": True, "step": 5_000_000},
    "Online took": {"kind": "col", "labels": [str(y) for y in sorted(yearly)],
                                 "series": [{"name": "Online Share", "values": [round(yearly[y][2], 4) for y in sorted(yearly)]}],
                                 "highlight": "2021", "fmt": "pct0", "step": 0.1},
    "US stores were": {"kind": "bar", "labels": [m for m, _ in markets],
                             "series": [{"name": "Revenue", "values": [round(v) for _, v in markets]}], "highlight": "United States",
                             "fmt": "money_m"},
    "Computers brought": {"kind": "bar", "labels": [c for c, _ in cats],
                          "series": [{"name": "Revenue", "values": [round(v) for _, v in cats]}], "highlight": "Computers", "fmt": "money_m"},
    "Nearly half": {"kind": "bar", "labels": [c for c, _ in curr],
                       "series": [{"name": "Share of Revenue", "values": [round(v, 4) for _, v in curr]}], "highlight": "USD", "fmt": "pct1"},
    "One third of buyers": {"kind": "bar", "labels": ["One order", "Two orders", "Three or more"],
                             "series": [{"name": "Share of Customers", "values": [round(bands[b][1], 4) for b in ("One order", "Two orders", "Three or more")]},
                                        {"name": "Share of Revenue", "values": [round(bands[b][2], 4) for b in ("One order", "Two orders", "Three or more")]}],
                             "fmt": "pct1", "legend": True},
    "Average online delivery": {"kind": "line", "labels": [str(y) for y, _ in deliv],
                             "series": [{"name": "Avg Delivery Days", "values": [round(d, 1) for _, d in deliv]}], "fmt": "num1", "labelsOn": True, "step": 2, "max": 8},
}
KPI = [("Revenue", f"${H['revenue']/1e6:.1f}m", "revenue", ""), ("Gross profit", f"${H['gross_profit']/1e6:.1f}m", "profit", ""),
       ("Orders", f"{H['orders']:,}", "orders", ""), ("Buyers", f"{H['customers_buying']:,}", "customers", ""),
       ("Online share", f"{H['online_share']*100:.1f}%", "online", "Share of revenue"),
       ("Sales decline", f"\u2212{(1 - period[2][2] / period[2][1]) * 100:.0f}%", "fall", "May to Dec 2020 vs 2019")]

pages = []
order = json.loads((PAGES / "pages.json").read_text())["pageOrder"]
for pid in order:
    pj = json.loads((PAGES / pid / "page.json").read_text())
    bg = unq(lit(pj["objects"]["background"][0]["properties"]["image"]["image"]["name"]))
    items = []
    for f in sorted(glob.glob(str(PAGES / pid / "visuals" / "*" / "visual.json"))):
        v = json.loads(Path(f).read_text())
        pos, t = v["position"], v["visual"]["visualType"]
        it = {"type": t, "x": pos["x"], "y": pos["y"], "w": pos["width"], "h": pos["height"], "z": pos["z"]}
        vco = v["visual"].get("visualContainerObjects", {})
        bgp = vco.get("background", [{}])[0].get("properties", {})
        if unq(lit(bgp.get("show", {"expr": {"Literal": {"Value": "false"}}}))) == "true":
            it["fill"] = unq(lit(bgp["color"]["solid"]["color"])) if "color" in bgp else "#FFFFFF"
            it["transparency"] = float(lit(bgp.get("transparency", {"expr": {"Literal": {"Value": "45D"}}})).rstrip("D"))
        if t == "textbox":
            it["paragraphs"] = [[{"text": r["value"], "size": float(r["textStyle"]["fontSize"].rstrip("pt")),
                                  "bold": r["textStyle"]["fontWeight"] == "bold", "color": r["textStyle"]["color"]}
                                 for r in p["textRuns"]] for p in v["visual"]["objects"]["general"][0]["properties"]["paragraphs"]]
        elif t == "image":
            url = v["visual"]["objects"]["general"][0]["properties"]["imageUrl"]["expr"]["ResourcePackageItem"]["ItemName"]
            it["image"] = url
            ti = vco.get("title", [{}])[0].get("properties", {})
            if "text" in ti and unq(lit(ti["show"])) == "true":
                it["title"] = unq(lit(ti["text"]))
        elif t == "cardVisual":
            it["kpis"] = [{"label": a, "value": b, "icon": c, "note": d} for a, b, c, d in KPI]
        else:
            it["title"] = unq(lit(vco["title"][0]["properties"]["text"]))
            it["subtitle"] = unq(lit(vco["subTitle"][0]["properties"]["text"]))
            key = next(k for k in CHARTS if it["title"].startswith(k))
            it["chart"] = CHARTS[key]
        items.append(it)
    pages.append({"id": pid, "name": pj["displayName"], "background": bg, "items": sorted(items, key=lambda i: i["z"])})

(ROOT / "report" / "pptx_spec.json").write_text(json.dumps({"pages": pages}, indent=1))
print("spec written:", [len(p["items"]) for p in pages], "peak", peak)
