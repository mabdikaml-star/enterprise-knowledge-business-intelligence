#!/usr/bin/env python3
"""
make_data_profile.py
--------------------
Render a two-panel profile of the seeded dataset:
  1. Monthly revenue (ex-VAT) with the festive-season peak visible
  2. Revenue by product category

Output: screenshots/phase3_data_profile.png
Usage:  python database/seed/make_data_profile.py
"""
import os
import sqlite3
from collections import OrderedDict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB = os.path.join(PROJECT_ROOT, "ekbi.db")
OUT = os.path.join(PROJECT_ROOT, "screenshots", "phase3_data_profile.png")

NAVY, BLUE, LIGHT = "#0f172a", "#2563eb", "#e2e8f0"


def fetch(sql):
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    rows = conn.execute(sql).fetchall()
    conn.close()
    return rows


def zar(x, _):
    return f"R {x/1e6:.1f}m" if x >= 1e6 else f"R {x/1e3:.0f}k"


def main():
    monthly = OrderedDict()
    for r in fetch("""
        SELECT substr(sale_date,1,7) AS m, SUM(subtotal) AS rev
        FROM sales_transactions WHERE status='Completed'
        GROUP BY m ORDER BY m
    """):
        monthly[r["m"]] = r["rev"]

    cats = fetch("""
        SELECT pc.category_name AS c, SUM(si.line_total) AS rev
        FROM sales_items si
        JOIN sales_transactions st ON st.sale_id = si.sale_id
        JOIN products p ON p.product_id = si.product_id
        JOIN product_categories pc ON pc.category_id = p.category_id
        WHERE st.status='Completed'
        GROUP BY pc.category_name ORDER BY rev DESC
    """)

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "axes.edgecolor": "#cbd5e1",
        "axes.labelcolor": NAVY,
        "text.color": NAVY,
        "xtick.color": "#475569",
        "ytick.color": "#475569",
    })

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.4),
                                   gridspec_kw={"width_ratios": [1.45, 1]})
    fig.patch.set_facecolor("#f8fafc")

    # ---- Panel 1: monthly revenue ----
    labels = list(monthly.keys())
    values = list(monthly.values())
    colours = [BLUE] * len(values)
    peak = values.index(max(values))
    colours[peak] = "#dc2626"

    ax1.set_facecolor("white")
    ax1.bar(range(len(values)), values, color=colours, width=0.72)
    ax1.set_title("Monthly revenue (ex-VAT) — festive-season peak highlighted",
                  fontsize=12, fontweight="bold", loc="left", pad=12)
    ax1.set_xticks(range(len(labels)))
    ax1.set_xticklabels([l[2:] for l in labels], rotation=60, fontsize=8.5)
    ax1.yaxis.set_major_formatter(FuncFormatter(zar))
    ax1.set_ylim(0, max(values) * 1.30)
    ax1.grid(axis="y", color=LIGHT, linewidth=0.8)
    ax1.set_axisbelow(True)
    for s in ("top", "right"):
        ax1.spines[s].set_visible(False)
    ax1.annotate(f"Dec 2025\nR {values[peak]/1e6:.2f}m",
                 xy=(peak, values[peak]), xytext=(peak, values[peak] * 1.14),
                 ha="center", fontsize=9, color="#dc2626", fontweight="bold")

    # ---- Panel 2: revenue by category ----
    ax2.set_facecolor("white")
    names = [r["c"] for r in cats][::-1]
    revs = [r["rev"] for r in cats][::-1]
    ax2.barh(names, revs, color=BLUE, height=0.65)
    ax2.set_title("Revenue by product category", fontsize=12,
                  fontweight="bold", loc="left", pad=12)
    ax2.xaxis.set_major_formatter(FuncFormatter(zar))
    ax2.grid(axis="x", color=LIGHT, linewidth=0.8)
    ax2.set_axisbelow(True)
    for s in ("top", "right"):
        ax2.spines[s].set_visible(False)
    ax2.tick_params(axis="y", labelsize=9)

    fig.suptitle("EKBI — Kamal Wholesale Ltd  ·  Phase 3 sample-data profile",
                 fontsize=14, fontweight="bold", x=0.01, ha="left", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    fig.savefig(OUT, dpi=160, facecolor=fig.get_facecolor())
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
