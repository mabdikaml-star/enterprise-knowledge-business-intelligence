# Phase 1 — Requirements Analysis
## EKBI for Kamal Wholesale Ltd (fictional, South Africa)

**Phase purpose:** Decide *exactly* what we are building, for whom, and how we will know it works — before writing any code.  
**Why it matters:** 80% of failed student/professional projects fail here: vague scope, no roles, no acceptance criteria. This document is your contract for Phases 2–10 and your best interview talking point.

---

## 1. Project background

Kamal Wholesale Ltd is a fictional South African wholesale & distribution company headquartered in Johannesburg, Gauteng, with distribution to retailers, spaza shops, hospitality and institutions across Gauteng, KwaZulu-Natal and the Western Cape. It sells fast-moving consumer goods (FMCG): beverages, snacks, household care, personal care and basic foods — bought from local suppliers, stored in warehouses, and sold in bulk.

All company data in this project is **synthetic and realistic**: ZAR amounts, South African supplier/customer names, VAT-inclusive pricing where relevant, `DD/MM/YYYY` dates, and business patterns (month-end peaks, festive-season spikes in Nov–Dec, payday effects).

## 2. Business problem

| Current-state pain (scenario) | Business impact |
|-------------------------------|-----------------|
| Sales tracked in disconnected spreadsheets | No single revenue/profit view; month-end reporting takes days |
| Stock levels checked manually per warehouse | Stock-outs of fast movers; cash locked in slow movers |
| Supplier performance judged on anecdotes | Late deliveries & price increases go unnoticed |
| Policies & reports in shared folders, no metadata | Staff cannot find the right document; outdated versions circulate |
| Decisions based on gut feel, no evidence trail | Repeated operational mistakes; no organisational learning |

**Problem statement:** Kamal Wholesale Ltd lacks an integrated information system that turns its operational data and documents into trusted, timely, actionable knowledge for decision-makers.

## 3. Project objectives

1. Provide **one trusted source of truth** (relational database) for sales, inventory, suppliers, finances and documents.
2. Deliver **real-time executive KPIs** and interactive visualisations for Management.
3. Enable **analytical drill-down** (product, category, department, supplier, period comparisons).
4. Provide **proactive alerts & recommendations** (low stock, slow movers, supplier risk, profit dips).
5. Centralise **organisational knowledge** with metadata, search, versioning and access control.
6. Generate **auditable, downloadable reports** (CSV/PDF/Excel) for operational and strategic use.
7. Demonstrate **IKM + BI integration** in a portfolio-ready, interview-ready system.

## 4. Stakeholders & user roles

| Role | Who they represent | Primary needs |
|------|-------------------|---------------|
| **Administrator** | IT / system owner | User accounts, roles, document governance, backups, audit log |
| **Management** | Executives & department heads | Executive dashboard, financials, DSS recommendations, all reports |
| **Analyst** | BI / data analyst | Sales, inventory, supplier analytics, exports, Power BI data |
| **Department Employee** | Sales, Warehouse, Procurement, Finance, HR staff | Own-department views, document upload/search, low-stock alerts |

### Permission matrix (summary — enforced in Phase 4)

| Capability | Admin | Management | Analyst | Employee |
|------------|:-----:|:----------:|:-------:|:--------:|
| View Executive Dashboard | ✓ | ✓ | ✓ | Own dept only |
| View Sales / Inventory / Supplier / Financial | ✓ | ✓ | ✓ | Own dept only |
| Run DSS recommendations | ✓ | ✓ | ✓ | View only |
| Generate & download reports | ✓ | ✓ | ✓ | Own dept |
| Upload documents | ✓ | ✓ | ✓ | ✓ |
| Edit/delete any document | ✓ | Own dept | — | Own uploads |
| Manage users & roles | ✓ | — | — | — |
| View audit log | ✓ | ✓ (summary) | — | — |

## 5. Functional requirements

Priority key: **M**ust (Phase 4–8 core) · **S**hould (if time allows) · **C**ould (stretch). Every requirement has an acceptance test in Phase 9.

### A. Executive Dashboard
- **FR-A1 (M):** Show total revenue, total expenditure, net profit, total orders, inventory valuation, active customers, active suppliers — as KPI cards with ZAR formatting and period comparison (vs previous month/year).
- **FR-A2 (M):** Monthly & annual performance charts (revenue vs expenditure vs profit line/bar; sales by category doughnut; orders trend).
- **FR-A3 (M):** KPI trend indicators (▲/▼ % change) and a “last updated” timestamp from the database.
- **FR-A4 (S):** Filter dashboard by year/month and department.

### B. Sales Intelligence
- **FR-B1 (M):** Sales by product, category and department (tables + charts).
- **FR-B2 (M):** Best-selling (by revenue & units) and underperforming products lists.
- **FR-B3 (M):** Monthly/annual revenue trend; period-vs-period comparison (MoM, YoY % change).
- **FR-B4 (M):** Sales report generation (feeds Reports Centre).

### C. Inventory Intelligence
- **FR-C1 (M):** Current stock by product/warehouse with reorder level & status (In Stock / Low / Out of Stock).
- **FR-C2 (M):** Low-stock and out-of-stock alert lists.
- **FR-C3 (M):** Inventory turnover ratio & days-of-stock per product.
- **FR-C4 (M):** Fast-moving vs slow-moving classification (based on sales velocity).
- **FR-C5 (M):** Inventory recommendations (reorder quantities, dead-stock flags) — feeds DSS.

### D. Supplier Intelligence
- **FR-D1 (M):** Supplier directory (contact, category, payment terms, lead time).
- **FR-D2 (M):** Delivery performance: on-time %, average lead time, late deliveries count.
- **FR-D3 (M):** Supplier cost analysis (spend by supplier/category, price trend).
- **FR-D4 (M):** Reliability score & best-performing supplier ranking.
- **FR-D5 (M):** Supplier performance report.

### E. Financial Intelligence
- **FR-E1 (M):** Revenue, expenditure breakdown (COGS, salaries, transport, rent, marketing, utilities), net profit & profit margin.
- **FR-E2 (M):** Monthly financial trend & budget-vs-actual comparison (if budget data present).
- **FR-E3 (M):** Financial report generation.

### F. Knowledge Management Portal
- **FR-F1 (M):** Upload documents (PDF, DOCX, XLSX, TXT, images) with title, description, department, category, tags, author/owner, effective date.
- **FR-F2 (M):** Metadata management & classification (category + tag taxonomy).
- **FR-F3 (M):** Full-text/metadata search & filters (department, category, tag, date, owner).
- **FR-F4 (M):** Document versioning (new version keeps history; current version flagged).
- **FR-F5 (M):** Access control by role/department; download/view tracking (access log).
- **FR-F6 (S):** Document lifecycle status (Draft → Approved → Archived) with retention note.

### G. Decision Support System (DSS)
- **FR-G1 (M):** Rule-based insight engine over live data (thresholds defined in `services/dss_rules.py` in Phase 8).
- **FR-G2 (M):** Insights in plain language, each with evidence (e.g. “12 products below reorder level — estimated stock-out risk: High”).
- **FR-G3 (M):** Recommendations for inventory, sales and supplier actions, prioritised by impact.
- **FR-G4 (S):** Anomaly flags (e.g. revenue drop >20% MoM, supplier lead time spike).

### H. Reports Centre
- **FR-H1 (M):** Report catalogue: Sales, Financial, Inventory, Supplier, Executive Summary.
- **FR-H2 (M):** Export to CSV and PDF (Excel via openpyxl as bonus).
- **FR-H3 (M):** Each report includes title, period, generated-by, timestamp, tables, at least one chart, and a short analytical summary.
- **FR-H4 (S):** Scheduled/email reports — documented as future work (not implemented).

### Cross-cutting
- **FR-X1 (M):** User authentication (login/logout, hashed passwords, session timeout).
- **FR-X2 (M):** Role-based access control on every route & document.
- **FR-X3 (M):** Global search (documents + products + suppliers) with results grouped by type.
- **FR-X4 (M):** Responsive layout (mobile + desktop), collapsible sidebar, consistent navy/white/blue theme.
- **FR-X5 (M):** Audit log (who did what, when) for logins, uploads, downloads, report generation.
- **FR-X6 (S):** Data export for Power BI (one-click CSV bundle of fact/dimension tables).

## 6. Non-functional requirements

| ID | Category | Requirement |
|----|----------|-------------|
| NFR-1 | Performance | Dashboard loads in < 2s with sample data (~10k sales rows); reports < 5s |
| NFR-2 | Usability | Consistent layout, professional typography, keyboard-accessible forms, clear error messages |
| NFR-3 | Security | Hashed passwords (Werkzeug), CSRF protection, input validation, SQL-injection-safe ORM queries, no secrets in Git |
| NFR-4 | Privacy / POPIA | Minimal personal data, role-based visibility, audit trail, document access control — aligned to South Africa's Protection of Personal Information Act |
| NFR-5 | Maintainability | Modular code (routes/services/models), documented functions, PEP8, type hints where practical |
| NFR-6 | Portability | Runs on Windows/macOS/Linux; PostgreSQL *or* SQLite via config; no paid services required |
| NFR-7 | Reliability | Graceful error pages, database backup script + restore instructions, seed script recreates demo data |
| NFR-8 | Scalability | Relational schema supports growth to ~100k rows without redesign; analytics run offline so they never block the web app |

## 7. Scope

**In scope:** Web app (8 modules), relational DB + seed data, analytics scripts, Power BI model documentation + CSVs, reports, DSS rules, auth/RBAC, docs & screenshots.  
**Out of scope (future work):** Real payment gateway, e-commerce checkout, mobile app, live Power BI Service publishing, email scheduling, multi-branch ERP integration, AI/ML forecasting (documented as extension).

## 8. Assumptions & constraints

- Single-tenant, single-company system; English UI; ZAR only.
- Sample data is fictional but statistically realistic (seasonality, Pareto sales distribution).
- Developer is a beginner-to-intermediate Python/Flask learner — architecture favours clarity over cleverness.
- Power BI Desktop is used locally; the `.pbix` file is *not* committed (too large) — CSVs + DAX docs + screenshots are.

## 9. Risks & mitigations

| Risk | Mitigation |
|------|------------|
| Scope creep (8 modules is large) | MoSCoW priorities; build Must first, in phase order |
| Database setup blocks progress | SQLite fallback from day one; Docker Compose as optional path |
| Power BI learning curve | Start with CSV exports; DAX measures documented incrementally in Phase 6 |
| Time pressure before job applications | Each phase ends with a demo-able milestone + screenshot |

## 10. Phase 1 exit criteria (how we know we're done)

- [x] This document approved by you (the developer)
- [x] Tech stack & architecture decided (`02_System_Planning.md`)
- [x] IKM/BI story mapped (`03_IKM_and_BI_Framework.md`)
- [x] 10-phase roadmap with deliverables (`04_Development_Roadmap.md`)
- [ ] You confirm the 4 decisions at the end of the Phase 1 chat summary → then we start Phase 2

---

*Next: `02_System_Planning.md` — architecture, data flow, API outline, security plan.*
