"""
backend/models/trading.py
-------------------------
Trading partners and products: customers, suppliers, categories, products.
"""

from backend.app.extensions import db


class Customer(db.Model):
    __tablename__ = "customers"

    customer_id = db.Column(db.Integer, primary_key=True)
    customer_code = db.Column(db.String(20), nullable=False, unique=True)
    customer_name = db.Column(db.String(150), nullable=False)
    customer_type = db.Column(db.String(30), nullable=False, default="Retailer")
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    province = db.Column(db.String(50))
    city = db.Column(db.String(50))
    address = db.Column(db.Text)
    vat_number = db.Column(db.String(30))
    credit_limit = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    payment_terms_days = db.Column(db.Integer, nullable=False, default=30)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    sales = db.relationship("SalesTransaction", backref="customer", lazy="dynamic")

    def __repr__(self):
        return f"<Customer {self.customer_code} {self.customer_name}>"


class Supplier(db.Model):
    __tablename__ = "suppliers"

    supplier_id = db.Column(db.Integer, primary_key=True)
    supplier_code = db.Column(db.String(20), nullable=False, unique=True)
    supplier_name = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(50))
    contact_person = db.Column(db.String(100))
    email = db.Column(db.String(150))
    phone = db.Column(db.String(20))
    province = db.Column(db.String(50))
    city = db.Column(db.String(50))
    address = db.Column(db.Text)
    vat_number = db.Column(db.String(30))
    payment_terms_days = db.Column(db.Integer, nullable=False, default=30)
    average_lead_time_days = db.Column(db.Integer, nullable=False, default=7)
    reliability_score = db.Column(db.Numeric(5, 2))
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    products = db.relationship("Product", backref="supplier")
    purchase_orders = db.relationship("PurchaseOrder", backref="supplier", lazy="dynamic")

    def __repr__(self):
        return f"<Supplier {self.supplier_code} {self.supplier_name}>"


class ProductCategory(db.Model):
    __tablename__ = "product_categories"

    category_id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    products = db.relationship("Product", backref="category")

    def __repr__(self):
        return f"<ProductCategory {self.category_name}>"


class Product(db.Model):
    __tablename__ = "products"

    product_id = db.Column(db.Integer, primary_key=True)
    sku = db.Column(db.String(30), nullable=False, unique=True)
    product_name = db.Column(db.String(150), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey("product_categories.category_id"), nullable=False)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.supplier_id"))
    unit_of_measure = db.Column(db.String(20), nullable=False, default="Unit")
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    cost_price = db.Column(db.Numeric(10, 2), nullable=False)
    reorder_level = db.Column(db.Integer, nullable=False, default=0)
    reorder_quantity = db.Column(db.Integer, nullable=False, default=0)
    shelf_life_days = db.Column(db.Integer)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    def __repr__(self):
        return f"<Product {self.sku} {self.product_name}>"
