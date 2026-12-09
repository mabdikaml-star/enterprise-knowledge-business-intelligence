-- ============================================================================
-- EKBI — Kamal Wholesale Ltd
-- 03 · Financial analysis & budgets  (Module E)
-- ----------------------------------------------------------------------------
-- All amounts are excluding VAT (accounting basis).
-- Works on SQLite and PostgreSQL.
-- ============================================================================

-- 1. Profit and loss summary -------------------------------------------------
SELECT
    (SELECT ROUND(COALESCE(SUM(amount), 0), 2) FROM financial_transactions
      WHERE transaction_type = 'Income')                          AS total_income,
    (SELECT ROUND(COALESCE(SUM(amount), 0), 2) FROM financial_transactions
      WHERE category = 'Cost of Goods Sold')                      AS cost_of_goods_sold,
    (SELECT ROUND(COALESCE(SUM(amount), 0), 2) FROM financial_transactions
      WHERE transaction_type = 'Expense' AND category <> 'Cost of Goods Sold') AS operating_expenses;

-- 2. Income and expenses by category ----------------------------------------
SELECT
    transaction_type,
    category,
    COUNT(*)                      AS transactions,
    ROUND(SUM(amount), 2)         AS total,
    ROUND(SUM(amount) * 100.0 / SUM(SUM(amount)) OVER (PARTITION BY transaction_type), 1) AS share_pct
FROM financial_transactions
GROUP BY transaction_type, category
ORDER BY transaction_type, total DESC;

-- 3. Monthly income, expenses and profit ------------------------------------
SELECT
    substr(CAST(transaction_date AS TEXT), 1, 7) AS month,
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END), 2) AS income,
    ROUND(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 2) AS expenses,
    ROUND(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END)
        - SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 2) AS profit
FROM financial_transactions
GROUP BY month
ORDER BY month;

-- 4. Expense trend by department -------------------------------------------
SELECT
    d.department_name                          AS department,
    substr(CAST(f.transaction_date AS TEXT), 1, 7) AS month,
    ROUND(SUM(f.amount), 2)                    AS expenses
FROM financial_transactions f
JOIN departments d ON d.department_id = f.department_id
WHERE f.transaction_type = 'Expense'
GROUP BY d.department_id, d.department_name, month
ORDER BY department, month;

-- 5. Budget vs actual (variance analysis) -----------------------------------
-- Actual = financial transactions in the same department, category, year and month.
SELECT
    d.department_name,
    b.category,
    b.budget_year,
    b.budget_month,
    ROUND(b.budgeted_amount, 2)                     AS budget,
    ROUND(COALESCE(a.actual_amount, 0), 2)          AS actual,
    ROUND(COALESCE(a.actual_amount, 0) - b.budgeted_amount, 2) AS variance,
    ROUND((COALESCE(a.actual_amount, 0) - b.budgeted_amount)
          / NULLIF(b.budgeted_amount, 0) * 100, 1)  AS variance_pct
FROM budgets b
JOIN departments d ON d.department_id = b.department_id
LEFT JOIN (
    SELECT
        department_id,
        category,
        CAST(substr(CAST(transaction_date AS TEXT), 1, 4) AS INTEGER) AS yr,
        CAST(substr(CAST(transaction_date AS TEXT), 6, 2) AS INTEGER) AS mth,
        SUM(amount) AS actual_amount
    FROM financial_transactions
    WHERE transaction_type = 'Expense'
    GROUP BY department_id, category, yr, mth
) a ON a.department_id = b.department_id
   AND a.category = b.category
   AND a.yr = b.budget_year
   AND a.mth = b.budget_month
ORDER BY b.budget_year, b.budget_month, d.department_name, b.category;

-- 6. Departments over budget (latest year) ----------------------------------
WITH variance AS (
    SELECT
        b.department_id,
        b.category,
        b.budget_year,
        b.budget_month,
        b.budgeted_amount,
        COALESCE(a.actual_amount, 0) AS actual_amount
    FROM budgets b
    LEFT JOIN (
        SELECT
            department_id,
            category,
            CAST(substr(CAST(transaction_date AS TEXT), 1, 4) AS INTEGER) AS yr,
            CAST(substr(CAST(transaction_date AS TEXT), 6, 2) AS INTEGER) AS mth,
            SUM(amount) AS actual_amount
        FROM financial_transactions
        WHERE transaction_type = 'Expense'
        GROUP BY department_id, category, yr, mth
    ) a ON a.department_id = b.department_id
       AND a.category = b.category
       AND a.yr = b.budget_year
       AND a.mth = b.budget_month
)
SELECT
    d.department_name,
    v.category,
    v.budget_year,
    v.budget_month,
    ROUND(v.budgeted_amount, 2)      AS budget,
    ROUND(v.actual_amount, 2)        AS actual,
    ROUND(v.actual_amount - v.budgeted_amount, 2) AS overspend
FROM variance v
JOIN departments d ON d.department_id = v.department_id
WHERE v.actual_amount > v.budgeted_amount
ORDER BY overspend DESC;

-- 7. Cost of goods sold by month -------------------------------------------
SELECT
    substr(CAST(transaction_date AS TEXT), 1, 7) AS month,
    COUNT(*)                                   AS purchases,
    ROUND(SUM(amount), 2)                      AS cogs
FROM financial_transactions
WHERE category = 'Cost of Goods Sold'
GROUP BY month
ORDER BY month;

-- 8. Gross margin by month (sales revenue vs COGS) -------------------------
WITH revenue AS (
    SELECT substr(CAST(sale_date AS TEXT), 1, 7) AS month,
           SUM(subtotal) AS revenue
    FROM sales_transactions
    WHERE status = 'Completed'
    GROUP BY month
),
cogs AS (
    SELECT substr(CAST(transaction_date AS TEXT), 1, 7) AS month,
           SUM(amount) AS cogs
    FROM financial_transactions
    WHERE category = 'Cost of Goods Sold'
    GROUP BY month
)
SELECT
    r.month,
    ROUND(r.revenue, 2)        AS revenue,
    ROUND(COALESCE(c.cogs, 0), 2) AS cogs,
    ROUND(r.revenue - COALESCE(c.cogs, 0), 2) AS gross_profit,
    ROUND((r.revenue - COALESCE(c.cogs, 0)) / NULLIF(r.revenue, 0) * 100, 1) AS gross_margin_pct
FROM revenue r
LEFT JOIN cogs c ON c.month = r.month
ORDER BY r.month;
