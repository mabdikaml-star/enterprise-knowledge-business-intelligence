# EKBI — Data Dictionary (Phase 2)
## Kamal Wholesale Ltd — 20 tables, 5 BI views

> **How to read this:** `PK` = primary key · `FK` = foreign key · `UK` = unique key · `NN` = NOT NULL · `CHK` = CHECK constraint. Money is always `DECIMAL` in ZAR (R). Dates display as `DD/MM/YYYY` in the app.

---

## 1. Organisation

### `departments` — Company departments (Sales, Warehouse, Procurement, Finance, HR, IT)
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| department_id | SERIAL / INTEGER | PK | Surrogate key |
| department_name | VARCHAR(100) | NN, UK | e.g. Sales, Warehouse |
| department_code | VARCHAR(20) | NN, UK | e.g. SAL, WH |
| description | TEXT | — | Department purpose |
| manager_id | INTEGER | FK → users.user_id | Department manager (added after users) |
| is_active | BOOLEAN | NN, DEFAULT TRUE | Soft-delete flag |
| created_at / updated_at | TIMESTAMP | NN, DEFAULT now | Audit timestamps |

### `users` — System users / employees (one row per login account)
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| user_id | SERIAL | PK | Surrogate key |
| employee_number | VARCHAR(20) | NN, UK | e.g. KW-001 |
| first_name / last_name | VARCHAR(50) | NN | Employee name |
| email | VARCHAR(150) | NN, UK | Login email |
| password_hash | VARCHAR(255) | NN | Werkzeug hash — never plain text |
| role | VARCHAR(30) | NN, CHK | Administrator / Management / Analyst / Department Employee |
| department_id | INTEGER | NN, FK → departments | Employee's department |
| phone | VARCHAR(20) | — | Contact number |
| is_active | BOOLEAN | NN, DEFAULT TRUE | Disable account without deleting history |
| last_login_at | TIMESTAMP | — | Updated on login |

## 2. Trading partners

### `customers` — Retailers, spaza shops, hospitality, institutions
Key fields: `customer_code` (UK, CUS-001), `customer_name` (NN), `customer_type` (CHK: Retailer/Spaza Shop/Hospitality/Institution/Wholesaler/Other), `province`, `city`, `vat_number`, `credit_limit` DECIMAL(12,2) ≥0, `payment_terms_days` ≥0, `is_active`.

### `suppliers` — Local SA suppliers
Key fields: `supplier_code` (UK, SUP-001), `supplier_name` (NN), `category`, `province`, `vat_number`, `payment_terms_days`, `average_lead_time_days`, `reliability_score` DECIMAL(5,2) 0–100 (computed in Phase 6, stored for dashboard), `is_active`.

## 3. Products

### `product_categories` — Beverages, Snacks, Household, Personal Care, Foods…
`category_id` PK, `category_name` NN+UK, `description`, `is_active`.

### `products` — Product master (one row per SKU)
`product_id` PK, `sku` NN+UK (KW-BEV-001), `product_name` NN, `category_id` FK→product_categories, `supplier_id` FK→suppliers (nullable — not every product has a single supplier), `unit_of_measure` CHK (Unit/Case/Pallet/Box/Litre/Kg), `unit_price` >0, `cost_price` ≥0, `reorder_level` ≥0, `reorder_quantity` ≥0, `shelf_life_days` >0 nullable, `is_active`.

## 4. Sales

### `sales_transactions` — Sale header (one row per invoice/order)
`sale_id` PK, `sale_number` NN+UK (SAL-2024-0001), `customer_id` FK, `department_id` FK, `sold_by_user_id` FK→users, `sale_date` NN, `due_date`, `status` CHK (Completed/Pending/Cancelled/Returned), `subtotal`/`vat_amount`/`total_amount` DECIMAL(12,2) ≥0, `payment_method` CHK (Cash/EFT/Credit/Card), `notes`.

### `sales_items` — Sale line items (one row per product per sale)
`sale_item_id` PK, `sale_id` FK→sales_transactions **ON DELETE CASCADE**, `product_id` FK, `quantity` >0, `unit_price` ≥0, `discount_percent` 0–100, `line_total` ≥0, **UK(sale_id, product_id)** — a product appears once per sale.

## 5. Purchasing

### `purchase_orders` — Purchase order header
`purchase_order_id` PK, `po_number` NN+UK (PO-2024-0001), `supplier_id` FK, `ordered_by_user_id` FK, `order_date` NN, `expected_delivery_date`, `actual_delivery_date`, `status` CHK (Pending/Approved/Received/Cancelled), `subtotal`/`vat_amount`/`total_amount` ≥0.

### `purchase_items` — PO line items
`purchase_item_id` PK, `purchase_order_id` FK CASCADE, `product_id` FK, `quantity_ordered` >0, `quantity_received` ≥0, `unit_cost` ≥0, `line_total` ≥0, UK(purchase_order_id, product_id).

## 6. Inventory

### `inventory` — Stock per product per warehouse
`inventory_id` PK, `product_id` FK, `warehouse_location` CHK (Johannesburg HQ / Gauteng Warehouse / KZN Warehouse / Western Cape Warehouse), `quantity_on_hand` ≥0, `quantity_reserved` ≥0, `last_count_date`, **UK(product_id, warehouse_location)** — one stock row per product per warehouse.

## 7. Finance

### `financial_transactions` — All income & expenses (single ledger)
`transaction_id` PK, `transaction_date` NN, `transaction_type` CHK (Income/Expense), `category` CHK (Sales Revenue, Cost of Goods Sold, Salaries, Transport, Rent, Marketing, Utilities, Equipment, Other Income, Other Expense), `description` NN, `amount` >0, `department_id` FK nullable, `related_sale_id` FK nullable, `related_purchase_id` FK nullable, `created_by_user_id` FK.

### `budgets` — Monthly departmental budgets (budget vs actual in Phase 6)
`budget_id` PK, `department_id` FK, `budget_year` 2000–2100, `budget_month` 1–12, `category`, `budgeted_amount` ≥0, UK(department_id, budget_year, budget_month, category).

## 8. Knowledge Management

### `document_categories` — Policies, Reports, Contracts, Procedures, Training…
`document_category_id` PK, `category_name` NN+UK, `description`.

### `documents` — Document master (one row per logical document, current version)
`document_id` PK, `document_number` NN+UK (DOC-2024-0001), `title` NN, `description`, `department_id` FK, `document_category_id` FK, `owner_user_id` FK, `file_name`, `file_path`, `file_type`, `file_size_bytes` ≥0, `version_number` ≥1, `lifecycle_status` CHK (Draft/Approved/Archived), `effective_date`, `retention_until`, `access_level` CHK (Public/Department/Restricted), `is_current_version`.

### `document_tags` + `document_tag_map` — Many-to-many tagging
`document_tags`: `tag_id` PK, `tag_name` NN+UK. `document_tag_map`: composite PK(document_id, tag_id), both FKs CASCADE — resolves the many-to-many between documents and tags.

### `document_versions` — Version history (one row per uploaded version)
`version_id` PK, `document_id` FK CASCADE, `version_number` ≥1, `file_name`, `file_path`, `file_size_bytes`, `uploaded_by_user_id` FK, `change_notes`, UK(document_id, version_number).

### `document_access_log` — Who viewed/downloaded what, when (usage analytics + POPIA)
`access_id` PK, `document_id` FK CASCADE, `user_id` FK, `access_type` CHK (View/Download/Upload/Edit/Delete), `accessed_at`, `ip_address`.

## 9. Governance

### `audit_log` — System-wide audit trail
`audit_id` PK, `user_id` FK nullable (NULL = failed login), `action` (LOGIN, UPLOAD, DOWNLOAD, REPORT…), `entity_type`, `entity_id`, `details`, `ip_address`, `created_at`.

## 10. BI Views (read-only, for dashboards / Power BI)

| View | Purpose | Feeds module |
|------|---------|--------------|
| `v_monthly_performance` | Revenue by month | A Executive, E Financial |
| `v_sales_by_product` | Units & revenue per product | B Sales |
| `v_inventory_status` | Stock + Low/Out-of-stock flag | C Inventory |
| `v_supplier_spend` | Spend & order count per supplier | D Supplier |
| `v_financial_summary` | Income/expense by category | E Financial |

## 11. Relationship summary (cardinality)

- departments 1—∞ users, sales, budgets, financial transactions, documents
- users 1—∞ sales, purchase orders, financial transactions, documents, audit log
- customers 1—∞ sales_transactions
- suppliers 1—∞ products, purchase_orders
- product_categories 1—∞ products
- sales_transactions 1—∞ sales_items (CASCADE delete)
- purchase_orders 1—∞ purchase_items (CASCADE delete)
- products 1—∞ inventory (one row per warehouse)
- documents 1—∞ document_versions, document_access_log; ∞—∞ document_tags via document_tag_map

## 12. Design rules applied

1. **Third Normal Form (3NF):** No repeating groups; every non-key fact depends on the whole key. E.g. product price lives only in `products`, not copied into every sale.
2. **Surrogate PKs + natural UKs:** `SERIAL` PKs for joins, plus UKs on business codes (SKU, sale_number, email) to prevent duplicates.
3. **DECIMAL for money, never FLOAT** — avoids rounding errors in ZAR amounts.
4. **CHECK constraints** enforce business rules at the database level (negative stock/quantities impossible).
5. **CASCADE only where safe:** Deleting a sale deletes its items; deleting a document deletes its versions/tags/logs. Never CASCADE from users/departments — history must be preserved.
6. **Soft deletes:** `is_active` flags instead of hard deletes for users, customers, suppliers, products.
7. **Indexes** on every FK + date columns used in analytics queries.
