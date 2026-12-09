# EKBI — Power Query steps

How to load the EKBI CSV exports into Power BI Desktop, with the exact M code
for every transformation.

## 1. Export the data

```bash
python analytics/scripts/run_analytics.py
```

This writes the clean, analysis-ready CSVs to `powerbi/datasets/`:

| File | Rows | Grain |
|------|-----:|-------|
| `sales.csv` | 11 159 | one row per sale |
| `sales_items.csv` | 25 832 | one row per sale line |
| `inventory.csv` | 187 | one row per product × warehouse |
| `purchase_orders.csv` | 454 | one row per purchase order |
| `financial_transactions.csv` | 10 880 | one row per ledger entry |
| `documents.csv` | 42 | one row per document |
| `supplier_scorecard.csv` | 15 | one row per supplier |
| `monthly_performance.csv` | 23 | one row per month |

## 2. Connect

**Home → Get Data → Text/CSV**, select all files in `powerbi/datasets/`, then
**Transform Data** (do not load directly).

## 3. Shared M steps

Apply these to every table.

### 3.1 Promote headers and set types

```powerquery
let
    Source = Csv.Files(File.Contents("powerbi/datasets/sales.csv"), [Delimiter = ",", Encoding = 65001]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"sale_id", Int64.Type},
        {"sale_date", type date},
        {"due_date", type date},
        {"subtotal", type number},
        {"vat_amount", type number},
        {"total_amount", type number},
        {"customer_id", Int64.Type},
        {"department_id", Int64.Type}
    })
in
    Typed
```

> **Encoding 65001** (UTF-8) is required — supplier and customer names contain
> South African characters such as `eMalahleni` and `Gqeberha`.

### 3.2 Remove the unused helper columns

```powerquery
Removed = Table.SelectColumns(Typed, {"sale_id", "sale_number", "sale_date",
    "status", "customer_id", "department_id", "subtotal", "vat_amount",
    "total_amount", "payment_method", "customer_name", "customer_type", "province"})
```

### 3.3 Replace nulls with defaults (never leave blanks in a fact table)

```powerquery
Replaced = Table.ReplaceValue(Removed, null, 0, Replacer.ReplaceValue,
    {"subtotal", "vat_amount", "total_amount"})
```

## 4. Date table (DimDate)

Generate a proper date table so time-intelligence DAX works.

```powerquery
let
    StartDate = #date(2025, 1, 1),
    EndDate   = #date(2026, 12, 31),
    Days      = Duration.Days(EndDate - StartDate),
    Dates     = List.Dates(StartDate, Days + 1, #duration(1, 0, 0, 0)),
    ToTable   = Table.FromList(Dates, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    Typed     = Table.TransformColumnTypes(ToTable, {{"Date", type date}}),
    Year      = Table.AddColumn(Typed, "Year", each Date.Year([Date]), Int64.Type),
    MonthNum  = Table.AddColumn(Year, "MonthNum", each Date.Month([Date]), Int64.Type),
    MonthName = Table.AddColumn(MonthNum, "MonthName", each Date.ToText([Date], "MMMM"), type text),
    MonthLabel= Table.AddColumn(MonthName, "MonthLabel", each Date.ToText([Date], "MMM yyyy"), type text),
    Quarter   = Table.AddColumn(MonthLabel, "Quarter", each "Q" & Text.From(Date.Quarter([Date])), type text)
in
    Quarter
```

Then in the model: **Mark as date table → Date column = `Date`**.

## 5. Dimension tables

### DimProduct (built from `sales_items.csv`)

```powerquery
let
    Source = Csv.Files(File.Contents("powerbi/datasets/sales_items.csv"), [Delimiter = ",", Encoding = 65001]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Selected = Table.SelectColumns(Promoted, {"product_id", "sku", "product_name",
        "category_id", "category_name", "unit_price", "cost_price", "reorder_level"}),
    Deduped  = Table.Distinct(Selected, {"product_id"}),
    Typed    = Table.TransformColumnTypes(Deduped, {
        {"product_id", Int64.Type}, {"category_id", Int64.Type},
        {"unit_price", type number}, {"cost_price", type number},
        {"reorder_level", Int64.Type}
    })
in
    Typed
```

### DimCustomer (built from `sales.csv`)

```powerquery
let
    Source = Csv.Files(File.Contents("powerbi/datasets/sales.csv"), [Delimiter = ",", Encoding = 65001]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Selected = Table.SelectColumns(Promoted, {"customer_id", "customer_name", "customer_type", "province"}),
    Deduped  = Table.Distinct(Selected, {"customer_id"}),
    Typed    = Table.TransformColumnTypes(Deduped, {{"customer_id", Int64.Type}})
in
    Typed
```

## 6. Relationships

Create these in **Model view** (all single-direction, single-column):

| From | To | Cardinality |
|------|-----|-------------|
| `DimDate[Date]` | `FactSales[sale_date]` | 1 → * |
| `DimDate[Date]` | `FactFinance[transaction_date]` | 1 → * |
| `DimDate[Date]` | `FactPurchases[order_date]` | 1 → * |
| `DimProduct[product_id]` | `FactSalesLines[product_id]` | 1 → * |
| `DimProduct[product_id]` | `FactInventory[product_id]` | 1 → * |
| `DimCustomer[customer_id]` | `FactSales[customer_id]` | 1 → * |
| `DimSupplier[supplier_id]` | `FactPurchases[supplier_id]` | 1 → * |

Hide every foreign-key column on the fact tables and every non-reporting column
on the dimensions so the field list stays clean.

## 7. Data-refresh strategy

- **Development:** the CSVs are regenerated by `run_analytics.py`, so refresh
  means re-running the script and clicking *Refresh* in Power BI.
- **Production (optional):** publish to the Power BI Service and connect the
  gateway to the PostgreSQL `kamal_ekbi` database using the same table names.
  The SQL views (`v_monthly_performance`, `v_sales_by_product`,
  `v_inventory_status`, `v_supplier_spend`, `v_financial_summary`) exist
  precisely for this purpose.

## 8. Common pitfalls

| Pitfall | Fix |
|---------|-----|
| Dates load as text | Set the column type to *Date* in Power Query, not in the model |
| ZAR shows as `$` | Set the measure format to *Currency → South African Rand* |
| Revenue is 15% too high | You used `total_amount` (incl. VAT) instead of `subtotal` |
| YoY returns blank | `DimDate` is not marked as a date table, or the relationship is missing |
| Duplicate product rows | You did not `Table.Distinct` on `product_id` when building DimProduct |
| Numbers differ from the dashboard | A filter is applied on the page — check the Filters pane |
