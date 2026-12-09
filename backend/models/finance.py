"""
backend/models/finance.py
-------------------------
Finance domain: the general ledger (financial transactions) and budgets.

Money is DECIMAL everywhere. Financial transactions are stored excluding VAT
(accounting basis); sales invoices store subtotal, VAT and total separately.
"""

from backend.app.extensions import db


class FinancialTransaction(db.Model):
    __tablename__ = "financial_transactions"

    transaction_id = db.Column(db.Integer, primary_key=True)
    transaction_date = db.Column(db.Date, nullable=False)
    transaction_type = db.Column(db.String(10), nullable=False)   # Income / Expense
    category = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    amount = db.Column(db.Numeric(12, 2), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.department_id"))
    related_sale_id = db.Column(db.Integer, db.ForeignKey("sales_transactions.sale_id"))
    related_purchase_id = db.Column(db.Integer, db.ForeignKey("purchase_orders.purchase_order_id"))
    created_by_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    department = db.relationship("Department")

    def __repr__(self):
        return f"<FinTxn {self.transaction_type} {self.category} {self.amount}>"


class Budget(db.Model):
    __tablename__ = "budgets"

    budget_id = db.Column(db.Integer, primary_key=True)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.department_id"), nullable=False)
    budget_year = db.Column(db.Integer, nullable=False)
    budget_month = db.Column(db.Integer, nullable=False)
    category = db.Column(db.String(50), nullable=False)
    budgeted_amount = db.Column(db.Numeric(12, 2), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    department = db.relationship("Department")

    def __repr__(self):
        return f"<Budget {self.budget_year}-{self.budget_month:02d} {self.category}>"
