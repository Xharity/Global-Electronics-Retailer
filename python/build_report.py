"""
Generate the Power BI report (PBIR) for the Global Electronics PBIP project.
Design: a soft colour background image on every page, every visual on frosted glass (white at 68% transparency,
rounded white edge, soft violet shadow) set once in the custom theme. Insight text boxes sit below each visual.
Run after build_semantic_model.py; validate with: powerbi-report-author validate powerbi/project/GlobalElectronics.Report
"""
import json
import shutil
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REP = ROOT / "powerbi" / "project" / "GlobalElectronics.Report"
DEFN = REP / "definition"
PAGES = DEFN / "pages"
RES = REP / "StaticResources" / "RegisteredResources"
VC_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/visualContainer/2.4.0/schema.json"
PAGE_SCHEMA = "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/page/2.1.0/schema.json"
INK, SUB, VIOLET, CORAL = "#1B1530", "#3A3452", "#4B3A9C", "#D9542F"
W, H = 1600, 1000
THEME = "RetailGlass.json"


def lit(v):
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, int):
        s = f"{v}L"
    elif isinstance(v, float):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def color(hexv):
    return {"solid": {"color": lit(hexv)}}


def props(**kw):
    return [{"properties": {k: v for k, v in kw.items()}}]


def col(entity, prop):
    return {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def mea(entity, prop):
    return {"Measure": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": prop}}


def proj(field):
    kind = "Column" if "Column" in field else "Measure"
    e, p = field[kind]["Expression"]["SourceRef"]["Entity"], field[kind]["Property"]
    return {"field": field, "queryRef": f"{e}.{p}", "nativeQueryRef": p}


def in_filter(entity, prop, values):
    return {"name": f"filter{prop.replace(chr(32), chr(95))}{len(values)}", "field": col(entity, prop), "type": "Categorical",
            "filter": {"Version": 2, "From": [{"Name": "d", "Entity": entity, "Type": 0}],
                       "Where": [{"Condition": {"In": {"Expressions": [{"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": prop}}],
                                                        "Values": [[lit(v)["expr"]] for v in values]}}}]}}


class Page:
    def __init__(self, name, display, bg):
        self.id, self.display, self.bg, self.visuals, self.z = name, display, bg, [], 0

    def add(self, vtype, x, y, w, h, visual):
        self.z += 1000
        vid = f"{self.id[:12]}v{self.z // 1000:03d}"
        visual["visualType"] = vtype
        self.visuals.append({"$schema": VC_SCHEMA, "name": vid,
                             "position": {"x": x, "y": y, "z": self.z, "height": h, "width": w, "tabOrder": self.z},
                             "visual": visual})
        return self.visuals[-1]

    def text(self, x, y, w, h, paragraphs, glass=None):
        """paragraphs: list of lists of (text, size, bold, colour)."""
        paras = [{"textRuns": [{"value": t, "textStyle": {"fontSize": f"{s}pt", "fontWeight": "bold" if b else "normal",
                                                          "color": c, "fontFamily": "Segoe UI"}} for t, s, b, c in runs]}
                 for runs in paragraphs]
        vco = {"background": props(show=lit(False)), "border": props(show=lit(False)), "dropShadow": props(show=lit(False)),
               "padding": props(top=lit(2.0), bottom=lit(2.0), left=lit(4.0), right=lit(4.0))}
        if glass:
            vco["background"] = props(show=lit(True), color=color(glass[0]), transparency=lit(float(glass[1])))
            vco["border"] = props(show=lit(True), color=color("#FFFFFF"), radius=lit(14.0))
            vco["padding"] = props(top=lit(10.0), bottom=lit(8.0), left=lit(16.0), right=lit(16.0))
        return self.add("textbox", x, y, w, h, {"objects": {"general": props(paragraphs=paras)}, "visualContainerObjects": vco})

    def insight(self, x, y, w, h, text, alert=False):
        return self.text(x, y, w, h, [[(text, 12, True, INK)]], glass=("#FBE3DA", 35) if alert else ("#FFFFFF", 55))

    def chart(self, vtype, x, y, w, h, title, subtitle, query, objects=None, filters=None, sort=None):
        vis = {"query": {"queryState": query},
               "objects": objects or {},
               "visualContainerObjects": {
                   "title": props(show=lit(True), text=lit(title), fontSize=lit(14.0), bold=lit(True), fontColor=color(INK)),
                   "subTitle": props(show=lit(True), text=lit(subtitle), fontSize=lit(10.0), fontColor=color(SUB))}}
        if sort:
            vis["query"]["sortDefinition"] = sort
        v = self.add(vtype, x, y, w, h, vis)
        if filters:
            for i, f in enumerate(filters):
                f["name"] = f"{self.id[:12]}f{len(self.visuals)+1:03d}{i}"
            v["filterConfig"] = {"filters": filters}
        return v

    def write(self):
        d = PAGES / self.id
        if d.exists():
            shutil.rmtree(d)
        (d / "visuals").mkdir(parents=True)
        page = {"$schema": PAGE_SCHEMA, "name": self.id, "displayName": self.display, "displayOption": "FitToPage",
                "height": H, "width": W,
                "objects": {"background": props(image={"image": {"name": lit(self.bg), "url": {"expr": {"ResourcePackageItem": {
                    "PackageName": "RegisteredResources", "PackageType": 1, "ItemName": self.bg}}}, "scaling": lit("Fit")}},
                    transparency=lit(0.0)),
                    "outspace": props(color=color("#F3F1FA"))}}
        (d / "page.json").write_text(json.dumps(page, indent=2))
        for v in self.visuals:
            (d / "visuals" / v["name"]).mkdir()
            (d / "visuals" / v["name"] / "visual.json").write_text(json.dumps(v, indent=2))


def labels(size=11.0):
    return {"labels": props(show=lit(True), fontSize=lit(size), color=color(INK), bold=lit(True))}


HIGHLIGHT = "#2A1C6E"   # a deeper shade of the bar violet, used only for the top bar in each chart


def top_bar(objs, entity, column, value):
    """Colour one category's bar a shade darker so the highest point stands out."""
    lit_value = f"{value}L" if isinstance(value, int) else f"'{value}'"
    objs.setdefault("dataPoint", []).append({
        "properties": {"fill": color(HIGHLIGHT)},
        "selector": {"data": [{"scopeId": {"Comparison": {"ComparisonKind": 0,
            "Left": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": column}},
            "Right": {"Literal": {"Value": lit_value}}}}}]}})
    return objs


def money_labels(size=11.0):
    d = labels(size)
    d["labels"][0]["properties"].update(labelDisplayUnits={"expr": {"Literal": {"Value": "1000000D"}}}, labelPrecision=lit(1))
    return d


def pct_labels(size=11.0):
    d = labels(size)
    d["labels"][0]["properties"].update(labelPrecision=lit(1))
    return d


def inside_pct_labels():
    """Thick bars, no value axis and small outside labels, so the two bars in a row never collide."""
    d = {"labels": props(show=lit(True), fontSize=lit(10.0), color=color(INK), bold=lit(True), labelPrecision=lit(1)),
         "valueAxis": props(show=lit(False), start=lit(0.0), end=lit(0.7)),
         "categoryAxis": props(innerPadding=lit(8), outerPadding=lit(4))}
    d["dataPoint"] = [{"properties": {"fill": color("#8576D6")}, "selector": {"metadata": "Sales.Share of Revenue"}}]
    return d


ICONS = ["revenue", "profit", "orders", "customers", "online", "fall", "dataset"]
DATASET = "Global Electronics Retailer"
PERIOD = "Sales data, January 2016 to February 2021"


def resource(name):
    return {"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1, "ItemName": name}}}


def header(pg, page_no, section, title, lede):
    """Dataset banner on every page, so anyone opening the file knows which data set and page they are on."""
    pg.text(40, 8, 1520, 48, [[(" ", 6, False, INK)]], glass=("#FFFFFF", 30))
    pg.add("image", 52, 12, 40, 40, {
        "objects": {"general": props(imageUrl=resource("icon_dataset.png")), "imageScaling": props(imageScalingType=lit("Fit"))},
        "visualContainerObjects": {"title": props(show=lit(False)), "background": props(show=lit(False)),
                                   "border": props(show=lit(False)), "dropShadow": props(show=lit(False)),
                                   "padding": props(top=lit(0.0), bottom=lit(0.0), left=lit(0.0), right=lit(0.0))}})
    pg.text(100, 12, 1130, 40, [[(DATASET, 17, True, INK), (f"     {PERIOD}     {section}", 12, False, SUB)]])
    pg.text(1250, 11, 300, 44, [[("Prepared by ", 9.5, False, INK), ("Charity Umoh", 9.5, True, INK)],
                                [("Business Analyst, Business Intelligence", 9.5, False, INK)]])
    pg.text(40, 54, 1520, 44, [[(title, 21, True, INK)]])
    if lede:
        pg.text(40, 96, 1520, 58, [[(lede, 12.5, False, INK)]])


YEARS = [2016, 2017, 2018, 2019, 2020]
REV, DATE = mea("Sales", "Revenue"), "Date"

# ================================================================ Page 1
p1 = Page("salesperformance000001", "Sales performance", "bg_p1.png")
header(p1, 1, "Sales performance", "Revenue fell 69% from May to December 2020",
       "Revenue rose from $6.9m in 2016 to $18.3m in 2019. The first two months of 2020 were 6% ahead of the prior year, but the trend "
       "reversed in May. From May to December, revenue fell 69% year on year, with store sales down 70% and online sales down 67%. Online "
       "accounted for a larger share of 2020 revenue because store sales fell more sharply.")
KPI_LABELS = {"Revenue": "Revenue", "Gross Profit": "Gross profit", "Orders": "Orders", "Customers Buying": "Buyers",
              "Online Share": "Online share", "Fall Since May 2020": "Sales decline, May to Dec 2020"}
kpis = [("Sales", "Revenue"), ("Sales", "Gross Profit"), ("Sales", "Orders"), ("Sales", "Customers Buying"),
        ("Sales", "Online Share"), ("Sales", "Fall Since May 2020")]
p1.add("cardVisual", 40, 156, 1520, 108, {
    "query": {"queryState": {"Data": {"projections": [proj(mea(e, m)) for e, m in kpis]}}},
    "objects": {"value": [{"properties": {"fontSize": lit(24.0), "bold": lit(True), "fontColor": color(INK)}, "selector": {"id": "default"}}]
                + [{"properties": {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}}, "labelPrecision": lit(1)}, "selector": {"metadata": f"Sales.{m}"}}
                   for m in ("Revenue", "Gross Profit")]
                + [{"properties": {"labelDisplayUnits": {"expr": {"Literal": {"Value": "1D"}}}, "labelPrecision": lit(0)}, "selector": {"metadata": f"Sales.{m}"}}
                   for m in ("Orders", "Customers Buying")]
                + [{"properties": {"labelPrecision": lit(1)}, "selector": {"metadata": "Sales.Online Share"}},
                   {"properties": {"labelPrecision": lit(0)},
                    "selector": {"metadata": "Sales.Fall Since May 2020"}}],
                "image": [{"properties": {"show": lit(True), "imageType": lit("image"), "position": lit("Left"),
                                          "fixedSize": lit(True), "size": lit(40), "padding": lit(12)}, "selector": {"id": "default"}}]
                + [{"properties": {"show": lit(True), "imageType": lit("image"),
                                   "image": {"image": {"name": lit(f"icon_{ic}.png"), "url": resource(f"icon_{ic}.png"),
                                                       "scaling": lit("Fit")}}},
                    "selector": {"metadata": f"Sales.{m}"}} for m, ic in {"Revenue": "revenue", "Gross Profit": "profit", "Orders": "orders", "Customers Buying": "customers", "Online Share": "online", "Fall Since May 2020": "fall"}.items()],
                "fillCustom": [{"properties": {"show": lit(True), "fillColor": color("#FFFFFF"), "transparency": lit(50.0)}, "selector": {"id": "default"}}],
                "shapeCustomRectangle": [{"properties": {"tileShape": lit("rectangleRoundedByPixel"), "rectangleRoundedCurve": lit(14)}}],
                "label": [{"properties": {"fontSize": lit(11.0), "bold": lit(True), "fontColor": color(VIOLET), "textWrap": lit(True)},
                           "selector": {"id": "default"}}]
                + [{"properties": {"text": lit(t)}, "selector": {"metadata": f"Sales.{m}"}} for m, t in KPI_LABELS.items()]},
    "visualContainerObjects": {"title": props(show=lit(False)), "background": props(show=lit(False)),
                               "border": props(show=lit(False)), "dropShadow": props(show=lit(False))}})
p1.chart("lineChart", 40, 278, 1010, 280, "The sales decline became clear in May 2020",
         "Revenue by month, January 2016 to February 2021. The dot marks the peak month, December 2019 at $2.5m",
         {"Category": {"projections": [dict(proj(col(DATE, "Month Start")), active=True)]},
          "Y": {"projections": [proj(REV), proj(mea("Sales", "Peak Month Revenue"))]}},
         objects={"lineStyles": [{"properties": {"strokeWidth": lit(3)}},
                                 {"properties": {"strokeWidth": lit(0), "showMarker": lit(True), "markerShape": lit("circle"),
                                                 "markerSize": lit(6), "markerColor": color(CORAL)},
                                  "selector": {"metadata": "Sales.Peak Month Revenue"}}],
                  "dataPoint": [{"properties": {"fill": color(CORAL)}, "selector": {"metadata": "Sales.Peak Month Revenue"}}],
                  "legend": props(show=lit(False)),
                  "valueAxis": props(start=lit(0.0), end=lit(3000000.0)),
                  "labels": [{"properties": {"show": lit(True)}},
                             {"properties": {"showSeries": lit(False)}, "selector": {"metadata": "Sales.Revenue"}},
                             {"properties": {"showSeries": lit(True), "fontSize": lit(11.0), "bold": lit(True), "color": color(INK),
                                             "labelPosition": lit("Above"), "labelDisplayUnits": {"expr": {"Literal": {"Value": "1000000D"}}},
                                             "labelPrecision": lit(1)},
                              "selector": {"metadata": "Sales.Peak Month Revenue"}}]})
p1.insight(40, 566, 1010, 92, "March and April had stretches without orders in prior years as well. From May, revenue fell sharply "
           "against the same months in 2019. By October, monthly revenue was down 84% to $246k.")
p1.chart("clusteredColumnChart", 1066, 278, 494, 280, "Revenue reached $18.3m in 2019, then nearly halved in 2020",
         "Revenue by full year", {"Category": {"projections": [dict(proj(col(DATE, "Year")), active=True)]}, "Y": {"projections": [proj(REV)]}},
         objects=top_bar(money_labels(), DATE, "Year", 2019), filters=[in_filter(DATE, "Year", YEARS)])
p1.insight(1066, 566, 494, 92, "Revenue grew 72% in 2018 and 43% in 2019 before falling 49% to $9.3m in 2020. The yearly view ends "
           "in 2020 because 2021 records stop on 20 February.")
p1.chart("clusteredColumnChart", 40, 672, 752, 218, "Both channels lost about two thirds of revenue from May to December",
         "Revenue for the same months of 2019 and 2020",
         {"Category": {"projections": [dict(proj(col(DATE, "Period")), active=True)]}, "Series": {"projections": [proj(col(DATE, "Year"))]},
          "Y": {"projections": [proj(REV)]}}, objects=money_labels(), filters=[in_filter(DATE, "Year", [2019, 2020])])
p1.insight(40, 898, 752, 84, "Revenue for those eight months fell from $13.2m in 2019 to $4.1m in 2020. Stores were down 70% and "
           "online was down 67%.", alert=True)
p1.chart("clusteredColumnChart", 808, 672, 752, 218, "Online took a larger share of sales even as its revenue fell",
         "Online share of revenue by year (2021 covers January and February)",
         {"Category": {"projections": [dict(proj(col(DATE, "Year")), active=True)]}, "Y": {"projections": [proj(mea("Sales", "Online Share"))]}},
         objects=top_bar(labels(), DATE, "Year", 2021), filters=[in_filter(DATE, "Year", YEARS + [2021])])
p1.insight(808, 898, 752, 84, "Online rose from 16.8% of revenue in 2016 to 22.3% in 2020. In 2020, online revenue fell 47% and "
           "store revenue fell 50%.")

# ================================================================ Page 2
p2 = Page("marketsproducts0000002", "Markets, products and customers", "bg_p2.png")
header(p2, 2, "Markets, products and customers", "US stores and online accounted for 63% of revenue",
       "US stores and the online shop generated $35.2m of the retailer's $55.8m in revenue. Computers were the largest category, with "
       "desktops alone bringing in $9.9m. Customers who placed three or more orders accounted for 56% of revenue, making repeat purchasing "
       "an important part of the sales recovery.")
desc = lambda field: {"field": field, "direction": "Descending"}  # noqa: E731
p2.chart("clusteredBarChart", 40, 150, 500, 700, "US stores were the largest source of revenue",
         "Revenue by store country, with the online store as its own market",
         {"Category": {"projections": [dict(proj(col("Stores", "Market")), active=True)]}, "Y": {"projections": [proj(REV)]}},
         objects=top_bar(money_labels(12.0), "Stores", "Market", "United States"), sort={"sort": [desc(REV)], "isDefaultSort": False})
p2.insight(40, 858, 500, 124, "US stores accounted for 43% of total revenue. Online generated $11.4m, and UK stores generated $5.7m. "
           "Revenue fell across all markets in 2020, with declines ranging from 33% in France to 59% in Germany.")
p2.chart("clusteredBarChart", 556, 150, 494, 312, "Computers brought in 35% of revenue", "Revenue by category",
         {"Category": {"projections": [dict(proj(col("Products", "Category")), active=True)]}, "Y": {"projections": [proj(REV)]},
          "Tooltips": {"projections": [proj(mea("Sales", "Gross Margin %"))]}},
         objects=top_bar(money_labels(), "Products", "Category", "Computers"), sort={"sort": [desc(REV)], "isDefaultSort": False})
p2.insight(556, 468, 494, 112, "Desktops alone generated $9.9m, or 18% of total revenue. Gross margins ranged from 55% to 61%, so "
           "review sales volume and gross profit together when setting recovery priorities.")
p2.chart("clusteredBarChart", 1066, 150, 494, 312, "Nearly half of revenue came from orders placed in currencies other than US dollars",
         "Share of revenue by order currency",
         {"Category": {"projections": [dict(proj(col("Sales", "Currency Code")), active=True)]},
          "Y": {"projections": [proj(mea("Sales", "Share of Revenue"))]}},
         objects=top_bar(labels(), "Sales", "Currency Code", "USD"), sort={"sort": [desc(mea("Sales", "Share of Revenue"))], "isDefaultSort": False})
p2.insight(1066, 468, 494, 104, "Euros accounted for 20% of revenue, British pounds 13%, Canadian dollars 8% and Australian "
           "dollars 5%.")
p2.chart("clusteredBarChart", 556, 586, 494, 310, "One third of buyers generated more than half of revenue",
         "Share of customers and of revenue, by number of orders",
         {"Category": {"projections": [dict(proj(col("Customers", "Order Band")), active=True)]},
          "Y": {"projections": [proj(mea("Sales", "Share of Customers")), proj(mea("Sales", "Share of Revenue"))]}},
         objects=inside_pct_labels())
p2.insight(556, 902, 494, 80, "The 3,862 customers with three or more orders spent $31.3m. Another 4,615 ordered just once.")
p2.chart("lineChart", 1066, 578, 494, 290, "Average online delivery time fell from 7.2 to 4.0 days",
         "Average days from order to delivery, online orders",
         {"Category": {"projections": [dict(proj(col(DATE, "Year")), active=True)]}, "Y": {"projections": [proj(mea("Sales", "Avg Delivery Days"))]}},
         objects=dict(labels(), lineStyles=props(strokeWidth=lit(3))), filters=[in_filter(DATE, "Year", YEARS + [2021])])
p2.insight(1066, 874, 494, 108, "The average reached 4.1 days in 2019 and 4.0 days in 2020. The measure covers online orders with a "
           "recorded delivery date.")

# ================================================================ Page 3
p3 = Page("findingsactions0000003", "Findings and actions", "bg_p3.png")
header(p3, 3, "Findings and proposed actions", "Start the sales recovery with US stores, online and repeat buyers", "")
pairs = [
    ("US stores were the largest source of revenue, and the decline affected every market.",
     "Start with US stores. Break down the decline by category, order volume and average order value, then set monthly recovery targets "
     "based on the largest gaps.", True),
    ("Online held up slightly better than stores, and delivery averaged four days.",
     "Track online revenue and orders alongside delivery time. Use revenue and order growth to judge recovery, with online share showing "
     "how the channel mix is changing.", False),
    ("Customers with three or more orders generated 56% of revenue.",
     "Test a reorder or loyalty offer with a defined customer group. Track repeat orders and gross profit after the cost of the offer.", False),
    ("3,379 customer profiles had no recorded order.",
     "Confirm which profiles represent reachable prospects, then test a first purchase offer and measure conversion.", True),
    ("March and April repeatedly had days without recorded orders.",
     "Check store opening calendars and order records before using those months to set seasonal targets.", False)]
p3.text(40, 104, 560, 36, [[("Finding", 16, True, INK)]])
p3.text(620, 104, 940, 36, [[("Proposed action", 16, True, INK)]])
y = 142
for f, a, al in pairs:
    p3.text(40, y, 560, 68, [[(f, 13, True, INK)]], glass=("#FBE3DA", 15) if al else ("#FFFFFF", 35))
    p3.text(620, y, 940, 68, [[(a, 13, True, SUB)]], glass=("#FFFFFF", 35))
    y += 74
p3.text(40, y + 14, 1010, 220, [[("How I built it", 19, True, INK)],
                                [("I used Power Query to prepare the sales, customer, product, store and exchange rate files for Power BI. "
                                  "I built 19 DAX measures covering revenue, gross margin, year on year comparisons, online share and "
                                  "delivery time. I recalculated the reported figures in Python and reconciled them to the SQL results.",
                                  15, False, INK)]],
        glass=("#FFFFFF", 30))
p3.text(40, y + 248, 1010, 232, [[("Reporting notes", 19, True, INK)],
                                 [("Revenue and gross profit use US dollar list prices and unit costs. Discounts are unavailable. Delivery "
                                   "time covers online orders with recorded delivery dates. The sales records run through 20 February 2021.",
                                   15, False, INK)]],
        glass=("#FBE3DA", 20))
p3.add("image", 1066, y + 14, 494, 466, {
    "objects": {"general": props(imageUrl={"expr": {"ResourcePackageItem": {"PackageName": "RegisteredResources", "PackageType": 1,
                                                                             "ItemName": "model_retail.png"}}}),
                "imageScaling": props(imageScalingType=lit("Fit"))},
    "visualContainerObjects": {"title": props(show=lit(True), text=lit("Data model"), fontSize=lit(14.0), bold=lit(True), fontColor=color(INK)),
                               "background": props(show=lit(True), color=color("#FFFFFF"), transparency=lit(10.0))}})

# ================================================================ Theme, resources, report.json, pages.json
for old in PAGES.iterdir():
    if old.is_dir():
        shutil.rmtree(old)
for pg in (p1, p2, p3):
    pg.write()
(PAGES / "pages.json").write_text(json.dumps({
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/pagesMetadata/1.1.0/schema.json",
    "pageOrder": [p1.id, p2.id, p3.id], "activePageName": p1.id}, indent=2))
RES.mkdir(parents=True, exist_ok=True)
for i in (1, 2, 3):
    shutil.copy(ROOT / "images" / f"pbi_background_p{i}.png", RES / f"bg_p{i}.png")
shutil.copy(ROOT / "images" / "model_powerbi_view.png", RES / "model_retail.png")
for n in ICONS:
    shutil.copy(ROOT / "images" / "icons" / f"icon_{n}.png", RES / f"icon_{n}.png")
theme = {
    "name": "RetailGlass.json",
    "dataColors": ["#4B3A9C", "#B3A8EE", "#D9542F", "#8576D6", "#98D6C8", "#3A3452"],
    "background": "#FFFFFF", "foreground": INK, "tableAccent": VIOLET,
    "textClasses": {"label": {"fontFace": "Segoe UI", "color": INK, "fontSize": 10},
                    "title": {"fontFace": "Segoe UI Semibold", "color": INK, "fontSize": 13},
                    "callout": {"fontFace": "Segoe UI Semibold", "color": INK, "fontSize": 24}},
    "visualStyles": {"*": {"*": {
        "background": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "transparency": 68}],
        "border": [{"show": True, "color": {"solid": {"color": "#FFFFFF"}}, "radius": 16, "width": 1}],
        "dropShadow": [{"show": True, "color": {"solid": {"color": "#4B3A9C"}}, "transparency": 85, "position": "Outer",
                        "preset": "Custom", "shadowBlur": 18, "shadowDistance": 4, "angle": 90}],
        "visualHeader": [{"show": False}],
        "padding": [{"top": 12, "bottom": 8, "left": 14, "right": 14}],
        "valueAxis": [{"gridlineColor": {"solid": {"color": "#C9C1F2"}}, "labelColor": {"solid": {"color": INK}}}],
        "categoryAxis": [{"labelColor": {"solid": {"color": INK}}}]}}},
}
(RES / THEME).write_text(json.dumps(theme, indent=2))
rep = json.loads((DEFN / "report.json").read_text())
rep["themeCollection"]["customTheme"] = {"name": THEME, "reportVersionAtImport": rep["themeCollection"]["baseTheme"]["reportVersionAtImport"],
                                         "type": "RegisteredResources"}
rep["resourcePackages"] = [p for p in rep["resourcePackages"] if p["name"] != "RegisteredResources"] + [{
    "name": "RegisteredResources", "type": "RegisteredResources",
    "items": [{"name": THEME, "path": THEME, "type": "CustomTheme"}]
             + [{"name": f"bg_p{i}.png", "path": f"bg_p{i}.png", "type": "Image"} for i in (1, 2, 3)]
             + [{"name": "model_retail.png", "path": "model_retail.png", "type": "Image"}]
             + [{"name": f"icon_{n}.png", "path": f"icon_{n}.png", "type": "Image"} for n in ICONS]}]
(DEFN / "report.json").write_text(json.dumps(rep, indent=2))
print("report written")
