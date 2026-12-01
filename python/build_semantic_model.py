"""
Write the Power BI semantic model (TMDL) for the PBIP project:
Power Query reads the five CSVs from the data folder, cleans and types them; DAX measures carry every figure in the brief.
"""
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SM = ROOT / "powerbi" / "project" / "GlobalElectronics.SemanticModel"
DEF = SM / "definition"
(DEF / "tables").mkdir(parents=True, exist_ok=True)
DATA_FOLDER = r"C:\Global-Electronics-Retailer\data\raw" + "\\"
_rng = __import__("random").Random(2021)
u = lambda: str(uuid.UUID(int=_rng.getrandbits(128), version=4))  # noqa: E731  (fixed seed: same tags on every build)


def ind(text, n):
    return "\n".join(("\t" * n + line) if line.strip() else "" for line in text.strip("\n").split("\n"))


def col(name, dtype, fmt=None, summarize="none", source=None, expr=None, sort_by=None, hidden=False):
    q = f"'{name}'" if " " in name else name
    head = f"\tcolumn {q}" + (f" = {expr}" if expr else "")
    lines = [head, f"\t\tdataType: {dtype}"]
    if fmt:
        lines.append(f"\t\tformatString: {fmt}")
    if hidden:
        lines.append("\t\tisHidden")
    lines += [f"\t\tlineageTag: {u()}", f"\t\tsummarizeBy: {summarize}"]
    if not expr:
        lines.append(f"\t\tsourceColumn: {source or name}")
    if sort_by:
        lines.append(f"\t\tsortByColumn: '{sort_by}'" if " " in sort_by else f"\t\tsortByColumn: {sort_by}")
    lines.append("\n\t\tannotation SummarizationSetBy = Automatic\n")
    return "\n".join(lines)


def measure(name, expr, fmt, folder):
    q = f"'{name}'" if " " in name or "%" in name else name
    body = expr.strip()
    if "\n" in body:
        first = f"\tmeasure {q} =\n" + ind(body, 3)
    else:
        first = f"\tmeasure {q} = {body}"
    return f"{first}\n\t\tformatString: {fmt}\n\t\tdisplayFolder: {folder}\n\t\tlineageTag: {u()}\n"


def table(name, cols, m, measures=(), hidden=False):
    q = f"'{name}'" if " " in name else name
    out = [f"table {q}", f"\tlineageTag: {u()}"] + (["\tisHidden"] if hidden else []) + [""]
    out += list(measures)
    out += cols
    out.append(f"\tpartition {q} = m\n\t\tmode: import\n\t\tsource =\n" + ind(m, 4) + "\n")
    out.append("\tannotation PBI_ResultType = Table\n")
    (DEF / "tables" / f"{name}.tmdl").write_text("\n".join(out))


CSV = lambda f, cols, enc=65001: (  # noqa: E731
    f'Source = Csv.Document(File.Contents(DataFolder & "{f}"), [Delimiter = ",", Columns = {cols}, Encoding = {enc}, QuoteStyle = QuoteStyle.Csv]),\n'
    '    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),')

# ---------------------------------------------------------------- Sales (fact)
SALES_M = f"""
let
    {CSV("Sales.csv", 9)}
    Typed = Table.TransformColumnTypes(Headers, {{{{"Order Number", Int64.Type}}, {{"Line Item", Int64.Type}}, {{"CustomerKey", Int64.Type}}, {{"StoreKey", Int64.Type}}, {{"ProductKey", Int64.Type}}, {{"Quantity", Int64.Type}}, {{"Currency Code", type text}}}}),
    Dates = Table.TransformColumnTypes(Typed, {{{{"Order Date", type date}}, {{"Delivery Date", type date}}}}, "en-US"),
    DeliveryDays = Table.AddColumn(Dates, "Delivery Days", each if [Delivery Date] = null then null else Duration.Days([Delivery Date] - [Order Date]), Int64.Type)
in
    DeliveryDays
"""
sales_cols = [col("Order Number", "int64", "0"), col("Line Item", "int64", "0"), col("Order Date", "dateTime", "Long Date"),
              col("Delivery Date", "dateTime", "Long Date"), col("CustomerKey", "int64", "0", hidden=True),
              col("StoreKey", "int64", "0", hidden=True), col("ProductKey", "int64", "0", hidden=True),
              col("Quantity", "int64", "#,0", "sum"), col("Currency Code", "string"), col("Delivery Days", "int64", "0", "average")]
M = []
F = "Sales"
M.append(measure("Revenue", "SUMX ( Sales, Sales[Quantity] * RELATED ( Products[Unit Price USD] ) )", r'\$#,0', F))
M.append(measure("Cost", "SUMX ( Sales, Sales[Quantity] * RELATED ( Products[Unit Cost USD] ) )", r'\$#,0', F))
M.append(measure("Gross Profit", "[Revenue] - [Cost]", r'\$#,0', F))
M.append(measure("Gross Margin %", "DIVIDE ( [Gross Profit], [Revenue] )", "0.0%", F))
M.append(measure("Orders", "DISTINCTCOUNT ( Sales[Order Number] )", "#,0", F))
M.append(measure("Items per Order", "DIVIDE ( SUM ( Sales[Quantity] ), [Orders] )", "0.0", F))
M.append(measure("Average Order Value", "DIVIDE ( [Revenue], [Orders] )", r'\$#,0', F))
M.append(measure("Share of Revenue", "DIVIDE ( [Revenue], CALCULATE ( [Revenue], ALLSELECTED () ) )", "0.0%", F))
M.append(measure("Revenue LY", "CALCULATE ( [Revenue], SAMEPERIODLASTYEAR ( 'Date'[Date] ) )", r'\$#,0', "Time"))
M.append(measure("Revenue vs LY %", "DIVIDE ( [Revenue] - [Revenue LY], [Revenue LY] )", "0%", "Time"))
M.append(measure("Fall Since May 2020", """
VAR Rev2020 = CALCULATE ( [Revenue], DATESBETWEEN ( 'Date'[Date], DATE ( 2020, 5, 1 ), DATE ( 2020, 12, 31 ) ) )
VAR Rev2019 = CALCULATE ( [Revenue], DATESBETWEEN ( 'Date'[Date], DATE ( 2019, 5, 1 ), DATE ( 2019, 12, 31 ) ) )
RETURN DIVIDE ( Rev2019 - Rev2020, Rev2019 )""", "\u22120%", "Time"))  # shown with a minus sign, as a decline
M.append(measure("Online Revenue", 'CALCULATE ( [Revenue], Stores[Channel] = "Online" )', r'\$#,0', "Channel"))
M.append(measure("Online Share", "DIVIDE ( [Online Revenue], [Revenue] )", "0.0%", "Channel"))
M.append(measure("Peak Month Revenue",
                 "VAR PeakValue = MAXX ( ALLSELECTED ( 'Date'[Month Start] ), [Revenue] ) "
                 "RETURN IF ( NOT ISBLANK ( [Revenue] ) && [Revenue] = PeakValue, [Revenue] )",
                 "$#,0", "Revenue"))
M.append(measure("Revenue Local Currency", """
SUMX (
    Sales,
    Sales[Quantity] * RELATED ( Products[Unit Price USD] )
        * LOOKUPVALUE ( 'Exchange Rates'[Exchange], 'Exchange Rates'[Date], Sales[Order Date], 'Exchange Rates'[Currency], Sales[Currency Code] )
)""", "#,0", "Channel"))
M.append(measure("Avg Delivery Days", """
AVERAGEX (
    FILTER ( VALUES ( Sales[Order Number] ), NOT ISBLANK ( CALCULATE ( MAX ( Sales[Delivery Days] ) ) ) ),
    CALCULATE ( MAX ( Sales[Delivery Days] ) )
)""", "0.0", "Channel"))
M.append(measure("Customers Buying", "DISTINCTCOUNT ( Sales[CustomerKey] )", "#,0", "Customers"))
M.append(measure("Share of Customers", "DIVIDE ( [Customers Buying], CALCULATE ( [Customers Buying], ALLSELECTED ( Customers ) ) )", "0%", "Customers"))
M.append(measure("Customers Never Ordered", 'COUNTROWS ( FILTER ( Customers, Customers[Order Count] = 0 ) )', "#,0", "Customers"))
table("Sales", sales_cols, SALES_M, M)

# ---------------------------------------------------------------- Products
PROD_M = f"""
let
    {CSV("Products.csv", 10)}
    CleanMoney = Table.TransformColumns(Headers, {{{{"Unit Cost USD", each Text.Remove(_, {{"$", ",", " "}})}}, {{"Unit Price USD", each Text.Remove(_, {{"$", ",", " "}})}}}}),
    Trimmed = Table.TransformColumns(CleanMoney, {{{{"Product Name", Text.Trim}}, {{"Brand", Text.Trim}}, {{"Subcategory", Text.Trim}}, {{"Category", Text.Trim}}}}),
    Typed = Table.TransformColumnTypes(Trimmed, {{{{"ProductKey", Int64.Type}}, {{"Unit Cost USD", Currency.Type}}, {{"Unit Price USD", Currency.Type}}}}, "en-US"),
    Kept = Table.SelectColumns(Typed, {{"ProductKey", "Product Name", "Brand", "Color", "Unit Cost USD", "Unit Price USD", "Subcategory", "Category"}})
in
    Kept
"""
table("Products", [col("ProductKey", "int64", "0", hidden=True), col("Product Name", "string"), col("Brand", "string"),
                   col("Color", "string"), col("Unit Cost USD", "decimal", r'\$#,0.00'), col("Unit Price USD", "decimal", r'\$#,0.00'),
                   col("Subcategory", "string"), col("Category", "string")], PROD_M)

# ---------------------------------------------------------------- Customers
CUST_M = f"""
let
    {CSV("Customers.csv", 10, 1252)}
    Typed = Table.TransformColumnTypes(Headers, {{{{"CustomerKey", Int64.Type}}, {{"Birthday", type date}}}}, "en-US"),
    Trimmed = Table.TransformColumns(Typed, {{{{"City", Text.Trim}}, {{"State", Text.Trim}}, {{"Country", Text.Trim}}, {{"Continent", Text.Trim}}}}),
    Age = Table.AddColumn(Trimmed, "Age", each Number.RoundDown(Duration.Days(#date(2021, 2, 20) - [Birthday]) / 365.25), Int64.Type),
    AgeBand = Table.AddColumn(Age, "Age Band", each if [Age] < 35 then "18 to 34" else if [Age] < 50 then "35 to 49" else if [Age] < 65 then "50 to 64" else "65 plus", type text),
    Kept = Table.SelectColumns(AgeBand, {{"CustomerKey", "Gender", "City", "State", "Country", "Continent", "Birthday", "Age", "Age Band"}})
in
    Kept
"""
cust_cols = [col("CustomerKey", "int64", "0", hidden=True), col("Gender", "string"), col("City", "string"), col("State", "string"),
             col("Country", "string"), col("Continent", "string"), col("Birthday", "dateTime", "Long Date"), col("Age", "int64", "0"),
             col("Age Band", "string"),
             col("Order Count", "int64", "0", expr="CALCULATE ( DISTINCTCOUNT ( Sales[Order Number] ) ) + 0"),
             col("Order Band", "string", expr='SWITCH ( TRUE (), Customers[Order Count] = 0, "No orders", Customers[Order Count] = 1, "One order", Customers[Order Count] = 2, "Two orders", "Three or more" )',
                 sort_by="Order Band Order"),
             col("Order Band Order", "int64", "0", expr="MIN ( Customers[Order Count], 3 )", hidden=True)]
table("Customers", cust_cols, CUST_M)

# ---------------------------------------------------------------- Stores
STORE_M = f"""
let
    {CSV("Stores.csv", 5)}
    Typed = Table.TransformColumnTypes(Headers, {{{{"StoreKey", Int64.Type}}, {{"Square Meters", Int64.Type}}, {{"Open Date", type date}}}}, "en-US"),
    Channel = Table.AddColumn(Typed, "Channel", each if [StoreKey] = 0 then "Online" else "Store", type text),
    Renamed = Table.RenameColumns(Channel, {{{{"Country", "Market"}}}})
in
    Renamed
"""
table("Stores", [col("StoreKey", "int64", "0", hidden=True), col("Market", "string"), col("State", "string"),
                 col("Square Meters", "int64", "#,0"), col("Open Date", "dateTime", "Long Date"), col("Channel", "string")], STORE_M)

# ---------------------------------------------------------------- Exchange Rates
FX_M = f"""
let
    {CSV("Exchange_Rates.csv", 3)}
    Typed = Table.TransformColumnTypes(Headers, {{{{"Date", type date}}, {{"Currency", type text}}, {{"Exchange", type number}}}}, "en-US")
in
    Typed
"""
table("Exchange Rates", [col("Date", "dateTime", "Long Date"), col("Currency", "string"), col("Exchange", "double", "0.0000")], FX_M)

# ---------------------------------------------------------------- Date
DATE_M = """
let
    StartDate = #date(2016, 1, 1),
    EndDate = #date(2021, 12, 31),
    Dates = List.Dates(StartDate, Duration.Days(EndDate - StartDate) + 1, #duration(1, 0, 0, 0)),
    AsTable = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}),
    Typed = Table.TransformColumnTypes(AsTable, {{"Date", type date}}),
    Year = Table.AddColumn(Typed, "Year", each Date.Year([Date]), Int64.Type),
    MonthNo = Table.AddColumn(Year, "Month No", each Date.Month([Date]), Int64.Type),
    Month = Table.AddColumn(MonthNo, "Month", each Date.ToText([Date], "MMM", "en-US"), type text),
    MonthStart = Table.AddColumn(Month, "Month Start", each Date.StartOfMonth([Date]), type date),
    Period = Table.AddColumn(MonthStart, "Period", each if [Month No] <= 2 then "January and February" else if [Month No] <= 4 then "March and April" else "May to December", type text),
    PeriodOrder = Table.AddColumn(Period, "Period Order", each if [Month No] <= 2 then 1 else if [Month No] <= 4 then 2 else 3, Int64.Type)
in
    PeriodOrder
"""
table("Date", [col("Date", "dateTime", "Long Date"), col("Year", "int64", "0"), col("Month No", "int64", "0", hidden=True),
               col("Month", "string", sort_by="Month No"), col("Month Start", "dateTime", "mmm yyyy"),
               col("Period", "string", sort_by="Period Order"), col("Period Order", "int64", "0", hidden=True)], DATE_M)
# mark as date table
p = DEF / "tables" / "Date.tmdl"
p.write_text(p.read_text().replace("table Date\n", "table Date\n\tdataCategory: Time\n", 1)
             .replace("\tcolumn Date\n\t\tdataType: dateTime", "\tcolumn Date\n\t\tdataType: dateTime\n\t\tisKey", 1))

# ---------------------------------------------------------------- Relationships, expressions, model, database
rels = [("Sales", "Order Date", "Date", "Date"), ("Sales", "CustomerKey", "Customers", "CustomerKey"),
        ("Sales", "StoreKey", "Stores", "StoreKey"), ("Sales", "ProductKey", "Products", "ProductKey"),
        ("Exchange Rates", "Date", "Date", "Date")]
q = lambda t: f"'{t}'" if " " in t else t  # noqa: E731
qc = lambda c: f"'{c}'" if " " in c else c  # noqa: E731
(DEF / "relationships.tmdl").write_text("\n".join(
    f"relationship {u()}\n\tfromColumn: {q(a)}.{qc(b)}\n\ttoColumn: {q(c)}.{qc(d)}\n" for a, b, c, d in rels))
(DEF / "expressions.tmdl").write_text(
    f'expression DataFolder = "{DATA_FOLDER}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
    f"\tlineageTag: {u()}\n\n\tannotation PBI_ResultType = Text\n")
tables = ["Sales", "Products", "Customers", "Stores", "Exchange Rates", "Date"]
(DEF / "model.tmdl").write_text(
    "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n\tsourceQueryCulture: en-US\n"
    "\tdiscourageImplicitMeasures\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
    '\tannotation __PBI_TimeIntelligenceEnabled = 0\n\n\tannotation PBI_QueryOrder = ["DataFolder","Sales","Products","Customers","Stores","Exchange Rates","Date"]\n\n'
    + "".join(f"ref table {q(t)}\n" for t in tables))
(DEF / "database.tmdl").write_text("database\n\tcompatibilityLevel: 1600\n")
(SM / "definition.pbism").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json",\n  "version": "4.2",\n  "settings": {}\n}\n')
(SM / ".platform").write_text('{\n  "$schema": "https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json",\n'
                              '  "metadata": {\n    "type": "SemanticModel",\n    "displayName": "GlobalElectronics"\n  },\n'
                              f'  "config": {{\n    "version": "2.0",\n    "logicalId": "{u()}"\n  }}\n}}\n')
print("semantic model written")
