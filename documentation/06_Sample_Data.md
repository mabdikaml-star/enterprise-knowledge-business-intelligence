# Phase 3 — Sample Data
## EKBI for Kamal Wholesale Ltd

**Phase purpose:** Turn the empty Phase 2 schema into a realistic, believable South African wholesale dataset that every dashboard, report and recommendation in later phases can be built on.

**Why it matters:** A portfolio project with 5 fake rows looks like a toy. A project with 50 000 internally consistent rows — where stock levels match sales, VAT adds up, and December actually beats July — demonstrates data engineering, business understanding and analytical maturity.

---

## 1. What we built

| Deliverable | File | Purpose |
|-------------|------|---------|
| Seed loader | `database/seed/seed_all.py` | One command: create schema → generate → load → sanity summary |
| Data profile chart | `database/seed/make_data_profile.py` → `screenshots/phase3_data_profile.png` | Visual proof of the seasonality and category mix |
| Reference data | `database/seed/reference_data.py` | SA departments, staff, customers, suppliers, 82-SKU catalogue, 42-document library |
| Generators | `database/seed/generators.py` | Deterministic row builders for sales, inventory, purchases, finance, budgets and documents |
| Sanity queries | `database/queries/sanity_checks.sql` | 8 reusable checks that prove the data is coherent |
| Seed README | `database/seed/README.md` | Usage, volumes, design notes, troubleshooting |
| This document | `documentation/06_Sample_Data.md` | Phase narrative, results and exit criteria |

## 2. Dataset at a glance

| Area | Rows | Detail |
|------|-----:|--------|
| Departments | 7 | Executive, Sales, Warehouse & Distribution, Procurement, Finance, HR, IT |
| Users | 12 | One login per role; PBKDF2-hashed passwords |
| Customers | 48 | 12 spaza shops, 15 retailers, 13 wholesalers, 8 hospitality — across 9 provinces |
| Suppliers | 15 | Category specialists with lead times (3–9 days) and reliability scores (74–95) |
| Product categories | 10 | Beverages → Health & Wellness |
| Products | 82 | Realistic ZAR price points, cost prices, units of measure, shelf life |
| Sales transactions | 11 159 | Jan 2025 – Nov 2026; 92 % Completed, 4 % Pending, 3 % Cancelled, 1 % Returned |
| Sales items | 25 832 | 1–5 lines per sale; volume discounts up to 10 % |
| Purchase orders | 454 | 1–2 per supplier per month; 82 % Received |
| Purchase items | 1 891 | Quantities sized from actual demand |
| Inventory | 187 | One row per product per warehouse across 4 warehouses |
| Financial transactions | 10 880 | Revenue, COGS and monthly operating expenses |
| Budgets | 253 | Department × month × category for budget-vs-actual |
| Documents | 42 | 7 categories, 16 tags, 90 tag links, 57 versions |
| Access log | 520 | View / download / edit events with timestamps and IP addresses |
| Audit log | 320 | Logins, uploads, downloads, exports, record creation |
| **Total** | **≈ 51 900** | Generated and loaded in **~2.5 seconds** |

**Headline results (default seed):**

| Metric | Value |
|--------|-------|
| Completed sales | 10 256 |
| Revenue (excl. VAT) | R 41 570 029 |
| Revenue (incl. VAT) | R 47 805 534 |
| Units sold | 745 711 |
| Cost of goods sold | R 29 621 811 |
| Gross profit | R 11 948 219 (28.7 % margin) |
| Operating expenses | R 9 188 652 |
| **Net profit** | **R 2 759 566 (6.6 % margin)** |
| Low-stock lines | 10 |
| Out-of-stock lines | 6 |

## 3. How realism was engineered

1. **Deterministic randomness.** One seeded `random.Random` instance drives every choice. `--seed 20260101` (the default) always produces the identical database — essential for reproducible analytics, pytest fixtures and portfolio screenshots.
2. **South African seasonality.** Demand multipliers: December **1.28×** (festive season), April 1.06× (Easter), June/July 0.94× (mid-winter). The result is a clearly visible December revenue peak in every chart.
3. **Weekday trading pattern.** Sales weighted Mon–Fri (Friday highest), half-day Saturday, near-zero Sunday — a wholesaler is closed on weekends.
4. **Year-on-year growth.** 2026 volumes are 8 % above 2025, so trend lines and YoY comparisons have real content.
5. **Customer-segment behaviour.** Wholesalers order 1–5 lines and 12–96 units; spaza shops order 1–3 lines and 1–24 units. Credit limit drives order frequency.
6. **Demand-linked inventory.** Reorder level = 7 days of demand, reorder quantity = 21 days, stock on hand = 21–45 days of cover per warehouse. Stock alerts are therefore *true*, not random.
7. **Supplier reliability → late deliveries.** On-time probability is derived from each supplier's `reliability_score`, producing a realistic 55–100 % on-time spread for supplier scorecards.
8. **Correct VAT arithmetic.** `subtotal` (ex-VAT), `vat_amount` = 15 % of subtotal, `total_amount` = subtotal + VAT. The sanity checks assert this for all 11 159 sales.
9. **Reconciling financials.** Sales Revenue is posted ex-VAT per completed sale; received purchase orders become Cost of Goods Sold; monthly operating expenses (salaries, rent, transport, utilities, marketing, equipment) complete the picture. Net margin lands at a believable 6.6 %.
10. **POPIA-aware document library.** 42 documents carry access levels (Public 9, Department 27, Restricted 6), retention dates, version history, tags and an access log — the raw material for knowledge-usage analytics.

## 4. How to run

```bash
cd enterprise-knowledge-business-intelligence

# 1. Load the data (SQLite — no server needed)
python database/seed/seed_all.py

# 2. Verify it
sqlite3 -header -column ekbi.db < database/queries/sanity_checks.sql

# PostgreSQL instead of SQLite
python database/seed/seed_all.py --postgres postgresql://user:pass@localhost/kamal_ekbi
```

The loader is **idempotent** — it drops and recreates all EKBI tables, so re-running never duplicates data.

Expected output ends with a sanity summary and the four demo logins.

## 5. Verification results

All eight checks in `database/queries/sanity_checks.sql` pass:

| Check | Result |
|-------|--------|
| Row counts across 17 tables | 51 882 rows |
| Sales subtotal = Σ line totals | 0 mismatches |
| VAT = 15 % of subtotal | 0 mismatches |
| Total = subtotal + VAT | 0 mismatches |
| Sales without line items | 0 |
| Non-positive financial amounts | 0 |
| Negative stock | 0 |
| Monthly seasonality | December peak confirmed (R 2.11 m in Dec 2025 vs R 1.55 m in Feb 2025) |

## 6. Troubleshooting

| Error | Cause | Fix |
|-------|-------|-----|
| `no such table: departments` | Schema not applied | Run `seed_all.py` — it applies `schema_sqlite.sql` automatically |
| `FOREIGN KEY constraint failed` | Insert order broken | Should not happen; `INSERT_ORDER` enforces parent-before-child |
| Different numbers to this document | Different `--seed` | Use the default seed `20260101` |
| `psycopg2` not found | PostgreSQL mode without the driver | `pip install psycopg2-binary`, or use the default SQLite mode |
| Documents missing from disk | Ran with `--no-files` | Re-run without the flag; files land in `backend/uploads/documents/` |
| `database is locked` | Another process holds the DB | Close other connections; the loader commits in batches |

## 7. Compatibility with other phases

- **Phase 2:** Loads into the exact schema — no column added, renamed or repurposed. Both SQLite and PostgreSQL paths are supported.
- **Phase 4 (backend):** SQLAlchemy models will map 1:1 onto these tables; the demo users and PBKDF2 hashes are ready for Flask-Login. Passwords use the Werkzeug hash format, so `check_password_hash()` works without custom code.
- **Phase 5 (frontend):** Every KPI card and chart has data — revenue, orders, stock alerts, supplier spend, budget variance.
- **Phase 6 (BI/analytics):** `database/queries/sanity_checks.sql` is the starting point for the analytical query library; Power BI can consume the same tables and views.
- **Phase 7 (knowledge portal):** 42 documents, 57 versions and 520 access-log events are ready for upload/search/versioning/audit demos.
- **Phase 8 (DSS):** 10 low-stock and 6 out-of-stock lines, a 55–100 % supplier on-time spread and budget variances give the rule engine real findings.

## 8. Phase 3 exit criteria

- [x] `database/seed/` generators + `seed_all.py` complete and runnable
- [x] ~10 000 sales transactions (11 159 generated; 10 256 completed)
- [x] Data dictionary / reference data documented
- [x] Sanity queries return sensible KPIs (all arithmetic checks pass)
- [x] SQLite load tested end-to-end (~2.5 s)
- [x] PostgreSQL path implemented (same code, `--postgres` flag)
- [ ] You review the numbers and confirm → unlocks Phase 4 (Flask backend, auth, RBAC, JSON API)

---

*Phase 4 preview: Flask application factory, SQLAlchemy models mirroring these 20 tables, session-based login with PBKDF2 verification, role-based access decorators, `/api/kpis` and friends, plus `requirements.txt` and `.env.example`.*
