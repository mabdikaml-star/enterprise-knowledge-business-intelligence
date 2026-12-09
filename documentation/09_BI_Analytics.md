# Phase 6 — Business Intelligence & Analytics

> **Status:** Complete
> **Deliverables:** SQL library · Pandas analytics pack · Power BI model specification · Executed analytics notebook

---

## 1. What this phase delivers

Phase 6 turns the operational database into an **intelligence layer**. Three
consumers now read the same relational source of truth and must agree on every
figure:

| Consumer | Technology | Where it lives |
|----------|-----------|----------------|
| Operational dashboards | Flask + Chart.js | `frontend/`, `backend/services/` |
| Ad-hoc analysis | SQL + Pandas | `database/queries/`, `analytics/` |
| Executive reporting | Power BI (DAX / Power Query) | `powerbi/` |

This is the "single source of truth" principle from Phase 1 put into practice —
and the reconciliation tests prove it rather than assume it.

---

## 2. SQL analytics library

`database/queries/` contains five analytical query sets. Every file runs
unmodified against the SQLite development database and against PostgreSQL
(portable date idiom: `substr(CAST(sale_date AS TEXT), 1, 7)` for year-month).

| File | Questions it answers |
|------|---------------------|
| `01_sales_analysis.sql` | Monthly revenue, MoM and YoY growth, category margin, best/worst sellers, Pareto ABC, top customers, provincial split, order-status mix |
| `02_inventory_and_suppliers.sql` | Stock status, low-stock alerts, warehouse value, days of cover, supplier scorecard, declared-vs-observed reliability gaps, late deliveries, spend by category |
| `03_finance_and_budgets.sql` | Income statement, category cost analysis, monthly profit, budget vs actual, overspend departments, COGS and gross margin |
| `04_knowledge_and_governance.sql` | Library summary, access-level distribution, most-accessed documents, tag usage, retention alerts, audit activity, failed logins, user activity |
| `05_data_quality.sql` | Completeness, validity, consistency, uniqueness, referential integrity and timeliness checks, rolled up into a quality scorecard |

### Conventions used throughout

- **Revenue excludes VAT.** `subtotal` is the accounting revenue figure; `total_amount` is the cash figure.
- **Completed sales only** for revenue and margin. Cancelled and returned orders are excluded.
- **Money is ZAR**, rounded to 2 decimals at presentation time only.
- Date filtering uses the portable `substr(CAST(... AS TEXT), 1, 7)` idiom so the
  same file runs on SQLite and PostgreSQL.

**Validation:** all five files execute cleanly against `ekbi.db` (verified
2026-12-09). Example — the Pareto query returns 20 "A" products responsible for
roughly 80% of revenue.

---

## 3. Pandas analytics pack

`analytics/scripts/run_analytics.py` is a reproducible script that:

1. loads the SQLite database into Pandas DataFrames;
2. recomputes every dashboard KPI from first principles;
3. runs ABC/Pareto, supplier scorecard, inventory cover and data-quality analyses;
4. writes **8 analysis CSVs**, **4 charts** and **8 Power BI datasets**.

```bash
python analytics/scripts/run_analytics.py            # full run
python analytics/scripts/run_analytics.py --no-charts # skip matplotlib
```

### Outputs

| Output | Contents |
|--------|----------|
| `analytics/outputs/kpi_summary.csv` | Headline KPIs reconciled against the API |
| `analytics/outputs/monthly_performance.csv` | 23 months of revenue, orders, units, MoM % |
| `analytics/outputs/category_performance.csv` | Revenue, cost, margin by category |
| `analytics/outputs/product_abc_analysis.csv` | Every SKU ranked with cumulative % and ABC class |
| `analytics/outputs/supplier_scorecard.csv` | On-time %, reliability gap, spend per supplier |
| `analytics/outputs/inventory_analysis.csv` | Stock status, value, days of cover per SKU |
| `analytics/outputs/data_quality_report.csv` | 18 automated quality checks |
| `analytics/outputs/knowledge_usage.csv` | Document access and retention summary |
| `analytics/outputs/charts/*.png` | `monthly_revenue`, `category_revenue`, `abc_pareto`, `inventory_status` |

### Reconciliation (the important part)

```
Revenue (ex-VAT)   R 41,570,029.34
Completed orders   10,256
Expected           R 41,570,029.34 / 10,256  (Phase 3 seed)
```

The script fails loudly if the numbers drift. The same assertion appears in
`tests/test_phase4_api.py`, in the notebook, and in the Power BI validation page.

---

## 4. Analytics notebook

`analytics/notebooks/ekbi_analysis.ipynb` is an **executed** Jupyter notebook
(outputs included) that walks through the analysis: loading, KPIs, seasonality,
category margins, Pareto/ABC, information-quality checks, reconciliation, and
export to Power BI. It doubles as the narrative artefact for the portfolio — a
reader can open it on GitHub and see the actual results without running anything.

---

## 5. Power BI model

Because the `.pbix` is a binary format that cannot be reviewed in a diff, the
model is specified in two documents that together allow anyone to rebuild it
exactly:

| Document | Contents |
|----------|----------|
| `powerbi/power_query_steps.md` | Exact M code for every table, the generated `DimDate`, dimension tables, relationships, refresh strategy, common pitfalls |
| `powerbi/measures/dax_measures.md` | ~30 DAX measures grouped into core financials, time intelligence, supplier performance, Pareto/ABC, budget variance and knowledge management — plus a validation page of reconciliation cards |

### Model shape

```
DimDate ──┬── FactSales ── FactSalesLines ── DimProduct ── DimCategory
          ├── FactFinance                  DimCustomer
          └── FactPurchases ── DimSupplier

FactInventory ── DimProduct
```

### Measures that matter

```dax
Total Revenue = SUMX ( FactSales,
    IF ( FactSales[status] = "Completed", FactSales[subtotal], 0 ) )

Net Margin % = DIVIDE ( [Net Profit], [Total Revenue] )

On-Time % = DIVIDE ( [On-Time Orders], [Received Orders] )

ABC Class = VAR Share = [Cumulative % of Revenue]
            RETURN SWITCH ( TRUE (), Share <= 0.80, "A", Share <= 0.95, "B", "C" )
```

The DAX deliberately mirrors the SQL and Pandas logic — same filters, same
exclusions — which is why all three consumers agree.

---

## 6. Design decisions

| Decision | Rationale |
|----------|-----------|
| Revenue ex-VAT everywhere | VAT is a pass-through liability, not income. Mixing bases is the most common BI error. |
| Completed sales only for revenue | Including cancelled orders overstates performance and breaks margin calculations. |
| Portable SQL date idiom | The portfolio must demo on SQLite *and* deploy to PostgreSQL. |
| CSV exports for Power BI | Power BI Desktop cannot connect to SQLite natively; CSV is the neutral interchange. |
| Documented DAX instead of a committed `.pbix` | Binary files cannot be code-reviewed; documentation can. |
| Executed notebook with outputs | A portfolio reviewer sees results on GitHub without installing anything. |
| Reconciliation assertions in three places | Trust in a BI system is earned by testing, not by assertion. |

---

## 7. Verification performed

| Check | Result |
|-------|--------|
| All 5 SQL files execute against `ekbi.db` | ✅ Pass |
| `run_analytics.py` completes without error | ✅ Pass |
| Revenue reconciles to seed total | ✅ R 41 570 029.34 |
| Order count reconciles to seed | ✅ 10 256 |
| 8 analysis CSVs written | ✅ Pass |
| 8 Power BI datasets written with expected row counts | ✅ Pass |
| 4 charts render | ✅ Pass (viewed `abc_pareto.png`) |
| Notebook executes end-to-end with no errors | ✅ Pass |
| Notebook reconciliation assertions pass | ✅ Pass |

---

## 8. Exit criteria

- [x] SQL analytics library covering sales, inventory, suppliers, finance, knowledge and data quality
- [x] Pandas analytics pack with reproducible script
- [x] Power BI datasets exported
- [x] Power Query transformations documented with exact M code
- [x] DAX measure library documented
- [x] Analytics notebook executed with outputs
- [x] All figures reconcile with the Flask dashboard
- [x] Documentation written

---

## 9. Academic note

This phase demonstrates the **analytics** layer of the BI stack introduced in
`03_IKM_and_BI_Framework.md`: the same data is consumed three ways (operational
SQL, statistical Python, semantic DAX) and the reconciliation checks make the
"single version of the truth" claim testable rather than rhetorical. It also
shows awareness of the practical constraints of BI delivery — binary artefacts
that cannot be reviewed, datasets that must be exported for external tools, and
the need to document a model precisely enough for someone else to rebuild it.
