"""
backend/services/finance.py
---------------------------
Financial Intelligence queries (Module E).

The general ledger stores amounts **excluding VAT**. Sales invoices also carry
an inclusive total; this module reports the accounting (ex-VAT) view so that
revenue, costs and profit reconcile with the financial statements.
"""

from backend.services.kpis import _all


def summary(scope_dept: int | None = None) -> dict:
    """Income vs expenses by category, with profit margins."""
    dept = " AND department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}

    income = _all(
        f"""
        SELECT category, COUNT(*) AS transactions, COALESCE(SUM(amount), 0) AS total
        FROM financial_transactions
        WHERE transaction_type = 'Income'{dept}
        GROUP BY category
        ORDER BY total DESC
        """,
        params,
    )
    expenses = _all(
        f"""
        SELECT category, COUNT(*) AS transactions, COALESCE(SUM(amount), 0) AS total
        FROM financial_transactions
        WHERE transaction_type = 'Expense'{dept}
        GROUP BY category
        ORDER BY total DESC
        """,
        params,
    )

    total_income = round(sum(float(r["total"] or 0) for r in income), 2)
    total_expenses = round(sum(float(r["total"] or 0) for r in expenses), 2)

    for r in income + expenses:
        r["transactions"] = int(r["transactions"] or 0)
        r["total"] = round(float(r["total"] or 0), 2)

    return {
        "income_by_category": income,
        "expenses_by_category": expenses,
        "total_income": total_income,
        "total_expenses": total_expenses,
        "net_result": round(total_income - total_expenses, 2),
        "net_margin_pct": round((total_income - total_expenses) / total_income * 100, 1) if total_income else None,
        "currency": "ZAR",
        "vat_basis": "ex_vat",
    }


def monthly(scope_dept: int | None = None) -> list[dict]:
    """Month-by-month income, expenses and profit for the financial trend chart."""
    dept = " AND department_id = :dept" if scope_dept else ""
    params = {"dept": scope_dept} if scope_dept else {}
    rows = _all(
        f"""
        SELECT
            substr(CAST(transaction_date AS TEXT), 1, 7) AS month,
            COALESCE(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END), 0) AS income,
            COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS expenses,
            COUNT(*) AS transactions
        FROM financial_transactions
        WHERE 1 = 1{dept}
        GROUP BY month
        ORDER BY month
        """,
        params,
    )
    for r in rows:
        income = float(r["income"] or 0)
        expenses = float(r["expenses"] or 0)
        r["income"] = round(income, 2)
        r["expenses"] = round(expenses, 2)
        r["profit"] = round(income - expenses, 2)
        r["transactions"] = int(r["transactions"] or 0)
    return rows


def budget_vs_actual(department_id: int | None = None, year: int | None = None) -> list[dict]:
    """Budget compared with actual spend per department and category."""
    clauses = []
    params: dict = {}
    if department_id:
        clauses.append("b.department_id = :dept")
        params["dept"] = department_id
    if year:
        clauses.append("b.budget_year = :year")
        params["year"] = year
    where = ("WHERE " + " AND ".join(clauses)) if clauses else ""

    rows = _all(
        f"""
        SELECT
            b.department_id,
            d.department_name,
            b.category,
            b.budget_year,
            b.budget_month,
            b.budgeted_amount,
            COALESCE((
                SELECT SUM(f.amount) FROM financial_transactions f
                WHERE f.department_id = b.department_id
                  AND f.category = b.category
                  AND substr(CAST(f.transaction_date AS TEXT), 1, 4) = CAST(b.budget_year AS TEXT)
                  AND CAST(substr(CAST(f.transaction_date AS TEXT), 6, 2) AS INTEGER) = b.budget_month
            ), 0) AS actual_amount
        FROM budgets b
        JOIN departments d ON d.department_id = b.department_id
        {where}
        ORDER BY b.department_id, b.budget_year, b.budget_month, b.category
        """,
        params,
    )
    for r in rows:
        budgeted = float(r["budgeted_amount"] or 0)
        actual = float(r["actual_amount"] or 0)
        r["budgeted_amount"] = round(budgeted, 2)
        r["actual_amount"] = round(actual, 2)
        r["variance"] = round(actual - budgeted, 2)
        r["variance_pct"] = round((actual - budgeted) / budgeted * 100, 1) if budgeted else None
    return rows
