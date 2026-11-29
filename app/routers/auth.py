from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User, RoleEnum
from app.schemas.user import UserResponse, Token, LoginRequest, UserCreate
from app.security import verify_password, create_access_token, get_password_hash
from app.dependencies import get_current_user, require_super_admin

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post(
    "/token",
    response_model=Token,
    summary="OAuth2 Token Login (Swagger UI 'Authorize' compatible)"
)
def login_for_access_token(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):
    """
    Standard OAuth2 password flow endpoint used by Swagger UI.
    Authenticate using username and password to receive a Bearer JWT.
    Also gracefully handles if user pastes an existing Bearer token into username.
    """
    input_user = form_data.username.strip() if form_data.username else ""
    input_pass = form_data.password.strip() if form_data.password else ""

    # Friendly check: If user pasted a JWT token into the username field in Swagger UI
    if input_user.startswith("eyJ"):
        token_payload = decode_access_token(input_user)
        if token_payload and "sub" in token_payload:
            user = db.query(User).filter(User.username == token_payload["sub"]).first()
            if user and user.is_active:
                return {
                    "access_token": input_user,
                    "token_type": "bearer",
                    "role": user.role.value,
                    "username": user.username,
                    "user_id": user.id
                }

    user = db.query(User).filter(
        (User.username == input_user) | (User.email == input_user)
    ).first()

    if not user or not verify_password(input_pass, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=(
                "Incorrect credentials. "
                "Use Username: 'superadmin' and Password: 'SuperAdmin@2026' in the Swagger Authorize box."
            ),
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Account is inactive"
        )

    token_data = {
        "sub": user.username,
        "role": user.role.value,
        "user_id": user.id
    }
    access_token = create_access_token(data=token_data)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role.value,
        "username": user.username,
        "user_id": user.id
    }

@router.post(
    "/login",
    response_model=Token,
    summary="JSON Body Login (Web & Mobile Clients)"
)
def login_json(
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    JSON-based login endpoint for web frontend, mobile apps, or API testing.
    """
    user = db.query(User).filter(
        (User.username == credentials.username) | (User.email == credentials.username)
    ).first()

    if not user or not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is deactivated"
        )

    token_data = {
        "sub": user.username,
        "role": user.role.value,
        "user_id": user.id
    }
    access_token = create_access_token(data=token_data)

    return {
        "access_token": access_token,
        "token_type": "bearer",
        "role": user.role.value,
        "username": user.username,
        "user_id": user.id
    }

@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get Current Authenticated User"
)
def read_current_user(current_user: User = Depends(get_current_user)):
    """
    Returns current authenticated user details and role.
    """
    return current_user

@router.post(
    "/create-admin",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create New Admin or Super Admin (Super Admin Only)"
)
def create_admin_user(
    user_in: UserCreate,
    current_user: User = Depends(require_super_admin),
    db: Session = Depends(get_db)
):
    """
    Create a new administrator. Only accessible by users with `super_admin` role.
    """
    # Check if username exists
    if db.query(User).filter(User.username == user_in.username).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{user_in.username}' is already taken"
        )
    # Check if email exists
    if db.query(User).filter(User.email == user_in.email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Email '{user_in.email}' is already registered"
        )

    new_user = User(
        username=user_in.username,
        email=user_in.email,
        hashed_password=get_password_hash(user_in.password),
        full_name=user_in.full_name,
        role=user_in.role or RoleEnum.SUPER_ADMIN,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user
