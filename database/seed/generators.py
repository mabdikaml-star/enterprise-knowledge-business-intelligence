"""
generators.py
-------------
Deterministic row builders for the EKBI seed data (Phase 3).

Every function returns plain lists of dictionaries whose keys match the
database column names exactly, so `seed_all.py` can insert them directly.

All randomness comes from a single seeded `random.Random` instance, so the
same seed always produces the same database — essential for reproducible
analytics, tests and portfolio screenshots.
"""

import datetime as dt
import hashlib
import random

from reference_data import (
    DEPARTMENTS, USERS, DEMO_PASSWORDS, CUSTOMERS, SUPPLIERS, CATEGORIES,
    PRODUCTS, SEASONALITY, YOY_GROWTH, BASE_SALES_PER_MONTH, WEEKDAY_WEIGHTS,
    PERIOD_START, PERIOD_END, DOCUMENT_CATEGORIES, DOCUMENT_TAGS, DOCUMENTS,
    SA_FIRST_NAMES, SA_LAST_NAMES,
)

VAT_RATE = 0.15                     # South African VAT
WAREHOUSES = ["Johannesburg HQ", "Gauteng Warehouse", "KZN Warehouse", "Western Cape Warehouse"]

# Monthly operating expenses (category, department, monthly amount ZAR, day of month)
# Sized so the business is profitable but with realistic margin pressure —
# the Decision Support module needs something to talk about.
OPERATING_EXPENSES = [
    ("Salaries",  "EXE",  45000, 25),
    ("Salaries",  "SAL",  80000, 25),
    ("Salaries",  "WHD",  55000, 25),
    ("Salaries",  "PRO",  28000, 25),
    ("Salaries",  "FIN",  36000, 25),
    ("Salaries",  "HRM",  22000, 25),
    ("Salaries",  "IT",   30000, 25),
    ("Rent",      "EXE",  42000,  1),
    ("Transport", "WHD",  26000, 10),
    ("Utilities", "WHD",  15000, 12),
    ("Marketing", "SAL",  12000, 15),
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def hash_password(password: str, rng: random.Random) -> str:
    """
    Return a Werkzeug-compatible PBKDF2 hash:
        pbkdf2:sha256:260000$<salt>$<hex digest>

    Werkzeug's `check_password_hash()` can verify this format directly, so the
    Flask login built in Phase 4 needs no custom verification code.
    """
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    salt = "".join(rng.choice(alphabet) for _ in range(16))
    iterations = 260_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), iterations)
    return f"pbkdf2:sha256:{iterations}${salt}${digest.hex()}"


def month_range(start=(2025, 1), end=(2026, 11)):
    """Yield (year, month) tuples inclusive of both endpoints."""
    y, m = start
    while (y, m) <= end:
        yield (y, m)
        m += 1
        if m == 13:
            y, m = y + 1, 1


def days_in_month(year: int, month: int) -> int:
    if month == 12:
        nxt = dt.date(year + 1, 1, 1)
    else:
        nxt = dt.date(year, month + 1, 1)
    return (nxt - dt.date(year, month, 1)).days


def weighted_choice(rng, items, weights):
    return rng.choices(items, weights=weights, k=1)[0]


def money(x: float) -> float:
    """Round to 2 decimal places — money is never stored with more precision."""
    return round(x + 1e-9, 2)


def vat_split(subtotal: float):
    """Return (vat_amount, total_amount) for an ex-VAT subtotal."""
    vat = money(subtotal * VAT_RATE)
    return vat, money(subtotal + vat)


# ---------------------------------------------------------------------------
# 1. Departments & users
# ---------------------------------------------------------------------------
def build_departments_users(rng):
    departments, users = [], []
    dept_id_by_code = {}

    for i, (code, name, desc) in enumerate(DEPARTMENTS, start=1):
        departments.append({
            "department_id": i,
            "department_name": name,
            "department_code": code,
            "description": desc,
            "manager_id": None,          # set after users exist (circular FK)
            "is_active": 1,
        })
        dept_id_by_code[code] = i

    for i, (emp_no, first, last, email, role, dept_code, phone) in enumerate(USERS, start=1):
        users.append({
            "user_id": i,
            "employee_number": emp_no,
            "first_name": first,
            "last_name": last,
            "email": email,
            "password_hash": hash_password(DEMO_PASSWORDS[role], rng),
            "role": role,
            "department_id": dept_id_by_code[dept_code],
            "phone": phone,
            "is_active": 1,
            "last_login_at": None,
        })

    # Department manager = the highest-ranked user in that department
    for dept in departments:
        members = [u for u in users if u["department_id"] == dept["department_id"]]
        if members:
            role_rank = {"Administrator": 0, "Management": 1, "Analyst": 2, "Department Employee": 3}
            dept["manager_id"] = min(members, key=lambda u: role_rank[u["role"]])["user_id"]

    return departments, users, dept_id_by_code


# ---------------------------------------------------------------------------
# 2. Customers & suppliers
# ---------------------------------------------------------------------------
def build_customers(rng):
    rows = []
    for i, (name, ctype, province, city, credit, terms) in enumerate(CUSTOMERS, start=1):
        contact = f"{rng.choice(SA_FIRST_NAMES)} {rng.choice(SA_LAST_NAMES)}"
        slug = name.lower().replace(" & ", "-").replace(" ", "-").replace(".", "")
        rows.append({
            "customer_id": i,
            "customer_code": f"CUS-{i:03d}",
            "customer_name": name,
            "customer_type": ctype,
            "contact_person": contact,
            "email": f"info@{slug}.co.za",
            "phone": f"+27 {rng.randint(10, 87):02d} {rng.randint(100, 999)} {rng.randint(1000, 9999)}",
            "province": province,
            "city": city,
            "address": f"Shop {rng.randint(1, 60)}, {rng.choice(['Main Road', 'Church Street', 'Voortrekker Road', 'Commissioner Street'])}, {city}",
            "vat_number": f"4{rng.randint(100000000, 999999999)}",
            "credit_limit": money(credit),
            "payment_terms_days": terms,
            "is_active": 1,
        })
    return rows


def build_suppliers(rng):
    rows = []
    for i, (name, category, province, city, lead, reliability) in enumerate(SUPPLIERS, start=1):
        contact = f"{rng.choice(SA_FIRST_NAMES)} {rng.choice(SA_LAST_NAMES)}"
        slug = name.lower().replace(" ", "").replace(".", "").replace("&", "and")
        rows.append({
            "supplier_id": i,
            "supplier_code": f"SUP-{i:03d}",
            "supplier_name": name,
            "category": category,
            "contact_person": contact,
            "email": f"sales@{slug}.co.za",
            "phone": f"+27 {rng.randint(10, 87):02d} {rng.randint(100, 999)} {rng.randint(1000, 9999)}",
            "province": province,
            "city": city,
            "address": f"{rng.randint(1, 40)} {rng.choice(['Industrial Road', 'Warehouse Park', 'Factory Lane'])}, {city}",
            "vat_number": f"4{rng.randint(100000000, 999999999)}",
            "payment_terms_days": rng.choice([30, 30, 45, 60]),
            "average_lead_time_days": lead,
            "reliability_score": money(reliability),
            "is_active": 1,
        })
    return rows


# ---------------------------------------------------------------------------
# 3. Categories & products
# ---------------------------------------------------------------------------
def build_categories_products(rng, suppliers):
    categories = []
    for i, (name, desc) in enumerate(CATEGORIES, start=1):
        categories.append({
            "category_id": i,
            "category_name": name,
            "description": desc,
            "is_active": 1,
        })
    cat_id = {c["category_name"]: c["category_id"] for c in categories}

    # Which suppliers can supply each category
    suppliers_by_category = {}
    for s in suppliers:
        suppliers_by_category.setdefault(s["category"], []).append(s["supplier_id"])

    products = []
    for i, (sku, name, cat, uom, price, cost, shelf, weight) in enumerate(PRODUCTS, start=1):
        pool = suppliers_by_category.get(cat) or [suppliers[0]["supplier_id"]]
        products.append({
            "product_id": i,
            "sku": sku,
            "product_name": name,
            "category_id": cat_id[cat],
            "supplier_id": pool[i % len(pool)],
            "unit_of_measure": uom,
            "unit_price": money(price),
            "cost_price": money(cost),
            "reorder_level": 0,       # filled in after demand is calculated
            "reorder_quantity": 0,
            "shelf_life_days": shelf,
            "is_active": 1,
            "_weight": weight,        # internal — not inserted
        })
    return categories, products


# ---------------------------------------------------------------------------
# 4. Sales
# ---------------------------------------------------------------------------
def build_sales(rng, products, customers, sales_user_ids, sales_dept_id):
    """Generate sales transactions and line items for the full trading period."""
    sales, items = [], []
    units_sold = {p["product_id"]: 0.0 for p in products}
    seq_by_year = {}

    product_ids = [p["product_id"] for p in products]
    product_by_id = {p["product_id"]: p for p in products}
    product_weights = [p["_weight"] for p in products]

    customer_ids = [c["customer_id"] for c in customers]
    # Bigger customers (higher credit limit) order more often
    customer_weights = [max(1.0, c["credit_limit"] ** 0.5) for c in customers]
    customer_by_id = {c["customer_id"]: c for c in customers}

    weekday_weights = WEEKDAY_WEIGHTS

    for (year, month) in month_range(PERIOD_START, PERIOD_END):
        season = SEASONALITY[month] * (YOY_GROWTH if year == 2026 else 1.0)
        n_sales = int(round(BASE_SALES_PER_MONTH * season))
        n_days = days_in_month(year, month)

        # Day-of-month weights: busier weekdays, quieter month-end
        day_weights = []
        for d in range(1, n_days + 1):
            wd = dt.date(year, month, d).weekday()
            day_weights.append(weekday_weights[wd])
        days = list(range(1, n_days + 1))

        for _ in range(n_sales):
            day = weighted_choice(rng, days, day_weights)
            sale_date = dt.date(year, month, day)

            seq_by_year[year] = seq_by_year.get(year, 0) + 1
            sale_number = f"SAL-{year}-{seq_by_year[year]:04d}"

            customer = customer_by_id[weighted_choice(rng, customer_ids, customer_weights)]

            # 1-5 lines per sale; wholesalers buy more lines
            size_bias = {"Wholesaler": 1.0, "Retailer": 0.0, "Hospitality": 0.0,
                         "Spaza Shop": -1.0, "Institution": 0.0}.get(customer["customer_type"], 0.0)
            n_lines = 1 + int(rng.random() * 2) + int(max(0, size_bias + rng.random() * 2))
            n_lines = min(5, max(1, n_lines))

            chosen = set()
            while len(chosen) < n_lines:
                chosen.add(weighted_choice(rng, product_ids, product_weights))

            subtotal = 0.0
            line_rows = []
            for pid in chosen:
                product = product_by_id[pid]

                # Quantity: bigger customers buy bigger quantities
                if customer["customer_type"] == "Wholesaler":
                    qty = rng.choice([12, 24, 24, 36, 48, 60, 96])
                elif customer["customer_type"] == "Spaza Shop":
                    qty = rng.choice([1, 2, 6, 6, 12, 12, 24])
                else:
                    qty = rng.choice([6, 12, 12, 24, 24, 36, 48])

                # Occasional volume discount
                discount = 0.0
                if qty >= 48 and rng.random() < 0.35:
                    discount = rng.choice([2.5, 5.0, 7.5, 10.0])

                line_total = money(qty * product["unit_price"] * (1 - discount / 100))
                subtotal += line_total
                units_sold[pid] += qty

                line_rows.append({
                    "sale_id": None,          # filled after the sale gets its id
                    "product_id": pid,
                    "quantity": qty,
                    "unit_price": product["unit_price"],
                    "discount_percent": money(discount),
                    "line_total": line_total,
                })

            subtotal = money(subtotal)
            vat_amount, total_amount = vat_split(subtotal)

            status = "Completed"
            r = rng.random()
            if r >= 0.96:
                status = "Pending"
            elif r >= 0.93:
                status = "Cancelled"
            elif r >= 0.92:
                status = "Returned"

            payment = weighted_choice(rng, ["EFT", "Cash", "Card", "Credit"], [55, 25, 10, 10])

            notes = None
            if month == 12 and rng.random() < 0.25:
                notes = "Festive season bulk order"

            sale_id = len(sales) + 1
            sales.append({
                "sale_id": sale_id,
                "sale_number": sale_number,
                "customer_id": customer["customer_id"],
                "department_id": sales_dept_id,
                "sold_by_user_id": rng.choice(sales_user_ids),
                "sale_date": sale_date.isoformat(),
                "due_date": (sale_date + dt.timedelta(days=customer["payment_terms_days"])).isoformat(),
                "status": status,
                "subtotal": subtotal,
                "vat_amount": vat_amount,
                "total_amount": total_amount,
                "payment_method": payment,
                "notes": notes,
            })
            for line in line_rows:
                line["sale_id"] = sale_id
                items.append(line)

    return sales, items, units_sold


# ---------------------------------------------------------------------------
# 5. Inventory
# ---------------------------------------------------------------------------
def build_inventory(rng, products, units_sold):
    """
    Stock on hand is derived from the demand actually observed in the sales
    data, so inventory levels, reorder levels and stock alerts all stay
    internally consistent with the rest of the database.
    """
    months = len(list(month_range(PERIOD_START, PERIOD_END)))
    days = months * 30.44
    daily = {pid: units_sold[pid] / days for pid in units_sold}

    # Rank products by velocity so fast movers are stocked in more warehouses
    ranked = sorted(products, key=lambda p: units_sold[p["product_id"]], reverse=True)

    inventory = []
    inv_id = 0
    for rank, product in enumerate(ranked):
        pid = product["product_id"]
        rate = daily[pid]

        product["reorder_level"] = max(1, int(round(rate * 7)))
        product["reorder_quantity"] = max(1, int(round(rate * 21)))

        if rank < 25:
            locations = WAREHOUSES
        elif rank < 55:
            locations = WAREHOUSES[:2]
        else:
            locations = [WAREHOUSES[0]]

        share = {1: 1.0, 2: 0.65, 4: 0.40}[len(locations)]
        cover_days = rng.uniform(21, 45)

        for loc in locations:
            inv_id += 1
            inventory.append({
                "inventory_id": inv_id,
                "product_id": pid,
                "warehouse_location": loc,
                "quantity_on_hand": money(rate * share * cover_days),
                "quantity_reserved": money(rate * share * rng.uniform(0, 2)),
                "last_count_date": dt.date(2026, 11, rng.randint(1, 28)).isoformat(),
            })

    # Deliberately create stock alerts so the Inventory module has something to show
    zero_products = rng.sample([p for p in ranked[:40]], 6)
    for product in zero_products:
        row = next(r for r in inventory if r["product_id"] == product["product_id"])
        row["quantity_on_hand"] = 0
        row["quantity_reserved"] = 0

    low_products = rng.sample([p for p in ranked[:60] if p not in zero_products], 10)
    for product in low_products:
        row = next(r for r in inventory if r["product_id"] == product["product_id"])
        row["quantity_on_hand"] = money(max(1, product["reorder_level"] - 1))

    return inventory


# ---------------------------------------------------------------------------
# 6. Purchase orders
# ---------------------------------------------------------------------------
def build_purchases(rng, products, suppliers, procurement_user_ids, units_sold):
    """Generate purchase orders with line items, linked to the supplier catalogue."""
    pos, items = [], []
    seq_by_year = {}
    product_by_supplier = {}
    for p in products:
        product_by_supplier.setdefault(p["supplier_id"], []).append(p)

    # Daily demand per product (used to size order quantities)
    months = len(list(month_range(PERIOD_START, PERIOD_END)))
    days = months * 30.44
    demand = {pid: units_sold.get(pid, 0.0) / days for pid in units_sold}

    for (year, month) in month_range(PERIOD_START, PERIOD_END):
        for supplier in suppliers:
            catalogue = product_by_supplier.get(supplier["supplier_id"], [])
            if not catalogue:
                continue
            # 1-2 orders per supplier per month
            for _ in range(rng.choice([1, 1, 2])):
                day = rng.randint(1, days_in_month(year, month))
                order_date = dt.date(year, month, day)

                seq_by_year[year] = seq_by_year.get(year, 0) + 1
                po_number = f"PO-{year}-{seq_by_year[year]:04d}"

                n_lines = rng.randint(3, min(8, len(catalogue)))
                chosen = rng.sample(catalogue, n_lines)

                subtotal = 0.0
                line_rows = []
                for product in chosen:
                    rate = demand.get(product["product_id"], 0.0)
                    cover = rng.uniform(20, 45)
                    qty = max(6, int(round(rate * cover))) if rate else rng.randint(12, 48)
                    unit_cost = money(product["cost_price"] * rng.uniform(0.97, 1.03))
                    line_total = money(qty * unit_cost)
                    subtotal += line_total
                    line_rows.append({
                        "product_id": product["product_id"],
                        "quantity_ordered": qty,
                        "quantity_received": 0,
                        "unit_cost": unit_cost,
                        "line_total": line_total,
                    })

                subtotal = money(subtotal)
                vat_amount, total_amount = vat_split(subtotal)

                r = rng.random()
                if r < 0.82:
                    status = "Received"
                elif r < 0.90:
                    status = "Approved"
                elif r < 0.98:
                    status = "Pending"
                else:
                    status = "Cancelled"

                expected = order_date + dt.timedelta(days=supplier["average_lead_time_days"])
                actual = None
                if status == "Received":
                    # On-time performance follows the supplier's reliability score,
                    # so the Supplier Intelligence module has a realistic spread.
                    on_time_prob = (supplier["reliability_score"] / 100.0) * 0.95
                    if rng.random() < on_time_prob:
                        actual = expected + dt.timedelta(days=rng.choice([-1, 0, 0]))
                    else:
                        actual = expected + dt.timedelta(days=rng.choice([1, 2, 3, 4, 6, 8]))

                po_id = len(pos) + 1
                pos.append({
                    "purchase_order_id": po_id,
                    "po_number": po_number,
                    "supplier_id": supplier["supplier_id"],
                    "ordered_by_user_id": rng.choice(procurement_user_ids),
                    "order_date": order_date.isoformat(),
                    "expected_delivery_date": expected.isoformat(),
                    "actual_delivery_date": actual.isoformat() if actual else None,
                    "status": status,
                    "subtotal": subtotal,
                    "vat_amount": vat_amount,
                    "total_amount": total_amount,
                    "notes": None,
                })
                for line in line_rows:
                    line["purchase_order_id"] = po_id
                    line["quantity_received"] = line["quantity_ordered"] if status == "Received" else 0
                    items.append(line)

    return pos, items


# ---------------------------------------------------------------------------
# 7. Financial transactions
# ---------------------------------------------------------------------------
def build_finance(rng, sales, purchase_orders, dept_id_by_code, finance_user_ids):
    """
    One income row per completed sale (ex-VAT, accounting basis) and one COGS
    row per received purchase order, plus monthly operating expenses.
    """
    rows = []

    for sale in sales:
        if sale["status"] != "Completed":
            continue
        rows.append({
            "transaction_id": len(rows) + 1,
            "transaction_date": sale["sale_date"],
            "transaction_type": "Income",
            "category": "Sales Revenue",
            "description": f"Sales revenue - {sale['sale_number']}",
            "amount": sale["subtotal"],
            "department_id": sale["department_id"],
            "related_sale_id": sale["sale_id"],
            "related_purchase_id": None,
            "created_by_user_id": rng.choice(finance_user_ids),
        })

    for po in purchase_orders:
        if po["status"] != "Received":
            continue
        rows.append({
            "transaction_id": len(rows) + 1,
            "transaction_date": po["actual_delivery_date"] or po["order_date"],
            "transaction_type": "Expense",
            "category": "Cost of Goods Sold",
            "description": f"Stock purchase - {po['po_number']}",
            "amount": po["subtotal"],
            "department_id": dept_id_by_code["PRO"],
            "related_sale_id": None,
            "related_purchase_id": po["purchase_order_id"],
            "created_by_user_id": rng.choice(finance_user_ids),
        })

    for (year, month) in month_range(PERIOD_START, PERIOD_END):
        n_days = days_in_month(year, month)
        for (category, dept_code, amount, day) in OPERATING_EXPENSES:
            d = min(day, n_days)
            rows.append({
                "transaction_id": len(rows) + 1,
                "transaction_date": dt.date(year, month, d).isoformat(),
                "transaction_type": "Expense",
                "category": category,
                "description": f"{category} - {dt.date(year, month, 1):%B %Y}",
                "amount": money(amount * rng.uniform(0.97, 1.03)),
                "department_id": dept_id_by_code[dept_code],
                "related_sale_id": None,
                "related_purchase_id": None,
                "created_by_user_id": rng.choice(finance_user_ids),
            })

        # Occasional equipment purchases and other income
        if month % 5 == 0:
            rows.append({
                "transaction_id": len(rows) + 1,
                "transaction_date": dt.date(year, month, 18).isoformat(),
                "transaction_type": "Expense",
                "category": "Equipment",
                "description": f"IT equipment replacement - {dt.date(year, month, 1):%B %Y}",
                "amount": money(rng.uniform(25000, 65000)),
                "department_id": dept_id_by_code["IT"],
                "related_sale_id": None,
                "related_purchase_id": None,
                "created_by_user_id": rng.choice(finance_user_ids),
            })
        if rng.random() < 0.4:
            rows.append({
                "transaction_id": len(rows) + 1,
                "transaction_date": dt.date(year, month, rng.randint(5, 25)).isoformat(),
                "transaction_type": "Income",
                "category": "Other Income",
                "description": f"Scrap sales and rebates - {dt.date(year, month, 1):%B %Y}",
                "amount": money(rng.uniform(3000, 12000)),
                "department_id": dept_id_by_code["FIN"],
                "related_sale_id": None,
                "related_purchase_id": None,
                "created_by_user_id": rng.choice(finance_user_ids),
            })

    return rows


# ---------------------------------------------------------------------------
# 8. Budgets
# ---------------------------------------------------------------------------
def build_budgets(rng, dept_id_by_code):
    rows = []
    budget_id = 0
    for (year, month) in month_range(PERIOD_START, PERIOD_END):
        for (category, dept_code, amount, _) in OPERATING_EXPENSES:
            budget_id += 1
            rows.append({
                "budget_id": budget_id,
                "department_id": dept_id_by_code[dept_code],
                "budget_year": year,
                "budget_month": month,
                "category": category,
                "budgeted_amount": money(amount * rng.uniform(0.93, 1.07)),
            })
    return rows


# ---------------------------------------------------------------------------
# 9. Knowledge management library
# ---------------------------------------------------------------------------
def build_documents(rng, dept_id_by_code, users,
                    upload_root="uploads/documents", disk_prefix="backend"):
    """
    Build documents, versions, tag links, access log and audit log.

    `file_path` stored in the database is relative to the Flask app root
    (e.g. "uploads/documents/policy.txt"); the seed writes the actual file to
    "<project>/<disk_prefix>/<file_path>".
    """
    categories = []
    for i, (name, desc) in enumerate(DOCUMENT_CATEGORIES, start=1):
        categories.append({
            "document_category_id": i,
            "category_name": name,
            "description": desc,
        })
    cat_id = {c["category_name"]: c["document_category_id"] for c in categories}

    tags = []
    for i, name in enumerate(DOCUMENT_TAGS, start=1):
        tags.append({"tag_id": i, "tag_name": name})
    tag_id = {t["tag_name"]: t["tag_id"] for t in tags}

    user_ids = [u["user_id"] for u in users]
    dept_users = {}
    for u in users:
        dept_users.setdefault(u["department_id"], []).append(u["user_id"])

    documents, versions, tag_map, files = [], [], [], []
    doc_number_seq = {}

    for i, (title, cat, dept_code, access, lifecycle, doc_tags) in enumerate(DOCUMENTS, start=1):
        year = 2026 if "2026" in doc_tags else 2025
        doc_number_seq[year] = doc_number_seq.get(year, 0) + 1

        safe_name = "".join(ch if ch.isalnum() else "-" for ch in title.lower())
        safe_name = "-".join(part for part in safe_name.split("-") if part)
        file_name = f"{safe_name}.txt"

        # Small readable body so downloads and previews work in Phase 7
        body = (
            f"KAMAL WHOLESALE LTD\n"
            f"{'=' * 60}\n"
            f"Document:  {title}\n"
            f"Category:  {cat}\n"
            f"Owner:     {dept_code} Department\n"
            f"Status:    {lifecycle}\n"
            f"Access:    {access}\n"
            f"{'=' * 60}\n\n"
            f"1. PURPOSE\n"
            f"This document defines how {title.lower()} is applied at Kamal Wholesale Ltd.\n\n"
            f"2. SCOPE\n"
            f"Applies to all employees, contractors and systems that process\n"
            f"company information.\n\n"
            f"3. ROLES AND RESPONSIBILITIES\n"
            f"Document owners review content annually. The Information Officer\n"
            f"ensures POPIA compliance and records retention.\n\n"
            f"4. REVIEW CYCLE\n"
            f"Reviewed annually or when legislation changes.\n\n"
            f"{'-' * 60}\n"
            f"Kamal Wholesale Ltd - fictional company created for a portfolio project.\n"
            f"All content is synthetic.\n"
        )
        file_size = len(body.encode("utf-8"))
        file_path = f"{upload_root}/{file_name}"

        n_versions = rng.choices([1, 2, 3], weights=[60, 30, 10], k=1)[0]
        owner_dept = dept_id_by_code[dept_code]
        owner = rng.choice(dept_users.get(owner_dept, user_ids))

        effective = dt.date(year, rng.randint(1, 12), rng.randint(1, 28))
        retention = dt.date(effective.year + 5, effective.month, effective.day)

        documents.append({
            "document_id": i,
            "document_number": f"DOC-{year}-{doc_number_seq[year]:04d}",
            "title": title,
            "description": f"{cat} document owned by the {dept_code} department.",
            "department_id": owner_dept,
            "document_category_id": cat_id[cat],
            "owner_user_id": owner,
            "file_name": file_name,
            "file_path": file_path,
            "file_type": "txt",
            "file_size_bytes": file_size,
            "version_number": n_versions,
            "lifecycle_status": lifecycle,
            "effective_date": effective.isoformat(),
            "retention_until": retention.isoformat(),
            "access_level": access,
            "is_current_version": 1,
        })

        for v in range(1, n_versions + 1):
            versions.append({
                "version_id": len(versions) + 1,
                "document_id": i,
                "version_number": v,
                "file_name": file_name if v == n_versions else f"{safe_name}-v{v}.txt",
                "file_path": file_path if v == n_versions else f"{upload_root}/{safe_name}-v{v}.txt",
                "file_size_bytes": file_size if v == n_versions else file_size - rng.randint(20, 400),
                "uploaded_by_user_id": owner,
                "change_notes": "Initial release" if v == 1 else f"Revision {v} - content updated",
            })
            if v < n_versions:
                files.append((f"{disk_prefix}/{upload_root}/{safe_name}-v{v}.txt", body + f"\n[Revision {v}]\n"))

        files.append((f"{disk_prefix}/{file_path}", body))

        for tag in doc_tags:
            tag_map.append({"document_id": i, "tag_id": tag_id[tag]})

    # ---- access log: who opened what, when ----
    access_rows = []
    access_id = 0
    for _ in range(520):
        doc = rng.choice(documents)
        user = rng.choice(user_ids)
        days_ago = rng.randint(0, 400)
        when = dt.datetime(2026, 12, 9) - dt.timedelta(days=days_ago,
                                                       hours=rng.randint(0, 10),
                                                       minutes=rng.randint(0, 59))
        access_id += 1
        access_rows.append({
            "access_id": access_id,
            "document_id": doc["document_id"],
            "user_id": user,
            "access_type": weighted_choice(rng, ["View", "View", "Download", "Download", "Edit"], [50, 20, 15, 10, 5]),
            "accessed_at": when.strftime("%Y-%m-%d %H:%M:%S"),
            "ip_address": f"10.0.{rng.randint(0, 5)}.{rng.randint(2, 250)}",
        })

    # ---- audit log: system events ----
    audit_rows = []
    actions = [
        ("LOGIN", "User", 0.55), ("LOGOUT", "User", 0.15),
        ("DOCUMENT_VIEW", "Document", 0.10), ("DOCUMENT_DOWNLOAD", "Document", 0.08),
        ("DOCUMENT_UPLOAD", "Document", 0.05), ("REPORT_EXPORT", "Report", 0.05),
        ("RECORD_CREATE", "SalesTransaction", 0.02),
    ]
    for _ in range(320):
        action, entity = weighted_choice(rng, actions, [a[2] for a in actions])[:2]
        days_ago = rng.randint(0, 400)
        when = dt.datetime(2026, 12, 9) - dt.timedelta(days=days_ago,
                                                       hours=rng.randint(0, 10))
        audit_rows.append({
            "audit_id": len(audit_rows) + 1,
            "user_id": rng.choice(user_ids),
            "action": action,
            "entity_type": entity,
            "entity_id": rng.randint(1, 50) if entity != "User" else None,
            "details": f"{action.lower().replace('_', ' ')} performed",
            "ip_address": f"10.0.{rng.randint(0, 5)}.{rng.randint(2, 250)}",
            "created_at": when.strftime("%Y-%m-%d %H:%M:%S"),
        })

    return {
        "document_categories": categories,
        "document_tags": tags,
        "documents": documents,
        "document_versions": versions,
        "document_tag_map": tag_map,
        "document_access_log": access_rows,
        "audit_log": audit_rows,
        "files": files,
    }
