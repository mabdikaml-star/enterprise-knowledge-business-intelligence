-- ============================================================================
-- EKBI — Kamal Wholesale Ltd
-- 04 · Knowledge usage & governance  (Modules F and H)
-- ----------------------------------------------------------------------------
-- Works on SQLite and PostgreSQL.
-- ============================================================================

-- 1. Document library summary ----------------------------------------------
SELECT
    COUNT(*)                                              AS documents,
    COUNT(DISTINCT document_category_id)                  AS categories,
    COUNT(DISTINCT department_id)                         AS departments,
    SUM(CASE WHEN lifecycle_status = 'Approved' THEN 1 ELSE 0 END)  AS approved,
    SUM(CASE WHEN lifecycle_status = 'Draft' THEN 1 ELSE 0 END)     AS drafts,
    SUM(CASE WHEN lifecycle_status = 'Archived' THEN 1 ELSE 0 END)  AS archived,
    ROUND(AVG(version_number), 2)                         AS avg_versions
FROM documents;

-- 2. Documents by access level (POPIA access control) ----------------------
SELECT
    access_level,
    COUNT(*)                        AS documents,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM documents
GROUP BY access_level
ORDER BY documents DESC;

-- 3. Most-accessed documents ------------------------------------------------
SELECT
    d.document_number,
    d.title,
    dc.category_name,
    d.access_level,
    COUNT(l.access_id)                                        AS accesses,
    SUM(CASE WHEN l.access_type = 'Download' THEN 1 ELSE 0 END) AS downloads,
    MAX(l.accessed_at)                                        AS last_accessed
FROM documents d
JOIN document_categories dc ON dc.document_category_id = d.document_category_id
LEFT JOIN document_access_log l ON l.document_id = d.document_id
GROUP BY d.document_id, d.document_number, d.title, dc.category_name, d.access_level
ORDER BY accesses DESC
LIMIT 10;

-- 4. Knowledge usage by category -------------------------------------------
SELECT
    dc.category_name,
    COUNT(DISTINCT d.document_id)                     AS documents,
    COUNT(l.access_id)                                AS accesses,
    ROUND(COUNT(l.access_id) * 1.0 / COUNT(DISTINCT d.document_id), 1) AS accesses_per_document
FROM document_categories dc
LEFT JOIN documents d ON d.document_category_id = dc.document_category_id
LEFT JOIN document_access_log l ON l.document_id = d.document_id
GROUP BY dc.document_category_id, dc.category_name
ORDER BY accesses DESC;

-- 5. Tag usage --------------------------------------------------------------
SELECT
    t.tag_name,
    COUNT(m.document_id) AS documents
FROM document_tags t
LEFT JOIN document_tag_map m ON m.tag_id = t.tag_id
GROUP BY t.tag_id, t.tag_name
ORDER BY documents DESC, t.tag_name;

-- 6. Documents nearing their retention date --------------------------------
-- Retention dates within 12 months of the reference date (2026-12-09).
SELECT
    document_number,
    title,
    department_id,
    retention_until,
    CAST(julianday(retention_until) - julianday('2026-12-09') AS INTEGER) AS days_remaining
FROM documents
WHERE retention_until IS NOT NULL
  AND retention_until <= date('2026-12-09', '+12 months')
ORDER BY retention_until;

-- 7. Audit activity by action ----------------------------------------------
SELECT
    action,
    COUNT(*)                 AS events,
    MIN(created_at)          AS first_occurred,
    MAX(created_at)          AS last_occurred
FROM audit_log
GROUP BY action
ORDER BY events DESC;

-- 8. Failed login attempts (security monitoring) ---------------------------
SELECT
    action,
    COUNT(*)        AS attempts,
    MIN(created_at) AS first_attempt,
    MAX(created_at) AS last_attempt
FROM audit_log
WHERE action = 'LOGIN_FAILED'
GROUP BY action;

-- 9. User activity summary -------------------------------------------------
SELECT
    u.employee_number,
    u.first_name || ' ' || u.last_name AS full_name,
    u.role,
    COUNT(a.audit_id)                  AS audit_events,
    MAX(a.created_at)                  AS last_activity
FROM users u
LEFT JOIN audit_log a ON a.user_id = u.user_id
GROUP BY u.user_id, u.employee_number, u.first_name, u.last_name, u.role
ORDER BY audit_events DESC;
