# Phase 10 — Deployment & Handover Guide

> **Status:** Complete
> **Audience:** anyone who wants to run EKBI locally, demo it, or deploy it to a server

---

## 1. Prerequisites

| Requirement | Version | Notes |
|-------------|---------|-------|
| Python | 3.11+ (developed on 3.13) | `python3 --version` |
| pip | latest | `python -m pip install --upgrade pip` |
| SQLite | 3.35+ | bundled with Python; used for local runs |
| PostgreSQL (optional) | 15+ | only needed for the production path |
| Power BI Desktop (optional) | current | to open the CSV datasets and rebuild the model |

No Node.js, no build step — the front-end is vanilla HTML/CSS/JS with Chart.js
vendored locally.

---

## 2. Local development (5 minutes)

```bash
# 1. Get the code
git clone <your-repo-url>
cd enterprise-knowledge-business-intelligence

# 2. Isolated environment
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

# 3. Dependencies
pip install -r requirements.txt

# 4. Database + ~52 000 rows of South African sample data
python database/seed/seed_all.py
#    -> creates ekbi.db and backend/uploads/documents/*.txt
#    -> prints a summary ending with the demo logins

# 5. Confirm the data is sound
sqlite3 -header -column ekbi.db < database/queries/sanity_checks.sql

# 6. Run
python backend/run.py
#    -> http://127.0.0.1:5000
```

Sign in with any of the demo accounts printed by the seed script:

| Role | Email | Password |
|------|-------|----------|
| Administrator | aisha.kamal@kamal.co.za | `KamalAdmin@2026` |
| Management | thabo.mokoena@kamal.co.za | `KamalManage@2026` |
| Analyst | lerato.molefe@kamal.co.za | `KamalAnalyst@2026` |
| Department Employee | naledi.khumalo@kamal.co.za | `KamalStaff@2026` |

### Verify everything works

```bash
pytest                                    # 188 tests
python analytics/scripts/run_analytics.py # reconciliation + charts + Power BI datasets
```

The analytics script prints a reconciliation block that must read
`R 41 570 029.34 / 10 256` — the same figures as the dashboard.

---

## 3. Configuration

Copy `.env.example` to `.env` and adjust. Every value has a working default for
local development.

| Variable | Purpose | Production guidance |
|----------|---------|---------------------|
| `SECRET_KEY` | Session signing | **Required.** Generate: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `FLASK_ENV` | `development` / `testing` / `production` | `production` |
| `DATABASE_URL` | SQLAlchemy URL | PostgreSQL URL with a least-privilege user |
| `WTF_CSRF_ENABLED` | CSRF protection | Keep `1` |
| `EKBI_ALLOW_FRAMING` | Allow embedding in an iframe | Keep `0`; only used for demo panes |
| `EKBI_UPLOAD_FOLDER` | Document storage (optional) | A persistent volume outside the web root |

`SECRET_KEY` defaults to a development value; the app prints a warning if it is
still in use outside testing. **Never deploy with the default.**

### One-click demo sign-in (development only)

`/auth/demo-login` signs the visitor in as the seeded Administrator without a
password, so a reviewer can open the preview and see the system immediately. The
route returns **404 unless `DEBUG` is on**, and it writes `DEMO_LOGIN` to the
audit trail. It cannot be used against a production deployment.

---

## 4. Switching to PostgreSQL

The schema in `database/schema/schema.sql` is the primary (PostgreSQL) definition;
`schema_sqlite.sql` mirrors it for local runs.

```bash
# 1. Create the database and a least-privilege role
sudo -u postgres psql -c "CREATE DATABASE kamal_ekbi;"
sudo -u postgres psql -c "CREATE USER ekbi_user WITH PASSWORD 'change-me';"
sudo -u postgres psql -c "GRANT ALL PRIVILEGES ON DATABASE kamal_ekbi TO ekbi_user;"

# 2. Apply the schema
psql -U postgres -d kamal_ekbi -f database/schema/schema.sql

# 3. Point the app at it
echo 'DATABASE_URL=postgresql://ekbi_user:change-me@localhost:5432/kamal_ekbi' >> .env
```

Notes:

* The analytical SQL in `database/queries/` uses the portable
  `substr(CAST(col AS TEXT), 1, 7)` idiom, so the same files run on both engines.
* `printf()` appears in one report query for zero-padded month keys. Replace it
  with `to_char(..., 'YYYY-MM')` if you port the reports to PostgreSQL — or keep
  SQLite for the report layer and PostgreSQL for the operational database.
* SQLite is genuinely adequate for a single-user demo; PostgreSQL earns its place
  with concurrent users, backups and row-level security.

---

## 5. Production deployment (gunicorn + nginx)

```bash
# On the server
sudo apt update && sudo apt install -y python3-venv nginx
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt gunicorn

# 1. Environment
cp .env.example .env
#    set FLASK_ENV=production, SECRET_KEY, DATABASE_URL

# 2. Load data (or restore a dump)
python database/seed/seed_all.py

# 3. systemd unit: /etc/systemd/system/ekbi.service
[Unit]
Description=EKBI (Kamal Wholesale Ltd)
After=network.target

[Service]
User=ekbi
WorkingDirectory=/opt/ekbi
EnvironmentFile=/opt/ekbi/.env
ExecStart=/opt/ekbi/venv/bin/gunicorn -w 3 -b 127.0.0.1:8000 "backend.app:create_app('production')"
Restart=always

[Install]
WantedBy=multi-user.target
```

```nginx
# /etc/nginx/sites-available/ekbi
server {
    listen 80;
    server_name ekbi.example.co.za;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 8m;
    }

    # Rate-limit the login endpoint (application has no built-in limiter)
    location /auth/login {
        limit_req zone=login burst=5 nodelay;
        proxy_pass http://127.0.0.1:8000;
        include /etc/nginx/proxy_params;
    }
}
```

Add the matching `limit_req_zone` in the `http` block:

```nginx
limit_req_zone $binary_remote_addr zone=login:10m rate=10r/m;
```

Then enable TLS (Certbot is the quickest path) — `ProductionConfig` already sets
`SESSION_COOKIE_SECURE = True`, so cookies will only be sent over HTTPS.

### Hardening checklist for go-live

- [ ] `SECRET_KEY` generated and stored outside the repository
- [ ] `FLASK_ENV=production`
- [ ] TLS enabled; HSTS added at the proxy
- [ ] Login rate limiting active
- [ ] PostgreSQL role limited to the `kamal_ekbi` database
- [ ] Nightly `pg_dump` with a tested restore
- [ ] Upload folder on a persistent volume, excluded from backups of code
- [ ] `pip-audit` or Dependabot enabled
- [ ] Logs shipped off-box; alert on spikes in failed logins
- [ ] Demo accounts disabled or re-passworded

---

## 5b. Stand-alone dashboard (no server)

If you need to show the numbers without running anything — a demo on someone
else's laptop, an email attachment, a printed appendix — build the static
snapshot:

```bash
python scripts/build_static_dashboard.py
# -> ekbi-dashboard.html   (one file, ~27 KB, no JavaScript, no network)
```

It embeds the real figures and inline SVG charts, so it opens from a file
manager or email client. It is a snapshot: regenerate it after the data changes.
The interactive modules (knowledge portal uploads, DSS filters, report downloads)
still require the running application.

## 6. Rebuilding from scratch

The database and the generated artefacts are disposable — that is deliberate, so
a reviewer can always reproduce the demo.

```bash
# Database + document bodies
rm -f ekbi.db && rm -rf backend/uploads/documents
python database/seed/seed_all.py

# Analytics outputs, charts and Power BI datasets
python analytics/scripts/run_analytics.py

# Tests
pytest
```

`ekbi.db`, `analytics/outputs/*`, `backend/uploads/*` and `*.pbix` are all
git-ignored for this reason.

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `ekbi.db not found` when running tests | Seed not loaded | `python database/seed/seed_all.py` |
| `TemplateNotFound` | App started from the wrong directory | Run from the project root, or use `python backend/run.py` |
| Downloads 404 in the Knowledge Portal | Upload folder missing | Re-run the seed script (it writes the document bodies) |
| Charts do not render | A browser extension or CSP violation | Check the console; Chart.js is vendored, no network needed |
| `no space left on device` during tests | `/tmp` is a small tmpfs | `pytest --basetemp=.pytest_tmp` |
| Revenue figures differ from the docs | Seed was regenerated with a different seed | Rebuild with the default seed (`20260101`) |
| Power BI shows 15% too much revenue | Used `total_amount` instead of `subtotal` | Revenue excludes VAT — see `powerbi/README.md` |

---

## 8. Repository handover

The repository package is prepared with `scripts/package_repo.sh`. It produces a
clean zip that excludes local databases, uploaded documents, caches, coverage
files and Power BI binaries — everything a fresh clone can regenerate.

```bash
bash scripts/package_repo.sh
# -> dist/ekbi-repository-<timestamp>.zip
```

Recommended first commit message set (conventional commits):

```
feat: database schema and sample data (phases 2-3)
feat: Flask API with RBAC and audit trail (phase 4)
feat: enterprise front-end and dashboards (phase 5)
feat: SQL analytics, Pandas pack and Power BI model (phase 6)
feat: knowledge portal with document-level access control (phase 7)
feat: decision support system and reports centre (phase 8)
test: security and compliance suite (phase 9)
docs: deployment and handover guide (phase 10)
```

---

## 9. Academic note

Deployment is part of the system, not an afterthought. This guide records the
decisions that make the project reproducible (seeded data, regenerable artefacts,
environment-driven configuration) and the security decisions that make it
deployable (secret management, TLS, rate limiting, least-privilege database
access). A portfolio project that only runs on its author's laptop is a demo; one
that another person can rebuild from a README is a system.
