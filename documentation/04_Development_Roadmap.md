# Development Roadmap (10 Phases)
## EKBI for Kamal Wholesale Ltd

**Status (2026-12-09):** all ten phases complete — 188 tests passing, all modules live.

**How to use this roadmap:** One phase at a time. Each phase ends with a demo-able milestone, a screenshot, and a Git commit. Do not start the next phase until the current phase's exit criteria pass.

---

| Phase | Name | What we build | Key deliverables | Exit criteria (demo-able) |
|-------|------|---------------|------------------|---------------------------|
| **1** | Requirements & planning | This documentation pack | Requirements, architecture, IKM/BI framework, roadmap, folder structure | You approve tech choices & scope |
| **2** | Database design | ERD + relational schema | ERD diagram, `database/schema/schema.sql`, entity/relationship docs, constraints list | ERD reviewed; schema creates cleanly on PostgreSQL & SQLite |
| **3** | Sample data | Realistic SA seed data | `database/seed/` generators + `seed_all.py`, data dictionary | DB loads with ~10k sales rows; sanity queries return sensible KPIs |
| **4** | Backend & API | Flask app, auth, RBAC, models, JSON endpoints | `backend/` skeleton, login, role decorators, `/api/kpis` etc., `requirements.txt`, `.env.example` | Login works per role; API returns correct KPI JSON; unauthorised access blocked |
| **5** | Frontend & dashboard | Templates, CSS theme, Chart.js dashboards | Sidebar layout, KPI cards, all module pages (A–E), responsive design | Dashboard renders live data; mobile layout checked; screenshot saved |
| **6** | BI & analytics | Analytical SQL, Pandas scripts, Power BI model | `database/queries/`, `analytics/scripts/`, Power Query steps, DAX measures doc, CSV exports | Analytics outputs match dashboard numbers; Power BI file opens with correct totals |
| **7** | Knowledge portal | Document repository | Upload, metadata, search, versioning, access log, lifecycle status | Upload→search→download→version flow works per role; audit log records it |
| **8** | Decision support | DSS rule engine + Reports Centre | `services/dss.py`, insights page, PDF/CSV/Excel report generators | DSS shows prioritised, evidence-backed recommendations; reports download correctly |
| **9** | Testing & security | pytest suite + security pass | `tests/`, security checklist, bug-fix commits | All tests pass; security checklist signed off; error pages verified |
| **10** | Docs, GitHub & deployment | Final documentation & publish | Final README, user guide, deployment (Render/Railway or local), screenshots, GitHub release | Repo is portfolio-ready; fresh clone runs via README steps; demo video/GIF optional |

## Working agreements (professional standards from day one)

1. **Git workflow:** `main` (always working) ← feature branches (`phase-2-database`, `phase-4-backend`…) ← merge after demo. Conventional commits: `feat:`, `fix:`, `docs:`, `test:`.
2. **One phase = one demo.** We screenshot every milestone into `screenshots/` — your GitHub history becomes your portfolio evidence.
3. **No secrets in Git.** `.env` is git-ignored; only `.env.example` is committed.
4. **Test before you commit.** Phase 9 formalises this, but we sanity-check every phase as we go.
5. **Document decisions.** Every “why did we choose Flask over FastAPI?” answer lives in `documentation/` — interview gold.

## Suggested pace (realistic for a final-year student)

Phases 1–3: ~1 week · Phase 4: ~1–2 weeks · Phase 5: ~2 weeks · Phase 6: ~1–2 weeks · Phases 7–8: ~2 weeks · Phase 9: ~1 week · Phase 10: ~1 week. Adjust to your timetable — consistency beats speed.

## Phase 1 checklist (this phase)

- [x] Project folder structure created
- [x] README.md (Phase 1 version)
- [x] `.gitignore` (secrets, DBs, uploads, `.pbix`)
- [x] `01_Requirements_Analysis.md` — problem, objectives, FR/NFR, roles, scope, risks
- [x] `02_System_Planning.md` — architecture, tech decisions, API outline, security/POPIA
- [x] `03_IKM_and_BI_Framework.md` — principle mapping + interview script
- [x] `04_Development_Roadmap.md` — this file
- [x] Developer confirms 4 Phase 1 decisions (see Phase 1 chat summary) → unlocks Phase 2

## Phase 2 checklist (database design)

- [x] 20-table relational schema designed (PKs, FKs, UNIQUE keys, CHECK constraints)
- [x] `database/schema/schema.sql` — PostgreSQL 15+ version (8 update triggers, 17 indexes, 5 BI views)
- [x] `database/schema/schema_sqlite.sql` — SQLite version with identical table/column names
- [x] `database/schema/erd.mmd` — Mermaid ERD (renders on GitHub / mermaid.live)
- [x] `database/schema/data_dictionary.md` — every table & column documented
- [x] `documentation/05_Database_Design.md` — rationale, relationships, run/test instructions, troubleshooting
- [x] Tested: SQLite schema creates cleanly (20 tables + 5 views); CHECK, FK, UNIQUE and CASCADE rules verified
- [x] Tested: PostgreSQL schema parses cleanly through the real PostgreSQL parser (libpg_query, 72 statements)
- [ ] Developer reviews the ERD and confirms → unlocks Phase 3 (seed data)

## Phase 3 checklist (sample data)

- [x] `database/seed/reference_data.py` — SA departments, staff, customers, suppliers, 82-SKU catalogue, document library
- [x] `database/seed/generators.py` — deterministic row builders (sales, inventory, purchases, finance, budgets, documents)
- [x] `database/seed/seed_all.py` — one-command loader with SQLite and PostgreSQL support
- [x] `database/queries/sanity_checks.sql` — 8 reusable integrity & KPI checks
- [x] `database/seed/README.md` + `documentation/06_Sample_Data.md`
- [x] ~11 000 sales transactions / ~26 000 line items with festive-season seasonality
- [x] All arithmetic integrity checks pass (subtotal, VAT, totals, no orphans)
- [x] Realistic P&L: 28.7 % gross margin, 6.6 % net margin
- [ ] Developer reviews the numbers and confirms → unlocks Phase 4 (Flask backend)

## Phase 4 checklist (backend & API)

- [x] `backend/app/` — application factory, config (dev/testing/production), extensions
- [x] `backend/models/` — 20 SQLAlchemy models matching the Phase 2 schema
- [x] `backend/routes/auth.py` — CSRF-protected login/logout with audit logging
- [x] `backend/routes/api.py` — 18 JSON endpoints across modules A–H
- [x] `backend/services/` — SQL and business logic separated from routes
- [x] `backend/utils/` — RBAC decorators, ZAR/date formatting, JSON envelope
- [x] `requirements.txt` and `.env.example`
- [x] Login works for all four roles; wrong passwords rejected
- [x] Unauthenticated → 401, forbidden role → 403 (tested)
- [x] `/api/kpis` returns values that reconcile with the Phase 3 seed
- [x] 41 automated tests passing; live server verified over HTTP
- [ ] Developer reviews the API and confirms → unlocks Phase 5 (front-end & dashboards)

## Phase 5 checklist (frontend & dashboard)

- [x] Dark navy / white / blue enterprise theme (`frontend/static/css/app.css`)
- [x] App shell with collapsible sidebar and role-aware navigation
- [x] KPI cards with ZAR formatting and ▲/▼ trend indicators
- [x] Chart.js visualisations for modules A–E (11 charts, bundled locally)
- [x] Responsive tables, badges and meters
- [x] Mobile layout down to 390 px
- [x] Landing page and split-screen sign-in page
- [x] 32 page tests passing (88 tests in total)
- [x] Live server verified for every page over HTTP
- [ ] Screenshots captured on your machine (`python scripts/capture_screenshots.py`)
- [ ] Developer reviews the interface and confirms → unlocks Phase 6 (BI & analytics)

---

## Phase 6 checklist (BI & analytics)

- [x] Analytical SQL library: 5 query sets (sales, inventory & suppliers, finance & budgets, knowledge & governance, data quality)
- [x] All SQL files execute against `ekbi.db` (and are PostgreSQL-portable)
- [x] Pandas analytics pack: `analytics/scripts/run_analytics.py`
- [x] 8 analysis CSVs + 4 charts written to `analytics/outputs/`
- [x] 8 Power BI datasets written to `powerbi/datasets/`
- [x] Executed Jupyter notebook with outputs (`analytics/notebooks/ekbi_analysis.ipynb`)
- [x] Power Query transformations documented with exact M code
- [x] ~30 DAX measures documented, including a validation page
- [x] Reconciliation proven: Pandas = Flask API = seed total (R 41 570 029.34 / 10 256 orders)
- [x] Phase 6 documentation written (`documentation/09_BI_Analytics.md`)
- [x] Developer reviews the analytics and confirms → unlocks Phase 7 (Knowledge portal)

---

## Phase 7 checklist (Knowledge portal)

- [x] Document library page with search, filters, tags and pagination
- [x] Full-text search across plain-text attachments, in addition to metadata search
- [x] Document-level access control: Public / Department / Restricted
- [x] Denied documents return 404 (no existence oracle)
- [x] Upload with metadata validation, extension allow-list and 5 MB limit
- [x] Versioning: new uploads create versions with change notes, earlier versions retained
- [x] Department Employees restricted to their own department for uploads
- [x] Access log records views and downloads; Management/Admin see the full trail
- [x] Detail drawer with metadata, preview, version history and access trail
- [x] 36 Phase 7 tests passing (159 tests in total)
- [x] Phase 7 documentation written (`documentation/10_Knowledge_Portal.md`)
- [ ] Developer reviews the portal and confirms → unlocks Phase 8 (DSS & reports)

---

## Phase 8 checklist (DSS & reports)

- [x] Rule engine with 10 documented rules and configurable thresholds
- [x] Recommendations carry evidence, action, impact and a link to the source module
- [x] Severity ordering (critical → warning → info) and severity filters
- [x] Rulebook page section documents every rule in plain language
- [x] 7 reports defined once and exported to CSV, Excel and PDF
- [x] Role-aware exports (Department Employees scoped to their own department)
- [x] Every download written to the audit trail
- [x] 35 Phase 8 tests passing (159 tests in total)
- [x] Phase 8 documentation written (`documentation/11_DSS_Reports.md`)
- [x] Developer reviews the DSS and reports and confirms → unlocks Phase 9 (Testing & security)

---

## Phase 9 checklist (testing, security & compliance)

- [x] Expanded suite: 188 tests across API, pages, knowledge, DSS, reports and security
- [x] 88% backend line coverage (`pytest --cov=backend`)
- [x] Security headers: CSP, nosniff, referrer policy, permissions policy, clickjacking protection
- [x] CSRF protection verified on state-changing requests
- [x] SQL-injection payloads tested against search parameters
- [x] Upload hardening tested: path traversal, oversized payload, missing file
- [x] OWASP Top 10 review documented with status per risk
- [x] POPIA eight conditions mapped to implementation and evidence
- [x] Residual risks and production recommendations documented
- [x] Phase 9 documentation written (`documentation/12_Testing_Security_POPIA.md`)
- [x] Developer reviews the security review and confirms → unlocks Phase 10 (Documentation & deployment)

---

## Phase 10 checklist (documentation, repository & deployment)

- [x] Deployment guide: local run, PostgreSQL, gunicorn + nginx, hardening checklist
- [x] Troubleshooting table covering the failure modes actually encountered
- [x] Repository packaging script (`scripts/package_repo.sh`) with a verified clean extraction
- [x] Clean extraction re-seeds and passes all 188 tests
- [x] README updated: all 10 phases, quickstart, demo accounts, documentation index
- [x] `.gitignore` reviewed: databases, uploads, caches and Power BI binaries excluded
- [x] LICENSE added (MIT)
- [x] Phase 10 documentation written (`documentation/13_Deployment_Guide.md`)
- [ ] User confirms the BI system works well → repository package handed over

---

*All ten phases complete. The repository package is prepared and validated; it is released once the user confirms the system is working well.*
