# Phase 5 — Frontend & Dashboard
## EKBI for Kamal Wholesale Ltd

**Phase purpose:** Turn the JSON API into a professional, responsive enterprise interface — the part a marker, a lecturer or a recruiter actually sees first.

**Why it matters:** A correct API with an ugly or broken interface reads as unfinished. This phase delivers the dark-navy/white/blue design system promised in Phase 1, five data-rich module pages, a collapsible navigation shell and a mobile layout.

---

## 1. What we built

| Area | Files |
|------|-------|
| Design system | `frontend/static/css/app.css` (~950 lines) |
| App shell | `frontend/templates/base.html` — sidebar, topbar, icon set, KPI macro |
| Module pages | `dashboard.html`, `sales.html`, `inventory.html`, `suppliers.html`, `financial.html` |
| System pages | `users.html`, `audit.html`, `placeholder.html` |
| Public pages | `index.html` (landing), `auth/login.html` (split-screen sign-in) |
| Shared JS | `js/app.js` (formatting, API, navigation), `js/charts.js` (Chart.js helpers) |
| Page JS | `js/pages/{dashboard,sales,inventory,suppliers,financial,users,audit}.js` |
| Vendor | `js/vendor/chart.umd.js` — Chart.js 4.4.7 bundled locally |
| Tests | `tests/test_phase5_pages.py` — 32 page tests |
| Screenshot tool | `scripts/capture_screenshots.py` |

## 2. Design system

| Token | Value | Use |
|-------|-------|-----|
| `--navy-900` | `#0f172a` | Sidebar, primary surfaces |
| `--blue-600` | `#2563eb` | Primary actions, active nav, brand mark |
| `--bg` | `#f1f5f9` | Page background |
| `--card` | `#ffffff` | Cards, tables |
| `--border` | `#e2e8f0` | Dividers, table borders |
| `--green` / `--amber` / `--red` | `#059669` / `#d97706` / `#dc2626` | Positive / warning / negative status |

- **Typography:** Segoe UI system stack, 14 px base, tabular numerals for money and counts.
- **Spacing:** 1 rem grid; cards use a 12 px radius; shadows are subtle (`0 1px 2px`).
- **Status language is consistent everywhere:** green = good, amber = warning, red = critical — in KPI cards, badges, meters and charts.
- **Icons:** an inline SVG icon set (no icon font, no CDN) so the interface renders offline.

## 3. Application shell

```
┌──────────────┬──────────────────────────────────────────────┐
│              │ ☰  Page title            ● Live  ⟳  (AB) Name │
│   SIDEBAR    ├──────────────────────────────────────────────┤
│  EKBI        │                                              │
│              │   content area (cards, charts, tables)       │
│  A Dashboard │                                              │
│  B Sales     │                                              │
│  C Inventory │                                              │
│  D Suppliers │                                              │
│  E Financial │                                              │
│  F/G/H soon  │                                              │
└──────────────┴──────────────────────────────────────────────┘
```

- **Collapsible sidebar** — desktop toggle shrinks it to a 76 px icon rail; the preference is stored in `localStorage`.
- **Off-canvas mobile nav** — below 520 px the sidebar slides in over a dimmed backdrop and closes when a link is chosen.
- **Role-aware navigation** — User Management appears only for Administrators, Audit Trail only for Administrator/Management.
- **Data freshness indicator** — the topbar shows “Live data · HH:MM:SS” after each load, with a refresh button.

## 4. Module pages

| Page | Route | KPIs | Charts | Tables |
|------|-------|------|--------|--------|
| **A · Executive Dashboard** | `/dashboard` | Revenue, net profit, orders, inventory value, customers, suppliers, low stock, out of stock | Income vs expenditure vs profit (combo), sales by category (doughnut), orders trend (bar) | Stock alerts, top products, latest months |
| **B · Sales Intelligence** | `/sales` | Revenue, orders, units, average order value | Revenue trend (line), revenue by category (horizontal bar), order status (doughnut) | Best sellers, under-performers, top customers |
| **C · Inventory Intelligence** | `/inventory` | Stock lines, stock at cost, low stock, out of stock | Stock by warehouse (bar), status split (doughnut) | Stock alerts, filterable stock listing |
| **D · Supplier Intelligence** | `/suppliers` | Suppliers, total spend, average on-time, purchase orders | Spend by category (doughnut) | Delivery performance with on-time meters |
| **E · Financial Intelligence** | `/financial` | Income, expenses, net result, net margin | Income vs expenditure vs profit (combo), expenses by category (bar) | Budget vs actual, income by category |

**Requirement coverage:** FR-A1 (KPI cards with ZAR and period comparison), FR-A2 (revenue/expenditure/profit chart, category doughnut, orders trend), FR-A3 (▲/▼ trend indicators and “last updated”), FR-B1/B2/B3 (product, category and customer analysis; best/worst sellers; MoM/YoY), FR-C1/C2 (stock by warehouse with reorder status and alerts), FR-D1/D2 (supplier performance and on-time delivery), FR-E1/E2 (revenue, costs, profit, budget variance).

## 5. Data flow

```
Page JavaScript          JSON API                  Service layer              Database
───────────────          ─────────                 ─────────────              ────────
fetch("/api/kpis")  →    routes/api.py       →    services/kpis.py     →    sales_transactions
fetch("/api/finance/monthly")                →    services/finance.py  →    financial_transactions
fetch("/api/inventory/alerts")               →    services/inventory.py →   inventory
        │
        └─ Chart.js renders into <canvas>
```

- Every page loads its data with `Promise.all` so the API calls run in parallel.
- Chart instances are tracked and destroyed before re-rendering, preventing canvas leaks.
- Loading states are visible immediately (skeleton shimmer), so the page never looks frozen.

## 6. Charts

Chart.js 4.4.7 is **bundled locally** (`frontend/static/js/vendor/chart.umd.js`) rather than loaded from a CDN. The interface therefore works offline, in the sandboxed preview, and on a machine with no internet — and the version is pinned in the repository.

`js/charts.js` provides four reusable helpers with a shared enterprise style:

| Helper | Used for |
|--------|----------|
| `line()` | Revenue trend |
| `bar()` (vertical & horizontal) | Orders trend, revenue by category, stock by warehouse, expenses by category |
| `doughnut()` | Category mix, order status, stock status |
| `combo()` | Income vs expenditure vs profit (bars + profit line) |

All tooltips format currency in ZAR (`R 1 234,56`) and use `en-ZA` number formatting.

## 7. Responsive behaviour

| Breakpoint | Behaviour |
|-----------|-----------|
| > 1280 px | 4-column KPI grids, two-column chart layouts |
| ≤ 1280 px | 6-column grids become 3 columns |
| ≤ 1100 px | KPI grids become 2 columns; chart rows stack |
| ≤ 980 px | Sidebar always collapsed to the icon rail; landing/login panels stack |
| ≤ 760 px | Single-column content, compact KPI values, user metadata hidden |
| ≤ 520 px | Sidebar becomes an off-canvas drawer with a backdrop |

Tables scroll horizontally inside their cards rather than breaking the layout, and every chart is `responsive: true` with `maintainAspectRatio: false`.

## 8. Accessibility & polish

- Semantic landmarks: `<aside>` for navigation, `<header>`, `<main>`, `<nav>`.
- `aria-label` on every chart canvas describing what it shows.
- `aria-expanded` on the navigation toggle; icon-only buttons carry `aria-label`.
- Visible focus rings on inputs and buttons; 4.5:1 contrast on body text.
- Money uses tabular numerals so columns line up when scrolling.
- A print stylesheet hides the sidebar, topbar and filters so reports print cleanly.

## 9. How to run

```bash
cd enterprise-knowledge-business-intelligence
pip install -r requirements.txt
python database/seed/seed_all.py        # if not already seeded
python backend/run.py                   # http://127.0.0.1:5000
```

Sign in with `aisha.kamal@kamal.co.za` / `KamalAdmin@2026` (see README for all four roles).

### Screenshots

```bash
pip install playwright && playwright install chromium
python scripts/capture_screenshots.py
```

Captures all five module pages, the login screen and a mobile dashboard into `screenshots/`.

## 10. Testing

```bash
pytest            # 88 tests (41 API + 32 page + data checks)
```

Page tests cover:

- every module page renders for all four roles;
- role-restricted pages return 403 for the wrong roles;
- each page contains the chart canvases it needs;
- the sidebar lists all eight modules;
- Chart.js is served locally (no CDN dependency);
- the API endpoints behind every chart return `success: true`.

## 11. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| Charts stay on “Loading…” | A JavaScript error or an API 401 | Open the browser console; sign in again if the session expired |
| Blank page after login | Static assets not served | Check the app is started from the project root (`python backend/run.py`) |
| Sidebar stuck collapsed | Stored preference | Click ☰ to toggle, or clear `ekbi.sidebar` in `localStorage` |
| Numbers show as `NaN` | Endpoint returned an unexpected shape | Check `/api/...` directly in the browser |
| Mobile menu does not close | Backdrop click | Choose a link; the drawer closes on navigation |

## 12. Phase 5 exit criteria

- [x] Dark navy / white / blue enterprise theme implemented
- [x] Collapsible sidebar with role-aware navigation
- [x] KPI cards with ZAR formatting and ▲/▼ trend indicators
- [x] Chart.js visualisations for modules A–E (11 charts total)
- [x] Responsive tables with horizontal scrolling and status badges
- [x] Mobile layout implemented and tested at 390 px
- [x] Chart.js bundled locally — no CDN dependency
- [x] 32 page tests passing (88 tests in total)
- [x] Live server verified over HTTP for every page
- [ ] Screenshots captured with `scripts/capture_screenshots.py` on your machine
- [ ] You review the interface and confirm → unlocks Phase 6 (BI & analytics)

---

*Phase 6 preview: analytical SQL library in `database/queries/`, Pandas/NumPy scripts and a Jupyter notebook in `analytics/`, CSV exports for Power BI, and the Power Query + DAX measures documentation in `powerbi/`.*
