# Phase 1 — IKM & BI Framework
## How Information and Knowledge Management principles power EKBI

**Phase purpose:** Map every IKM principle to a concrete EKBI feature, so you can explain — in interviews, in your portfolio, and in a viva — *why* the system is built the way it is.  
**Why it matters:** Employers hiring for BI/Data/Information roles don't just want charts. They want to know you understand how information becomes knowledge, and knowledge becomes decisions.

---

## 1. The EKBI value chain

```
DATA (sales, stock, documents)
  → INFORMATION (organised, described, quality-checked)
    → KNOWLEDGE (patterns, insights, recommendations)
      → DECISION (reorder, negotiate, invest, archive)
        → ACTION (recorded back into the system → new data)
```

EKBI is designed so each arrow is a real feature, not a slogan.

## 2. Principle-by-principle mapping

| IKM principle | What it means | Where EKBI implements it | Business benefit |
|---------------|---------------|--------------------------|------------------|
| **Information lifecycle management** | Creation → storage → organisation → retrieval → sharing → retention/disposal | Documents have lifecycle status (Draft→Approved→Archived, FR-F6); audit log tracks the full journey; seed data + backup script cover creation/retention | Nothing is lost, outdated versions don't circulate, retention is defensible |
| **Knowledge organisation** | Classification schemes & taxonomies | Document categories + tag taxonomy (FR-F2); product categories; department structure | Staff find things in seconds instead of searching folders |
| **Metadata management** | “Data about data” — title, author, date, owner, tags, version | Every document carries structured metadata (FR-F1); every product/supplier has descriptive attributes | Search becomes precise; ownership & accountability are clear |
| **Information retrieval** | Finding the right information fast | Global search (FR-X3), document filters, dashboard drill-downs, Power BI slicers | Managers answer questions in one view, not five spreadsheets |
| **Information quality** | Accuracy, completeness, timeliness, consistency, validity | Single source of truth (one DB), constraints & validation, “last updated” timestamps, KPI period comparisons | Decisions are made on trusted numbers — the foundation of BI |
| **Data governance** | Roles, standards, stewardship, audit | RBAC matrix, audit log (FR-X5), ZAR/date standards, POPIA-aware access control | Accountability, security, and compliance (POPIA) by design |
| **Document management** | Controlled storage, versioning, access | Knowledge Portal (FR-F1–F5): upload, version history, download tracking | One authoritative copy of every policy/report |
| **Knowledge sharing** | Making knowledge available to the right people | Role/department-scoped sharing, Reports Centre, DSS plain-language insights | Organisational learning — insights don't live in one manager's head |
| **Organisational learning** | Capturing lessons & feeding them back | DSS recommendations + audit trail + analytics notebooks document *why* decisions were made | The same mistake isn't repeated; performance improves over time |
| **Decision support** | Evidence-based recommendations, not just data dumps | DSS rule engine (FR-G1–G4): thresholds → insight → evidence → recommended action | Managers get “what to do next”, not just “here's a chart” |

## 3. BI process mapping (how data becomes insight in EKBI)

| BI stage | EKBI implementation | Phase |
|----------|---------------------|-------|
| Data collection | Sales, purchases, inventory, financial transactions captured once in the DB | 3–4 |
| Data integration | Relational schema joins products↔sales↔suppliers↔departments | 2–3 |
| Data warehousing (lightweight) | Analytical SQL views/queries in `database/queries/` | 6 |
| Data analysis | Pandas/NumPy/Plotly scripts: turnover, Pareto, seasonality, supplier scoring | 6 |
| Data visualisation | Chart.js dashboards + Power BI (Power Query, DAX measures, slicers) | 5–6 |
| KPI reporting | Executive Dashboard KPI cards with MoM/YoY comparisons | 5 |
| Decision support | DSS rules translate metrics into prioritised recommendations | 8 |
| Distribution | Reports Centre (CSV/PDF/Excel) + document portal sharing | 7–8 |

## 4. Metadata standard for documents (preview — implemented in Phase 7)

Each document record will carry: **Title, Description, Department, Category, Tags, Author/Owner, Effective Date, Version, Lifecycle Status, File Type, File Size, Uploaded By, Uploaded Date, Access Level.** This mirrors Dublin Core–style metadata practice and is exactly what a Knowledge Management Officer does in industry.

## 5. Information quality checks (built into the system)

- **Accuracy:** Foreign keys + check constraints (e.g. quantity ≥ 0, price > 0) prevent impossible data.
- **Completeness:** Required fields on every form; seed data has no orphan records.
- **Timeliness:** “Last updated” on dashboard; DSS runs on live data, not monthly exports.
- **Consistency:** One ZAR formatter, one date standard (`DD/MM/YYYY`), one category taxonomy everywhere.
- **Validity:** WTForms validation + file-type/size checks on uploads.

## 6. How to talk about this in an interview (60-second version)

> “EKBI applies IKM principles through BI tooling. Operational data is captured once into a governed relational database — that's information quality and lifecycle management. Metadata and classification make documents retrievable — that's knowledge organisation. Dashboards and analytics turn information into knowledge, and the DSS rule engine turns knowledge into prioritised, evidence-based recommendations. Every step is role-controlled and audit-logged, which is data governance and POPIA compliance. So the system doesn't just show charts — it closes the loop from data to decision to action.”

---

*Next: `04_Development_Roadmap.md` — the 10 phases, deliverables and exit criteria.*
