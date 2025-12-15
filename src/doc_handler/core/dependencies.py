"""FastAPI dependency injection utilities.

Provides reusable dependencies for FastAPI routes.
"""

from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from src.doc_handler.db.session import get_db
from src.doc_handler.core.security import verify_token
from src.doc_handler.core.schemas import TokenData


# HTTP Bearer scheme for extracting bearer token from Authorization header
http_bearer = HTTPBearer(auto_error=False)


async def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> TokenData:
    """
    Verify JWT token and return current user token data.
    Extracts token from Authorization: Bearer <token> header.
    
    Args:
        request: FastAPI request object
        db: Database session
        
    Returns:
        TokenData with email, user_id, role
        
    Raises:
        HTTPException: If token is invalid or expired
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    # Extract token from Authorization header
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise credentials_exception
    
    token = auth_header.split(" ")[1]
    token_data = verify_token(token)
    if token_data is None:
        raise credentials_exception
        
    return token_data


async def get_admin_user(
    current_user: TokenData = Depends(get_current_user),
) -> TokenData:
    """
    Verify current user is admin.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        TokenData if user is admin
        
    Raises:
        HTTPException: If user is not admin
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin role required",
        )
    return current_user


async def get_optional_user(
    request: Request,
    db: Session = Depends(get_db),
) -> TokenData:
    """
    Try to get current user from Authorization header, but don't fail if token is missing.
    
    Args:
        request: FastAPI request object
        db: Database session
        
    Returns:
        TokenData if token provided and valid, None otherwise
    """
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        return None

    try:
        token = auth_header.split(" ")[1]
        return verify_token(token)
    except Exception:
        return None
