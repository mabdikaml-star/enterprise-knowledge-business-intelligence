#!/usr/bin/env python3
"""
scripts/build_static_dashboard.py
---------------------------------
Build a single, self-contained HTML dashboard from ekbi.db.

Why this exists
---------------
The Flask application needs a running server and a signed-in session. For a
quick look — a demo on someone else's machine, an email attachment, a portfolio
preview with no backend — that is more friction than necessary.

This script renders the same numbers the live dashboard shows into ONE html
file: inline CSS, inline SVG charts, no JavaScript, no external requests, no
login. It is a snapshot, not a live view: regenerate it whenever the database
changes.

    python scripts/build_static_dashboard.py
    -> ekbi-dashboard.html
"""

from __future__ import annotations

import html
import os
import sqlite3
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, "ekbi.db")
# Written to the project root (not dist/) so the file is visible in the
# workspace preview and easy to find.
OUT_PATH = os.path.join(PROJECT_ROOT, "ekbi-dashboard.html")

# ---------------------------------------------------------------------------
# Formatting (South African conventions)
# ---------------------------------------------------------------------------
def zar(value: float, decimals: int = 2) -> str:
    return "R " + number(value, decimals)


def number(value: float, decimals: int = 0) -> str:
    if value is None:
        return "—"
    text = f"{float(value):,.{decimals}f}"
    return text.replace(",", "\u00a0").replace(".", ",")


def pct(value: float, decimals: int = 1) -> str:
    if value is None:
        return "—"
    return number(value, decimals) + "%"


def esc(value) -> str:
    return html.escape(str(value if value is not None else ""))


# ---------------------------------------------------------------------------
# Data access
# ---------------------------------------------------------------------------
def connect() -> sqlite3.Connection:
    if not os.path.exists(DB_PATH):
        raise SystemExit("ekbi.db not found — run `python database/seed/seed_all.py` first")
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def rows(conn: sqlite3.Connection, sql: str, params: tuple = ()) -> list[dict]:
    return [dict(r) for r in conn.execute(sql, params).fetchall()]


def load(conn: sqlite3.Connection) -> dict:
    data: dict = {}

    data["period"] = (rows(conn, """
        SELECT MAX(substr(CAST(sale_date AS TEXT), 1, 7)) AS m
        FROM sales_transactions WHERE status = 'Completed'
    """)[0]["m"] or "")

    data["totals"] = rows(conn, """
        SELECT
            COALESCE(SUM(subtotal), 0)                                    AS revenue,
            COALESCE(SUM(CASE WHEN status = 'Completed' THEN subtotal ELSE 0 END), 0) AS revenue_completed,
            COUNT(CASE WHEN status = 'Completed' THEN 1 END)              AS orders,
            COALESCE(SUM(vat_amount), 0)                                  AS vat
        FROM sales_transactions
    """)[0]

    data["finance"] = rows(conn, """
        SELECT
            COALESCE(SUM(CASE WHEN transaction_type = 'Income'  THEN amount ELSE 0 END), 0) AS income,
            COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS expense,
            COALESCE(SUM(CASE WHEN category = 'Cost of Goods Sold' THEN amount ELSE 0 END), 0) AS cogs
        FROM financial_transactions
    """)[0]

    data["units"] = rows(conn, """
        SELECT COALESCE(SUM(si.quantity), 0) AS units
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        WHERE st.status = 'Completed'
    """)[0]["units"]

    data["inventory"] = rows(conn, """
        SELECT
            COUNT(*) AS lines,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand = 0 THEN 1 ELSE 0 END), 0) AS out_of_stock,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand > 0 AND i.quantity_on_hand <= p.reorder_level THEN 1 ELSE 0 END), 0) AS low_stock,
            COALESCE(SUM(CASE WHEN i.quantity_on_hand > p.reorder_level THEN 1 ELSE 0 END), 0) AS in_stock,
            COALESCE(SUM(i.quantity_on_hand * p.cost_price), 0) AS stock_at_cost
        FROM inventory i JOIN products p ON p.product_id = i.product_id
    """)[0]

    data["partners"] = rows(conn, """
        SELECT
            (SELECT COUNT(*) FROM customers)       AS customers,
            (SELECT COUNT(*) FROM suppliers)       AS suppliers,
            (SELECT COUNT(*) FROM products)        AS products,
            (SELECT COUNT(*) FROM documents)       AS documents
    """)[0]

    data["monthly"] = rows(conn, """
        SELECT substr(CAST(sale_date AS TEXT), 1, 7) AS month,
               COALESCE(SUM(subtotal), 0) AS revenue,
               COUNT(*) AS orders
        FROM sales_transactions
        WHERE status = 'Completed'
        GROUP BY month
        ORDER BY month
    """)

    data["monthly_profit"] = {
        r["month"]: r["profit"]
        for r in rows(conn, """
            SELECT substr(CAST(transaction_date AS TEXT), 1, 7) AS month,
                   COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0)
                 - COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS profit
            FROM financial_transactions
            GROUP BY month
        """)
    }

    data["categories"] = rows(conn, """
        SELECT pc.category_name AS category,
               COALESCE(SUM(si.line_total), 0) AS revenue,
               COALESCE(SUM(si.quantity * p.cost_price), 0) AS cost
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE st.status = 'Completed'
        GROUP BY pc.category_name
        ORDER BY revenue DESC
    """)

    data["top_products"] = rows(conn, """
        SELECT p.product_name AS product, pc.category_name AS category,
               COALESCE(SUM(si.quantity), 0) AS units,
               COALESCE(SUM(si.line_total), 0) AS revenue
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE st.status = 'Completed'
        GROUP BY p.product_id
        ORDER BY revenue DESC
        LIMIT 10
    """)

    data["low_stock"] = rows(conn, """
        SELECT p.product_name AS product, p.sku, pc.category_name AS category,
               i.quantity_on_hand AS on_hand, p.reorder_level,
               CASE WHEN i.quantity_on_hand = 0 THEN 'Out of stock'
                    ELSE 'Low stock' END AS status
        FROM inventory i
        JOIN products p ON p.product_id = i.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE i.quantity_on_hand <= p.reorder_level
        ORDER BY (i.quantity_on_hand * 1.0 / NULLIF(p.reorder_level, 0)) ASC
        LIMIT 12
    """)

    data["suppliers"] = rows(conn, """
        SELECT s.supplier_name AS supplier, s.category,
               COUNT(po.purchase_order_id) AS orders,
               COALESCE(SUM(po.total_amount), 0) AS spend,
               COALESCE(SUM(CASE WHEN po.status = 'Received' THEN 1 ELSE 0 END), 0) AS received,
               COALESCE(SUM(CASE WHEN po.status = 'Received'
                                 AND po.actual_delivery_date <= po.expected_delivery_date
                                THEN 1 ELSE 0 END), 0) AS on_time
        FROM suppliers s
        LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
        GROUP BY s.supplier_id
        ORDER BY spend DESC
        LIMIT 8
    """)

    data["provinces"] = rows(conn, """
        SELECT c.province AS province, COALESCE(SUM(st.subtotal), 0) AS revenue
        FROM sales_transactions st
        JOIN customers c ON c.customer_id = st.customer_id
        WHERE st.status = 'Completed'
        GROUP BY c.province
        ORDER BY revenue DESC
    """)

    return data


# ---------------------------------------------------------------------------
# SVG chart helpers (no JavaScript, no external libraries)
# ---------------------------------------------------------------------------
def _ticks(max_value: float, count: int = 4) -> list[float]:
    if max_value <= 0:
        return [0.0]
    raw = max_value / count
    magnitude = 10 ** (len(str(int(raw))) - 1) if raw >= 1 else 1
    step = max(magnitude, round(raw / magnitude) * magnitude)
    return [step * i for i in range(1, count + 1) if step * i <= max_value * 1.02]


def bar_chart(labels: list[str], values: list[float], line_values: list[float] | None = None,
              width: int = 980, height: int = 300, chart_id: str = "") -> str:
    """Vertical bars with an optional second series drawn as a line."""
    padding_left, padding_bottom, padding_top = 64, 34, 18
    plot_w = width - padding_left - 16
    plot_h = height - padding_bottom - padding_top
    max_value = max(values + (line_values or [])) or 1

    bars = []
    n = len(values)
    slot = plot_w / max(n, 1)
    bar_w = max(4.0, min(26.0, slot * 0.62))
    for index, value in enumerate(values):
        h = (value / max_value) * plot_h
        x = padding_left + slot * index + (slot - bar_w) / 2
        y = padding_top + plot_h - h
        bars.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{max(h, 0.5):.1f}" '
            f'rx="2" fill="#2563eb"><title>{esc(labels[index])}: {zar(value)}</title></rect>'
        )

    line_path = ""
    points = []
    if line_values:
        for index, value in enumerate(line_values):
            x = padding_left + slot * index + slot / 2
            y = padding_top + plot_h - (value / max_value) * plot_h
            points.append((x, y))
        if points:
            line_path = '<polyline fill="none" stroke="#f59e0b" stroke-width="2.2" points="' + " ".join(
                f"{x:.1f},{y:.1f}" for x, y in points) + '"/>'
            line_path += "".join(
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3" fill="#fff" stroke="#f59e0b" stroke-width="2">'
                f'<title>{esc(labels[i])}: {zar(line_values[i])}</title></circle>'
                for i, (x, y) in enumerate(points)
            )

    grid = "".join(
        f'<line x1="{padding_left}" y1="{padding_top + plot_h - (t / max_value) * plot_h:.1f}" '
        f'x2="{width - 16}" y2="{padding_top + plot_h - (t / max_value) * plot_h:.1f}" '
        f'stroke="#eef2f7"/>'
        f'<text x="{padding_left - 8}" y="{padding_top + plot_h - (t / max_value) * plot_h + 3:.1f}" '
        f'text-anchor="end" class="axis">{number(t / 1e6, 1)}m</text>'
        for t in _ticks(max_value)
    )

    label_every = max(1, n // 12)
    x_labels = "".join(
        f'<text x="{padding_left + slot * i + slot / 2:.1f}" y="{height - 12}" '
        f'text-anchor="middle" class="axis">{esc(labels[i])}</text>'
        for i in range(0, n, label_every)
    )

    id_attr = f' id="{chart_id}"' if chart_id else ""
    return (
        f'<svg{id_attr} viewBox="0 0 {width} {height}" role="img" '
        f'aria-label="Bar chart" class="chart">{grid}{x_labels}'
        f'<line x1="{padding_left}" y1="{padding_top + plot_h}" x2="{width - 16}" '
        f'y2="{padding_top + plot_h}" stroke="#cbd5e1"/>'
        f'{"".join(bars)}{line_path}</svg>'
    )


def h_bars(items: list[tuple[str, float, str]], width: int = 520, row_h: int = 34,
           filterable: bool = False) -> str:
    """Horizontal bars: label, value, and a right-aligned annotation."""
    label_w, value_w = 150, 92
    bar_x = label_w
    bar_max = width - label_w - value_w
    max_value = max((v for _, v, _ in items), default=1) or 1
    height = row_h * len(items) + 8

    parts = []
    for index, (label, value, note) in enumerate(items):
        y = index * row_h + 6
        w = max(1.0, (value / max_value) * bar_max)
        group_open = f'<g data-cat="{esc(label)}">' if filterable else ""
        group_close = "</g>" if filterable else ""
        parts.append(f'{group_open}<text x="0" y="{y + 14}" class="row-label">{esc(label)}</text>'
                     f'<rect x="{bar_x}" y="{y + 4}" width="{w:.1f}" height="14" rx="3" fill="#2563eb">'
                     f'<title>{esc(label)}: {zar(value)}</title></rect>'
                     f'<text x="{width}" y="{y + 15}" text-anchor="end" class="row-value">{esc(note)}</text>'
                     f'{group_close}')
    return f'<svg viewBox="0 0 {width} {height}" role="img" class="chart">{"".join(parts)}</svg>'


def donut(segments: list[tuple[str, float, str]], size: int = 190) -> str:
    """Simple donut chart built from SVG arcs."""
    total = sum(v for _, v, _ in segments) or 1
    cx = cy = size / 2
    radius = size / 2 - 12
    inner = radius * 0.58
    parts = []
    angle = -90.0
    for label, value, colour in segments:
        sweep = (value / total) * 360.0
        start = angle
        end = angle + sweep
        angle = end
        large = 1 if sweep > 180 else 0
        def point(deg: float, r: float) -> tuple[float, float]:
            import math
            rad = math.radians(deg)
            return cx + r * math.cos(rad), cy + r * math.sin(rad)
        x1, y1 = point(start, radius)
        x2, y2 = point(end, radius)
        x3, y3 = point(end, inner)
        x4, y4 = point(start, inner)
        parts.append(
            f'<path d="M{x1:.1f},{y1:.1f} A{radius:.1f},{radius:.1f} 0 {large} 1 {x2:.1f},{y2:.1f} '
            f'L{x3:.1f},{y3:.1f} A{inner:.1f},{inner:.1f} 0 {large} 0 {x4:.1f},{y4:.1f} Z" '
            f'fill="{colour}"><title>{esc(label)}: {number(value)}</title></path>'
        )
    return (
        f'<svg viewBox="0 0 {size} {size}" role="img" class="chart donut">{"".join(parts)}'
        f'<text x="{cx}" y="{cy - 2}" text-anchor="middle" class="donut-value">'
        f'{number(total)}</text>'
        f'<text x="{cx}" y="{cy + 16}" text-anchor="middle" class="donut-label">stock lines</text></svg>'
    )



# Inline JavaScript for the interactive controls.
# Kept outside the HTML f-string so braces do not need escaping.
STATIC_JS = """<script>
    (function () {
      "use strict";

      /* ---- 1. Monthly chart range: all / last 12 / last 6 ------------- */
      document.querySelectorAll("[data-range]").forEach(function (button) {
        button.addEventListener("click", function () {
          document.querySelectorAll("[data-range]").forEach(function (b) {
            b.classList.toggle("active", b === button);
          });
          ["all", "12", "6"].forEach(function (range) {
            var panel = document.getElementById("range-" + range);
            if (panel) panel.classList.toggle("hidden", range !== button.dataset.range);
          });
        });
      });

      /* ---- 2. Category chips: click to isolate one category ---------- */
      var chips = Array.prototype.slice.call(document.querySelectorAll("#cat-chips .chip"));
      chips.forEach(function (chip) {
        chip.addEventListener("click", function () {
          var alreadyActive = chip.classList.contains("active") && chips.filter(function (c) {
            return c.classList.contains("active");
          }).length === 1;
          chips.forEach(function (c) { c.classList.remove("active"); });
          var rows = document.querySelectorAll("g[data-cat]");
          if (alreadyActive) {
            chips.forEach(function (c) { c.classList.add("active"); });
            rows.forEach(function (row) { row.style.display = ""; });
            return;
          }
          chip.classList.add("active");
          rows.forEach(function (row) {
            row.style.display = row.getAttribute("data-cat") === chip.dataset.cat ? "" : "none";
          });
        });
      });

      /* ---- 3. Sortable tables --------------------------------------- */
      document.querySelectorAll("th.sortable").forEach(function (header) {
        header.addEventListener("click", function () {
          var table = header.closest("table");
          var index = Array.prototype.indexOf.call(header.parentNode.children, header);
          var body = table.querySelector("tbody");
          if (!body) return;
          var rows = Array.prototype.slice.call(body.querySelectorAll("tr"));
          var ascending = !header.classList.contains("asc");
          rows.sort(function (a, b) {
            var av = a.children[index] ? a.children[index].getAttribute("data-v") : "";
            var bv = b.children[index] ? b.children[index].getAttribute("data-v") : "";
            var an = parseFloat(av), bn = parseFloat(bv);
            if (!isNaN(an) && !isNaN(bn)) return ascending ? an - bn : bn - an;
            return ascending ? String(av).localeCompare(String(bv))
                             : String(bv).localeCompare(String(av));
          });
          rows.forEach(function (row) { body.appendChild(row); });
          table.querySelectorAll("th.sortable").forEach(function (th) {
            th.classList.remove("asc", "desc");
          });
          header.classList.add(ascending ? "asc" : "desc");
        });
      });
    })();
  </script>"""


# ---------------------------------------------------------------------------
# HTML assembly
# ---------------------------------------------------------------------------
def build(data: dict) -> str:
    revenue = float(data["totals"]["revenue_completed"] or 0)
    cogs = float(data["finance"]["cogs"] or 0)
    gross = revenue - cogs
    expense = float(data["finance"]["expense"] or 0)
    net = float(data["finance"]["income"] or 0) - expense
    gross_margin = (gross / revenue * 100) if revenue else 0
    net_margin = (net / revenue * 100) if revenue else 0
    orders = int(data["totals"]["orders"] or 0)
    units = float(data["units"] or 0)
    stock_value = float(data["inventory"]["stock_at_cost"] or 0)

    months = [m["month"] for m in data["monthly"]]
    month_values = [float(m["revenue"]) for m in data["monthly"]]
    profit_values = [float(data["monthly_profit"].get(m, 0)) for m in months]
    short_months = [datetime.strptime(m, "%Y-%m").strftime("%b %y") for m in months]

    category_items = [(c["category"], float(c["revenue"]), zar(c["revenue"], 0))
                      for c in data["categories"]]

    inventory_segments = [
        ("In stock", int(data["inventory"]["in_stock"]), "#16a34a"),
        ("Low stock", int(data["inventory"]["low_stock"]), "#f59e0b"),
        ("Out of stock", int(data["inventory"]["out_of_stock"]), "#dc2626"),
    ]

    top_rows = "".join(
        f"<tr><td data-v='{esc(p['product'])}'>{esc(p['product'])}</td>"
        f"<td class='muted'>{esc(p['category'])}</td>"
        f"<td class='num' data-v='{float(p['units']):.0f}'>{number(p['units'])}</td>"
        f"<td class='num' data-v='{float(p['revenue']):.2f}'>{zar(p['revenue'], 0)}</td></tr>"
        for p in data["top_products"]
    )

    low_rows = "".join(
        f"<tr><td data-v='{esc(s['product'])}'>{esc(s['product'])}</td>"
        f"<td class='muted mono'>{esc(s['sku'])}</td>"
        f"<td class='num' data-v='{float(s['on_hand']):.0f}'>{number(s['on_hand'])}</td>"
        f"<td class='num' data-v='{float(s['reorder_level']):.0f}'>{number(s['reorder_level'])}</td>"
        f"<td><span class='badge {'badge-red' if s['status'] == 'Out of stock' else 'badge-amber'}'>"
        f"{esc(s['status'])}</span></td></tr>"
        for s in data["low_stock"]
    )

    supplier_rows = ""
    for s in data["suppliers"]:
        received = int(s["received"] or 0)
        on_time = int(s["on_time"] or 0)
        rate = (on_time / received * 100) if received else 0
        colour = "#16a34a" if rate >= 90 else ("#f59e0b" if rate >= 75 else "#dc2626")
        supplier_rows += (
            f"<tr><td data-v='{esc(s['supplier'])}'><strong>{esc(s['supplier'])}</strong>"
            f"<span class='sub'>{esc(s['category'] or '')}</span></td>"
            f"<td class='num' data-v='{int(s['orders'] or 0)}'>{number(s['orders'])}</td>"
            f"<td class='num' data-v='{float(s['spend'] or 0):.2f}'>{zar(s['spend'], 0)}</td>"
            f"<td class='num' data-v='{rate:.2f}'>{pct(rate)}</td>"
            f"<td><div class='meter'><span style='width:{min(rate, 100):.1f}%;background:{colour};'></span></div></td></tr>"
        )

    province_items = [(p["province"], float(p["revenue"]), zar(p["revenue"], 0))
                      for p in data["provinces"]]

    category_chips = "".join(
        f'<button type="button" class="chip active" data-cat="{esc(name)}">{esc(name)}</button>'
        for name, _, _ in category_items
    )

    legend = "".join(
        f"<span class='legend-item'><i style='background:{colour}'></i>{esc(label)}</span>"
        for label, _, colour in inventory_segments
    )

    generated = datetime.now().strftime("%d/%m/%Y %H:%M")
    period_label = datetime.strptime(data["period"], "%Y-%m").strftime("%B %Y") if data["period"] else "—"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kamal Wholesale Ltd — Executive Dashboard (snapshot)</title>
<style>
  :root {{
    --navy:#0f172a; --blue:#2563eb; --blue-dark:#1d4ed8; --bg:#f1f5f9;
    --card:#ffffff; --border:#e2e8f0; --text:#0f172a; --soft:#475569;
    --muted:#94a3b8; --green:#16a34a; --amber:#f59e0b; --red:#dc2626;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0; background: var(--bg); color: var(--text);
    font-family: -apple-system, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    font-size: 14px; line-height: 1.45;
  }}
  .topbar {{
    background: linear-gradient(120deg, #0f172a 0%, #16233f 60%, #1e3a8a 100%);
    color: #fff; padding: 26px 32px;
    display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 16px;
  }}
  .topbar h1 {{ margin: 0; font-size: 22px; letter-spacing: -0.2px; }}
  .topbar p {{ margin: 6px 0 0; color: #cbd5e1; font-size: 13px; }}
  .topbar .stamp {{ text-align: right; font-size: 12px; color: #cbd5e1; }}
  .topbar .stamp strong {{ display: block; color: #fff; font-size: 14px; }}
  .wrap {{ max-width: 1180px; margin: 0 auto; padding: 24px 24px 60px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px; }}
  .kpi .label {{ font-size: 11px; text-transform: uppercase; letter-spacing: 0.06em; color: var(--muted); font-weight: 700; }}
  .kpi .value {{ font-size: 23px; font-weight: 700; margin-top: 6px; letter-spacing: -0.4px; }}
  .kpi .foot {{ font-size: 11.5px; color: var(--soft); margin-top: 3px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 18px 20px; margin-bottom: 16px; }}
  .card h2 {{ margin: 0 0 4px; font-size: 15px; }}
  .card .hint {{ margin: 0 0 12px; color: var(--muted); font-size: 12px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1.55fr 1fr; gap: 16px; }}
  @media (max-width: 860px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th {{ text-align: left; font-size: 11px; text-transform: uppercase; letter-spacing: 0.05em;
        color: var(--muted); padding: 8px 8px; border-bottom: 1px solid var(--border); }}
  td {{ padding: 8px; border-bottom: 1px solid #f1f5f9; vertical-align: middle; }}
  tr:last-child td {{ border-bottom: 0; }}
  .num {{ text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }}
  .muted {{ color: var(--soft); }}
  .mono {{ font-family: Consolas, Menlo, monospace; font-size: 12px; }}
  .sub {{ display: block; color: var(--muted); font-size: 11px; }}
  .badge {{ display: inline-block; padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 700; }}
  .badge-red {{ background: #fee2e2; color: #b91c1c; }}
  .badge-amber {{ background: #fef3c7; color: #92400e; }}
  .badge-green {{ background: #dcfce7; color: #166534; }}
  .chart {{ width: 100%; height: auto; display: block; }}
  .axis {{ font-size: 10px; fill: var(--muted); }}
  .row-label {{ font-size: 11.5px; fill: var(--text); }}
  .row-value {{ font-size: 11.5px; fill: var(--soft); font-variant-numeric: tabular-nums; }}
  .donut {{ max-width: 190px; margin: 0 auto; }}
  .donut-value {{ font-size: 22px; font-weight: 700; fill: var(--text); }}
  .donut-label {{ font-size: 10px; fill: var(--muted); }}
  .legend {{ display: flex; gap: 14px; justify-content: center; margin-top: 8px; font-size: 12px; color: var(--soft); }}
  .legend-item {{ display: inline-flex; align-items: center; gap: 6px; }}
  .legend-item i {{ width: 10px; height: 10px; border-radius: 3px; display: inline-block; }}
  .meter {{ width: 92px; height: 7px; background: #eef2f7; border-radius: 999px; overflow: hidden; display: inline-block; }}
  .meter span {{ display: block; height: 100%; }}
  .footer {{ color: var(--muted); font-size: 11.5px; margin-top: 24px; border-top: 1px solid var(--border); padding-top: 14px; }}
  .card-head {{ display: flex; flex-wrap: wrap; align-items: flex-start; justify-content: space-between; gap: 10px; }}
  .hidden {{ display: none; }}
  .seg {{ display: inline-flex; border: 1px solid var(--border); border-radius: 8px; overflow: hidden; }}
  .seg-btn {{
    border: 0; background: #fff; padding: 6px 11px; font-size: 12px; font-weight: 600;
    color: var(--soft); cursor: pointer; font-family: inherit;
  }}
  .seg-btn + .seg-btn {{ border-left: 1px solid var(--border); }}
  .seg-btn.active {{ background: var(--blue); color: #fff; }}
  .chips {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 10px; }}
  .chip {{
    border: 1px solid var(--border); background: #fff; color: var(--soft);
    border-radius: 999px; padding: 4px 11px; font-size: 11.5px; font-weight: 600;
    cursor: pointer; font-family: inherit;
  }}
  .chip:hover {{ border-color: #bfdbfe; color: var(--blue-dark); }}
  .chip.active {{ background: var(--blue); border-color: var(--blue); color: #fff; }}
  th.sortable {{ cursor: pointer; user-select: none; }}
  th.sortable:hover {{ color: var(--blue-dark); }}
  th.sortable::after {{ content: " ↕"; opacity: .45; font-size: 10px; }}
  th.sortable.asc::after {{ content: " ↑"; opacity: 1; }}
  th.sortable.desc::after {{ content: " ↓"; opacity: 1; }}
  @media print {{
    body {{ background: #fff; }}
    .card, .kpi {{ break-inside: avoid; box-shadow: none; }}
    .seg, .chips {{ display: none; }}
  }}
</style>
</head>
<body>
  <header class="topbar">
    <div>
      <h1>Kamal Wholesale Ltd — Executive Dashboard</h1>
      <p>Enterprise Knowledge &amp; Business Intelligence System · Snapshot of {period_label}</p>
    </div>
    <div class="stamp">
      <strong>Static snapshot</strong>
      Generated {generated}<br>All values in ZAR, VAT excluded
    </div>
  </header>

  <main class="wrap">
    <section class="kpis">
      <div class="kpi"><div class="label">Revenue (ex-VAT)</div><div class="value">{zar(revenue, 0)}</div><div class="foot">{number(orders)} completed orders</div></div>
      <div class="kpi"><div class="label">Gross profit</div><div class="value">{zar(gross, 0)}</div><div class="foot">{pct(gross_margin)} gross margin</div></div>
      <div class="kpi"><div class="label">Net profit</div><div class="value">{zar(net, 0)}</div><div class="foot">{pct(net_margin)} net margin</div></div>
      <div class="kpi"><div class="label">Units sold</div><div class="value">{number(units)}</div><div class="foot">Across all categories</div></div>
      <div class="kpi"><div class="label">Inventory value</div><div class="value">{zar(stock_value, 0)}</div><div class="foot">{number(data['inventory']['lines'])} stock lines at cost</div></div>
    </section>

    <section class="card">
      <div class="card-head">
        <div>
          <h2>Monthly revenue and profit</h2>
          <p class="hint">Bars: revenue excluding VAT · Line: net profit for the same month</p>
        </div>
        <div class="seg" role="group" aria-label="Chart range">
          <button type="button" class="seg-btn active" data-range="all">All months</button>
          <button type="button" class="seg-btn" data-range="12">Last 12</button>
          <button type="button" class="seg-btn" data-range="6">Last 6</button>
        </div>
      </div>
      <div id="range-all">{bar_chart(short_months, month_values, profit_values, chart_id="chart-all")}</div>
      <div id="range-12" class="hidden">{bar_chart(short_months[-12:], month_values[-12:], profit_values[-12:], chart_id="chart-12")}</div>
      <div id="range-6" class="hidden">{bar_chart(short_months[-6:], month_values[-6:], profit_values[-6:], chart_id="chart-6")}</div>
    </section>

    <section class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <h2>Revenue by category</h2>
            <p class="hint">Completed sales only · click a category to isolate it</p>
          </div>
        </div>
        <div class="chips" id="cat-chips">{category_chips}</div>
        {h_bars(category_items, filterable=True)}
      </div>
      <div class="card">
        <h2>Inventory status</h2>
        <p class="hint">Stock lines by availability</p>
        {donut(inventory_segments)}
        <div class="legend">{legend}</div>
        <table style="margin-top:14px">
          <tr><td>In stock</td><td class="num">{number(data['inventory']['in_stock'])}</td></tr>
          <tr><td>Low stock</td><td class="num">{number(data['inventory']['low_stock'])}</td></tr>
          <tr><td>Out of stock</td><td class="num">{number(data['inventory']['out_of_stock'])}</td></tr>
        </table>
      </div>
    </section>

    <section class="grid-2">
      <div class="card">
        <h2>Top 10 products</h2>
        <p class="hint">Ranked by revenue</p>
        <table>
          <thead><tr><th class="sortable">Product</th><th>Category</th><th class="num sortable">Units</th><th class="num sortable">Revenue</th></tr></thead>
          <tbody>{top_rows}</tbody>
        </table>
      </div>
      <div class="card">
        <h2>Stock alerts</h2>
        <p class="hint">Lines at or below their reorder level</p>
        <table>
          <thead><tr><th class="sortable">Product</th><th class="num sortable">On hand</th><th class="num sortable">Reorder</th><th>Status</th></tr></thead>
          <tbody>{low_rows}</tbody>
        </table>
      </div>
    </section>

    <section class="card">
      <h2>Supplier delivery performance</h2>
      <p class="hint">On-time percentage of received purchase orders</p>
      <table>
        <thead><tr><th class="sortable">Supplier</th><th class="num sortable">Orders</th><th class="num sortable">Spend</th><th class="num sortable">On-time</th><th style="width:110px"></th></tr></thead>
        <tbody>{supplier_rows}</tbody>
      </table>
    </section>

    <section class="card">
      <h2>Revenue by province</h2>
      <p class="hint">Where Kamal Wholesale's customers are</p>
      {h_bars(province_items)}
    </section>

    <p class="footer">
      Snapshot generated from the EKBI database on {generated} · {number(data['partners']['customers'])} customers ·
      {number(data['partners']['suppliers'])} suppliers · {number(data['partners']['products'])} products ·
      {number(data['partners']['documents'])} documents.<br>
      This is a static view. Regenerate it with <span class="mono">python scripts/build_static_dashboard.py</span>.
    </p>
  </main>
  {STATIC_JS}
</body>
</html>
"""


def main() -> None:
    conn = connect()
    try:
        data = load(conn)
    finally:
        conn.close()

    os.makedirs(os.path.dirname(OUT_PATH), exist_ok=True)
    with open(OUT_PATH, "w", encoding="utf-8") as handle:
        handle.write(build(data))

    size = os.path.getsize(OUT_PATH)
    print(f"Static dashboard written to {OUT_PATH}")
    print(f"Size: {size / 1024:.0f} KB · period {data['period']} · "
          f"revenue {zar(float(data['totals']['revenue_completed']), 2)}")


if __name__ == "__main__":
    main()
