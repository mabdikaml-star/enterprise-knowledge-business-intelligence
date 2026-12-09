"""
backend/services/reports.py
----------------------------
Reports Centre (Module H).

Every report is defined once (SQL + columns + formatting) and rendered to CSV,
Excel or PDF from the same data, so the three formats can never disagree.

Role awareness
--------------
Department Employees export **their own department's** sales and financial
reports. Inventory, supplier and knowledge reports are company-wide, exactly as
they are in the dashboards those employees can already open.

Every download is written to the audit trail.
"""

from __future__ import annotations

import csv
import io
from datetime import datetime

from sqlalchemy import text

from backend.app.extensions import db

ZAR = "R {:,.2f}"


def _rows(sql: str, params: dict | None = None) -> list[dict]:
    return [dict(r) for r in db.session.execute(text(sql), params or {}).mappings().all()]


def _month_param() -> str | None:
    row = _rows(
        "SELECT MAX(substr(CAST(sale_date AS TEXT), 1, 7)) AS m "
        "FROM sales_transactions WHERE status = 'Completed'"
    )
    return row[0]["m"] if row else None


# ---------------------------------------------------------------------------
# Report definitions
# ---------------------------------------------------------------------------
def _sales_data(department_id: int | None = None) -> list[dict]:
    where = "WHERE st.status = 'Completed'"
    params: dict = {}
    if department_id:
        where += " AND st.department_id = :dept"
        params["dept"] = department_id
    return _rows(
        f"""
        SELECT substr(CAST(st.sale_date AS TEXT), 1, 7)          AS month,
               pc.category_name                                 AS category,
               COUNT(DISTINCT st.sale_id)                       AS orders,
               COALESCE(SUM(si.quantity), 0)                    AS units,
               COALESCE(SUM(si.line_total), 0)                  AS revenue,
               COALESCE(SUM(si.quantity * p.cost_price), 0)     AS cost,
               COALESCE(SUM(si.line_total), 0)
                 - COALESCE(SUM(si.quantity * p.cost_price), 0) AS gross_profit
        FROM sales_transactions st
        JOIN sales_items si ON si.sale_id = st.sale_id
        JOIN products p ON p.product_id = si.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        {where}
        GROUP BY month, pc.category_name
        ORDER BY month, category
        """,
        params,
    )


def _inventory_data() -> list[dict]:
    return _rows(
        """
        SELECT p.sku, p.product_name, pc.category_name, i.warehouse_location AS warehouse,
               i.quantity_on_hand, i.quantity_reserved, p.reorder_level,
               CASE WHEN i.quantity_on_hand = 0 THEN 'Out of Stock'
                    WHEN i.quantity_on_hand <= p.reorder_level THEN 'Low Stock'
                    ELSE 'In Stock' END AS stock_status,
               ROUND(i.quantity_on_hand * p.cost_price, 2) AS stock_value,
               p.unit_price, p.cost_price
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        ORDER BY stock_status, stock_value DESC
        """
    )


def _supplier_data() -> list[dict]:
    return _rows(
        """
        SELECT s.supplier_name, s.category, s.province, s.reliability_score,
               COUNT(po.purchase_order_id) AS orders,
               COALESCE(SUM(po.total_amount), 0) AS spend,
               COALESCE(SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END), 0) AS received,
               COALESCE(SUM(CASE WHEN po.status = 'Received'
                                 AND po.actual_delivery_date <= po.expected_delivery_date
                                THEN 1 ELSE 0 END), 0) AS on_time,
               ROUND(COALESCE(SUM(CASE WHEN po.status = 'Received'
                                 AND po.actual_delivery_date <= po.expected_delivery_date
                                THEN 1.0 ELSE 0.0 END), 0)
                     * 100.0
                     / NULLIF(SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END), 0), 1) AS on_time_pct
        FROM suppliers s
        LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
        GROUP BY s.supplier_id
        ORDER BY spend DESC
        """
    )


def _finance_data(department_id: int | None = None) -> list[dict]:
    where = ""
    params: dict = {}
    if department_id:
        where = "WHERE department_id = :dept"
        params["dept"] = department_id
    return _rows(
        f"""
        SELECT category,
               COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS income,
               COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS expense
        FROM financial_transactions
        {where}
        GROUP BY category
        ORDER BY category
        """,
        params,
    )


def _budget_data(department_id: int | None = None) -> list[dict]:
    where = ""
    params: dict = {}
    if department_id:
        where = "WHERE b.department_id = :dept"
        params["dept"] = department_id
    return _rows(
        f"""
        SELECT dp.department_name, b.budget_year, b.budget_month, b.category,
               b.budgeted_amount,
               COALESCE((SELECT SUM(ft.amount) FROM financial_transactions ft
                          WHERE ft.department_id = b.department_id
                            AND ft.category = b.category
                            AND ft.transaction_type = 'Expense'
                            AND substr(CAST(ft.transaction_date AS TEXT), 1, 7)
                                = printf('%04d-%02d', b.budget_year, b.budget_month)), 0) AS actual,
               COALESCE((SELECT SUM(ft.amount) FROM financial_transactions ft
                          WHERE ft.department_id = b.department_id
                            AND ft.category = b.category
                            AND ft.transaction_type = 'Expense'
                            AND substr(CAST(ft.transaction_date AS TEXT), 1, 7)
                                = printf('%04d-%02d', b.budget_year, b.budget_month)), 0)
                   - b.budgeted_amount AS variance
        FROM budgets b
        JOIN departments dp ON dp.department_id = b.department_id
        {where}
        ORDER BY dp.department_name, b.budget_year DESC, b.budget_month DESC
        """,
        params,
    )


def _knowledge_data() -> list[dict]:
    return _rows(
        """
        SELECT d.document_number, d.title, dc.category_name, dp.department_name,
               u.first_name || ' ' || u.last_name AS owner, d.access_level,
               d.lifecycle_status, d.version_number, d.retention_until, d.updated_at
        FROM documents d
        JOIN document_categories dc ON dc.document_category_id = d.document_category_id
        JOIN departments dp ON dp.department_id = d.department_id
        JOIN users u ON u.user_id = d.owner_user_id
        ORDER BY dp.department_name, dc.category_name, d.title
        """
    )


def _quality_data() -> list[dict]:
    checks = [
        ("Completeness", "Sales missing a customer",
         "SELECT COUNT(*) AS n FROM sales_transactions WHERE customer_id IS NULL", "sales_transactions"),
        ("Validity", "Sales with an invalid status",
         "SELECT COUNT(*) AS n FROM sales_transactions WHERE status NOT IN ('Completed','Pending','Cancelled','Returned')", "sales_transactions"),
        ("Validity", "Sales where total != subtotal + VAT",
         "SELECT COUNT(*) AS n FROM sales_transactions WHERE ABS(total_amount - (subtotal + vat_amount)) > 0.02", "sales_transactions"),
        ("Consistency", "Sale lines priced below cost",
         "SELECT COUNT(*) AS n FROM sales_items si JOIN products p ON p.product_id = si.product_id WHERE si.unit_price < p.cost_price", "sales_items"),
        ("Uniqueness", "Duplicate document numbers",
         "SELECT COUNT(*) AS n FROM (SELECT document_number FROM documents GROUP BY document_number HAVING COUNT(*) > 1)", "documents"),
        ("Integrity", "Sales items without a product",
         "SELECT COUNT(*) AS n FROM sales_items si LEFT JOIN products p ON p.product_id = si.product_id WHERE p.product_id IS NULL", "sales_items"),
    ]
    return [
        {
            "dimension": dimension,
            "check": label,
            "exceptions": int(_rows(sql)[0]["n"]),
            "table": table,
        }
        for dimension, label, sql, table in checks
    ]


REPORTS: dict[str, dict] = {
    "sales-performance": {
        "title": "Sales performance by category",
        "module": "Sales Intelligence",
        "description": "Monthly orders, units, revenue, cost and gross profit per category.",
        "columns": ["month", "category", "orders", "units", "revenue", "cost", "gross_profit"],
        "headers": ["Month", "Category", "Orders", "Units", "Revenue (R)", "Cost of sales (R)", "Gross profit (R)"],
        "money": {"revenue", "cost", "gross_profit"},
        "builder": _sales_data,
        "department_scoped": True,
    },
    "inventory-status": {
        "title": "Inventory status and valuation",
        "module": "Inventory Intelligence",
        "description": "Every stock line with its status, reorder level and value at cost.",
        "columns": ["sku", "product_name", "category_name", "warehouse", "quantity_on_hand",
                    "quantity_reserved", "reorder_level", "stock_status", "stock_value",
                    "unit_price", "cost_price"],
        "headers": ["SKU", "Product", "Category", "Warehouse", "On hand", "Reserved",
                    "Reorder level", "Status", "Stock value (R)", "Unit price (R)", "Cost (R)"],
        "money": {"stock_value", "unit_price", "cost_price"},
        "builder": _inventory_data,
        "department_scoped": False,
    },
    "supplier-scorecard": {
        "title": "Supplier scorecard",
        "module": "Supplier Intelligence",
        "description": "Spend, order counts and observed on-time delivery per supplier.",
        "columns": ["supplier_name", "category", "province", "reliability_score", "orders",
                    "spend", "received", "on_time", "on_time_pct"],
        "headers": ["Supplier", "Category", "Province", "Declared reliability (%)", "Orders",
                    "Spend (R)", "Received", "On time", "Observed on-time (%)"],
        "money": {"spend"},
        "builder": _supplier_data,
        "department_scoped": False,
    },
    "financial-summary": {
        "title": "Income and expenditure by category",
        "module": "Financial Intelligence",
        "description": "Income and expense totals per ledger category.",
        "columns": ["category", "income", "expense"],
        "headers": ["Category", "Income (R)", "Expense (R)"],
        "money": {"income", "expense"},
        "builder": _finance_data,
        "department_scoped": True,
    },
    "budget-variance": {
        "title": "Budget versus actual",
        "module": "Financial Intelligence",
        "description": "Budgeted amount, actual expenditure and variance per department and category.",
        "columns": ["department_name", "budget_year", "budget_month", "category",
                    "budgeted_amount", "actual", "variance"],
        "headers": ["Department", "Year", "Month", "Category", "Budget (R)", "Actual (R)", "Variance (R)"],
        "money": {"budgeted_amount", "actual", "variance"},
        "builder": _budget_data,
        "department_scoped": True,
    },
    "knowledge-register": {
        "title": "Document register",
        "module": "Knowledge Management Portal",
        "description": "The controlled document register with owners, access levels and retention dates.",
        "columns": ["document_number", "title", "category_name", "department_name", "owner",
                    "access_level", "lifecycle_status", "version_number", "retention_until", "updated_at"],
        "headers": ["Number", "Title", "Category", "Department", "Owner", "Access", "Status",
                    "Version", "Retention until", "Updated"],
        "money": set(),
        "builder": _knowledge_data,
        "department_scoped": False,
    },
    "data-quality": {
        "title": "Data quality report",
        "module": "Reports Centre",
        "description": "Automated completeness, validity, consistency, uniqueness and integrity checks.",
        "columns": ["dimension", "check", "exceptions", "table"],
        "headers": ["Dimension", "Check", "Exceptions", "Table"],
        "money": set(),
        "builder": _quality_data,
        "department_scoped": False,
    },
}


def catalogue() -> list[dict]:
    """Report definitions for the Reports Centre page."""
    return [
        {
            "code": code,
            "title": spec["title"],
            "module": spec["module"],
            "description": spec["description"],
            "formats": ["csv", "xlsx", "pdf"],
            "department_scoped": spec["department_scoped"],
            "rows": len(spec["builder"]()),
        }
        for code, spec in REPORTS.items()
    ]


def build(code: str, fmt: str = "csv", department_id: int | None = None) -> tuple[bytes, str, str]:
    """
    Render a report. Returns (payload, mimetype, filename).

    The department filter is applied by the caller from the signed-in user's
    role — never from a request parameter.
    """
    spec = REPORTS.get(code)
    if spec is None:
        raise KeyError(code)
    if fmt not in ("csv", "xlsx", "pdf"):
        raise ValueError(f"Unsupported format '{fmt}'.")

    scoped = department_id if spec["department_scoped"] else None
    rows = spec["builder"](department_id=scoped) if spec["department_scoped"] else spec["builder"]()
    columns = spec["columns"]

    if fmt == "csv":
        return _to_csv(spec, rows, columns), "text/csv; charset=utf-8", f"{code}.csv"
    if fmt == "xlsx":
        return _to_xlsx(spec, rows, columns), (
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ), f"{code}.xlsx"
    return _to_pdf(spec, rows, columns), "application/pdf", f"{code}.pdf"


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------
def _format_cell(value, column: str, money_columns: set[str]) -> str:
    if value is None:
        return ""
    if column in money_columns:
        try:
            return f"{float(value):,.2f}"
        except (TypeError, ValueError):
            return str(value)
    return str(value)


def _to_csv(spec: dict, rows: list[dict], columns: list[str]) -> bytes:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(spec["headers"])
    for row in rows:
        writer.writerow([_format_cell(row.get(c), c, spec["money"]) for c in columns])
    return buffer.getvalue().encode("utf-8-sig")


def _to_xlsx(spec: dict, rows: list[dict], columns: list[str]) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = spec["title"][:31]

    navy = PatternFill("solid", fgColor="0F172A")
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(columns))
    title_cell = sheet.cell(row=1, column=1, value=f"Kamal Wholesale Ltd — {spec['title']}")
    title_cell.font = Font(bold=True, color="FFFFFF", size=13)
    title_cell.fill = navy
    title_cell.alignment = Alignment(vertical="center")
    sheet.row_dimensions[1].height = 26

    sheet.merge_cells(start_row=2, start_column=1, end_row=2, end_column=len(columns))
    meta = sheet.cell(row=2, column=1,
                      value=f"Module: {spec['module']}  ·  Generated {datetime.now():%d/%m/%Y %H:%M}  ·  ZAR, VAT excluded")
    meta.font = Font(italic=True, color="475569", size=9)

    header_row = 4
    header_fill = PatternFill("solid", fgColor="E2E8F0")
    for index, header in enumerate(spec["headers"], start=1):
        cell = sheet.cell(row=header_row, column=index, value=header)
        cell.font = Font(bold=True, size=10)
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for offset, row in enumerate(rows, start=header_row + 1):
        for index, column in enumerate(columns, start=1):
            value = row.get(column)
            if column in spec["money"] and value is not None:
                cell = sheet.cell(row=offset, column=index, value=float(value))
                cell.number_format = "#,##0.00"
            elif isinstance(value, (int, float)):
                cell = sheet.cell(row=offset, column=index, value=value)
            else:
                cell = sheet.cell(row=offset, column=index, value=_format_cell(value, column, spec["money"]))
            cell.font = Font(size=10)

    for index, column in enumerate(columns, start=1):
        longest = max(
            [len(str(spec["headers"][index - 1]))]
            + [len(_format_cell(r.get(column), column, spec["money"])) for r in rows[:200]]
        )
        sheet.column_dimensions[get_column_letter(index)].width = min(max(12, longest + 3), 42)

    sheet.freeze_panes = sheet.cell(row=header_row + 1, column=1)
    sheet.auto_filter.ref = (
        f"A{header_row}:{get_column_letter(len(columns))}{header_row + len(rows)}"
    )

    output = io.BytesIO()
    workbook.save(output)
    return output.getvalue()


def _to_pdf(spec: dict, rows: list[dict], columns: list[str]) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import mm
    from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)

    buffer = io.BytesIO()
    page_size = landscape(A4) if len(columns) > 5 else A4
    document = SimpleDocTemplate(
        buffer,
        pagesize=page_size,
        leftMargin=18 * mm, rightMargin=18 * mm,
        topMargin=16 * mm, bottomMargin=16 * mm,
        title=spec["title"],
        author="Kamal Wholesale Ltd — EKBI",
        subject=spec["module"],
    )

    styles = getSampleStyleSheet()
    heading = ParagraphStyle(
        "ekbi-heading", parent=styles["Heading1"],
        fontName="Helvetica-Bold", fontSize=15, textColor=colors.HexColor("#0F172A"),
        spaceAfter=2 * mm,
    )
    subheading = ParagraphStyle(
        "ekbi-sub", parent=styles["Normal"],
        fontName="Helvetica", fontSize=8.5, textColor=colors.HexColor("#475569"),
        spaceAfter=5 * mm,
    )
    cell_style = ParagraphStyle(
        "ekbi-cell", parent=styles["Normal"],
        fontName="Helvetica", fontSize=7.5, textColor=colors.HexColor("#0F172A"),
    )
    header_style = ParagraphStyle(
        "ekbi-head", parent=styles["Normal"],
        fontName="Helvetica-Bold", fontSize=7.5, textColor=colors.white,
    )

    story = [
        Paragraph(f"Kamal Wholesale Ltd — {spec['title']}", heading),
        Paragraph(
            f"{spec['module']}  ·  Generated {datetime.now():%d/%m/%Y %H:%M}  ·  "
            f"All values in South African Rand, VAT excluded  ·  {len(rows)} rows",
            subheading,
        ),
    ]

    table_rows = [[Paragraph(str(h), header_style) for h in spec["headers"]]]
    for row in rows[:400]:
        table_rows.append([
            Paragraph(_format_cell(row.get(c), c, spec["money"]), cell_style) for c in columns
        ])

    available_width = page_size[0] - 36 * mm
    table = Table(table_rows, repeatRows=1, colWidths=[available_width / len(columns)] * len(columns))
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E2E8F0")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(table)

    if len(rows) > 400:
        story.append(Spacer(1, 4 * mm))
        story.append(Paragraph(
            f"Showing the first 400 of {len(rows)} rows. Export to CSV or Excel for the full dataset.",
            subheading,
        ))

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(colors.HexColor("#94A3B8"))
        canvas.drawString(18 * mm, 10 * mm,
                          "Kamal Wholesale Ltd · Enterprise Knowledge & Business Intelligence System")
        canvas.drawRightString(page_size[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()
