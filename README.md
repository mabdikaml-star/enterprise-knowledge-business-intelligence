# Enterprise Knowledge & Business Intelligence System (EKBI)
## 🌐 Live demo

EKBI runs on Render and starts automatically — no download or setup needed.

**URL:** https://ekbi.onrender.com

Sign in with a demo account (fictional company, seeded sample data):

| Role | Email | Password |
|---|---|---|
| Administrator | `aisha.kamal@kamal.co.za` | `KamalAdmin@2026` |
| Management | `thabo.mokoena@kamal.co.za` | `KamalManage@2026` |
| Analyst | `lerato.molefe@kamal.co.za` | `KamalAnalyst@2026` |
| Sales | `naledi.khumalo@kamal.co.za` | `KamalStaff@2026` |
| Warehouse | `pieter.botha@kamal.co.za` | `KamalStaff@2026` |

> Demo credentials for a fictional company. Do not reuse these passwords anywhere.
### Kamal Wholesale Ltd — South Africa

> A professional portfolio project demonstrating how **Information & Knowledge Management (IKM)**, **Business Intelligence (BI)**, relational database design, data analytics and decision-support systems work together to improve organisational performance.

**Developer:** Final-year Information and Knowledge Management graduate, University of Johannesburg (UJ)  
**Company (fictional):** Kamal Wholesale Ltd — wholesale & distribution, Johannesburg, Gauteng  
**Status:** 🟢 All 10 phases complete — 188 tests passing, ready for review  
**Currency / Locale:** South African Rand (ZAR, `R`), English (South Africa), dates `DD/MM/YYYY`

---

## 1. What this system does

EKBI is a single, integrated enterprise platform with 8 interconnected modules:

| # | Module | Purpose in one line |
|---|--------|---------------------|
| A | Executive Dashboard | Company-wide KPIs: revenue, expenditure, profit, orders, inventory value |
| B | Sales Intelligence | Sales by product / category / department, trends, best & worst sellers |
| C | Inventory Intelligence | Stock levels, low/out-of-stock alerts, turnover, fast/slow movers |
| D | Supplier Intelligence | Supplier performance, reliability, delivery & cost analysis |
| E | Financial Intelligence | Revenue, profitability, operational costs, financial trends |
| F | Knowledge Management Portal | Document repository with metadata, tagging, search, versioning & access control |
| G | Decision Support System | Rule-based insights & evidence-based recommendations in plain language |
| H | Reports Centre | Downloadable CSV / PDF / Excel reports with charts, tables & summaries |

The system connects these modules through **one shared relational database**, so a sale recorded once automatically updates the dashboard, inventory, financials and recommendations. That integration is the core IKM + BI story of this project.

## 2. Why it matters (the business problem)

Kamal Wholesale Ltd (fictional) currently — in our scenario — stores sales in spreadsheets, supplier records in email, policies in shared folders with no metadata, and makes stocking decisions on gut feel. The result: stock-outs of fast movers, cash tied up in slow movers, no reliable supplier scorecard, and managers who cannot answer “are we actually making money this month?” in one view.

EKBI solves this by applying IKM principles (lifecycle management, metadata, retrieval, quality, governance) *through* BI tooling (KPIs, dashboards, analytics, decision support). See `documentation/03_IKM_and_BI_Framework.md` for the full mapping.

## 3. Technology stack (decided in Phase 1)

| Layer | Choice | Why (beginner-friendly + professional) |
|-------|--------|----------------------------------------|
| Frontend | HTML5, CSS3, Vanilla JavaScript, **Chart.js**, Jinja2 templates | Shows fundamentals, no build step, works offline, easy to demo |
| Backend | **Python 3.11+, Flask 3.x**, Flask-Login, Flask-WTF, SQLAlchemy 2.x | Simpler than FastAPI for session auth + server-rendered UI; still industry-standard |
| Database | **PostgreSQL 15+** (primary), SQLite fallback via SQLAlchemy URL | Strong relational integrity, window functions for analytics; SQLite lets you run it anywhere |
| Analytics | Pandas, NumPy, Matplotlib, Plotly | Offline analysis scripts in `analytics/` that feed insights back into the app |
| BI | **Power BI Desktop** — Power Query + DAX measures documented in `powerbi/` | CSV exports from EKBI become the Power BI data model; screenshots in `screenshots/` |
| Reports | ReportLab (PDF), openpyxl (Excel), csv module | No external service needed |
| Security | Werkzeug password hashing, RBAC, CSRF, input validation, audit log | POPIA-aware design (see Non-Functional Requirements) |
| Version control | Git + GitHub, conventional commits, feature branches | Portfolio-ready history |

Full rationale: `documentation/02_System_Planning.md`

## 4. Project structure

```
enterprise-knowledge-business-intelligence/
├── frontend/
│   ├── static/css/          # stylesheets (dark navy / white / blue theme)
│   ├── static/js/           # dashboard & chart scripts
│   ├── static/images/       # logo, icons
│   └── templates/           # Jinja2 HTML templates
├── backend/
│   ├── app/                 # Flask app factory & config
│   ├── routes/              # blueprints: dashboard, sales, inventory, etc.
│   ├── models/              # SQLAlchemy models (Phase 2/4)
│   ├── services/            # business logic: KPI, DSS, reports
│   └── utils/               # auth, decorators, formatters (ZAR, dates)
├── database/
│   ├── schema/              # PostgreSQL schema, SQLite schema, ERD (Mermaid + SVG), data dictionary
│   ├── seed/                # Phase 3: SA sample-data generators + seed_all.py
│   └── queries/             # sanity checks (Phase 3) + analytical SQL (Phase 6)
├── analytics/
│   ├── notebooks/           # Jupyter analysis (Phase 6)
│   ├── scripts/             # Pandas/Plotly scripts (Phase 6)
│   └── outputs/             # generated charts/tables
├── powerbi/
│   ├── datasets/            # exported CSVs for Power BI
│   ├── measures/            # DAX measures documentation
│   └── images/              # Power BI screenshots
├── documentation/           # all Phase 1–10 docs (start here)
├── screenshots/             # system screenshots for README/GitHub
├── tests/                   # pytest tests (Phase 9)
├── requirements.txt         # Python dependencies (Phase 4)
├── .gitignore
└── README.md                # this file
```

## 5. User roles

**Administrator** (full access, user & document management) · **Management** (all dashboards, reports, DSS) · **Analyst** (dashboards, reports, analytics, read-only documents) · **Department Employee** (own-department data + document upload/search). Full permission matrix: `documentation/01_Requirements_Analysis.md`

## 6. How to run it

> **All 10 phases are runnable today** — database, sample data, secured API, dashboards, analytics, knowledge portal, DSS and reports.

```bash
# 1. Clone & enter project
git clone <your-repo-url> && cd enterprise-knowledge-business-intelligence

# 2. Create virtual environment & install dependencies
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 3. Create tables & load sample data
python database/seed/seed_all.py
#    -> ekbi.db, ~52 000 rows in ~2.5 s, prints a sanity summary

# 4. Verify the data
sqlite3 -header -column ekbi.db < database/queries/sanity_checks.sql

# 5. Run the app
python backend/run.py        # http://127.0.0.1:5000

# 6. Run the test suite (188 tests)
pytest

# 7. Optional: regenerate the analytics pack and Power BI datasets
python analytics/scripts/run_analytics.py

# 8. Optional: capture screenshots for the README
python scripts/capture_screenshots.py

# 9. Optional: build a single-file dashboard with no server at all
python scripts/build_static_dashboard.py    # -> ekbi-dashboard.html
```

### Demo logins (seeded, hashed with PBKDF2)

| Role | Email | Password |
|------|-------|----------|
| Administrator | aisha.kamal@kamal.co.za | `KamalAdmin@2026` |
| Management | thabo.mokoena@kamal.co.za | `KamalManage@2026` |
| Analyst | lerato.molefe@kamal.co.za | `KamalAnalyst@2026` |
| Department Employee | naledi.khumalo@kamal.co.za | `KamalStaff@2026` |

## 7. Documentation index

| Doc | What it covers |
|-----|----------------|
| `documentation/01_Requirements_Analysis.md` | Business problem, objectives, functional & non-functional requirements, roles, scope, assumptions, risks |
| `documentation/02_System_Planning.md` | Architecture, data flow, API outline, tech decisions, security & POPIA plan |
| `documentation/03_IKM_and_BI_Framework.md` | How IKM principles map to every module (for interviews & viva) |
| `documentation/04_Development_Roadmap.md` | The 10 phases, deliverables & exit criteria per phase |
| `documentation/05_Database_Design.md` | Phase 2: schema rationale, relationships, run/test instructions, troubleshooting |
| `documentation/06_Sample_Data.md` | Phase 3: dataset volumes, realism design, verification results, exit criteria |
| `documentation/07_Backend_API.md` | Phase 4: architecture, auth & RBAC, full API reference, security measures, testing |
| `documentation/08_Frontend_Dashboard.md` | Phase 5: design system, app shell, module pages, charts, responsive & accessibility notes |
| `documentation/09_BI_Analytics.md` | Phase 6: SQL analytics library, Pandas pack, Power BI model, reconciliation |
| `documentation/10_Knowledge_Portal.md` | Phase 7: document-level access control, search, versioning, governance |
| `documentation/11_DSS_Reports.md` | Phase 8: rule-based decision support and CSV/Excel/PDF reporting |
| `documentation/12_Testing_Security_POPIA.md` | Phase 9: 188 tests, 88% coverage, OWASP review, POPIA mapping |
| `documentation/13_Deployment_Guide.md` | Phase 10: local run, PostgreSQL, gunicorn + nginx, hardening, troubleshooting |

## 8. Database design (Phase 2 — done)

The database is the single source of truth for all 8 modules: **20 tables** in 6 domains (Organisation · Trading partners · Products · Sales & Purchasing · Inventory & Finance · Knowledge & Governance), plus **5 BI views**, **8 update triggers** and **17 indexes**.

| File | What it is |
|------|------------|
| `database/schema/schema.sql` | PostgreSQL 15+ schema (primary) — tables, constraints, indexes, triggers, views |
| `database/schema/schema_sqlite.sql` | SQLite schema with identical table/column names (fallback for local runs) |
| `database/schema/erd.mmd` | Mermaid ER diagram — renders directly on GitHub |
| `database/schema/erd.svg` | Same ERD as a vector image (quick visual preview) |
| `screenshots/phase2_erd.png` | High-resolution ERD image for the README / portfolio |
| `database/schema/data_dictionary.md` | Every table and column explained (interview-ready) |
| `documentation/05_Database_Design.md` | Design rationale, relationships, run & test instructions, troubleshooting |

Quick start (SQLite — no server needed):

```bash
sqlite3 ekbi.db < database/schema/schema_sqlite.sql
sqlite3 ekbi.db ".tables"        # 20 tables + 5 views
```

## 9. Sample data (Phase 3 — done)

`python database/seed/seed_all.py` generates a deterministic South African wholesale dataset and loads it into a fresh database in about 2.5 seconds:

| Area | Rows |
|------|-----:|
| Departments / users | 7 / 12 |
| Customers / suppliers | 48 / 15 |
| Categories / products | 10 / 82 |
| Sales transactions / line items | 11 159 / 25 832 |
| Purchase orders / items | 454 / 1 891 |
| Inventory lines | 187 |
| Financial transactions / budgets | 10 880 / 253 |
| Documents / versions / access log | 42 / 57 / 520 |
| **Total** | **≈ 51 900** |

Realism features: festive-season demand peak (December 1.28×), weekday trading pattern, 8 % year-on-year growth, customer-segment ordering behaviour, demand-linked stock levels, supplier-reliability-driven late deliveries, correct 15 % VAT arithmetic, and a reconciling profit-and-loss (28.7 % gross, 6.6 % net margin).

Files: `database/seed/seed_all.py` · `reference_data.py` · `generators.py` · `database/queries/sanity_checks.sql`

![Phase 3 sample-data profile](screenshots/phase3_data_profile.png)

## 10. Backend & API (Phase 4 — done)

A Flask application with session authentication, role-based access control and 18 JSON endpoints across all eight modules.

```
backend/
├── app/          # create_app(), config, extensions (SQLAlchemy, LoginManager, CSRF)
├── models/       # 20 SQLAlchemy models mirroring the Phase 2 schema
├── routes/       # auth (login/logout) · api (JSON) · pages (dashboard)
├── services/     # kpis, sales, inventory, suppliers, finance — all SQL lives here
└── utils/        # RBAC decorators, ZAR/DD-MM-YYYY formatting, JSON envelope
```

| Endpoint | Purpose |
|----------|---------|
| `GET /api/health` | Liveness + row counts (public) |
| `GET /api/me` | Current user and effective permissions |
| `GET /api/kpis` | Revenue, profit, orders, inventory value, MoM/YoY trends, alerts |
| `GET /api/sales/monthly` · `/by-category` · `/top-products` · `/by-customer` | Sales Intelligence |
| `GET /api/inventory/summary` · `/alerts` · `/stock` | Inventory Intelligence |
| `GET /api/suppliers/performance` · `/spend-by-category` | Supplier Intelligence |
| `GET /api/finance/summary` · `/monthly` · `/budget-vs-actual` | Financial Intelligence |
| `GET /api/admin/users` | User management (Administrator only) |
| `GET /api/audit/recent` | Audit trail (Administrator full, Management summary) |

Responses use a consistent envelope (`{"success": true, "data": {...}}`), unauthenticated calls return **401**, and forbidden calls return **403**. All 41 tests pass.

## 11. Frontend & dashboard (Phase 5 — done)

A professional enterprise interface built with vanilla HTML5/CSS3/JavaScript and Chart.js — no build step, no framework, no CDN dependency.

- **App shell** — dark navy collapsible sidebar (icon rail on desktop, off-canvas drawer on mobile), white topbar with live-data indicator and user menu
- **Design system** — navy `#0f172a` / enterprise blue `#2563eb` / white cards, 12 px radii, consistent green-amber-red status language
- **Module pages** — Executive Dashboard, Sales, Inventory, Suppliers and Financial Intelligence, each with KPI cards, charts and tables
- **Charts** — 11 Chart.js visualisations (line, bar, horizontal bar, doughnut and combined bar+line)
- **Formatting** — ZAR (`R 1 234,56`) and South African dates (`DD/MM/YYYY`) throughout
- **Responsive** — four breakpoints down to 390 px; tables scroll inside their cards

| Page | Highlights |
|------|-----------|
| `/dashboard` | Revenue, profit, orders, inventory value, 8 KPI cards, income-vs-expenses chart, category doughnut, orders trend, stock alerts |
| `/sales` | Best sellers, under-performers, top customers, revenue trend, category mix, order status |
| `/inventory` | Stock by warehouse, status split, alert table, filterable stock listing |
| `/suppliers` | Delivery performance with on-time meters and score gaps, spend by category |
| `/financial` | Income vs expenditure vs profit, expenses by category, budget vs actual |

Screenshots: `screenshots/phase5_*.png` (generate with `python scripts/capture_screenshots.py`).

## 11b. BI & analytics (Phase 6 — done)

The same data is analysed three ways, and every consumer must agree on the numbers.

**SQL analytics library** — `database/queries/` contains five query sets (sales, inventory & suppliers, finance & budgets, knowledge & governance, data quality). Every file runs unmodified on SQLite and PostgreSQL.

**Pandas analytics pack** — `python analytics/scripts/run_analytics.py` regenerates 8 analysis CSVs, 4 charts and 8 Power BI datasets, and prints a reconciliation block:

```
Revenue (ex-VAT)   R 41,570,029.34
Completed orders   10,256
Expected           R 41,570,029.34 / 10,256  (Phase 3 seed)
```

**Analytics notebook** — `analytics/notebooks/ekbi_analysis.ipynb`, executed with outputs, covering KPIs, seasonality, category margins, Pareto/ABC and automated data-quality checks.

**Power BI** — the model is fully specified so it can be rebuilt exactly: `powerbi/power_query_steps.md` (M code, relationships, refresh strategy) and `powerbi/measures/dax_measures.md` (~30 DAX measures plus a validation page).

| Artefact | Location |
|----------|----------|
| SQL library + conventions | `database/queries/` |
| Pandas script | `analytics/scripts/run_analytics.py` |
| Analysis outputs & charts | `analytics/outputs/` |
| Executed notebook | `analytics/notebooks/ekbi_analysis.ipynb` |
| Power BI datasets | `powerbi/datasets/` |
| Power Query + DAX specs | `powerbi/power_query_steps.md`, `powerbi/measures/dax_measures.md` |

## 11c. Knowledge portal (Phase 7 — done)

A governed document repository with document-level access control, search across metadata *and* attachment text, versioning, and a full access trail.

- **Access levels** — Public (any signed-in user) · Department (department members, plus Management) · Restricted (owner or Administrator only)
- **Deliberate 404** — a denied document returns "not found", not "forbidden", so the API cannot be used to confirm that a document exists
- **Versioning** — uploading against an existing document creates v2, v3… with change notes; earlier versions stay on record
- **Upload safety** — extension allow-list, 5 MB limit, UUID storage names, department validated against the signed-in user
- **Search** — title, description, number and tags in SQL, plus full-text search of plain-text attachments

## 11d. Decision support & reports (Phase 8 — done)

- **DSS** — 10 transparent rules (stock-out risk, reorder point, overstock, supplier reliability gap, margin pressure, budget overspend, revenue decline, revenue concentration, retention review, data quality). Every recommendation carries its evidence, a recommended action and a link to the module where the numbers can be checked.
- **Reports Centre** — 7 reports, each defined once and exported to **CSV, Excel and PDF**. Exports are role-scoped (Department Employees get their own department) and every download is written to the audit trail.

## 11e. Testing, security & compliance (Phase 9 — done)

**188 automated tests, 88% backend line coverage.** The suite proves the permission matrix rather than describing it: Department Employees cannot read another department's data, denied documents return 404, and three independent consumers (API, Pandas, Power BI) return the same revenue figure.

- **Security headers** — CSP, `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, clickjacking protection outside development
- **CSRF** — token-less state-changing requests are rejected
- **Injection** — all SQL uses bound parameters; injection payloads return zero rows
- **Uploads** — path traversal, oversized payloads and missing files are all tested
- **OWASP Top 10** — each risk mapped to a control and a test
- **POPIA** — all eight conditions for lawful processing mapped to implementation and evidence

## 11f. Continuous integration

Every push to `main` runs the full suite on Python 3.11 and 3.12 via GitHub Actions
(`.github/workflows/tests.yml`): install → seed the database → 188 tests.

## 12. Development phases

Phase 1 (planning) → 2 Database design → 3 Sample data → 4 Backend & API → 5 Frontend & dashboard → 6 BI & analytics → 7 Knowledge portal → 8 Decision support & reports → 9 Testing, security & POPIA → **10 Documentation, deployment & handover — all complete.** See `documentation/04_Development_Roadmap.md` for the checklists.

## 13. Academic note

This project demonstrates: information systems design, relational database design & SQL, data analytics (Pandas/NumPy/Plotly), BI dashboarding (Power BI, DAX, Power Query), knowledge organisation & metadata, information retrieval, data governance, and translating information into actionable recommendations — the exact skill set for BI Analyst, Data Analyst, Information Analyst, Knowledge Management Officer, Business Analyst and Information Systems Analyst roles.

---

*Kamal Wholesale Ltd is a fictional company created for educational/portfolio purposes. All data is synthetic.*
