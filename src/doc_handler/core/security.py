"""Security utilities for authentication and authorization.

Provides:
- Password hashing and verification
- JWT token generation and verification
- RBAC decorators and utilities
"""

from datetime import datetime, timedelta
from typing import Optional
import bcrypt
from jose import JWTError, jwt
from pydantic import BaseModel
import os

# Configuration
SECRET_KEY = os.environ.get("JWT_SECRET_KEY", "dev-secret-key-change-in-production")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.environ.get("ACCESS_TOKEN_EXPIRE_MINUTES", 30))


class TokenData(BaseModel):
    """JWT token payload."""
    email: str
    user_id: int
    role: str


class Token(BaseModel):
    """Token response."""
    access_token: str
    token_type: str = "bearer"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain password against its bcrypt hash.
    
    Bcrypt has a 72-byte limit, so we truncate long passwords.
    """
    # Truncate password to 72 bytes if necessary (bcrypt limit)
    plain_password_bytes = plain_password[:72].encode('utf-8')
    hashed_password_bytes = hashed_password.encode('utf-8') if isinstance(hashed_password, str) else hashed_password
    return bcrypt.checkpw(plain_password_bytes, hashed_password_bytes)


def get_password_hash(password: str) -> str:
    """Hash a password using bcrypt.
    
    Bcrypt has a 72-byte limit, so we truncate long passwords.
    """
    # Truncate password to 72 bytes if necessary (bcrypt limit)
    password_bytes = password[:72].encode('utf-8')
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password_bytes, salt)
    return hashed.decode('utf-8')


def create_access_token(
    email: str,
    user_id: int,
    role: str,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Create a JWT access token.
    
    Args:
        email: User email address
        user_id: User ID
        role: User role ('admin', 'user', 'viewer')
        expires_delta: Optional custom expiration time
    
    Returns:
        Encoded JWT token string
    """
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    
    to_encode = {
        "email": email,
        "user_id": user_id,
        "role": role,
        "exp": expire
    }
    
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_token(token: str) -> Optional[TokenData]:
    """Verify a JWT token and extract payload.
    
    Args:
        token: JWT token string
    
    Returns:
        TokenData if valid, None if invalid
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        email: str = payload.get("email")
        user_id: int = payload.get("user_id")
        role: str = payload.get("role")
        
        if email is None or user_id is None:
            return None
        
        return TokenData(email=email, user_id=user_id, role=role)
    except JWTError:
        return None


def require_role(*allowed_roles):
    """Decorator to require specific roles for an endpoint.
    
    Usage:
        @app.get("/admin-only")
        @require_role("admin")
        def admin_endpoint(current_user: TokenData = Depends(get_current_user)):
            ...
    """
    def role_checker(current_user: TokenData):
        if current_user.role not in allowed_roles:
            raise PermissionError(f"Role '{current_user.role}' not allowed. Required: {allowed_roles}")
        return current_user
    
    return role_checker
