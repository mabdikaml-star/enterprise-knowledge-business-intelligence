# Phase 4 — Backend & API
## EKBI for Kamal Wholesale Ltd

**Phase purpose:** Turn the seeded database into a working, secured web application: a Flask backend with session authentication, role-based access control, and a JSON API that the front-end dashboards (Phase 5) and analytics tools (Phase 6) will consume.

**Why it matters:** This is the layer that proves the project is a *system* and not a spreadsheet. Every later module — dashboard, DSS, reports, Power BI exports — calls these endpoints.

---

## 1. What we built

| Component | File | Purpose |
|-----------|------|---------|
| App factory | `backend/app/__init__.py` | `create_app()` — blueprints, error handlers, CLI, extensions |
| Configuration | `backend/app/config.py` | Dev / Testing / Production configs, env-driven database URL |
| Extensions | `backend/app/extensions.py` | SQLAlchemy, LoginManager, CSRFProtect |
| Models (20 tables) | `backend/models/*.py` | SQLAlchemy models mirroring the Phase 2 schema 1:1 |
| Auth routes | `backend/routes/auth.py` | Login, logout, audit logging |
| API routes | `backend/routes/api.py` | 18 JSON endpoints across modules A–H |
| Pages | `backend/routes/pages.py` | Minimal dashboard proving session auth end-to-end |
| Services | `backend/services/*.py` | All SQL/business logic, one module per dashboard domain |
| Utilities | `backend/utils/*.py` | RBAC decorators, ZAR/date formatting, JSON envelope |
| Tests | `tests/test_phase4_api.py` | 41 tests covering the phase exit criteria |
| Dependencies | `requirements.txt` | Pinned-major-version Python packages |
| Environment template | `.env.example` | Every configurable value, documented |

## 2. Architecture

```
HTTP request
   │
   ├── browser ──► Flask blueprint (pages / auth) ──► Jinja2 template
   │                    │
   │                    └── session cookie ──► Flask-Login ──► current_user
   │
   └── fetch("/api/...") ──► api blueprint ──► @role_required(...) ──► service
                                                        │
                                                        └── SQLAlchemy ──► SQLite / PostgreSQL
```

Design decisions:

1. **Application factory pattern.** `create_app()` builds a fully configured app. Tests build isolated instances; production builds one instance. No import-time side effects.
2. **Blueprints per concern.** `auth`, `api` and `pages` are separate, so adding the document routes in Phase 7 or the DSS routes in Phase 8 does not touch existing code.
3. **Services own the SQL.** Routes never contain SQL. Each service module (`kpis`, `sales`, `inventory`, `suppliers`, `finance`) is independently testable and reusable by the Reports Centre and Power BI exports.
4. **Models mirror the schema exactly.** Same table names, same column names, same constraints — no translation layer, no drift.
5. **Portable SQL.** Date truncation uses `substr(CAST(col AS TEXT), 1, 7)`, which behaves identically on SQLite (TEXT dates) and PostgreSQL (DATE). The same code runs on both.

## 3. Authentication & authorisation

### Login flow
1. `GET /auth/login` renders the form with a CSRF token (Flask-WTF).
2. `POST /auth/login` verifies the password with Werkzeug's `check_password_hash` against the PBKDF2 hash stored by the Phase 3 seed.
3. On success Flask-Login creates the session, `last_login_at` is updated, and a `LOGIN` row is written to `audit_log`.
4. On failure a `LOGIN_FAILED` audit row is written (no user id) — useful for detecting brute-force attempts.

### Role-based access control
`backend/utils/auth.py` implements the Phase 1 permission matrix:

| Capability | Administrator | Management | Analyst | Department Employee |
|------------|:---:|:---:|:---:|:---:|
| `/api/kpis`, `/api/sales/*`, `/api/finance/*` | ✓ | ✓ | ✓ | own department only |
| `/api/inventory/*`, `/api/suppliers/*` | ✓ | ✓ | ✓ | ✓ (read-only) |
| `/api/finance/budget-vs-actual` | ✓ | ✓ | ✓ | — |
| `/api/admin/users` | ✓ | — | — | — |
| `/api/audit/recent` | full detail | summary | — | — |

*Interpretation note:* every sale in the seeded data belongs to the Sales department (that is how a wholesale business records revenue), so a Sales employee's scoped view equals the company total. A Warehouse employee sees zero sales — which is exactly what `test_warehouse_employee_sees_no_sales_revenue` asserts. This proves the filter works rather than silently leaking data.

Unauthenticated API requests return **401**; authenticated-but-forbidden requests return **403**. Both use the standard JSON error envelope.

## 4. API reference

All endpoints are `GET` and return the standard envelope.

| Endpoint | Roles | Purpose |
|----------|-------|---------|
| `/api/health` | public | Liveness + row counts |
| `/api` | public | Machine-readable endpoint index |
| `/api/me` | authenticated | Current user + effective permissions |
| `/api/kpis` | all roles (scoped) | Revenue, profit, orders, inventory value, trends, alerts |
| `/api/sales/monthly` | A/M/A (+ scoped) | Monthly revenue, orders, units |
| `/api/sales/by-category` | A/M/A (+ scoped) | Revenue and units per category |
| `/api/sales/top-products?limit=&order=` | A/M/A (+ scoped) | Best (`desc`) or worst (`asc`) sellers |
| `/api/sales/by-customer?limit=` | A/M/A (+ scoped) | Top customers by revenue |
| `/api/sales/by-status` | A/M/A | Order status distribution |
| `/api/inventory/summary` | all roles | Stock counts, valuation, per-warehouse totals |
| `/api/inventory/alerts` | all roles | Low-stock and out-of-stock lines |
| `/api/inventory/stock?warehouse=&status=&limit=` | all roles | Full stock listing with filters |
| `/api/inventory/by-warehouse` | all roles | Units and value per warehouse |
| `/api/suppliers/performance` | all roles | Spend, order count, on-time %, score gap |
| `/api/suppliers/spend-by-category` | all roles | Spend grouped by supplier category |
| `/api/finance/summary` | A/M/A (+ scoped) | Income/expense by category, net result |
| `/api/finance/monthly` | A/M/A (+ scoped) | Monthly income, expenses, profit |
| `/api/finance/budget-vs-actual` | A/M/A | Budget lines with variance |
| `/api/admin/users` | Administrator | User management list |
| `/api/audit/recent` | Admin / Mgmt | Full audit trail or action summary |

*A/M/A = Administrator, Management, Analyst.*

### Response envelope

```json
// success
{
  "success": true,
  "data": { "...": "..." },
  "generated_at": "2026-12-09T10:24:17Z"
}

// error
{
  "success": false,
  "error": { "code": "FORBIDDEN", "message": "You do not have permission..." },
  "generated_at": "2026-12-09T10:24:17Z"
}
```

### Example: `GET /api/kpis`

```json
{
  "period": {
    "month": "2026-11", "label": "November 2026",
    "previous_month": "2026-10", "year_ago_month": "2025-11"
  },
  "totals": {
    "revenue_ex_vat": 41570029.34,
    "revenue_incl_vat": 47805534.16,
    "cost_of_goods_sold": 29621810.79,
    "gross_profit": 11948218.55,
    "operating_expenses": 9188652.36,
    "net_profit": 2759566.19,
    "gross_margin_pct": 28.7,
    "net_margin_pct": 6.6,
    "orders": 10256,
    "units_sold": 745711.0,
    "inventory_value": 2025016.54,
    "active_customers": 48,
    "active_suppliers": 15,
    "cogs_basis": "general_ledger"
  },
  "trends": {
    "revenue": { "mom_change_pct": 6.4, "yoy_change_pct": 15.6, "...": "..." }
  },
  "alerts": { "low_stock": 10, "out_of_stock": 6 },
  "scope": "company",
  "currency": "ZAR"
}
```

These figures reconcile exactly with the Phase 3 seed output — the API is reading the same single source of truth.

## 5. How to run

```bash
cd enterprise-knowledge-business-intelligence

# 1. Install dependencies
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r requirements.txt

# 2. Load the sample data (if you have not already)
python database/seed/seed_all.py

# 3. Start the app
python backend/run.py
#    -> http://127.0.0.1:5000

# 4. Sign in with a demo account
#    Administrator  aisha.kamal@kamal.co.za       KamalAdmin@2026
#    Management     thabo.mokoena@kamal.co.za     KamalManage@2026
#    Analyst        lerato.molefe@kamal.co.za     KamalAnalyst@2026
#    Employee       naledi.khumalo@kamal.co.za    KamalStaff@2026
```

Optional configuration: copy `.env.example` to `.env` and set `SECRET_KEY`, `DATABASE_URL` (PostgreSQL) and `FLASK_ENV`.

## 6. Testing

```bash
pytest            # 41 tests, ~4 seconds
```

The suite covers the three Phase 4 exit criteria:

| Exit criterion | Tests |
|----------------|-------|
| Login works per role | `test_login_works_for_every_role` (all 4 roles), wrong-password rejection, logout, audit entry |
| API returns correct KPI JSON | `test_kpis_returns_company_wide_figures` asserts exact values against the seed, plus reconciliation checks |
| Unauthorised access blocked | 7 anonymous endpoints → 401; employee/analyst/management → 403 on admin routes |

Each test runs against a private copy of `ekbi.db`, so the suite never mutates development data.

## 7. Security measures (POPIA-aware)

| Measure | Implementation |
|---------|----------------|
| Password hashing | PBKDF2-SHA256, 260 000 iterations, 16-char random salt (Werkzeug format) |
| Session security | `HTTPONLY` cookies, `SameSite=Lax`, 8-hour lifetime, `SECURE` in production |
| CSRF protection | Flask-WTF `CSRFProtect` on every state-changing request |
| Authorisation | Role decorators on every endpoint; defence in depth (route + service scope) |
| Open-redirect prevention | `next` parameter must be a relative path starting with `/` |
| Audit trail | Login, logout and failed-login events recorded with IP address |
| Least privilege | Department Employees see only their own department's sales/financial data |
| No secrets in Git | `.env` ignored; only `.env.example` committed |
| Error handling | Generic 500 message — no stack traces or SQL leaked to clients |

## 8. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `ModuleNotFoundError: No module named 'backend'` | Ran from the wrong directory | Run `python backend/run.py` from the project root |
| `no such table: users` | Database not seeded | `python database/seed/seed_all.py` |
| `login failed` with correct password | Password changed, or seed run with a different hash | Re-run the seed, or check `password_hash` starts with `pbkdf2:sha256:` |
| `401` on every API call | Not signed in, or session expired | Sign in again; check `PERMANENT_SESSION_LIFETIME` |
| `403 FORBIDDEN` | Role not permitted for that endpoint | Sign in with a role that has access (see the matrix) |
| `400 BAD_REQUEST` | Invalid query parameter | `limit` must be an integer, `order` must be `asc`/`desc` |
| `SECRET_KEY` warning | Development default in use | Set `SECRET_KEY` in `.env` |
| Port 5000 in use | Another process bound to it | `FLASK_RUN_PORT=5001 python backend/run.py` |

## 9. Compatibility with other phases

- **Phase 2/3:** Models and services read the existing schema and seeded data unchanged — no migration required.
- **Phase 5:** The front-end calls these endpoints directly; the JSON shapes documented above are the contract.
- **Phase 6:** Analytical scripts and Power BI exports can reuse the service layer or query the same views.
- **Phase 7:** The document blueprint slots in alongside `auth`/`api`/`pages` and reuses `role_required` and `AuditLog`.
- **Phase 9:** The 41 tests become the regression suite; security checks are already structured per measure.

## 10. Phase 4 exit criteria

- [x] `backend/` skeleton with app factory, config, extensions
- [x] 20 SQLAlchemy models matching the Phase 2 schema
- [x] Login works for every role (Administrator, Management, Analyst, Department Employee)
- [x] RBAC enforced with decorators; unauthorised access returns 401/403
- [x] `/api/kpis` and 17 other endpoints return correct JSON
- [x] `requirements.txt` and `.env.example` provided
- [x] 41 automated tests passing
- [x] Live server verified end-to-end over HTTP (CSRF login → session → API → logout)
- [ ] You review the API and confirm → unlocks Phase 5 (front-end & dashboards)

---

*Phase 5 preview: the full dark-navy enterprise interface — collapsible sidebar, KPI cards with trend arrows, Chart.js visualisations for every module (A–E), responsive tables, ZAR and DD/MM/YYYY formatting throughout.*
