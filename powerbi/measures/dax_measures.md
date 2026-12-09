# EKBI — Power BI model & DAX measures

This document specifies the Power BI semantic model that sits on top of the CSV
exports in `powerbi/datasets/`. It gives the exact DAX used for every card and
chart so the numbers reconcile with the Flask dashboard.

> The `.pbix` binary itself is intentionally not committed (see `.gitignore`).
> Everything needed to rebuild it is documented here and in
> `powerbi/power_query_steps.md`.

---

## 1. Data model

```
                    ┌──────────────────┐
                    │   DimDate        │
                    │  Date (PK)       │
                    │  Year, Month,    │
                    │  MonthLabel      │
                    └────────┬─────────┘
                             │
        ┌────────────────────┼────────────────────┐
        │                    │                    │
┌───────▼────────┐   ┌───────▼────────┐   ┌───────▼────────┐
│  FactSales     │   │ FactFinance    │   │  FactInventory │
│  sale_id (PK)  │   │ transaction_id │   │  inventory_id  │
│  sale_date  ───┼───│ transaction_dt─┼───│ last_count_dt  │
│  customer_id ──┼─┐ │ department_id  │   │ product_id  ───┼──┐
│  subtotal      │ │ │ category       │   │ quantity_on_hand│ │
│  total_amount  │ │ │ amount         │   │ quantity_res.  │ │
└───────┬────────┘ │ └───────┬────────┘   └───────┬────────┘ │
        │          │         │                    │          │
┌───────▼────────┐ │  ┌──────▼───────┐            │          │
│  DimCustomer   │ │  │ DimDepartment│            │          │
│  customer_id   │ │  │ department_id│            │          │
└────────────────┘ │  └──────────────┘            │          │
                   │                              │          │
              ┌────▼─────────┐              ┌─────▼──────────▼──┐
              │ DimSupplier  │              │    DimProduct     │
              │ supplier_id  │              │  product_id (PK)  │
              └──────────────┘              │  category_id ─────┼──► DimCategory
                                            └───────────────────┘
```

### Tables imported from `powerbi/datasets/`

| Power BI table | Source CSV | Grain |
|----------------|-----------|-------|
| `FactSales` | `sales.csv` | one row per sale |
| `FactSalesLines` | `sales_items.csv` | one row per sale line |
| `FactFinance` | `financial_transactions.csv` | one row per ledger entry |
| `FactInventory` | `inventory.csv` | one row per product × warehouse |
| `FactPurchases` | `purchase_orders.csv` | one row per purchase order |
| `DimProduct` | derived from `sales_items.csv` / `inventory.csv` | one row per SKU |
| `DimCustomer` | derived from `sales.csv` | one row per customer |
| `DimSupplier` | `supplier_scorecard.csv` | one row per supplier |
| `DimDate` | generated in DAX or Power Query | one row per day |
| `DimDepartment` | from `financial_transactions.csv` | one row per department |

---

## 2. Core financial measures

```dax
-- ---------------------------------------------------------------------------
-- Revenue (excluding VAT — the accounting basis used throughout EKBI)
-- ---------------------------------------------------------------------------
Total Revenue =
SUMX (
    FactSales,
    IF ( FactSales[status] = "Completed", FactSales[subtotal], 0 )
)

-- Revenue including VAT (for cash/reconciliation views)
Total Revenue Incl VAT =
SUMX (
    FactSales,
    IF ( FactSales[status] = "Completed", FactSales[total_amount], 0 )
)

-- ---------------------------------------------------------------------------
-- Cost of goods sold and profitability
-- ---------------------------------------------------------------------------
Total COGS =
CALCULATE (
    SUM ( FactFinance[amount] ),
    FactFinance[category] = "Cost of Goods Sold"
)

Operating Expenses =
CALCULATE (
    SUM ( FactFinance[amount] ),
    FactFinance[transaction_type] = "Expense",
    FactFinance[category] <> "Cost of Goods Sold"
)

Gross Profit = [Total Revenue] - [Total COGS]

Net Profit = [Gross Profit] - [Operating Expenses]

Gross Margin % =
DIVIDE ( [Gross Profit], [Total Revenue] )

Net Margin % =
DIVIDE ( [Net Profit], [Total Revenue] )

-- ---------------------------------------------------------------------------
-- Volumes
-- ---------------------------------------------------------------------------
Completed Orders =
CALCULATE (
    COUNTROWS ( FactSales ),
    FactSales[status] = "Completed"
)

Units Sold =
CALCULATE (
    SUM ( FactSalesLines[quantity] ),
    FactSales[status] = "Completed"
)

Average Order Value =
DIVIDE ( [Total Revenue], [Completed Orders] )

-- ---------------------------------------------------------------------------
-- Inventory valuation
-- ---------------------------------------------------------------------------
Inventory Value at Cost =
SUMX (
    FactInventory,
    FactInventory[quantity_on_hand] * RELATED ( DimProduct[cost_price] )
)

Inventory Value at Retail =
SUMX (
    FactInventory,
    FactInventory[quantity_on_hand] * RELATED ( DimProduct[unit_price] )
)

Low Stock Lines =
CALCULATE (
    COUNTROWS ( FactInventory ),
    FactInventory[quantity_on_hand] > 0,
    FactInventory[quantity_on_hand] <= RELATED ( DimProduct[reorder_level] )
)

Out of Stock Lines =
CALCULATE (
    COUNTROWS ( FactInventory ),
    FactInventory[quantity_on_hand] = 0
)
```

---

## 3. Time intelligence

Requires a `DimDate` table marked as a date table and related to
`FactSales[sale_date]`.

```dax
-- Month-to-date revenue
Revenue MTD =
TOTALMTD ( [Total Revenue], DimDate[Date] )

-- Same month last year
Revenue Same Month LY =
CALCULATE (
    [Total Revenue],
    SAMEPERIODLASTYEAR ( DimDate[Date] )
)

-- Year-on-year change
Revenue YoY % =
VAR CurrentValue = [Total Revenue]
VAR PriorValue  = [Revenue Same Month LY]
RETURN
    DIVIDE ( CurrentValue - PriorValue, PriorValue )

-- Previous month and month-on-month change
Revenue Previous Month =
CALCULATE (
    [Total Revenue],
    PREVIOUSMONTH ( DimDate[Date] )
)

Revenue MoM % =
VAR CurrentValue = [Total Revenue]
VAR PriorValue  = [Revenue Previous Month]
RETURN
    DIVIDE ( CurrentValue - PriorValue, PriorValue )

-- Rolling 3-month revenue (smooths the trend line)
Revenue Rolling 3M =
CALCULATE (
    [Total Revenue],
    DATESINPERIOD ( DimDate[Date], MAX ( DimDate[Date] ), -3, MONTH )
)
```

---

## 4. Supplier performance measures

```dax
Purchase Orders = COUNTROWS ( FactPurchases )

Total Spend =
SUM ( FactPurchases[total_amount] )

Received Orders =
CALCULATE (
    COUNTROWS ( FactPurchases ),
    FactPurchases[status] = "Received"
)

On-Time Orders =
CALCULATE (
    COUNTROWS ( FactPurchases ),
    FactPurchases[status] = "Received",
    FactPurchases[actual_delivery_date] <= FactPurchases[expected_delivery_date]
)

On-Time % =
DIVIDE ( [On-Time Orders], [Received Orders] )

-- Positive value = the supplier performs worse than its declared reliability
Reliability Gap =
VAR Observed = [On-Time %] * 100
VAR Declared = SELECTEDVALUE ( DimSupplier[reliability_score] )
RETURN
    IF ( NOT ISBLANK ( Declared ) && NOT ISBLANK ( Observed ), Declared - Observed )

Average Order Value =
DIVIDE ( [Total Spend], [Purchase Orders] )
```

---

## 5. Product analysis (Pareto / ABC)

```dax
Product Revenue =
CALCULATE (
    SUM ( FactSalesLines[line_total] ),
    FactSales[status] = "Completed"
)

-- Cumulative revenue in product-rank order
Product Rank =
RANKX ( ALL ( DimProduct ), [Product Revenue], , DESC, Dense )

Cumulative Revenue =
VAR CurrentRank = [Product Rank]
RETURN
    SUMX (
        FILTER (
            ALL ( DimProduct ),
            [Product Rank] <= CurrentRank
        ),
        [Product Revenue]
    )

Cumulative % of Revenue =
DIVIDE ( [Cumulative Revenue], CALCULATE ( [Product Revenue], ALL ( DimProduct ) ) )

ABC Class =
VAR Share = [Cumulative % of Revenue]
RETURN
    SWITCH ( TRUE (),
        Share <= 0.80, "A",
        Share <= 0.95, "B",
        "C"
    )
```

---

## 6. Budget variance

```dax
Budget Amount = SUM ( Budgets[budgeted_amount] )

Actual Expense =
CALCULATE (
    SUM ( FactFinance[amount] ),
    FactFinance[transaction_type] = "Expense"
)

Budget Variance = [Actual Expense] - [Budget Amount]

Budget Variance % =
DIVIDE ( [Budget Variance], [Budget Amount] )

-- Flag for the DSS / conditional formatting
Budget Status =
SWITCH (
    TRUE (),
    [Budget Variance %] > 0.10, "Over budget",
    [Budget Variance %] < -0.10, "Under budget",
    "On budget"
)
```

---

## 7. Knowledge-management measures

```dax
Documents = COUNTROWS ( DimDocuments )

Accesses = COUNTROWS ( FactDocumentAccess )

Accesses per Document =
DIVIDE ( [Accesses], [Documents] )

Restricted Documents =
CALCULATE (
    COUNTROWS ( DimDocuments ),
    DimDocuments[access_level] = "Restricted"
)

Documents Nearing Retention =
CALCULATE (
    COUNTROWS ( DimDocuments ),
    DimDocuments[retention_until] <= TODAY () + 365,
    DimDocuments[retention_until] >= TODAY ()
)
```

---

## 8. Reconciliation checks

Build these as **cards on a hidden "Validation" page**. All three must return
`True` before the model is trusted.

```dax
Check 1 — Revenue matches source =
ABS ( [Total Revenue] - 41570029.34 ) < 0.01

Check 2 — Profit reconciles =
ABS ( [Net Profit] - ( [Total Revenue] - [Total COGS] - [Operating Expenses] ) ) < 0.01

Check 3 — Margin within range =
[Gross Margin %] > 0 && [Gross Margin %] < 1
```

> The literal in Check 1 is the Phase 3 seed total. If you regenerate the seed
> with a different `--seed`, update the constant (or replace it with a
> `CALCULATE` over the source table).

---

## 9. Recommended report pages

| Page | Visuals | Measures |
|------|---------|----------|
| **01 Executive Overview** | 6 KPI cards, revenue/profit combo chart, category doughnut | Total Revenue, Net Profit, Net Margin %, Completed Orders, Inventory Value at Cost |
| **02 Sales Analysis** | Monthly trend, Top 10 products bar, customer table, map by province | Product Revenue, Revenue MoM %, Revenue YoY % |
| **03 Inventory** | Stock status cards, warehouse bar, alert table | Low Stock Lines, Out of Stock Lines, Inventory Value at Cost |
| **04 Suppliers** | Scorecard table with conditional formatting, spend doughnut | On-Time %, Reliability Gap, Total Spend |
| **05 Finance** | Waterfall income→profit, budget variance matrix | Gross Profit, Net Profit, Budget Variance % |
| **06 Validation** | 3 cards that must all read True | The reconciliation measures above |
