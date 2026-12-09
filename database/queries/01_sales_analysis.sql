-- ============================================================================
-- EKBI — Kamal Wholesale Ltd
-- 01 · Sales analysis  (Module B)
-- ----------------------------------------------------------------------------
-- Works on SQLite and PostgreSQL.
-- Run with:  sqlite3 -header -column ekbi.db < database/queries/01_sales_analysis.sql
-- ============================================================================

-- 1. Monthly revenue, orders and units --------------------------------------
SELECT
    substr(CAST(st.sale_date AS TEXT), 1, 7) AS month,
    COUNT(*)                                 AS orders,
    ROUND(SUM(st.subtotal), 2)               AS revenue_ex_vat,
    ROUND(SUM(st.total_amount), 2)           AS revenue_incl_vat
FROM sales_transactions st
WHERE st.status = 'Completed'
GROUP BY month
ORDER BY month;

-- 2. Month-on-month growth --------------------------------------------------
-- revenue and % change versus the previous month
WITH monthly AS (
    SELECT
        substr(CAST(sale_date AS TEXT), 1, 7) AS month,
        SUM(subtotal)                         AS revenue
    FROM sales_transactions
    WHERE status = 'Completed'
    GROUP BY month
)
SELECT
    month,
    ROUND(revenue, 2)                                            AS revenue,
    ROUND(LAG(revenue) OVER (ORDER BY month), 2)                 AS previous_month,
    ROUND((revenue - LAG(revenue) OVER (ORDER BY month))
          / LAG(revenue) OVER (ORDER BY month) * 100, 1)         AS mom_change_pct
FROM monthly
ORDER BY month;

-- 3. Year-on-year comparison ------------------------------------------------
WITH monthly AS (
    SELECT
        substr(CAST(sale_date AS TEXT), 1, 7) AS month,
        SUM(subtotal)                         AS revenue
    FROM sales_transactions
    WHERE status = 'Completed'
    GROUP BY month
)
SELECT
    month,
    ROUND(revenue, 2)                            AS revenue,
    ROUND(LAG(revenue, 12) OVER (ORDER BY month), 2) AS revenue_year_ago,
    ROUND((revenue - LAG(revenue, 12) OVER (ORDER BY month))
          / NULLIF(LAG(revenue, 12) OVER (ORDER BY month), 0) * 100, 1) AS yoy_change_pct
FROM monthly
ORDER BY month;

-- 4. Revenue, units and margin by category ----------------------------------
SELECT
    pc.category_name                            AS category,
    SUM(si.quantity)                            AS units_sold,
    ROUND(SUM(si.line_total), 2)                AS revenue,
    ROUND(SUM(si.quantity * p.cost_price), 2)   AS cost_of_goods,
    ROUND(SUM(si.line_total) - SUM(si.quantity * p.cost_price), 2) AS gross_profit,
    ROUND((SUM(si.line_total) - SUM(si.quantity * p.cost_price))
          / NULLIF(SUM(si.line_total), 0) * 100, 1)               AS margin_pct
FROM sales_items si
JOIN sales_transactions st ON st.sale_id = si.sale_id
JOIN products p            ON p.product_id = si.product_id
JOIN product_categories pc ON pc.category_id = p.category_id
WHERE st.status = 'Completed'
GROUP BY pc.category_id, pc.category_name
ORDER BY revenue DESC;

-- 5. Best-selling products (top 10 by revenue) -------------------------------
SELECT
    p.sku,
    p.product_name,
    pc.category_name              AS category,
    SUM(si.quantity)              AS units_sold,
    ROUND(SUM(si.line_total), 2)  AS revenue,
    ROUND((SUM(si.line_total) - SUM(si.quantity * p.cost_price))
          / NULLIF(SUM(si.line_total), 0) * 100, 1) AS margin_pct
FROM sales_items si
JOIN sales_transactions st ON st.sale_id = si.sale_id
JOIN products p            ON p.product_id = si.product_id
JOIN product_categories pc ON pc.category_id = p.category_id
WHERE st.status = 'Completed'
GROUP BY p.product_id, p.sku, p.product_name, pc.category_name
ORDER BY revenue DESC
LIMIT 10;

-- 6. Under-performing products (lowest revenue, including products with none)
SELECT
    p.sku,
    p.product_name,
    COALESCE(SUM(si.line_total), 0) AS revenue,
    COALESCE(SUM(si.quantity), 0)   AS units_sold
FROM products p
LEFT JOIN sales_items si       ON si.product_id = p.product_id
LEFT JOIN sales_transactions st ON st.sale_id = si.sale_id AND st.status = 'Completed'
GROUP BY p.product_id, p.sku, p.product_name
ORDER BY revenue ASC
LIMIT 10;

-- 7. Pareto (ABC) classification -------------------------------------------
-- A = products making up the first 80% of revenue, B = next 15%, C = the rest
WITH product_revenue AS (
    SELECT
        p.product_id, p.sku, p.product_name,
        SUM(si.line_total) AS revenue
    FROM products p
    LEFT JOIN sales_items si       ON si.product_id = p.product_id
    LEFT JOIN sales_transactions st ON st.sale_id = si.sale_id AND st.status = 'Completed'
    GROUP BY p.product_id, p.sku, p.product_name
),
ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY revenue DESC) AS rn,
           SUM(revenue) OVER ()                       AS total_revenue
    FROM product_revenue
),
cumulative AS (
    SELECT *,
           SUM(revenue) OVER (ORDER BY rn) / NULLIF(total_revenue, 0) * 100 AS cumulative_pct
    FROM ranked
)
SELECT
    sku, product_name, ROUND(revenue, 2) AS revenue,
    ROUND(cumulative_pct, 2) AS cumulative_pct,
    CASE WHEN cumulative_pct <= 80 THEN 'A'
         WHEN cumulative_pct <= 95 THEN 'B'
         ELSE 'C' END AS abc_class
FROM cumulative
ORDER BY rn;

-- 8. Top customers by revenue ----------------------------------------------
SELECT
    c.customer_code,
    c.customer_name,
    c.customer_type,
    c.province,
    COUNT(st.sale_id)             AS orders,
    ROUND(SUM(st.subtotal), 2)    AS revenue,
    ROUND(AVG(st.subtotal), 2)    AS avg_order_value
FROM customers c
JOIN sales_transactions st ON st.customer_id = c.customer_id
WHERE st.status = 'Completed'
GROUP BY c.customer_id, c.customer_code, c.customer_name, c.customer_type, c.province
ORDER BY revenue DESC
LIMIT 10;

-- 9. Revenue by province ----------------------------------------------------
SELECT
    c.province,
    COUNT(DISTINCT c.customer_id) AS customers,
    COUNT(st.sale_id)             AS orders,
    ROUND(SUM(st.subtotal), 2)    AS revenue
FROM sales_transactions st
JOIN customers c ON c.customer_id = st.customer_id
WHERE st.status = 'Completed'
GROUP BY c.province
ORDER BY revenue DESC;

-- 10. Order status distribution --------------------------------------------
SELECT
    status,
    COUNT(*)                      AS orders,
    ROUND(SUM(total_amount), 2)   AS value_incl_vat,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM sales_transactions
GROUP BY status
ORDER BY orders DESC;
