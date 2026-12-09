-- ============================================================================
-- EKBI — Kamal Wholesale Ltd (fictional, South Africa)
-- Phase 2: Relational Database Schema — SQLite fallback (same tables/columns)
-- ============================================================================
-- File:      database/schema/schema_sqlite.sql
-- Purpose:   Identical structure to schema.sql (PostgreSQL) so the Flask app
--            runs anywhere via SQLAlchemy DATABASE_URL switch.
-- Run:       sqlite3 ekbi.db < database/schema/schema_sqlite.sql
--            (or via Python: python database/seed/seed_all.py --sqlite)
-- Notes:     - INTEGER PRIMARY KEY AUTOINCREMENT replaces SERIAL.
--            - BOOLEAN stored as INTEGER (0/1); app layer handles conversion.
--            - updated_at auto-update is handled in the app layer (SQLite
--              has no BEFORE UPDATE trigger equivalent for this pattern).
--            - Views use strftime() instead of DATE_TRUNC().
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS document_access_log;
DROP TABLE IF EXISTS audit_log;
DROP TABLE IF EXISTS document_tag_map;
DROP TABLE IF EXISTS document_versions;
DROP TABLE IF EXISTS documents;
DROP TABLE IF EXISTS document_tags;
DROP TABLE IF EXISTS document_categories;
DROP TABLE IF EXISTS financial_transactions;
DROP TABLE IF EXISTS budgets;
DROP TABLE IF EXISTS inventory;
DROP TABLE IF EXISTS purchase_items;
DROP TABLE IF EXISTS purchase_orders;
DROP TABLE IF EXISTS sales_items;
DROP TABLE IF EXISTS sales_transactions;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS product_categories;
DROP TABLE IF EXISTS suppliers;
DROP TABLE IF EXISTS customers;
DROP TABLE IF EXISTS users;
DROP TABLE IF EXISTS departments;

CREATE TABLE departments (
    department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT NOT NULL UNIQUE,
    department_code TEXT NOT NULL UNIQUE,
    description     TEXT,
    manager_id      INTEGER,
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE users (
    user_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_number TEXT NOT NULL UNIQUE,
    first_name      TEXT NOT NULL,
    last_name       TEXT NOT NULL,
    email           TEXT NOT NULL UNIQUE,
    password_hash   TEXT NOT NULL,
    role            TEXT NOT NULL CHECK (role IN ('Administrator','Management','Analyst','Department Employee')),
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    phone           TEXT,
    is_active       INTEGER NOT NULL DEFAULT 1,
    last_login_at   TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE customers (
    customer_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_code     TEXT NOT NULL UNIQUE,
    customer_name     TEXT NOT NULL,
    customer_type     TEXT NOT NULL DEFAULT 'Retailer' CHECK (customer_type IN ('Retailer','Spaza Shop','Hospitality','Institution','Wholesaler','Other')),
    contact_person    TEXT,
    email             TEXT,
    phone             TEXT,
    province          TEXT,
    city              TEXT,
    address           TEXT,
    vat_number        TEXT,
    credit_limit      DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (credit_limit >= 0),
    payment_terms_days INTEGER NOT NULL DEFAULT 30 CHECK (payment_terms_days >= 0),
    is_active         INTEGER NOT NULL DEFAULT 1,
    created_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE suppliers (
    supplier_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    supplier_code         TEXT NOT NULL UNIQUE,
    supplier_name         TEXT NOT NULL,
    category              TEXT,
    contact_person        TEXT,
    email                 TEXT,
    phone                 TEXT,
    province              TEXT,
    city                  TEXT,
    address               TEXT,
    vat_number            TEXT,
    payment_terms_days    INTEGER NOT NULL DEFAULT 30 CHECK (payment_terms_days >= 0),
    average_lead_time_days INTEGER NOT NULL DEFAULT 7 CHECK (average_lead_time_days >= 0),
    reliability_score     DECIMAL(5,2) CHECK (reliability_score IS NULL OR (reliability_score >= 0 AND reliability_score <= 100)),
    is_active             INTEGER NOT NULL DEFAULT 1,
    created_at            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at            TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE product_categories (
    category_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name TEXT NOT NULL UNIQUE,
    description   TEXT,
    is_active     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE products (
    product_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    sku             TEXT NOT NULL UNIQUE,
    product_name    TEXT NOT NULL,
    category_id     INTEGER NOT NULL REFERENCES product_categories(category_id),
    supplier_id     INTEGER REFERENCES suppliers(supplier_id),
    unit_of_measure TEXT NOT NULL DEFAULT 'Unit' CHECK (unit_of_measure IN ('Unit','Case','Pallet','Box','Litre','Kg')),
    unit_price      DECIMAL(10,2) NOT NULL CHECK (unit_price > 0),
    cost_price      DECIMAL(10,2) NOT NULL CHECK (cost_price >= 0),
    reorder_level   INTEGER NOT NULL DEFAULT 0 CHECK (reorder_level >= 0),
    reorder_quantity INTEGER NOT NULL DEFAULT 0 CHECK (reorder_quantity >= 0),
    shelf_life_days INTEGER CHECK (shelf_life_days IS NULL OR shelf_life_days > 0),
    is_active       INTEGER NOT NULL DEFAULT 1,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales_transactions (
    sale_id           INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_number       TEXT NOT NULL UNIQUE,
    customer_id       INTEGER NOT NULL REFERENCES customers(customer_id),
    department_id     INTEGER NOT NULL REFERENCES departments(department_id),
    sold_by_user_id   INTEGER NOT NULL REFERENCES users(user_id),
    sale_date         TEXT NOT NULL,
    due_date          TEXT,
    status            TEXT NOT NULL DEFAULT 'Completed' CHECK (status IN ('Completed','Pending','Cancelled','Returned')),
    subtotal          DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    vat_amount        DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (vat_amount >= 0),
    total_amount      DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
    payment_method    TEXT NOT NULL DEFAULT 'EFT' CHECK (payment_method IN ('Cash','EFT','Credit','Card')),
    notes             TEXT,
    created_at        TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales_items (
    sale_item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    sale_id           INTEGER NOT NULL REFERENCES sales_transactions(sale_id) ON DELETE CASCADE,
    product_id        INTEGER NOT NULL REFERENCES products(product_id),
    quantity          DECIMAL(10,2) NOT NULL CHECK (quantity > 0),
    unit_price        DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
    discount_percent  DECIMAL(5,2) NOT NULL DEFAULT 0 CHECK (discount_percent >= 0 AND discount_percent <= 100),
    line_total        DECIMAL(12,2) NOT NULL CHECK (line_total >= 0),
    UNIQUE (sale_id, product_id)
);

CREATE TABLE purchase_orders (
    purchase_order_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    po_number            TEXT NOT NULL UNIQUE,
    supplier_id          INTEGER NOT NULL REFERENCES suppliers(supplier_id),
    ordered_by_user_id   INTEGER NOT NULL REFERENCES users(user_id),
    order_date           TEXT NOT NULL,
    expected_delivery_date TEXT,
    actual_delivery_date TEXT,
    status               TEXT NOT NULL DEFAULT 'Pending' CHECK (status IN ('Pending','Approved','Received','Cancelled')),
    subtotal             DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    vat_amount           DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (vat_amount >= 0),
    total_amount         DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
    notes                TEXT,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchase_items (
    purchase_item_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    purchase_order_id   INTEGER NOT NULL REFERENCES purchase_orders(purchase_order_id) ON DELETE CASCADE,
    product_id          INTEGER NOT NULL REFERENCES products(product_id),
    quantity_ordered    DECIMAL(10,2) NOT NULL CHECK (quantity_ordered > 0),
    quantity_received   DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (quantity_received >= 0),
    unit_cost           DECIMAL(10,2) NOT NULL CHECK (unit_cost >= 0),
    line_total          DECIMAL(12,2) NOT NULL CHECK (line_total >= 0),
    UNIQUE (purchase_order_id, product_id)
);

CREATE TABLE inventory (
    inventory_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id          INTEGER NOT NULL REFERENCES products(product_id),
    warehouse_location  TEXT NOT NULL CHECK (warehouse_location IN ('Johannesburg HQ','Gauteng Warehouse','KZN Warehouse','Western Cape Warehouse')),
    quantity_on_hand    DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved   DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    last_count_date     TEXT,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (product_id, warehouse_location)
);

CREATE TABLE financial_transactions (
    transaction_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_date    TEXT NOT NULL,
    transaction_type    TEXT NOT NULL CHECK (transaction_type IN ('Income','Expense')),
    category            TEXT NOT NULL CHECK (category IN ('Sales Revenue','Cost of Goods Sold','Salaries','Transport','Rent','Marketing','Utilities','Equipment','Other Income','Other Expense')),
    description         TEXT NOT NULL,
    amount              DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    department_id       INTEGER REFERENCES departments(department_id),
    related_sale_id     INTEGER REFERENCES sales_transactions(sale_id),
    related_purchase_id INTEGER REFERENCES purchase_orders(purchase_order_id),
    created_by_user_id  INTEGER NOT NULL REFERENCES users(user_id),
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE budgets (
    budget_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    budget_year     INTEGER NOT NULL CHECK (budget_year >= 2000 AND budget_year <= 2100),
    budget_month    INTEGER NOT NULL CHECK (budget_month >= 1 AND budget_month <= 12),
    category        TEXT NOT NULL,
    budgeted_amount DECIMAL(12,2) NOT NULL CHECK (budgeted_amount >= 0),
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (department_id, budget_year, budget_month, category)
);

CREATE TABLE document_categories (
    document_category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    category_name        TEXT NOT NULL UNIQUE,
    description          TEXT,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE documents (
    document_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    document_number      TEXT NOT NULL UNIQUE,
    title                TEXT NOT NULL,
    description          TEXT,
    department_id        INTEGER NOT NULL REFERENCES departments(department_id),
    document_category_id INTEGER NOT NULL REFERENCES document_categories(document_category_id),
    owner_user_id        INTEGER NOT NULL REFERENCES users(user_id),
    file_name            TEXT NOT NULL,
    file_path            TEXT NOT NULL,
    file_type            TEXT NOT NULL,
    file_size_bytes      INTEGER NOT NULL DEFAULT 0 CHECK (file_size_bytes >= 0),
    version_number       INTEGER NOT NULL DEFAULT 1 CHECK (version_number >= 1),
    lifecycle_status     TEXT NOT NULL DEFAULT 'Draft' CHECK (lifecycle_status IN ('Draft','Approved','Archived')),
    effective_date       TEXT,
    retention_until      TEXT,
    access_level         TEXT NOT NULL DEFAULT 'Department' CHECK (access_level IN ('Public','Department','Restricted')),
    is_current_version   INTEGER NOT NULL DEFAULT 1,
    created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE document_tags (
    tag_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    tag_name    TEXT NOT NULL UNIQUE,
    description TEXT,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE document_tag_map (
    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    tag_id      INTEGER NOT NULL REFERENCES document_tags(tag_id) ON DELETE CASCADE,
    PRIMARY KEY (document_id, tag_id)
);

CREATE TABLE document_versions (
    version_id          INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id         INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    version_number      INTEGER NOT NULL CHECK (version_number >= 1),
    file_name           TEXT NOT NULL,
    file_path           TEXT NOT NULL,
    file_size_bytes     INTEGER NOT NULL DEFAULT 0 CHECK (file_size_bytes >= 0),
    uploaded_by_user_id INTEGER NOT NULL REFERENCES users(user_id),
    change_notes        TEXT,
    created_at          TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (document_id, version_number)
);

CREATE TABLE document_access_log (
    access_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(user_id),
    access_type TEXT NOT NULL CHECK (access_type IN ('View','Download','Upload','Edit','Delete')),
    accessed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ip_address  TEXT
);

CREATE TABLE audit_log (
    audit_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(user_id),
    action      TEXT NOT NULL,
    entity_type TEXT,
    entity_id   INTEGER,
    details     TEXT,
    ip_address  TEXT,
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_sales_date        ON sales_transactions(sale_date);
CREATE INDEX idx_sales_customer     ON sales_transactions(customer_id);
CREATE INDEX idx_sales_status       ON sales_transactions(status);
CREATE INDEX idx_sales_items_product ON sales_items(product_id);
CREATE INDEX idx_products_category  ON products(category_id);
CREATE INDEX idx_products_supplier  ON products(supplier_id);
CREATE INDEX idx_inventory_product  ON inventory(product_id);
CREATE INDEX idx_purchase_supplier  ON purchase_orders(supplier_id);
CREATE INDEX idx_purchase_date      ON purchase_orders(order_date);
CREATE INDEX idx_financial_date     ON financial_transactions(transaction_date);
CREATE INDEX idx_financial_type     ON financial_transactions(transaction_type);
CREATE INDEX idx_documents_dept     ON documents(department_id);
CREATE INDEX idx_documents_category ON documents(document_category_id);
CREATE INDEX idx_documents_title    ON documents(title);
CREATE INDEX idx_audit_user         ON audit_log(user_id);
CREATE INDEX idx_audit_created      ON audit_log(created_at);
CREATE INDEX idx_access_document    ON document_access_log(document_id);

CREATE VIEW v_monthly_performance AS
SELECT
    strftime('%Y-%m-01', sale_date) AS month_start,
    SUM(total_amount) AS revenue
FROM sales_transactions
WHERE status = 'Completed'
GROUP BY strftime('%Y-%m', sale_date);

CREATE VIEW v_sales_by_product AS
SELECT
    p.product_id, p.sku, p.product_name, pc.category_name,
    SUM(si.quantity) AS units_sold,
    SUM(si.line_total) AS revenue
FROM sales_items si
JOIN sales_transactions st ON st.sale_id = si.sale_id
JOIN products p ON p.product_id = si.product_id
JOIN product_categories pc ON pc.category_id = p.category_id
WHERE st.status = 'Completed'
GROUP BY p.product_id, p.sku, p.product_name, pc.category_name;

CREATE VIEW v_inventory_status AS
SELECT
    p.product_id, p.sku, p.product_name, pc.category_name,
    i.warehouse_location, i.quantity_on_hand, p.reorder_level,
    CASE
        WHEN i.quantity_on_hand = 0 THEN 'Out of Stock'
        WHEN i.quantity_on_hand <= p.reorder_level THEN 'Low Stock'
        ELSE 'In Stock'
    END AS stock_status
FROM inventory i
JOIN products p ON p.product_id = i.product_id
JOIN product_categories pc ON pc.category_id = p.category_id;

CREATE VIEW v_supplier_spend AS
SELECT
    s.supplier_id, s.supplier_code, s.supplier_name, s.category,
    COUNT(po.purchase_order_id) AS order_count,
    COALESCE(SUM(po.total_amount), 0) AS total_spend,
    AVG(po.total_amount) AS avg_order_value
FROM suppliers s
LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
GROUP BY s.supplier_id, s.supplier_code, s.supplier_name, s.category;

CREATE VIEW v_financial_summary AS
SELECT
    transaction_type, category,
    COUNT(*) AS transaction_count,
    SUM(amount) AS total_amount
FROM financial_transactions
GROUP BY transaction_type, category;
