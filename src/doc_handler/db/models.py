"""Database models for doc_handler - using SQLAlchemy ORM.

This module defines the core data models:
- User: Authentication and RBAC
- Template: Reusable document templates with versioning
- Document: Generated documents with metadata
- AuditLog: Track all user actions for compliance
"""

from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, LargeBinary, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class User(Base):
    """User model for authentication and authorization."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(String(50), default="user")  # 'admin', 'user', 'viewer'
    full_name = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    # Relationships
    templates = relationship("Template", back_populates="created_by_user")
    documents = relationship("Document", back_populates="generated_by_user")
    audit_logs = relationship("AuditLog", back_populates="user")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email}, role={self.role})>"


class Template(Base):
    """Template model for storing reusable document templates."""
    
    __tablename__ = "templates"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False, index=True)
    description = Column(Text, nullable=True)
    content = Column(LargeBinary, nullable=True)  # Stores template file (DOCX, HTML, etc.)
    template_text = Column(Text, nullable=False)  # Stores Jinja2 template string
    format = Column(String(50), nullable=False)  # 'html', 'docx', 'pdf'
    version = Column(Integer, default=1)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    is_active = Column(Boolean, default=True, index=True)
    
    # Relationships
    created_by_user = relationship("User", back_populates="templates")
    documents = relationship("Document", back_populates="template")
    
    def __repr__(self):
        return f"<Template(id={self.id}, name={self.name}, format={self.format}, version={self.version})>"


class Document(Base):
    """Document model for storing generated documents with metadata."""
    
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    template_id = Column(Integer, ForeignKey("templates.id"), nullable=True)  # nullable for direct rendering
    filename = Column(String(255), nullable=False, index=True)
    output_format = Column(String(50), nullable=False)  # 'html', 'pdf', 'docx'
    storage_path = Column(String(1024), nullable=False)  # S3 key or local path
    file_size = Column(Integer, nullable=True)  # in bytes
    generated_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    expires_at = Column(DateTime, nullable=True)  # For temporary documents
    is_encrypted = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False, index=True)
    
    # Document metadata (JSON for flexibility)
    document_metadata = Column(JSON, nullable=True)  # Additional custom metadata
    
    # Relationships
    template = relationship("Template", back_populates="documents")
    generated_by_user = relationship("User", back_populates="documents")
    
    def __repr__(self):
        return f"<Document(id={self.id}, filename={self.filename}, format={self.output_format})>"


class AuditLog(Base):
    """AuditLog model for compliance and tracking user actions."""
    
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    action = Column(String(100), nullable=False, index=True)  # 'render', 'download', 'delete', 'create'
    resource_type = Column(String(50), nullable=False, index=True)  # 'document', 'template', 'user'
    resource_id = Column(Integer, nullable=True)
    details = Column(JSON, nullable=True)  # Additional context
    ip_address = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, action={self.action}, user_id={self.user_id})>"
