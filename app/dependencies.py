import base64
from typing import Optional
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer, HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, RoleEnum
from app.security import decode_access_token, verify_password

# OAuth2 scheme for Swagger UI "Authorize" dialog
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/token",
    auto_error=False
)

# HTTPBearer scheme so Swagger UI and clients can paste a Bearer token
http_bearer_scheme = HTTPBearer(auto_error=False)

def get_current_user(
    request: Request,
    oauth2_token: Optional[str] = Depends(oauth2_scheme),
    bearer_creds: Optional[HTTPAuthorizationCredentials] = Depends(http_bearer_scheme),
    db: Session = Depends(get_db)
) -> User:
    """
    Extracts and validates user from multiple authentication methods:
    1. Bearer Token via Header (Authorization: Bearer <token>)
    2. Postman / HTTP Basic Auth (Authorization: Basic ...)
    3. Query parameter ?token=<jwt>
    4. Direct Query params ?username=...&password=... (case-insensitive, strips quotes)
    5. X-Token header
    """
    # --- Check Method 1: Direct Query Parameters (?username=...&password=...) ---
    qp = {k.lower(): v for k, v in request.query_params.items()}
    if ("username" in qp or "user" in qp) and ("password" in qp or "pass" in qp):
        raw_u = (qp.get("username") or qp.get("user") or "").strip().strip("'\"")
        raw_p = (qp.get("password") or qp.get("pass") or "").strip().strip("'\"")
        if raw_u and raw_p:
            user_obj = db.query(User).filter(
                (User.username == raw_u) | (User.email == raw_u)
            ).first()
            if user_obj and verify_password(raw_p, user_obj.hashed_password):
                if not user_obj.is_active:
                    raise HTTPException(status_code=400, detail="Account is deactivated")
                return user_obj
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid username or password in query parameters",
                    headers={"WWW-Authenticate": "Bearer"},
                )

    # --- Check Method 2: HTTP Basic Auth (Postman Basic Auth tab) ---
    if "authorization" in request.headers:
        auth_header = request.headers.get("authorization", "").strip()
        if auth_header.lower().startswith("basic "):
            try:
                encoded = auth_header[6:].strip()
                decoded = base64.b64decode(encoded).decode("utf-8")
                if ":" in decoded:
                    b_user, b_pass = decoded.split(":", 1)
                    user_obj = db.query(User).filter(
                        (User.username == b_user) | (User.email == b_user)
                    ).first()
                    if user_obj and verify_password(b_pass, user_obj.hashed_password):
                        if not user_obj.is_active:
                            raise HTTPException(status_code=400, detail="Account is deactivated")
                        return user_obj
            except Exception:
                pass

    # --- Check Method 3: Bearer Tokens ---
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
        token = request.query_params.get("token", "").strip().strip("'\"")

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Authentication required: No token or credentials provided. "
                "In Postman, either: "
                "1. Login via POST /api/v1/auth/login to get a token, then add it to Authorization -> Bearer Token; OR "
                "2. In Authorization tab, select 'Basic Auth' and enter username 'superadmin' and password 'SuperAdmin@2026'; OR "
                "3. Append ?username=superadmin&password=SuperAdmin@2026 to the URL."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Token expired or invalid. "
                "Please login again via POST /api/v1/auth/login to get a fresh token."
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
