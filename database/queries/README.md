# EKBI — Analytical query library

Reusable SQL for analysis, reporting and Power BI verification. Every file runs
on both SQLite and PostgreSQL (the portable date idiom
`substr(CAST(date_col AS TEXT), 1, 7)` is used instead of `strftime`/`DATE_TRUNC`).

| File | Module | Contents |
|------|--------|----------|
| `sanity_checks.sql` | All | Row counts, arithmetic integrity, headline KPIs |
| `01_sales_analysis.sql` | B Sales | Monthly revenue, MoM/YoY growth, category margin, best/worst sellers, Pareto ABC, top customers, province analysis |
| `02_inventory_and_suppliers.sql` | C Inventory, D Suppliers | Stock status, alerts, warehouse value, days of cover, supplier scorecard, reliability gaps, late deliveries |
| `03_finance_and_budgets.sql` | E Financial | P&L, category analysis, monthly profit, budget vs actual, overspend departments, gross margin by month |
| `04_knowledge_and_governance.sql` | F Knowledge, H Reports | Library summary, access levels, most-accessed documents, tag usage, retention alerts, audit activity, failed logins |
| `05_data_quality.sql` | All | Completeness, validity, consistency, uniqueness, referential integrity and timeliness checks |

## Running them

```bash
# One file
sqlite3 -header -column ekbi.db < database/queries/01_sales_analysis.sql

# All of them in sequence
for f in database/queries/0*.sql; do
  echo "=== $f ==="
  sqlite3 -header -column ekbi.db < "$f"
done
```

On PostgreSQL:

```bash
psql -d kamal_ekbi -f database/queries/01_sales_analysis.sql
```

## Conventions

- **Revenue is ex-VAT** unless the column name says `incl_vat`. This keeps
  revenue, cost of goods sold and profit on the same accounting basis.
- **Completed sales only.** Cancelled and returned transactions are excluded
  from every revenue figure.
- **Money is `DECIMAL(12,2)`** in the database; queries round to 2 dp so the
  results match the dashboard exactly.
- **Months are `YYYY-MM` strings**, which sort correctly and display with
  `EKBI.monthLong()` in the front-end.

## Verifying the numbers

The analytics pack (`python analytics/scripts/run_analytics.py`) reproduces the
same figures with Pandas and prints a reconciliation block:

```
Revenue (ex-VAT)   R 41,570,029.34
Completed orders   10,256
```

Those values must match `/api/kpis`, the dashboard KPI cards and the Phase 3
seed output. If they ever diverge, a query has drifted from the source of truth.
