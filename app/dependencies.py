from typing import Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, RoleEnum
from app.security import decode_access_token

# OAuth2 scheme for Swagger UI "Authorize" dialog
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    auto_error=False
)

# HTTPBearer scheme so Swagger UI also allows directly pasting a Bearer token
http_bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    request: Request,
    oauth2_token: Optional[str] = Depends(oauth2_scheme),
    bearer_creds: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Extracts and validates token from multiple sources:
    1. Swagger UI OAuth2 Password Bearer
    2. Swagger UI HTTPBearer header
    3. Raw Authorization header
    4. X-Token header or ?token= query parameter
    Raises a clear, helpful 401 message with exact credentials if not authenticated.
    """
    token = None
    if bearer_creds and bearer_creds.credentials:
        token = bearer_creds.credentials.strip()
    elif oauth2_token:
        token = oauth2_token.strip()
    elif "authorization" in request.headers:
        auth_header = request.headers.get("authorization", "").strip()
        if auth_header.lower().startswith("bearer "):
            token = auth_header[7:].strip()
        else:
            token = auth_header
    elif "x-token" in request.headers:
        token = request.headers.get("x-token", "").strip()
    elif "token" in request.query_params:
        token = request.query_params.get("token", "").strip()

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Authentication required: No token provided. "
                "In Swagger UI (/docs), click the green 'Authorize 🔓' button at the top-right, "
                "enter Username: 'superadmin' and Password: 'SuperAdmin@2026', then click 'Authorize'."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Token expired or invalid. "
                "Please re-authorize in Swagger UI (/docs) using username: 'superadmin' and password: 'SuperAdmin@2026'."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    username: str = payload.get("sub")
    if username is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload: 'sub' missing.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = db.query(User).filter(User.username == username).first()
    if user is None or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"User account '{username}' does not exist or has been disabled.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def get_optional_user(
    request: Request,
    oauth2_token: Optional[str] = Depends(oauth2_scheme),
    bearer_creds: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer_scheme),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """Helper to retrieve user if token is present, without throwing 401."""
    try:
        return get_current_user(
            request=request,
            oauth2_token=oauth2_token,
            bearer_creds=bearer_creds,
            db=db
        )
    except HTTPException:
        return None

def require_super_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Enforces Super Admin access for restricted endpoints."""
    if current_user.role != RoleEnum.SUPER_ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Access denied: Super Admin role required. Current role: '{current_user.role.value}'"
        )
    return current_user

def require_admin_or_super_admin(
    current_user: User = Depends(get_current_user)
) -> User:
    """Enforces Admin or Super Admin access."""
    if current_user.role not in (RoleEnum.SUPER_ADMIN, RoleEnum.ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: Admin privileges required."
        )
    return current_user
