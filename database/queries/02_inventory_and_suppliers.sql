-- ============================================================================
-- EKBI — Kamal Wholesale Ltd
-- 02 · Inventory & supplier analysis  (Modules C and D)
-- ----------------------------------------------------------------------------
-- Works on SQLite and PostgreSQL.
-- ============================================================================

-- 1. Stock status summary ---------------------------------------------------
SELECT
    COUNT(*)                                                              AS stock_lines,
    SUM(CASE WHEN i.quantity_on_hand = 0 THEN 1 ELSE 0 END)               AS out_of_stock,
    SUM(CASE WHEN i.quantity_on_hand > 0
              AND i.quantity_on_hand <= p.reorder_level THEN 1 ELSE 0 END) AS low_stock,
    SUM(CASE WHEN i.quantity_on_hand > p.reorder_level THEN 1 ELSE 0 END) AS in_stock,
    ROUND(SUM(i.quantity_on_hand * p.cost_price), 2)                      AS stock_at_cost,
    ROUND(SUM(i.quantity_on_hand * p.unit_price), 2)                      AS stock_at_retail
FROM inventory i
JOIN products p ON p.product_id = i.product_id;

-- 2. Stock alerts -----------------------------------------------------------
SELECT
    p.sku,
    p.product_name,
    pc.category_name                              AS category,
    i.warehouse_location                          AS warehouse,
    i.quantity_on_hand,
    p.reorder_level,
    p.reorder_quantity,
    p.reorder_level - i.quantity_on_hand          AS shortfall,
    CASE
        WHEN i.quantity_on_hand = 0 THEN 'Out of Stock'
        WHEN i.quantity_on_hand <= p.reorder_level THEN 'Low Stock'
        ELSE 'In Stock'
    END                                           AS status
FROM inventory i
JOIN products p            ON p.product_id = i.product_id
JOIN product_categories pc ON pc.category_id = p.category_id
WHERE i.quantity_on_hand <= p.reorder_level
ORDER BY
    CASE WHEN i.quantity_on_hand = 0 THEN 0 ELSE 1 END,
    p.product_name;

-- 3. Stock value by warehouse ----------------------------------------------
SELECT
    i.warehouse_location                              AS warehouse,
    COUNT(*)                                          AS stock_lines,
    SUM(i.quantity_on_hand)                           AS units,
    ROUND(SUM(i.quantity_on_hand * p.cost_price), 2)  AS value_at_cost,
    ROUND(SUM(i.quantity_on_hand * p.unit_price), 2)  AS value_at_retail
FROM inventory i
JOIN products p ON p.product_id = i.product_id
GROUP BY i.warehouse_location
ORDER BY value_at_cost DESC;

-- 4. Inventory days of cover -----------------------------------------------
-- How long current stock would last at the observed daily sales rate.
WITH daily_demand AS (
    SELECT
        si.product_id,
        SUM(si.quantity) / 695.0 AS units_per_day   -- 23 months x ~30.2 days
    FROM sales_items si
    JOIN sales_transactions st ON st.sale_id = si.sale_id
    WHERE st.status = 'Completed'
    GROUP BY si.product_id
)
SELECT
    p.sku,
    p.product_name,
    SUM(i.quantity_on_hand)                                  AS units_on_hand,
    ROUND(COALESCE(dd.units_per_day, 0), 3)                  AS units_per_day,
    ROUND(SUM(i.quantity_on_hand) / NULLIF(dd.units_per_day, 0), 1) AS days_of_cover
FROM inventory i
JOIN products p ON p.product_id = i.product_id
LEFT JOIN daily_demand dd ON dd.product_id = p.product_id
GROUP BY p.product_id, p.sku, p.product_name, dd.units_per_day
ORDER BY days_of_cover ASC
LIMIT 15;

-- 5. Supplier scorecard -----------------------------------------------------
SELECT
    s.supplier_code,
    s.supplier_name,
    s.category                  AS supplier_category,
    s.province,
    s.reliability_score,
    COUNT(po.purchase_order_id) AS orders,
    ROUND(SUM(po.total_amount), 2)  AS total_spend,
    ROUND(AVG(po.total_amount), 2)  AS avg_order_value,
    SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END) AS received,
    SUM(CASE WHEN po.status = 'Received'
              AND po.actual_delivery_date <= po.expected_delivery_date
             THEN 1 ELSE 0 END)                               AS on_time,
    ROUND(SUM(CASE WHEN po.status = 'Received'
                   AND po.actual_delivery_date <= po.expected_delivery_date
                  THEN 1 ELSE 0 END) * 100.0
          / NULLIF(SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END), 0), 1) AS on_time_pct
FROM suppliers s
LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
GROUP BY s.supplier_id, s.supplier_code, s.supplier_name, s.category, s.province, s.reliability_score
ORDER BY total_spend DESC;

-- 6. Suppliers performing below their stated reliability -------------------
WITH scorecard AS (
    SELECT
        s.supplier_id,
        s.supplier_name,
        s.reliability_score,
        SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END) AS received,
        SUM(CASE WHEN po.status = 'Received'
                  AND po.actual_delivery_date <= po.expected_delivery_date
                 THEN 1 ELSE 0 END) AS on_time
    FROM suppliers s
    JOIN purchase_orders po ON po.supplier_id = s.supplier_id
    GROUP BY s.supplier_id, s.supplier_name, s.reliability_score
)
SELECT
    supplier_name,
    reliability_score,
    received,
    on_time,
    ROUND(on_time * 100.0 / NULLIF(received, 0), 1) AS on_time_pct,
    ROUND(reliability_score - (on_time * 100.0 / NULLIF(received, 0)), 1) AS score_gap
FROM scorecard
WHERE received > 0
  AND (on_time * 100.0 / received) < reliability_score
ORDER BY score_gap DESC;

-- 7. Late deliveries by month ----------------------------------------------
SELECT
    substr(CAST(po.order_date AS TEXT), 1, 7) AS month,
    COUNT(*)                                  AS orders,
    SUM(CASE WHEN po.actual_delivery_date > po.expected_delivery_date
             THEN 1 ELSE 0 END)               AS late,
    ROUND(SUM(CASE WHEN po.actual_delivery_date > po.expected_delivery_date
                   THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS late_pct
FROM purchase_orders po
WHERE po.status = 'Received'
GROUP BY month
ORDER BY month;

-- 8. Spend by supplier category --------------------------------------------
SELECT
    COALESCE(s.category, 'Uncategorised') AS category,
    COUNT(DISTINCT s.supplier_id)         AS suppliers,
    COUNT(po.purchase_order_id)           AS orders,
    ROUND(SUM(po.total_amount), 2)        AS total_spend
FROM suppliers s
LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
GROUP BY COALESCE(s.category, 'Uncategorised')
ORDER BY total_spend DESC;
