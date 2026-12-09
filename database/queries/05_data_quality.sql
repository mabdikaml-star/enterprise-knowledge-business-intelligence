-- ============================================================================
-- EKBI — Kamal Wholesale Ltd
-- 05 · Information-quality checks
-- ----------------------------------------------------------------------------
-- Implements the quality dimensions described in
-- documentation/03_IKM_and_BI_Framework.md:
--   completeness · validity · consistency · uniqueness · timeliness
-- Every query returns a result set; a non-zero "issues" column is a finding.
-- ============================================================================

-- 1. Completeness: missing reference data ----------------------------------
SELECT 'Customers without an e-mail address' AS check_name,
       COUNT(*) AS issues
FROM customers WHERE email IS NULL OR email = ''
UNION ALL
SELECT 'Suppliers without an e-mail address', COUNT(*)
FROM suppliers WHERE email IS NULL OR email = ''
UNION ALL
SELECT 'Products without a cost price', COUNT(*)
FROM products WHERE cost_price IS NULL
UNION ALL
SELECT 'Sales without a customer', COUNT(*)
FROM sales_transactions WHERE customer_id IS NULL
UNION ALL
SELECT 'Documents without a retention date', COUNT(*)
FROM documents WHERE retention_until IS NULL;

-- 2. Validity: values outside the permitted domain -------------------------
SELECT 'Sales with an invalid status' AS check_name, COUNT(*) AS issues
FROM sales_transactions
WHERE status NOT IN ('Completed','Pending','Cancelled','Returned')
UNION ALL
SELECT 'Sales with a negative subtotal', COUNT(*)
FROM sales_transactions WHERE subtotal < 0
UNION ALL
SELECT 'Sales with VAT not equal to 15%', COUNT(*)
FROM sales_transactions WHERE ABS(vat_amount - ROUND(subtotal * 0.15, 2)) > 0.02
UNION ALL
SELECT 'Sales where total <> subtotal + VAT', COUNT(*)
FROM sales_transactions WHERE ABS(total_amount - (subtotal + vat_amount)) > 0.02
UNION ALL
SELECT 'Financial transactions that are not positive', COUNT(*)
FROM financial_transactions WHERE amount <= 0
UNION ALL
SELECT 'Inventory with negative stock', COUNT(*)
FROM inventory WHERE quantity_on_hand < 0
UNION ALL
SELECT 'Budgets with an invalid month', COUNT(*)
FROM budgets WHERE budget_month < 1 OR budget_month > 12;

-- 3. Consistency: cross-field and cross-table rules ------------------------
SELECT 'Sales where subtotal does not equal the sum of the lines' AS check_name, COUNT(*) AS issues
FROM sales_transactions st
WHERE ABS(st.subtotal - (SELECT SUM(line_total) FROM sales_items si
                         WHERE si.sale_id = st.sale_id)) > 0.05
UNION ALL
SELECT 'Products whose cost price exceeds the selling price', COUNT(*)
FROM products WHERE cost_price > unit_price
UNION ALL
SELECT 'Inventory lines for inactive products', COUNT(*)
FROM inventory i JOIN products p ON p.product_id = i.product_id
WHERE p.is_active = 0
UNION ALL
SELECT 'Sales recorded by a user who is inactive', COUNT(*)
FROM sales_transactions st JOIN users u ON u.user_id = st.sold_by_user_id
WHERE u.is_active = 0;

-- 4. Uniqueness: duplicate business keys -----------------------------------
SELECT 'Duplicate customer codes' AS check_name, COUNT(*) AS issues
FROM (SELECT customer_code FROM customers GROUP BY customer_code HAVING COUNT(*) > 1)
UNION ALL
SELECT 'Duplicate SKUs', COUNT(*)
FROM (SELECT sku FROM products GROUP BY sku HAVING COUNT(*) > 1)
UNION ALL
SELECT 'Duplicate sale numbers', COUNT(*)
FROM (SELECT sale_number FROM sales_transactions GROUP BY sale_number HAVING COUNT(*) > 1)
UNION ALL
SELECT 'Duplicate e-mail addresses', COUNT(*)
FROM (SELECT email FROM users GROUP BY email HAVING COUNT(*) > 1);

-- 5. Referential integrity: orphaned rows ----------------------------------
SELECT 'Sales items without a parent sale' AS check_name, COUNT(*) AS issues
FROM sales_items si LEFT JOIN sales_transactions st ON st.sale_id = si.sale_id
WHERE st.sale_id IS NULL
UNION ALL
SELECT 'Purchase items without a parent order', COUNT(*)
FROM purchase_items pi LEFT JOIN purchase_orders po ON po.purchase_order_id = pi.purchase_order_id
WHERE po.purchase_order_id IS NULL
UNION ALL
SELECT 'Documents without an owner', COUNT(*)
FROM documents d LEFT JOIN users u ON u.user_id = d.owner_user_id
WHERE u.user_id IS NULL
UNION ALL
SELECT 'Access log entries without a document', COUNT(*)
FROM document_access_log l LEFT JOIN documents d ON d.document_id = l.document_id
WHERE d.document_id IS NULL;

-- 6. Timeliness: stale data ------------------------------------------------
SELECT 'Products with no sale in the last 90 days' AS check_name, COUNT(*) AS issues
FROM products p
WHERE p.is_active = 1
  AND NOT EXISTS (
      SELECT 1 FROM sales_items si
      JOIN sales_transactions st ON st.sale_id = si.sale_id
      WHERE si.product_id = p.product_id
        AND st.status = 'Completed'
        AND st.sale_date >= date('2026-11-30', '-90 days')
  )
UNION ALL
SELECT 'Inventory not counted in the last 60 days', COUNT(*)
FROM inventory
WHERE last_count_date IS NULL OR last_count_date < date('2026-11-30', '-60 days')
UNION ALL
SELECT 'Documents never accessed', COUNT(*)
FROM documents d
WHERE NOT EXISTS (SELECT 1 FROM document_access_log l WHERE l.document_id = d.document_id);

-- 7. Overall quality scorecard ---------------------------------------------
-- One row per dimension: passed / total / pass rate.
SELECT
    'Completeness' AS dimension,
    SUM(CASE WHEN email IS NOT NULL AND email <> '' THEN 1 ELSE 0 END) AS passed,
    COUNT(*) AS total,
    ROUND(SUM(CASE WHEN email IS NOT NULL AND email <> '' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS pass_rate_pct
FROM customers
UNION ALL
SELECT 'Validity', COUNT(*), (SELECT COUNT(*) FROM sales_transactions),
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM sales_transactions), 1)
FROM sales_transactions
WHERE ABS(vat_amount - ROUND(subtotal * 0.15, 2)) <= 0.02
UNION ALL
SELECT 'Consistency', COUNT(*), (SELECT COUNT(*) FROM products),
       ROUND(COUNT(*) * 100.0 / (SELECT COUNT(*) FROM products), 1)
FROM products WHERE cost_price < unit_price
UNION ALL
SELECT 'Uniqueness', COUNT(DISTINCT sku), COUNT(*),
       ROUND(COUNT(DISTINCT sku) * 100.0 / COUNT(*), 1)
FROM products;
