"""
backend/models/__init__.py
--------------------------
Central model registry.

    from backend.models import User, SalesTransaction

Keeping the imports here means the rest of the application never needs to know
which module a model lives in.
"""

from backend.app.extensions import db  # noqa: F401  (re-exported for convenience)

from backend.models.organisation import Department, User  # noqa: F401
from backend.models.trading import Customer, Supplier, ProductCategory, Product  # noqa: F401
from backend.models.sales import (  # noqa: F401
    SalesTransaction,
    SalesItem,
    PurchaseOrder,
    PurchaseItem,
    Inventory,
)
from backend.models.finance import FinancialTransaction, Budget  # noqa: F401
from backend.models.knowledge import (  # noqa: F401
    DocumentCategory,
    Document,
    DocumentTag,
    DocumentTagMap,
    DocumentVersion,
    DocumentAccessLog,
    AuditLog,
)

__all__ = [
    "db",
    "Department", "User",
    "Customer", "Supplier", "ProductCategory", "Product",
    "SalesTransaction", "SalesItem", "PurchaseOrder", "PurchaseItem", "Inventory",
    "FinancialTransaction", "Budget",
    "DocumentCategory", "Document", "DocumentTag", "DocumentTagMap",
    "DocumentVersion", "DocumentAccessLog", "AuditLog",
]
