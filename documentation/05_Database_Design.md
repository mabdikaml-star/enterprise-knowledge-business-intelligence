# Phase 2 — Database Design
## EKBI for Kamal Wholesale Ltd

**Phase purpose:** Design the relational database that becomes the single source of truth for all 8 modules.  
**Why it matters:** Every dashboard, report, DSS recommendation and Power BI model in later phases reads from this database. A well-designed schema means correct numbers; a poor one means months of debugging. This is the most important technical phase in the project.

---

## 1. What we built in Phase 2

| Deliverable | File | Purpose |
|-------------|------|---------|
| PostgreSQL schema | `database/schema/schema.sql` | Primary database — 20 tables, 5 BI views, 8 triggers, 17 indexes |
| SQLite schema | `database/schema/schema_sqlite.sql` | Identical structure for local/fallback use (same table & column names) |
| ER diagram (Mermaid) | `database/schema/erd.mmd` | Renders on GitHub + mermaid.live — paste into your portfolio |
| ER diagram (SVG/PNG) | `database/schema/erd.svg` · `screenshots/phase2_erd.png` | Same diagram as an image — for the README, slides or a quick look |
| Data dictionary | `database/schema/data_dictionary.md` | Every table & column explained (interview-ready) |
| This document | `documentation/05_Database_Design.md` | Design rationale, relationships, how to run & test |

**Schema at a glance:** 20 tables grouped into 6 domains — Organisation (departments, users) · Trading partners (customers, suppliers) · Products (product_categories, products) · Sales & Purchasing (sales_transactions, sales_items, purchase_orders, purchase_items) · Inventory & Finance (inventory, financial_transactions, budgets) · Knowledge & Governance (documents, document_categories, document_tags, document_tag_map, document_versions, document_access_log, audit_log).

## 2. Design principles (and why)

1. **One sale, recorded once.** A sale is a header (`sales_transactions`) + lines (`sales_items`). The dashboard, inventory, financials and DSS all read the same rows — no spreadsheet reconciliation. This is information quality + lifecycle management in action.
2. **Header–lines pattern** for sales and purchase orders (real-world invoices work this way; totals live on the header, detail on the lines).
3. **Third Normal Form:** Product prices live only in `products`; supplier details only in `suppliers`. Change a price once, every report updates.
4. **Money as DECIMAL, never FLOAT** — `DECIMAL(12,2)` in ZAR avoids floating-point rounding errors (e.g. R 0,10 + R 0,20 ≠ R 0,30 in FLOAT).
5. **Business codes as UNIQUE keys** alongside surrogate PKs: `sku`, `sale_number` (SAL-2024-0001), `po_number`, `document_number`, `employee_number`, `email`. Prevents duplicates even if IDs differ.
6. **CHECK constraints** make impossible data uninsertable: negative quantities, discount >100%, month 13, negative stock — all rejected by the database, not just the web form.
7. **CASCADE sparingly:** Deleting a sale deletes its items; deleting a document deletes its versions/tags/logs. Users, departments, customers and suppliers are *never* cascade-deleted — business history must survive.
8. **Soft deletes** via `is_active` for users/customers/suppliers/products — disable without destroying history (audit + POPIA).
9. **Many-to-many resolved properly:** Documents ↔ Tags via `document_tag_map` with composite PK.
10. **Audit everything:** `audit_log` (system actions) + `document_access_log` (document usage) — governance, POPIA accountability, and future “most-used documents” analytics.

## 3. Relationships (narrative ERD)

```
departments 1──∞ users 1──∞ sales_transactions ∞──1 customers
suppliers 1──∞ products 1──∞ sales_items ∞──1 sales_transactions
suppliers 1──∞ purchase_orders 1──∞ purchase_items ∞──1 products
products 1──∞ inventory (per warehouse)
sales_transactions 1──∞ financial_transactions (revenue)
purchase_orders 1──∞ financial_transactions (costs)
documents 1──∞ document_versions / document_access_log
documents ∞──∞ document_tags (via document_tag_map)
users 1──∞ audit_log / document_access_log
```

Full visual ERD: `database/schema/erd.mmd` (Mermaid — renders directly on GitHub).

## 4. BI views (built into the schema)

Five read-only views pre-compute the aggregations dashboards need, so Phase 5/6 code stays simple and Power BI can consume them directly:

- `v_monthly_performance` — revenue by month → Executive Dashboard trend
- `v_sales_by_product` — units & revenue per product → best/worst sellers
- `v_inventory_status` — stock with `In Stock / Low Stock / Out of Stock` flag → alerts
- `v_supplier_spend` — spend & order count per supplier → supplier scorecard
- `v_financial_summary` — income/expense by category → Financial Intelligence

## 5. How to run & test Phase 2

### Option A — SQLite (works everywhere, no server needed) ✅ tested in this phase
```bash
cd enterprise-knowledge-business-intelligence
sqlite3 ekbi.db < database/schema/schema_sqlite.sql
sqlite3 ekbi.db ".tables"          # expect 20 tables + 5 views
sqlite3 ekbi.db ".schema users"    # inspect any table
```

### Option B — PostgreSQL (primary, for your machine / Phase 10 deployment)
```bash
createdb kamal_ekbi
psql -d kamal_ekbi -f database/schema/schema.sql
psql -d kamal_ekbi -c "\dt"        # expect 20 tables
psql -d kamal_ekbi -c "\dv"        # expect 5 views
```
> **Validation note:** this project was built in an environment without a running PostgreSQL server. The schema was therefore validated with the real PostgreSQL parser (`libpg_query` via `pglast`): all 72 statements parse cleanly. Run the commands above on your machine to confirm against a live server — if anything fails, the error text names the exact statement to fix.

### Sanity test (both options — proves constraints work)
```sql
-- Should FAIL (CHECK constraint): negative price
INSERT INTO products (sku, product_name, category_id, unit_price, cost_price)
VALUES ('TEST-001','Test', 1, -10, 5);
-- Should FAIL (FK constraint): non-existent category
INSERT INTO products (sku, product_name, category_id, unit_price, cost_price)
VALUES ('TEST-002','Test', 9999, 10, 5);
-- Should SUCCEED after inserting a category first
INSERT INTO product_categories (category_name) VALUES ('Test Category');
```

## 6. Troubleshooting (beginner-friendly)

| Error | Cause | Fix |
|-------|-------|-----|
| `relation "users" already exists` | Schema run twice without dropping | Re-run the full file (it drops first) or `DROP TABLE ... CASCADE` manually |
| `violates foreign key constraint` | Inserting a child before its parent (e.g. product before category) | Insert parents first: departments → users → categories → products → sales… |
| `permission denied` | Wrong DB user / not owner | Use the user who ran `createdb`, or `psql -U postgres` |
| SQLite: `no such table: users` | Ran queries before schema | Run `schema_sqlite.sql` first; check you're in the right folder |
| `syntax error` in PostgreSQL | Running the SQLite file on PostgreSQL (or vice versa) | Use `schema.sql` for PostgreSQL, `schema_sqlite.sql` for SQLite — never mix |

## 7. Compatibility with previous & next phases

- **Phase 1:** Implements every entity promised in `01_Requirements_Analysis.md` (employees→`users`, documents→`documents`+versions/tags/logs, etc.). No scope change.
- **Phase 3 (next):** Seed scripts will insert into *exactly* these tables/columns — no redesign needed.
- **Phase 4:** SQLAlchemy models will mirror these tables 1:1, so the same code runs on PostgreSQL or SQLite via `DATABASE_URL`.

## 8. Phase 2 exit criteria

- [x] 20-table schema designed with PKs, FKs, UKs, CHECKs, indexes
- [x] PostgreSQL + SQLite versions (identical names/columns)
- [x] ERD (Mermaid) + data dictionary + this document
- [x] SQLite schema tested: creates cleanly (20 tables + 5 views), constraints verified
- [x] PostgreSQL schema validated with the real PostgreSQL parser (libpg_query, 72 statements)
- [x] Cross-checked: both schemas have identical table names, column names and column order
- [ ] You review the ERD (`erd.mmd` on GitHub / mermaid.live) and confirm → unlocks Phase 3 seed data

---

*Phase 3 preview: realistic South African seed data — 6 departments, 12 users (one per role), 40+ customers, 15 suppliers, 60+ products, ~10 000 sales rows with festive-season seasonality, purchase orders, inventory, financials and documents — generated by `database/seed/seed_all.py`.*
