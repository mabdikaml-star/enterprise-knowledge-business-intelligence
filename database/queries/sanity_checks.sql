-- ============================================================================
-- EKBI — Kamal Wholesale Ltd
-- Phase 3 sanity checks — run after `python database/seed/seed_all.py`
-- ============================================================================
-- Usage (SQLite):
--     sqlite3 -header -column ekbi.db < database/queries/sanity_checks.sql
--
-- Every query below should return sensible, non-empty results. If a check
-- returns unexpected numbers, the seed data or the schema has a problem.
-- ============================================================================

-- 1. ROW COUNTS --------------------------------------------------------------
SELECT 'departments' AS table_name, COUNT(*) AS rows FROM departments
UNION ALL SELECT 'users', COUNT(*) FROM users
UNION ALL SELECT 'customers', COUNT(*) FROM customers
UNION ALL SELECT 'suppliers', COUNT(*) FROM suppliers
UNION ALL SELECT 'product_categories', COUNT(*) FROM product_categories
UNION ALL SELECT 'products', COUNT(*) FROM products
UNION ALL SELECT 'sales_transactions', COUNT(*) FROM sales_transactions
UNION ALL SELECT 'sales_items', COUNT(*) FROM sales_items
UNION ALL SELECT 'purchase_orders', COUNT(*) FROM purchase_orders
UNION ALL SELECT 'purchase_items', COUNT(*) FROM purchase_items
UNION ALL SELECT 'inventory', COUNT(*) FROM inventory
UNION ALL SELECT 'financial_transactions', COUNT(*) FROM financial_transactions
UNION ALL SELECT 'budgets', COUNT(*) FROM budgets
UNION ALL SELECT 'documents', COUNT(*) FROM documents
UNION ALL SELECT 'document_versions', COUNT(*) FROM document_versions
UNION ALL SELECT 'document_access_log', COUNT(*) FROM document_access_log
UNION ALL SELECT 'audit_log', COUNT(*) FROM audit_log;

-- 2. HEADLINE KPIs -----------------------------------------------------------
-- Revenue is reported excluding VAT (accounting basis).
SELECT
    (SELECT COUNT(*) FROM sales_transactions WHERE status = 'Completed')          AS completed_sales,
    (SELECT ROUND(SUM(subtotal), 2) FROM sales_transactions WHERE status='Completed') AS revenue_ex_vat,
    (SELECT ROUND(SUM(total_amount), 2) FROM sales_transactions WHERE status='Completed') AS revenue_incl_vat,
    (SELECT ROUND(SUM(amount), 2) FROM financial_transactions WHERE category = 'Cost of Goods Sold') AS cogs,
    (SELECT ROUND(SUM(amount), 2) FROM financial_transactions
      WHERE transaction_type='Expense' AND category <> 'Cost of Goods Sold')      AS operating_expenses;

-- 3. DATA INTEGRITY ----------------------------------------------------------
-- Each of these must return 0.
SELECT
    (SELECT COUNT(*) FROM sales_transactions st
      WHERE ABS(st.subtotal - (SELECT SUM(line_total) FROM sales_items si
                               WHERE si.sale_id = st.sale_id)) > 0.05)  AS sales_with_wrong_subtotal,
    (SELECT COUNT(*) FROM sales_transactions
      WHERE ABS(vat_amount - ROUND(subtotal * 0.15, 2)) > 0.02)          AS sales_with_wrong_vat,
    (SELECT COUNT(*) FROM sales_transactions
      WHERE ABS(total_amount - (subtotal + vat_amount)) > 0.02)          AS sales_with_wrong_total,
    (SELECT COUNT(*) FROM sales_transactions st
      WHERE NOT EXISTS (SELECT 1 FROM sales_items si WHERE si.sale_id = st.sale_id)) AS sales_without_items,
    (SELECT COUNT(*) FROM financial_transactions WHERE amount <= 0)      AS non_positive_amounts,
    (SELECT COUNT(*) FROM inventory WHERE quantity_on_hand < 0)          AS negative_stock;

-- 4. SALES PATTERNS ----------------------------------------------------------
-- December should be the strongest month (festive season); June/July the weakest.
SELECT substr(sale_date, 1, 7) AS month,
       COUNT(*)                AS sales,
       ROUND(SUM(subtotal), 2) AS revenue_ex_vat
FROM sales_transactions
WHERE status = 'Completed'
GROUP BY month
ORDER BY month;

-- Top 10 products by revenue — should be everyday staples, not random noise.
SELECT p.product_name, c.category_name,
       SUM(si.quantity) AS units_sold,
       ROUND(SUM(si.line_total), 2) AS revenue
FROM sales_items si
JOIN sales_transactions st ON st.sale_id = si.sale_id
JOIN products p            ON p.product_id = si.product_id
JOIN product_categories c  ON c.category_id = p.category_id
WHERE st.status = 'Completed'
GROUP BY p.product_id, p.product_name, c.category_name
ORDER BY revenue DESC
LIMIT 10;

-- 5. INVENTORY ALERTS --------------------------------------------------------
-- Should show a handful of low-stock and out-of-stock lines for the demo.
SELECT stock_status, COUNT(*) AS lines
FROM v_inventory_status
GROUP BY stock_status
ORDER BY lines DESC;

SELECT sku, product_name, warehouse_location, quantity_on_hand, stock_status
FROM v_inventory_status
WHERE stock_status <> 'In Stock'
ORDER BY stock_status, product_name;

-- 6. SUPPLIER PERFORMANCE ----------------------------------------------------
-- Late deliveries = actual delivery after the expected date.
SELECT s.supplier_name,
       COUNT(po.purchase_order_id)                AS orders,
       ROUND(SUM(po.total_amount), 2)             AS total_spend,
       SUM(CASE WHEN po.actual_delivery_date > po.expected_delivery_date
                THEN 1 ELSE 0 END)                AS late_deliveries,
       ROUND(AVG(CASE WHEN po.actual_delivery_date > po.expected_delivery_date
                      THEN 1.0 ELSE 0.0 END) * 100, 1) AS late_percentage
FROM suppliers s
JOIN purchase_orders po ON po.supplier_id = s.supplier_id
WHERE po.status = 'Received'
GROUP BY s.supplier_id, s.supplier_name
ORDER BY total_spend DESC;

-- 7. KNOWLEDGE MANAGEMENT ----------------------------------------------------
-- Most-accessed documents — feeds the "knowledge use" analytics in Phase 6.
SELECT d.title,
       COUNT(l.access_id)                  AS accesses,
       SUM(CASE WHEN l.access_type='Download' THEN 1 ELSE 0 END) AS downloads
FROM documents d
LEFT JOIN document_access_log l ON l.document_id = d.document_id
GROUP BY d.document_id, d.title
ORDER BY accesses DESC
LIMIT 10;

-- Documents per access level — POPIA access-control check.
SELECT access_level, COUNT(*) AS documents
FROM documents
GROUP BY access_level;

-- 8. BUDGET VS ACTUAL --------------------------------------------------------
-- Operating expenses are budgeted per department and month.
SELECT b.department_id, b.category,
       ROUND(SUM(b.budgeted_amount), 2)                AS budgeted,
       ROUND(SUM(f.amount), 2)                         AS actual,
       ROUND(SUM(f.amount) - SUM(b.budgeted_amount), 2) AS variance
FROM budgets b
JOIN financial_transactions f
  ON f.department_id = b.department_id
 AND f.category = b.category
 AND CAST(strftime('%Y', f.transaction_date) AS INTEGER) = b.budget_year
 AND CAST(strftime('%m', f.transaction_date) AS INTEGER) = b.budget_month
WHERE f.transaction_type = 'Expense'
GROUP BY b.department_id, b.category
ORDER BY b.department_id, b.category;
