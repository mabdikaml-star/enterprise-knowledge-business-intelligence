# Phase 8 — Decision Support System & Reports Centre

> **Status:** Complete
> **Modules:** G — Decision Support System · H — Reports Centre
> **Deliverables:** Rule engine with 10 transparent rules · recommendations with evidence · CSV/Excel/PDF exports

---

## 1. Decision Support System

### Why rules and not machine learning

A final-year project can easily produce a "recommendation engine" that is really
a black box. The DSS here is deliberately **rule-based and transparent**: every
recommendation names the rule that produced it, shows the numbers that triggered
it, states the recommended action, and links to the dashboard where the numbers
can be checked. A manager who disagrees can challenge the *threshold*, which is a
defensible conversation, rather than the *model*, which is not.

### The rulebook

| Rule | What it tests | Default threshold |
|------|---------------|-------------------|
| `stockout_risk` | Products with zero stock on hand | any |
| `low_stock` | Stock at or below reorder level, ranked by estimated days of cover | < 21 days → critical |
| `overstock` | More than 120 days of cover, or no sales in three months | 120 days |
| `supplier_reliability_gap` | Declared reliability minus observed on-time delivery | ≥ 10 points |
| `margin_pressure` | Category gross margin below the company average | ≥ 5 points |
| `budget_overspend` | Department spending above budget in the latest budgeted month | > 10% |
| `revenue_decline` | Month-on-month revenue change | ≤ −10% |
| `revenue_concentration` | Share of revenue in the top 10 products | > 25% |
| `retention_review` | Documents reaching their retention date | ≤ 90 days |
| `data_quality` | Automated quality checks that are not clean | any exception |

Thresholds live in one dictionary (`THRESHOLDS`) and are exposed through
`GET /api/dss/rules`, so the logic is inspectable at runtime rather than buried
in code.

### What the current dataset produces

Running against the seeded data yields **22 recommendations**: 17 critical
(6 stock-outs and 11 lines at or below their reorder point), 4 warnings (supplier
reliability gaps and excess stock) and 1 awareness item (the top 10 products
account for 33% of revenue). Rules that find nothing — margin pressure, budget
overspend, revenue decline — return nothing, which is the correct behaviour: a
DSS that always finds a problem is not credible.

### Resilience

Each rule runs inside its own `try/except`. A failing rule produces a
`rule_error` finding instead of taking the whole page down, and the test suite
asserts that no such entries exist against the seeded database.

---

## 2. Reports Centre

### One definition, three formats

Each report is defined once — a SQL query, a column list, and which columns are
money. CSV, Excel and PDF are rendered from that single definition, so the three
formats cannot disagree with each other.

| Report | Rows | Scoped by department? |
|--------|-----:|----------------------|
| Sales performance by category | 230 | Yes |
| Inventory status and valuation | 187 | No |
| Supplier scorecard | 15 | No |
| Income and expenditure by category | 9 | Yes |
| Budget versus actual | 253 | Yes |
| Document register | 42 | No |
| Data quality report | 6 | No |

### Format details

* **CSV** — UTF-8 with BOM so Excel opens South African accents correctly; money
  formatted to two decimals.
* **Excel** — openpyxl workbook with a navy title band, italic metadata line,
  frozen header row, auto-filter, sensible column widths and proper number
  formats (so `12 345.67` is a number, not text).
* **PDF** — ReportLab document with a title block, a repeating table header, zebra
  striping, page numbers, and a footer identifying the system. Landscape
  orientation is used automatically for wide reports; long exports are truncated
  at 400 rows with an explicit note pointing to CSV/Excel for the full dataset.

### Role-aware exports

The scope is derived from the **signed-in user**, never from a request parameter:

* Department Employees export their own department's sales, financial and budget
  reports (a Warehouse employee's budget report contains only
  "Warehouse & Distribution" rows — asserted in the tests).
* Inventory, supplier, document and data-quality reports are company-wide, which
  matches what those roles can already see in the dashboards.

### Accountability

Every download writes `report.download` to `audit_log` with the user, report
code, format and IP address. The Reports Centre states this on the page itself:
"who pulled this report, and when" is a question with an answer.

---

## 3. API reference

| Method & path | Purpose | Roles |
|---------------|---------|-------|
| `GET /api/dss/recommendations` | Prioritised findings with evidence, actions and links | all authenticated |
| `GET /api/dss/rules` | Rulebook and thresholds | all authenticated |
| `GET /api/reports` | Catalogue with formats and the caller's scope | all authenticated |
| `GET /api/reports/<code>/download?format=csv\|xlsx\|pdf` | Export a report | all authenticated (scoped) |

---

## 4. Verification performed

| Check | Result |
|-------|--------|
| Both pages render for all four roles | ✅ |
| Recommendations well-formed: every item has rule, evidence, action, link, impact | ✅ |
| Sorted critical → warning → info | ✅ |
| Stock-out rule finds exactly the 6 out-of-stock lines | ✅ |
| Supplier gap rule fires for underperforming suppliers | ✅ |
| No rule errors against the seeded data | ✅ |
| Rulebook lists all 10 rules with descriptions and thresholds | ✅ |
| All three formats download with correct MIME types | ✅ |
| CSV has a header row and > 100 data rows | ✅ |
| XLSX opens as a valid workbook with the expected header | ✅ |
| PDF starts with `%PDF` and contains the company name | ✅ |
| Unknown report → 404; unsupported format → 400 | ✅ |
| Downloads write `report.download` to the audit trail | ✅ |
| Department Employee exports are scoped and strictly smaller | ✅ |

**35 Phase 8 tests** in `tests/test_phase8_dss_reports.py` (159 tests in the full suite).

---

## 5. Academic note

The DSS demonstrates the difference between *data*, *information* and a
*recommendation*. Each card is a chain: a rule queries the data, evidence
summarises it as information, and the recommended action turns it into a decision
proposal — with the reasoning visible at every step. The Reports Centre
demonstrates the governance counterpart: the same numbers, delivered in three
formats, with an audit trail that makes the export itself accountable.
