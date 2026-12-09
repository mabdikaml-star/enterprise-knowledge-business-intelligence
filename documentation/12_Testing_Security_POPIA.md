# Phase 9 — Testing, Security & POPIA Review

> **Status:** Complete
> **Evidence:** 188 automated tests · 88% backend line coverage · OWASP-aligned review · POPIA condition mapping

---

## 1. Test results

| Suite | File | Tests | Focus |
|-------|------|------:|-------|
| Phase 4 | `tests/test_phase4_api.py` | 41 | API contract, RBAC, department scoping, reconciliation |
| Phase 5 | `tests/test_phase5_pages.py` | 32 | Page rendering per role, 403s, chart canvases, sidebar |
| Phase 7 | `tests/test_phase7_knowledge.py` | 36 | Document-level access control, search, upload, versioning |
| Phase 8 | `tests/test_phase8_dss_reports.py` | 35 | Rule output structure, report formats, scoped exports |
| Phase 9 | `tests/test_phase9_security.py` | 29 | Headers, sessions, CSRF, injection, upload hardening |
| **Total** | | **188** | **all passing** |

```bash
python -m pytest                 # 188 passed in ~75s
python -m pytest --cov=backend   # 88% total line coverage
```

### Coverage by area

| Area | Coverage | Note |
|------|---------:|------|
| Routes (API, DSS, reports, pages) | 84–100% | `reports.py` and `dss.py` fully covered |
| Services (business logic) | 77–98% | `formatting.py` is lower because its date helpers are exercised indirectly by the UI |
| Models | 93–100% | declarative; little logic to test |
| App factory & config | 89–93% | error handlers and CLI command partly manual |

The tests are **integration tests by design**: they run the real Flask app against
a private copy of the seeded database, which is how the RBAC and reconciliation
claims are actually proven rather than asserted.

---

## 2. Test design decisions

| Decision | Rationale |
|----------|-----------|
| Per-test database copy | Tests never mutate development data and always start from the known seed state |
| Per-test upload folder | Upload tests cannot write into the seeded document bodies |
| Fresh client per role | A single session cannot switch users, so role tests use separate clients |
| Reconciliation assertions | Revenue and order counts are asserted in the API, analytics and notebook — three independent consumers |
| Negative tests for access control | Denial is tested explicitly (403/404), not just "it worked for Admin" |
| OWASP-mapped security tests | Each test documents the attack class it defends against |

---

## 3. Security review (OWASP Top 10, 2021)

| OWASP risk | Status | How it is addressed | Evidence |
|------------|:------:|---------------------|----------|
| **A01 Broken access control** | ✅ | Role decorators on every endpoint; document-level access policy; denied documents return 404; department scope derived from the session, never a parameter | `test_phase9_security.py`, `test_phase7_knowledge.py` |
| **A02 Cryptographic failures** | ✅ | Passwords hashed with Werkzeug (PBKDF2/scrypt); session cookie `HttpOnly`, `SameSite=Lax`, `Secure` in production; no credentials in code or logs | `test_passwords_are_hashed_not_stored_in_clear`, `test_session_cookie_is_httponly_and_samesite` |
| **A03 Injection** | ✅ | All SQL uses bound parameters (SQLAlchemy `text()` with `:params`); no string concatenation of user input; injection payloads return zero rows | `test_search_rejects_sql_injection_patterns` |
| **A04 Insecure design** | ✅ | Threat model documented per module; upload allow-list; 5 MB limit; role matrix enforced server-side | Phase 7 & 8 docs |
| **A05 Security misconfiguration** | ✅ | Security headers (CSP, nosniff, referrer policy, permissions policy); clickjacking protection outside development; JSON error handlers that never leak tracebacks | `test_security_headers_are_present`, `test_error_responses_do_not_expose_tracebacks` |
| **A06 Vulnerable & outdated components** | ⚠️ | Dependencies pinned in `requirements.txt`; no CDN scripts (Chart.js is vendored locally). Automated dependency scanning is a deployment task | `requirements.txt`, §6 |
| **A07 Identification & authentication failures** | ✅ / ⚠️ | Session lifetime 8 h, secure cookies, generic login errors. **No rate limiting in application code** — expected at the reverse proxy (see §6) | Phase 4 auth tests |
| **A08 Software & data integrity failures** | ✅ | Uploads stored under server-generated names (UUID), never the client filename; report definitions are code, not editable spreadsheets | `test_uploaded_filename_cannot_escape_the_upload_folder` |
| **A09 Security logging & monitoring failures** | ✅ | Audit trail for logins, document access, uploads and report downloads; access log queryable by role | `test_upload_writes_an_audit_entry`, `test_download_writes_an_audit_entry` |
| **A10 Server-side request forgery** | ✅ | The application makes no outbound requests; no user-supplied URLs are fetched | n/a |

### Additional hardening in this phase

* `Content-Security-Policy` with `object-src 'none'` and no external origins
  (the front-end is fully self-hosted, which is why the CSP can be strict).
* `Cache-Control: no-store` on every `/api/` response so stale analytical data
  is never served from a browser cache.
* `413 Payload Too Large` handler so an oversized upload returns a clean JSON
  error instead of a framework page.
* Framing protection is **environment-aware**: production sends
  `X-Frame-Options: DENY` and `frame-ancestors 'none'`; development allows
  embedding so the demo can run in a preview pane.

---

## 4. POPIA compliance review

The Protection of Personal Information Act (Act 4 of 2013) sets eight conditions
for lawful processing. The system is a synthetic portfolio build, so this is a
**design-level** compliance mapping — the kind of analysis an Information
Officer would ask for before a real deployment.

| Condition | What POPIA requires | How the system addresses it |
|-----------|--------------------|-----------------------------|
| **1. Accountability** | The responsible party must be able to demonstrate compliance | Audit trail records who did what, when, from where; every report download is logged; document access is logged with IP address |
| **2. Processing limitation** | Personal information may only be processed for a specific, lawful purpose | Data collected is limited to what the business processes need (customers, users, suppliers); no sensitive personal information (race, health, religion, biometrics) is stored |
| **3. Purpose specification** | The purpose must be defined and communicated | Documented per module in `01_Requirements_Analysis.md`; the document register states why each document exists |
| **4. Further processing limitation** | Information may not be reused for an incompatible purpose | Analytics and DSS reuse operational data for the same management purpose; no onward selling or sharing of data |
| **5. Information quality** | The responsible party must take reasonable steps to ensure the information is complete, accurate and up to date | Automated quality checks (completeness, validity, consistency, uniqueness, integrity, timeliness) in `05_data_quality.sql` and `analytics/outputs/data_quality_report.csv`; DSS raises a `data_quality` finding when a check fails |
| **6. Openness** | Data subjects must be aware of the processing | Documented in the requirements analysis and the data dictionary; the fictional-company note makes the synthetic nature explicit |
| **7. Security safeguards** | Appropriate, reasonable technical and organisational measures | RBAC, document-level access control, hashed passwords, secure session cookies, CSRF protection, CSP and security headers, audit logging, upload restrictions, no plaintext secrets |
| **8. Data subject participation** | Data subjects may access, correct or delete their information | Not exercised in the demo (no real data subjects); the architecture supports correction through the owner/document model, and retention dates support deletion scheduling |

### Retention and deletion

Documents carry `retention_until`. The DSS flags documents approaching their
retention date, and the Knowledge Portal surfaces the remaining days in the
detail drawer. Deliberately, the system **flags rather than deletes**: disposal
of a record is a decision that must be recorded, not an automatic side effect.

### What is explicitly out of scope

* Real employee or customer data — the dataset is synthetic (see
  `06_Sample_Data.md`).
* Cross-border transfer, direct marketing, and unique-identifier processing —
  none of these activities occur in the system.
* Formal Information Officer registration and PAIA manuals — organisational
  matters outside a software portfolio project.

---

## 5. Residual risks and production recommendations

| Risk | Current state | Production action |
|------|---------------|-------------------|
| Brute-force login | No application rate limiting | Add `flask-limiter` or enforce at nginx (`limit_req`) |
| Session storage | Signed cookie session | Move to server-side sessions (Redis/DB) for revocation |
| Secrets | `.env` with `SECRET_KEY` | Use a secrets manager; rotate on deployment |
| Database | SQLite | PostgreSQL with a least-privilege application role, TLS, automated backups |
| Dependency vulnerabilities | Pinned versions | Enable Dependabot / `pip-audit` in CI |
| Transport | HTTP in development | TLS termination at the reverse proxy; HSTS enabled there |
| Monitoring | Audit log in the database | Ship logs to a central system; alert on failed-login spikes |
| Backups | None | Nightly `pg_dump` with tested restore |

---

## 6. How to reproduce

```bash
# 1. Full suite
python -m pytest

# 2. Coverage
python -m pytest --cov=backend --cov-report=term-missing

# 3. Security tests only
python -m pytest tests/test_phase9_security.py -v

# 4. Confirm the SQL library still runs
for f in database/queries/0*.sql; do sqlite3 ekbi.db < "$f" > /dev/null && echo "OK $f"; done
```

---

## 7. Academic note

Testing is where the project's claims become evidence. The permission matrix is
not a diagram — it is 40+ assertions that a Department Employee cannot read
another department's data. The reconciliation claim is not a slogan — it is an
assertion that three independent consumers return the same R 41 570 029.34. And
the POPIA mapping is not a compliance sticker: it identifies what the system
does (security safeguards, accountability, information quality) and what it
deliberately does not do (automatic deletion, real data subjects), which is a
more defensible position than claiming blanket compliance.
