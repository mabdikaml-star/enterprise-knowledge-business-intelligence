"""
backend/models/knowledge.py
----------------------------
Knowledge management & governance domain.

Documents have versions, tags (many-to-many), an access log and are linked to
the company-wide audit trail. Access levels are enforced in the service layer:
Public > Department > Restricted.
"""

from backend.app.extensions import db


class DocumentCategory(db.Model):
    __tablename__ = "document_categories"

    document_category_id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    documents = db.relationship("Document", backref="category")

    def __repr__(self):
        return f"<DocumentCategory {self.category_name}>"


class Document(db.Model):
    __tablename__ = "documents"

    document_id = db.Column(db.Integer, primary_key=True)
    document_number = db.Column(db.String(30), nullable=False, unique=True)
    title = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text)
    department_id = db.Column(db.Integer, db.ForeignKey("departments.department_id"), nullable=False)
    document_category_id = db.Column(
        db.Integer, db.ForeignKey("document_categories.document_category_id"), nullable=False
    )
    owner_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_type = db.Column(db.String(20), nullable=False)
    file_size_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    version_number = db.Column(db.Integer, nullable=False, default=1)
    lifecycle_status = db.Column(db.String(20), nullable=False, default="Draft")
    effective_date = db.Column(db.Date)
    retention_until = db.Column(db.Date)
    access_level = db.Column(db.String(20), nullable=False, default="Department")
    is_current_version = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    updated_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    department = db.relationship("Department")
    owner = db.relationship("User")
    versions = db.relationship("DocumentVersion", backref="document", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Document {self.document_number} {self.title}>"


class DocumentTag(db.Model):
    __tablename__ = "document_tags"

    tag_id = db.Column(db.Integer, primary_key=True)
    tag_name = db.Column(db.String(50), nullable=False, unique=True)
    description = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    def __repr__(self):
        return f"<DocumentTag {self.tag_name}>"


class DocumentTagMap(db.Model):
    __tablename__ = "document_tag_map"

    document_id = db.Column(
        db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), primary_key=True
    )
    tag_id = db.Column(
        db.Integer, db.ForeignKey("document_tags.tag_id", ondelete="CASCADE"), primary_key=True
    )

    document = db.relationship("Document", backref="tag_links")
    tag = db.relationship("DocumentTag")


class DocumentVersion(db.Model):
    __tablename__ = "document_versions"

    version_id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(
        db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False
    )
    version_number = db.Column(db.Integer, nullable=False)
    file_name = db.Column(db.String(255), nullable=False)
    file_path = db.Column(db.String(500), nullable=False)
    file_size_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    uploaded_by_user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    change_notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    uploaded_by = db.relationship("User")


class DocumentAccessLog(db.Model):
    __tablename__ = "document_access_log"

    access_id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(
        db.Integer, db.ForeignKey("documents.document_id", ondelete="CASCADE"), nullable=False
    )
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"), nullable=False)
    access_type = db.Column(db.String(20), nullable=False)
    accessed_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())
    ip_address = db.Column(db.String(45))

    document = db.relationship("Document")
    user = db.relationship("User")


class AuditLog(db.Model):
    __tablename__ = "audit_log"

    audit_id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.user_id"))
    action = db.Column(db.String(50), nullable=False)
    entity_type = db.Column(db.String(50))
    entity_id = db.Column(db.Integer)
    details = db.Column(db.Text)
    ip_address = db.Column(db.String(45))
    created_at = db.Column(db.DateTime, nullable=False, server_default=db.func.current_timestamp())

    user = db.relationship("User")
