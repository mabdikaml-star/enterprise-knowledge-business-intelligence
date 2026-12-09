"""
backend/models/sales.py
-----------------------
Sales, purchasing and inventory.

Sales and purchase orders both use the header + line-item pattern: the totals
live on the header, the detail lives on the lines, and the lines are deleted
with their parent (ON DELETE CASCADE in the database).
"""

from backend.app.extensions import db


class SalesTransaction(db.Model):
    __tablename__ = "sales_transactions"

    sale_id = db.Column(db.Integer, primary_key=True)
    sale_number = db.Column(db.String(30), nullable=False, unique=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.customer_id"), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.department_id"), nullable=False)
    sold_by_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    sale_date = db.Column(db.Date, nullable=False)
    due_date = db.Column(db.Date)
    status = db.Column(db.String(20), nullable=False, default="Completed")
    subtotal = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    vat_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    payment_method = db.Column(db.String(20), nullable=False, default="EFT")
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    items = db.relationship("SalesItem", backref="sale", cascade="all, delete-orphan")
    department = db.relationship("Department", foreign_keys=[department_id])
    sold_by = db.relationship("User", foreign_keys=[sold_by_user_id])

    def __repr__(self):
        return f"<Sale {self.sale_number} {self.status}>"


class SalesItem(db.Model):
    __tablename__ = "sales_items"

    sale_item_id = db.Column(db.Integer, primary_key=True)
    sale_id = db.Column(db.Integer, db.ForeignKey("sales_transactions.sale_id", ondelete="CASCADE"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False)
    quantity = db.Column(db.Numeric(10, 2), nullable=False)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    discount_percent = db.Column(db.Numeric(5, 2), nullable=False, default=0)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    product = db.relationship("Product")

    def __repr__(self):
        return f"<SalesItem sale={self.sale_id} product={self.product_id}>"


class PurchaseOrder(db.Model):
    __tablename__ = "purchase_orders"

    purchase_order_id = db.Column(db.Integer, primary_key=True)
    po_number = db.Column(db.String(30), nullable=False, unique=True)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.supplier_id"), nullable=False)
    ordered_by_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    order_date = db.Column(db.Date, nullable=False)
    expected_delivery_date = db.Column(db.Date)
    actual_delivery_date = db.Column(db.Date)
    status = db.Column(db.String(20), nullable=False, default="Pending")
    subtotal = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    vat_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    total_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    items = db.relationship("PurchaseItem", backref="purchase_order", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<PurchaseOrder {self.po_number} {self.status}>"


class PurchaseItem(db.Model):
    __tablename__ = "purchase_items"

    purchase_item_id = db.Column(db.Integer, primary_key=True)
    purchase_order_id = db.Column(
        db.Integer, db.ForeignKey("purchase_orders.purchase_order_id", ondelete="CASCADE"), nullable=False
    )
    product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False)
    quantity_ordered = db.Column(db.Numeric(10, 2), nullable=False)
    quantity_received = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    unit_cost = db.Column(db.Numeric(10, 2), nullable=False)
    line_total = db.Column(db.Numeric(12, 2), nullable=False)

    product = db.relationship("Product")


class Inventory(db.Model):
    __tablename__ = "inventory"

    inventory_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.product_id"), nullable=False)
    warehouse_location = db.Column(db.String(50), nullable=False)
    quantity_on_hand = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    quantity_reserved = db.Column(db.Numeric(10, 2), nullable=False, default=0)
    last_count_date = db.Column(db.Date)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    product = db.relationship("Product")

    def __repr__(self):
        return f"<Inventory product={self.product_id} {self.warehouse_location}>"
