"""Pydantic schemas for request/response validation.

These schemas define the API contracts for all endpoints.
"""

from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


# ============== User Schemas ==============

class UserCreate(BaseModel):
    """Schema for creating a new user."""
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserUpdate(BaseModel):
    """Schema for updating user details."""
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None


class UserResponse(BaseModel):
    """Schema for user response (safe - no password)."""
    id: int
    email: str
    full_name: Optional[str]
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime
    
    class Config:
        # pydantic v1 uses orm_mode to allow reading data from ORM objects
        orm_mode = True


class UserLogin(BaseModel):
    """Schema for user login."""
    email: EmailStr
    password: str


# ============== Template Schemas ==============

class TemplateCreate(BaseModel):
    """Schema for creating a template."""
    name: str
    description: Optional[str] = None
    format: str  # 'html', 'docx', 'pdf'


class TemplateUpdate(BaseModel):
    """Schema for updating a template."""
    name: Optional[str] = None
    description: Optional[str] = None


class TemplateResponse(BaseModel):
    """Schema for template response."""
    id: int
    name: str
    description: Optional[str]
    format: str
    version: int
    is_active: bool
    created_at: datetime
    updated_at: datetime
    created_by: int
    
    class Config:
        orm_mode = True


# ============== Document Schemas ==============

class DocumentRenderRequest(BaseModel):
    """Schema for render request (Week 3+ format).
    
    Template is passed as a string directly, supporting dynamic templates.
    """
    template: str  # Jinja2 template string
    data: dict = {}  # Template variables
    format: str = "html"  # 'html', 'docx', 'pdf'
    
    class Config:
        schema_extra = {
            "example": {
                "template": "<p>Hello {{name}}!</p>",
                "data": {"name": "World"},
                "format": "html"
            }
        }


class DocumentRenderRequestV1(BaseModel):
    """Schema for render request (Week 1-2 format - backward compatibility).
    
    Supports template_id for querying templates from database.
    DEPRECATED: Use DocumentRenderRequest instead.
    """
    template_id: int  # Template ID from database
    data: dict = {}  # Template variables
    output_format: Optional[str] = "html"  # 'html', 'docx', 'pdf'
    
    class Config:
        schema_extra = {
            "example": {
                "template_id": 123,
                "data": {"name": "World"},
                "output_format": "html"
            }
        }


class DocumentResponse(BaseModel):
    """Schema for document response."""
    id: int
    template_id: int
    filename: str
    output_format: str
    storage_path: str
    file_size: Optional[int]
    created_at: datetime
    expires_at: Optional[datetime]
    is_encrypted: bool
    
    class Config:
        orm_mode = True


class DocumentMetadata(BaseModel):
    """Schema for document metadata in queries."""
    id: int
    filename: str
    output_format: str
    created_at: datetime
    generated_by: int


# ============== Auth Schemas ==============

class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"


class TokenData(BaseModel):
    """JWT token payload."""
    email: str
    user_id: int
    role: str


# ============== General Schemas ==============

class ErrorResponse(BaseModel):
    """Standard error response."""
    detail: str
    code: Optional[str] = None


class SuccessResponse(BaseModel):
    """Standard success response."""
    status: str = "success"
    message: Optional[str] = None
    data: Optional[dict] = None
