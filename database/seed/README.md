# EKBI — Phase 3 Sample Data (Kamal Wholesale Ltd)

This folder contains the deterministic seed-data generator for the Enterprise
Knowledge & Business Intelligence System. It produces a realistic South African
wholesale dataset that every later phase (Flask API, dashboards, analytics,
Power BI, DSS, reports) reads from.

## Files

| File | Purpose |
|------|---------|
| `seed_all.py` | Entry point: builds the schema, generates all rows, loads them, prints a sanity summary |
| `reference_data.py` | Static SA reference data: departments, staff, customers, suppliers, product catalogue, document library |
| `generators.py` | Deterministic row builders (sales, inventory, purchases, finance, budgets, documents) |
| `README.md` | This file |

## Run it

```bash
# From the project root

# SQLite (default — no server required)
python database/seed/seed_all.py

# Custom database file
python database/seed/seed_all.py --db path/to/ekbi.db

# PostgreSQL (requires: pip install psycopg2-binary)
python database/seed/seed_all.py --postgres postgresql://user:pass@localhost/kamal_ekbi

# Different data (same seed = identical dataset every time)
python database/seed/seed_all.py --seed 42

# Skip writing the document files to backend/uploads/
python database/seed/seed_all.py --no-files
```

The script is **idempotent**: it drops and recreates every EKBI table first, so
you can run it as often as you like.

## What you get

| Area | Rows | Notes |
|------|-----:|-------|
| Departments | 7 | Executive, Sales, Warehouse, Procurement, Finance, HR, IT |
| Users | 12 | One account per role type, passwords hashed with PBKDF2 |
| Customers | 48 | Spazas, retailers, wholesalers, hospitality across 9 provinces |
| Suppliers | 15 | Category specialists with lead times and reliability scores |
| Product categories | 10 | Beverages, snacks, grocery, household, cleaning, personal care, baby, pet, stationery, health |
| Products | 82 | Realistic SA price points in ZAR, cost price and shelf life |
| Sales transactions | ~11 160 | Jan 2025 – Nov 2026, festive-season peak in December |
| Sales items | ~25 800 | 1–5 lines per sale, volume discounts on big orders |
| Purchase orders | ~450 | 1–2 per supplier per month; 82 % received |
| Purchase items | ~1 890 | Sized from actual product demand |
| Inventory | 187 | One row per product per warehouse; 10 low-stock + 6 out-of-stock lines |
| Financial transactions | ~10 880 | Sales revenue, COGS, salaries, rent, transport, utilities, marketing |
| Budgets | 253 | Monthly departmental budgets for budget-vs-actual reporting |
| Documents | 42 | Policies, procedures, reports, contracts, training, minutes, templates |
| Document versions | ~57 | 1–3 versions per document |
| Tag links | 90 | Many-to-many via `document_tag_map` |
| Access log | 520 | Who viewed/downloaded which document, and when |
| Audit log | 320 | Login, upload, download, export and record events |

**Total: ~51 900 rows, generated and loaded in under 3 seconds.**

## How the data is made realistic

1. **Deterministic.** A single seeded `random.Random` drives every choice, so
   the same seed always produces byte-identical data. Analytics, tests and
   screenshots stay reproducible.
2. **Seasonality.** Monthly demand multipliers peak in December (1.28×) with an
   Easter bump in April and a mid-winter dip in June/July — typical for a SA
   wholesaler.
3. **Weekday trading.** Sales are weighted toward Monday–Friday, with a
   half-day Saturday and almost nothing on Sunday.
4. **Year-on-year growth.** 2026 volumes are 8 % above 2025, so trend and
   year-on-year comparisons have something to say.
5. **Customer size matters.** Wholesalers order more lines and larger
   quantities than spaza shops; bigger credit limits mean more frequent orders.
6. **Inventory follows demand.** Stock on hand, reorder levels and reorder
   quantities are derived from the units actually sold, so stock alerts are
   consistent with trading activity.
7. **Supplier reliability drives late deliveries.** A supplier's
   `reliability_score` drives its on-time delivery probability, so the supplier
   scorecard has a realistic spread (roughly 55–100 % on time).
8. **VAT is calculated correctly.** Every sale has `subtotal` (ex-VAT),
   `vat_amount` (15 %) and `total_amount`, and each is stored separately.
9. **Financial statements reconcile.** Revenue is posted ex-VAT as Sales
   Revenue, received purchase orders become Cost of Goods Sold, and monthly
   operating expenses (salaries, rent, transport, utilities, marketing) give a
   realistic profit story: ~29 % gross margin, ~7 % net margin.
10. **Document library is POPIA-aware.** Access levels (Public / Department /
    Restricted), retention dates, version history and access logs are all
    populated so the knowledge portal has real governance data to show.

## Demo logins

Passwords are stored as PBKDF2 hashes (Werkzeug-compatible format), never in
plain text.

| Role | Email | Password |
|------|-------|----------|
| Administrator | aisha.kamal@kamal.co.za | `KamalAdmin@2026` |
| Management | thabo.mokoena@kamal.co.za | `KamalManage@2026` |
| Analyst | lerato.molefe@kamal.co.za | `KamalAnalyst@2026` |
| Department Employee | naledi.khumalo@kamal.co.za | `KamalStaff@2026` |

> These are demo credentials for a fictional company. Change them before any
> real deployment.

## Verify the data

```bash
sqlite3 -header -column ekbi.db < database/queries/sanity_checks.sql
```

The checks cover row counts, headline KPIs, arithmetic integrity (subtotal =
sum of lines, VAT = 15 %, total = subtotal + VAT), monthly seasonality, top
products, stock alerts, supplier on-time performance, document usage and
budget-versus-actual variances.

## Troubleshooting

| Problem | Cause | Fix |
|---------|-------|-----|
| `no such table: departments` | Schema not applied | The script applies it automatically; check you are running `database/seed/seed_all.py` from the project root |
| `FOREIGN KEY constraint failed` | Rows inserted out of dependency order | Should not happen — report it as a bug; `INSERT_ORDER` controls the sequence |
| `password_hash` looks wrong | You printed it | It's a PBKDF2 hash, not the password — verify with Werkzeug's `check_password_hash` |
| Documents don't download | Files not written | Re-run without `--no-files`; files land in `backend/uploads/documents/` (git-ignored) |
| Numbers differ from the docs | Different `--seed` | Use the default seed `20260101` |
