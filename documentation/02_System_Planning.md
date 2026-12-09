# Phase 1 — System Planning & Architecture
## EKBI for Kamal Wholesale Ltd

**Phase purpose:** Decide *how* the system is built — architecture, technology, data flow, security — so Phases 2–8 are consistent and maintainable.  
**Why it matters:** Good architecture is what separates a “student website” from an “enterprise system” in an interview. This document is your architecture story.

---

## 1. Architecture style: Modular monolith (deliberate choice)

EKBI will be a **modular monolith**: one Flask application, organised into clear modules (routes / services / models), backed by one relational database, with analytics and Power BI as *separate but connected* layers.

**Why not microservices?** They add deployment complexity with zero portfolio benefit at this scale. A modular monolith is what most SMEs actually run, is easier to debug as a beginner, and still demonstrates separation of concerns.

```
┌─────────────────────────────────────────────────────────────┐
│  PRESENTATION (Flask + Jinja2 + Chart.js)                   │
│  Executive Dashboard · Sales · Inventory · Supplier ·       │
│  Financial · Knowledge Portal · DSS · Reports Centre        │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP / JSON (internal API)
┌──────────────────────────▼──────────────────────────────────┐
│  APPLICATION (Flask blueprints + services)                  │
│  Auth & RBAC · KPI service · DSS rule engine ·              │
│  Report generator (PDF/CSV/Excel) · Document service        │
└──────────────────────────┬──────────────────────────────────┘
                           │ SQLAlchemy ORM (parameterised queries)
┌──────────────────────────▼──────────────────────────────────┐
│  DATA (PostgreSQL 15+ / SQLite fallback)                    │
│  Users · Departments · Customers · Products · Suppliers ·   │
│  Sales · Purchases · Inventory · Financials · Documents     │
└─────────────────────────────────────────────────────────────┘
         ▲                                    ▲
         │ CSV exports                        │ CSV / DB views
┌────────┴────────┐                  ┌────────┴────────┐
│  ANALYTICS      │                  │  POWER BI       │
│  Pandas/NumPy/  │                  │  Power Query +  │
│  Plotly scripts │                  │  DAX measures   │
└─────────────────┘                  └─────────────────┘
```

**Data flow (one sale, end to end):** Sale recorded → stored once in `sales_transactions` → Executive Dashboard KPI, Sales Intelligence, Inventory (stock decremented), Financial Intelligence (revenue/profit) and DSS rules all read the *same* row. No duplication, no spreadsheet reconciliation. That single-source-of-truth flow *is* information lifecycle management in practice.

## 2. Technology decisions (with rationale)

| Decision | Choice | Alternatives considered | Why this wins for you |
|----------|--------|------------------------|----------------------|
| Language | Python 3.11+ | — | Required by brief; also the #1 language for BI/data roles |
| Web framework | **Flask 3.x** | FastAPI | Flask = simpler auth/session handling + server-rendered templates; FastAPI is great for APIs but heavier for a beginner UI project. We will still expose JSON endpoints for charts, so you learn both patterns. |
| Templating | Jinja2 (Flask built-in) | React SPA | No build step, works offline, shows HTML/CSS/JS fundamentals employers still test for |
| Charts | **Chart.js 4.x** | Plotly.js, custom canvas | Lightweight, declarative, easy to feed from JSON endpoints |
| ORM | **SQLAlchemy 2.x** | Raw SQL only | Safe parameterised queries (no SQL injection), portable PostgreSQL↔SQLite, clear models for interviews |
| Database | **PostgreSQL 15+** primary | MySQL | Window functions & CTEs for analytics, strong constraints, industry BI standard. SQLite fallback keeps you unblocked. |
| Auth | Flask-Login + Werkzeug hashing | JWT/OAuth | Session auth fits server-rendered app; hashing + RBAC decorators are interview essentials |
| Validation | Flask-WTF + WTForms | Manual checks | CSRF tokens + server-side validation in one step |
| PDF reports | ReportLab | WeasyPrint | Pure-Python, reliable tables/charts, no system dependencies |
| Excel reports | openpyxl | pandas.ExcelWriter only | Formatted workbooks with styles |
| Analytics | Pandas, NumPy, Matplotlib, Plotly | — | Required by brief; scripts run offline, outputs feed DSS thresholds |
| BI | Power BI Desktop | Tableau | Required by brief; free Desktop edition; DAX/Power Query documented in `powerbi/` |
| Testing | pytest + Flask test client | — | Phase 9; proves professional standards |
| Deployment (Phase 10) | Render/Railway *or* local demo + GitHub | — | Free tier, PostgreSQL included; decide in Phase 10 |

## 3. Planned API / route outline (implemented in Phase 4)

Internal JSON endpoints feed Chart.js; HTML routes render pages. All routes require login except `/login`.

| Route | Method | Purpose |
|-------|--------|---------|
| `/login`, `/logout` | GET/POST | Authentication |
| `/dashboard` | GET | Executive Dashboard page |
| `/api/kpis` | GET | KPI JSON (revenue, profit, orders, inventory value…) |
| `/api/revenue-trend` | GET | Monthly revenue vs expenditure vs profit |
| `/sales`, `/api/sales-by-category` | GET | Sales Intelligence |
| `/inventory`, `/api/stock-status` | GET | Inventory Intelligence + alerts |
| `/suppliers`, `/api/supplier-performance` | GET | Supplier Intelligence |
| `/financials`, `/api/financial-trend` | GET | Financial Intelligence |
| `/documents`, `/documents/upload`, `/documents/<id>` | GET/POST | Knowledge Portal (search, upload, version, download) |
| `/dss` | GET | Decision Support insights & recommendations |
| `/reports`, `/reports/<type>/download?format=csv\|pdf` | GET | Reports Centre |
| `/admin/users` | GET/POST | User & role management (Admin only) |
| `/api/search?q=` | GET | Global search (documents, products, suppliers) |

## 4. Database entities (outline — full design in Phase 2)

`users`, `departments`, `customers`, `suppliers`, `product_categories`, `products`, `sales_transactions`, `sales_items`, `purchase_orders`, `purchase_items`, `inventory`, `financial_transactions`, `documents`, `document_categories`, `document_tags`, `document_versions`, `document_access_log`, `audit_log`, `budgets` (optional). Relationships, keys and constraints are designed in Phase 2 with an ERD — not here, to keep phases clean.

## 5. Security & POPIA plan

- **Passwords:** Werkzeug `generate_password_hash` (scrypt) — never stored or logged in plain text.
- **RBAC:** `@role_required('admin','management')` decorators on every sensitive route; document access checked per department/role.
- **Input validation:** WTForms server-side validation + length/type checks; file uploads validated by extension & size (10 MB max), stored outside web root.
- **Injection safety:** SQLAlchemy ORM only — no string-built SQL with user input.
- **CSRF:** Flask-WTF tokens on all POST forms.
- **Audit:** `audit_log` table records login, upload, download, report generation, user changes (who/when/what).
- **POPIA alignment:** Collect minimal personal data (name, email, role); no ID numbers or banking details in sample data; access is role-scoped and logged; retention note on documents (FR-F6).
- **Secrets:** `.env` file (git-ignored) for `SECRET_KEY` and `DATABASE_URL`; `.env.example` committed instead.

## 6. Design system (frontend)

- **Palette:** Deep navy `#0B1F3A` / `#12294D`, primary blue `#2563EB`, accent sky `#38BDF8`, white `#FFFFFF`, light grey `#F1F5F9`, success `#16A34A`, warning `#D97706`, danger `#DC2626`.
- **Layout:** Collapsible left sidebar (icons + labels), top bar (search, user, notifications), KPI card grid, chart panels, responsive tables (horizontal scroll on mobile).
- **Typography:** System font stack (`Segoe UI`, Inter fallback) for speed/offline reliability; tabular numbers for ZAR amounts.
- **ZAR formatting:** `R 1 250 000,00` (space thousands separator, comma decimal — South African convention) via a single `format_zar()` utility used everywhere.
- **Accessibility:** Semantic HTML, labelled form fields, sufficient contrast, keyboard-focus styles.

## 7. Folder-to-phase map

| Folder | Built in phase |
|--------|----------------|
| `documentation/` | 1 (this), 9–10 (final docs) |
| `database/schema/` | 2 |
| `database/seed/` + `database/queries/` | 3, 6 |
| `backend/` | 4 (skeleton), 7–8 (services) |
| `frontend/` | 5, 7 |
| `analytics/` | 6 |
| `powerbi/` | 6 |
| `tests/` | 9 |
| `screenshots/` | 5–10 (as features land) |

## 8. What Phase 1 deliberately does *not* do

No database tables, no Flask code, no HTML pages yet. If we code before agreeing requirements, we will rebuild. Phase 2 starts only after you confirm the decisions in the Phase 1 summary.

---

*Next: `03_IKM_and_BI_Framework.md` — the theory-to-practice mapping for your portfolio & interviews.*
