"""Template management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from src.doc_handler.db.session import get_db
from src.doc_handler.db.models import Template, User
from src.doc_handler.core.schemas import (
    TemplateCreate,
    TemplateUpdate,
    TemplateResponse,
    TokenData,
)
from src.doc_handler.core.dependencies import get_current_user, get_admin_user

router = APIRouter(prefix="/v1/templates", tags=["templates"])


@router.post("", response_model=TemplateResponse)
def create_template(
    template_data: TemplateCreate,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new template.
    
    Args:
        template_data: Template creation data (name, description, format)
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        TemplateResponse with created template details
        
    Raises:
        HTTPException 400: If template name already exists
    """
    # Check if template name already exists for this user
    existing = db.query(Template).filter(
        Template.name == template_data.name,
        Template.created_by == current_user.user_id
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Template with this name already exists"
        )
    
    # Create new template
    new_template = Template(
        name=template_data.name,
        description=template_data.description,
        format=template_data.format,
        version=1,
        created_by=current_user.user_id,
        is_active=True,
    )
    
    db.add(new_template)
    db.commit()
    db.refresh(new_template)
    
    return TemplateResponse.from_orm(new_template)


@router.get("", response_model=List[TemplateResponse])
def list_templates(
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
    skip: int = 0,
    limit: int = 100,
    is_active: bool = None,
):
    """
    List all templates accessible to current user.
    
    Args:
        current_user: Current authenticated user
        db: Database session
        skip: Number of records to skip (pagination)
        limit: Maximum number of records to return
        is_active: Filter by active status (optional)
        
    Returns:
        List of TemplateResponse objects
    """
    query = db.query(Template).filter(Template.created_by == current_user.user_id)
    
    if is_active is not None:
        query = query.filter(Template.is_active == is_active)
    
    templates = query.offset(skip).limit(limit).all()
    
    return [TemplateResponse.from_orm(t) for t in templates]


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(
    template_id: int,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get template details by ID.
    
    Args:
        template_id: Template ID
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        TemplateResponse
        
    Raises:
        HTTPException 404: If template not found or not owned by current user
    """
    template = db.query(Template).filter(
        Template.id == template_id,
        Template.created_by == current_user.user_id
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    return TemplateResponse.from_orm(template)


@router.put("/{template_id}", response_model=TemplateResponse)
def update_template(
    template_id: int,
    template_data: TemplateUpdate,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update template details (name, description).
    
    Note: Template content is immutable. To change content, create a new version.
    
    Args:
        template_id: Template ID
        template_data: Update data
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        Updated TemplateResponse
        
    Raises:
        HTTPException 404: If template not found
        HTTPException 400: If new name conflicts with existing template
    """
    template = db.query(Template).filter(
        Template.id == template_id,
        Template.created_by == current_user.user_id
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Check if new name conflicts
    if template_data.name:
        existing = db.query(Template).filter(
            Template.name == template_data.name,
            Template.created_by == current_user.user_id,
            Template.id != template_id
        ).first()
        
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Template with this name already exists"
            )
        
        template.name = template_data.name
    
    if template_data.description is not None:
        template.description = template_data.description
    
    db.commit()
    db.refresh(template)
    
    return TemplateResponse.from_orm(template)


@router.delete("/{template_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_template(
    template_id: int,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Soft-delete a template (mark as inactive).
    
    Args:
        template_id: Template ID
        current_user: Current authenticated user
        db: Database session
        
    Raises:
        HTTPException 404: If template not found
    """
    template = db.query(Template).filter(
        Template.id == template_id,
        Template.created_by == current_user.user_id
    ).first()
    
    if not template:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not found"
        )
    
    # Soft delete: mark as inactive
    template.is_active = False
    db.commit()


@router.post("/{template_id}/versions", response_model=TemplateResponse)
def create_template_version(
    template_id: int,
    template_data: TemplateCreate,
    current_user: TokenData = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new version of an existing template.
    
    This creates a copy with an incremented version number.
    The original template remains unchanged.
    
    Args:
        template_id: Original template ID
        template_data: New template data (must have same name)
        current_user: Current authenticated user
        db: Database session
        
    Returns:
        New TemplateResponse with incremented version
        
    Raises:
        HTTPException 404: If original template not found
        HTTPException 400: If name doesn't match original
    """
    original = db.query(Template).filter(
        Template.id == template_id,
        Template.created_by == current_user.user_id
    ).first()
    
    if not original:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Original template not found"
        )
    
    if template_data.name != original.name:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Version name must match original: '{original.name}'"
        )
    
    # Create new version
    new_version = Template(
        name=original.name,
        description=template_data.description or original.description,
        content=template_data.content if hasattr(template_data, 'content') else original.content,
        format=template_data.format,
        version=original.version + 1,
        created_by=current_user.user_id,
        is_active=True,
    )
    
    db.add(new_version)
    db.commit()
    db.refresh(new_version)
    
    return TemplateResponse.from_orm(new_version)
