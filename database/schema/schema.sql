-- ============================================================================
-- EKBI — Kamal Wholesale Ltd (fictional, South Africa)
-- Phase 2: Relational Database Schema — PostgreSQL 15+
-- ============================================================================
-- File:      database/schema/schema.sql
-- Purpose:   Create all tables, constraints, indexes, views and triggers
--            for the Enterprise Knowledge & Business Intelligence System.
-- Run:       createdb kamal_ekbi
--            psql -d kamal_ekbi -f database/schema/schema.sql
--            (or: psql -U <user> -d kamal_ekbi -f schema.sql)
-- Notes:     - Re-runnable: drops existing EKBI tables first (CASCADE).
--            - Money: DECIMAL(12,2) in ZAR (R). Never use FLOAT for money.
--            - Dates: DATE / TIMESTAMP. Display format in app: DD/MM/YYYY.
--            - SQLite fallback: see schema_sqlite.sql (same names/columns).
-- ============================================================================

-- Drop in reverse dependency order so the script can be re-run safely
DROP TABLE IF EXISTS document_access_log CASCADE;
DROP TABLE IF EXISTS audit_log CASCADE;
DROP TABLE IF EXISTS document_tag_map CASCADE;
DROP TABLE IF EXISTS document_versions CASCADE;
DROP TABLE IF EXISTS documents CASCADE;
DROP TABLE IF EXISTS document_tags CASCADE;
DROP TABLE IF EXISTS document_categories CASCADE;
DROP TABLE IF EXISTS financial_transactions CASCADE;
DROP TABLE IF EXISTS budgets CASCADE;
DROP TABLE IF EXISTS inventory CASCADE;
DROP TABLE IF EXISTS purchase_items CASCADE;
DROP TABLE IF EXISTS purchase_orders CASCADE;
DROP TABLE IF EXISTS sales_items CASCADE;
DROP TABLE IF EXISTS sales_transactions CASCADE;
DROP TABLE IF EXISTS products CASCADE;
DROP TABLE IF EXISTS product_categories CASCADE;
DROP TABLE IF EXISTS suppliers CASCADE;
DROP TABLE IF EXISTS customers CASCADE;
DROP TABLE IF EXISTS users CASCADE;
DROP TABLE IF EXISTS departments CASCADE;

-- ============================================================================
-- 1. ORGANISATION: Departments & Users (Employees)
-- ============================================================================

CREATE TABLE departments (
    department_id   SERIAL PRIMARY KEY,
    department_name VARCHAR(100) NOT NULL UNIQUE,
    department_code VARCHAR(20)  NOT NULL UNIQUE,
    description     TEXT,
    manager_id      INTEGER,  -- FK added after users (circular ref resolved below)
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE users (
    user_id         SERIAL PRIMARY KEY,
    employee_number VARCHAR(20)  NOT NULL UNIQUE,   -- e.g. KW-001
    first_name      VARCHAR(50)  NOT NULL,
    last_name       VARCHAR(50)  NOT NULL,
    email           VARCHAR(150) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) NOT NULL,          -- Werkzeug hash, never plain text
    role            VARCHAR(30)  NOT NULL
                    CHECK (role IN ('Administrator','Management','Analyst','Department Employee')),
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    phone           VARCHAR(20),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    last_login_at   TIMESTAMP,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Now that users exists, add the manager FK on departments
ALTER TABLE departments
    ADD CONSTRAINT fk_department_manager
    FOREIGN KEY (manager_id) REFERENCES users(user_id);

-- ============================================================================
-- 2. CUSTOMERS & SUPPLIERS
-- ============================================================================

CREATE TABLE customers (
    customer_id       SERIAL PRIMARY KEY,
    customer_code     VARCHAR(20)  NOT NULL UNIQUE,  -- CUS-001
    customer_name     VARCHAR(150) NOT NULL,
    customer_type     VARCHAR(30)  NOT NULL DEFAULT 'Retailer'
                      CHECK (customer_type IN ('Retailer','Spaza Shop','Hospitality','Institution','Wholesaler','Other')),
    contact_person    VARCHAR(100),
    email             VARCHAR(150),
    phone             VARCHAR(20),
    province          VARCHAR(50),                   -- e.g. Gauteng, KwaZulu-Natal
    city              VARCHAR(50),
    address           TEXT,
    vat_number        VARCHAR(30),
    credit_limit      DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (credit_limit >= 0),
    payment_terms_days INTEGER NOT NULL DEFAULT 30 CHECK (payment_terms_days >= 0),
    is_active         BOOLEAN NOT NULL DEFAULT TRUE,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE suppliers (
    supplier_id           SERIAL PRIMARY KEY,
    supplier_code         VARCHAR(20)  NOT NULL UNIQUE,  -- SUP-001
    supplier_name         VARCHAR(150) NOT NULL,
    category              VARCHAR(50),                   -- e.g. Beverages, FMCG
    contact_person        VARCHAR(100),
    email                 VARCHAR(150),
    phone                 VARCHAR(20),
    province              VARCHAR(50),
    city                  VARCHAR(50),
    address               TEXT,
    vat_number            VARCHAR(30),
    payment_terms_days    INTEGER NOT NULL DEFAULT 30 CHECK (payment_terms_days >= 0),
    average_lead_time_days INTEGER NOT NULL DEFAULT 7 CHECK (average_lead_time_days >= 0),
    reliability_score     DECIMAL(5,2) CHECK (reliability_score IS NULL OR (reliability_score >= 0 AND reliability_score <= 100)),
    is_active             BOOLEAN NOT NULL DEFAULT TRUE,
    created_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at            TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- 3. PRODUCTS & CATEGORIES
-- ============================================================================

CREATE TABLE product_categories (
    category_id   SERIAL PRIMARY KEY,
    category_name VARCHAR(100) NOT NULL UNIQUE,  -- Beverages, Snacks, Household, etc.
    description   TEXT,
    is_active     BOOLEAN NOT NULL DEFAULT TRUE,
    created_at    TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE products (
    product_id      SERIAL PRIMARY KEY,
    sku             VARCHAR(30)  NOT NULL UNIQUE,  -- KW-BEV-001
    product_name    VARCHAR(150) NOT NULL,
    category_id     INTEGER NOT NULL REFERENCES product_categories(category_id),
    supplier_id     INTEGER REFERENCES suppliers(supplier_id),
    unit_of_measure VARCHAR(20)  NOT NULL DEFAULT 'Unit'
                    CHECK (unit_of_measure IN ('Unit','Case','Pallet','Box','Litre','Kg')),
    unit_price      DECIMAL(10,2) NOT NULL CHECK (unit_price > 0),
    cost_price      DECIMAL(10,2) NOT NULL CHECK (cost_price >= 0),
    reorder_level   INTEGER NOT NULL DEFAULT 0 CHECK (reorder_level >= 0),
    reorder_quantity INTEGER NOT NULL DEFAULT 0 CHECK (reorder_quantity >= 0),
    shelf_life_days INTEGER CHECK (shelf_life_days IS NULL OR shelf_life_days > 0),
    is_active       BOOLEAN NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- 4. SALES (header + line items)
-- ============================================================================

CREATE TABLE sales_transactions (
    sale_id           SERIAL PRIMARY KEY,
    sale_number       VARCHAR(30)  NOT NULL UNIQUE,  -- SAL-2024-0001
    customer_id       INTEGER NOT NULL REFERENCES customers(customer_id),
    department_id     INTEGER NOT NULL REFERENCES departments(department_id),
    sold_by_user_id   INTEGER NOT NULL REFERENCES users(user_id),
    sale_date         DATE NOT NULL,
    due_date          DATE,
    status            VARCHAR(20) NOT NULL DEFAULT 'Completed'
                      CHECK (status IN ('Completed','Pending','Cancelled','Returned')),
    subtotal          DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    vat_amount        DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (vat_amount >= 0),
    total_amount      DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
    payment_method    VARCHAR(20) NOT NULL DEFAULT 'EFT'
                      CHECK (payment_method IN ('Cash','EFT','Credit','Card')),
    notes             TEXT,
    created_at        TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE sales_items (
    sale_item_id      SERIAL PRIMARY KEY,
    sale_id           INTEGER NOT NULL REFERENCES sales_transactions(sale_id) ON DELETE CASCADE,
    product_id        INTEGER NOT NULL REFERENCES products(product_id),
    quantity          DECIMAL(10,2) NOT NULL CHECK (quantity > 0),
    unit_price        DECIMAL(10,2) NOT NULL CHECK (unit_price >= 0),
    discount_percent  DECIMAL(5,2)  NOT NULL DEFAULT 0 CHECK (discount_percent >= 0 AND discount_percent <= 100),
    line_total        DECIMAL(12,2) NOT NULL CHECK (line_total >= 0),
    UNIQUE (sale_id, product_id)
);

-- ============================================================================
-- 5. PURCHASE ORDERS (header + line items)
-- ============================================================================

CREATE TABLE purchase_orders (
    purchase_order_id    SERIAL PRIMARY KEY,
    po_number            VARCHAR(30)  NOT NULL UNIQUE,  -- PO-2024-0001
    supplier_id          INTEGER NOT NULL REFERENCES suppliers(supplier_id),
    ordered_by_user_id   INTEGER NOT NULL REFERENCES users(user_id),
    order_date           DATE NOT NULL,
    expected_delivery_date DATE,
    actual_delivery_date DATE,
    status               VARCHAR(20) NOT NULL DEFAULT 'Pending'
                         CHECK (status IN ('Pending','Approved','Received','Cancelled')),
    subtotal             DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (subtotal >= 0),
    vat_amount           DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (vat_amount >= 0),
    total_amount         DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (total_amount >= 0),
    notes                TEXT,
    created_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE purchase_items (
    purchase_item_id    SERIAL PRIMARY KEY,
    purchase_order_id   INTEGER NOT NULL REFERENCES purchase_orders(purchase_order_id) ON DELETE CASCADE,
    product_id          INTEGER NOT NULL REFERENCES products(product_id),
    quantity_ordered    DECIMAL(10,2) NOT NULL CHECK (quantity_ordered > 0),
    quantity_received   DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (quantity_received >= 0),
    unit_cost           DECIMAL(10,2) NOT NULL CHECK (unit_cost >= 0),
    line_total          DECIMAL(12,2) NOT NULL CHECK (line_total >= 0),
    UNIQUE (purchase_order_id, product_id)
);

-- ============================================================================
-- 6. INVENTORY (stock per product per warehouse)
-- ============================================================================

CREATE TABLE inventory (
    inventory_id        SERIAL PRIMARY KEY,
    product_id          INTEGER NOT NULL REFERENCES products(product_id),
    warehouse_location  VARCHAR(50) NOT NULL
                        CHECK (warehouse_location IN ('Johannesburg HQ','Gauteng Warehouse','KZN Warehouse','Western Cape Warehouse')),
    quantity_on_hand    DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (quantity_on_hand >= 0),
    quantity_reserved   DECIMAL(10,2) NOT NULL DEFAULT 0 CHECK (quantity_reserved >= 0),
    last_count_date     DATE,
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (product_id, warehouse_location)
);

-- ============================================================================
-- 7. FINANCE: Transactions & Budgets
-- ============================================================================

CREATE TABLE financial_transactions (
    transaction_id      SERIAL PRIMARY KEY,
    transaction_date    DATE NOT NULL,
    transaction_type    VARCHAR(10) NOT NULL CHECK (transaction_type IN ('Income','Expense')),
    category            VARCHAR(50) NOT NULL
                        CHECK (category IN ('Sales Revenue','Cost of Goods Sold','Salaries','Transport','Rent','Marketing','Utilities','Equipment','Other Income','Other Expense')),
    description         TEXT NOT NULL,
    amount              DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    department_id       INTEGER REFERENCES departments(department_id),
    related_sale_id     INTEGER REFERENCES sales_transactions(sale_id),
    related_purchase_id INTEGER REFERENCES purchase_orders(purchase_order_id),
    created_by_user_id  INTEGER NOT NULL REFERENCES users(user_id),
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE budgets (
    budget_id       SERIAL PRIMARY KEY,
    department_id   INTEGER NOT NULL REFERENCES departments(department_id),
    budget_year     INTEGER NOT NULL CHECK (budget_year >= 2000 AND budget_year <= 2100),
    budget_month    INTEGER NOT NULL CHECK (budget_month >= 1 AND budget_month <= 12),
    category        VARCHAR(50) NOT NULL,
    budgeted_amount DECIMAL(12,2) NOT NULL CHECK (budgeted_amount >= 0),
    created_at      TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (department_id, budget_year, budget_month, category)
);

-- ============================================================================
-- 8. KNOWLEDGE MANAGEMENT: Documents, Categories, Tags, Versions, Access
-- ============================================================================

CREATE TABLE document_categories (
    document_category_id SERIAL PRIMARY KEY,
    category_name        VARCHAR(100) NOT NULL UNIQUE,  -- Policies, Reports, Contracts, etc.
    description          TEXT,
    created_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE documents (
    document_id          SERIAL PRIMARY KEY,
    document_number      VARCHAR(30)  NOT NULL UNIQUE,  -- DOC-2024-0001
    title                VARCHAR(200) NOT NULL,
    description          TEXT,
    department_id        INTEGER NOT NULL REFERENCES departments(department_id),
    document_category_id INTEGER NOT NULL REFERENCES document_categories(document_category_id),
    owner_user_id        INTEGER NOT NULL REFERENCES users(user_id),
    file_name            VARCHAR(255) NOT NULL,
    file_path            VARCHAR(500) NOT NULL,
    file_type            VARCHAR(20)  NOT NULL,   -- pdf, docx, xlsx, txt, png...
    file_size_bytes      BIGINT NOT NULL DEFAULT 0 CHECK (file_size_bytes >= 0),
    version_number       INTEGER NOT NULL DEFAULT 1 CHECK (version_number >= 1),
    lifecycle_status     VARCHAR(20) NOT NULL DEFAULT 'Draft'
                         CHECK (lifecycle_status IN ('Draft','Approved','Archived')),
    effective_date       DATE,
    retention_until      DATE,
    access_level         VARCHAR(20) NOT NULL DEFAULT 'Department'
                         CHECK (access_level IN ('Public','Department','Restricted')),
    is_current_version   BOOLEAN NOT NULL DEFAULT TRUE,
    created_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at           TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE document_tags (
    tag_id      SERIAL PRIMARY KEY,
    tag_name    VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE document_tag_map (
    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    tag_id      INTEGER NOT NULL REFERENCES document_tags(tag_id) ON DELETE CASCADE,
    PRIMARY KEY (document_id, tag_id)
);

CREATE TABLE document_versions (
    version_id          SERIAL PRIMARY KEY,
    document_id         INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    version_number      INTEGER NOT NULL CHECK (version_number >= 1),
    file_name           VARCHAR(255) NOT NULL,
    file_path           VARCHAR(500) NOT NULL,
    file_size_bytes     BIGINT NOT NULL DEFAULT 0 CHECK (file_size_bytes >= 0),
    uploaded_by_user_id INTEGER NOT NULL REFERENCES users(user_id),
    change_notes        TEXT,
    created_at          TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE (document_id, version_number)
);

CREATE TABLE document_access_log (
    access_id   SERIAL PRIMARY KEY,
    document_id INTEGER NOT NULL REFERENCES documents(document_id) ON DELETE CASCADE,
    user_id     INTEGER NOT NULL REFERENCES users(user_id),
    access_type VARCHAR(20) NOT NULL CHECK (access_type IN ('View','Download','Upload','Edit','Delete')),
    accessed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    ip_address  VARCHAR(45)
);

-- ============================================================================
-- 9. AUDIT LOG (governance & POPIA accountability)
-- ============================================================================

CREATE TABLE audit_log (
    audit_id    SERIAL PRIMARY KEY,
    user_id     INTEGER REFERENCES users(user_id),  -- NULL for failed logins
    action      VARCHAR(50) NOT NULL,               -- LOGIN, UPLOAD, DOWNLOAD, REPORT, etc.
    entity_type VARCHAR(50),
    entity_id   INTEGER,
    details     TEXT,
    ip_address  VARCHAR(45),
    created_at  TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- ============================================================================
-- 10. INDEXES (analytics & search performance)
-- ============================================================================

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

-- ============================================================================
-- 11. AUTO-UPDATE updated_at TRIGGER (PostgreSQL)
-- ============================================================================

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trg_departments_updated
    BEFORE UPDATE ON departments FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_users_updated
    BEFORE UPDATE ON users FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_customers_updated
    BEFORE UPDATE ON customers FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_suppliers_updated
    BEFORE UPDATE ON suppliers FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_products_updated
    BEFORE UPDATE ON products FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_purchase_orders_updated
    BEFORE UPDATE ON purchase_orders FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_inventory_updated
    BEFORE UPDATE ON inventory FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
CREATE TRIGGER trg_documents_updated
    BEFORE UPDATE ON documents FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- ============================================================================
-- 12. BI VIEWS (used by dashboards, analytics & Power BI exports — Phase 6)
-- ============================================================================

-- Monthly revenue / expenditure / profit for Executive Dashboard & Financials
CREATE VIEW v_monthly_performance AS
SELECT
    DATE_TRUNC('month', sale_date)::DATE AS month_start,
    SUM(total_amount) AS revenue
FROM sales_transactions
WHERE status = 'Completed'
GROUP BY DATE_TRUNC('month', sale_date);

-- Sales by product (best / worst sellers)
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

-- Inventory status with Low / Out-of-stock flags (Inventory Intelligence)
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

-- Supplier spend & order count (Supplier Intelligence)
CREATE VIEW v_supplier_spend AS
SELECT
    s.supplier_id, s.supplier_code, s.supplier_name, s.category,
    COUNT(po.purchase_order_id) AS order_count,
    COALESCE(SUM(po.total_amount), 0) AS total_spend,
    AVG(po.total_amount) AS avg_order_value
FROM suppliers s
LEFT JOIN purchase_orders po ON po.supplier_id = s.supplier_id
GROUP BY s.supplier_id, s.supplier_code, s.supplier_name, s.category;

-- Financial summary by type & category (Financial Intelligence)
CREATE VIEW v_financial_summary AS
SELECT
    transaction_type, category,
    COUNT(*) AS transaction_count,
    SUM(amount) AS total_amount
FROM financial_transactions
GROUP BY transaction_type, category;

-- ============================================================================
-- END OF SCHEMA — 20 tables, 5 BI views, 8 triggers, 17 indexes
-- Next: Phase 3 seed data (database/seed/seed_all.py)
-- ============================================================================
