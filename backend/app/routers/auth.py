"""
CivicLens Authentication Router

User registration, login, and profile management.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime

from app.core.database import get_db
from app.core.security import (
    get_password_hash,
    verify_password,
    create_access_token,
    get_current_user
)
from app.models.user import User, UserRole

router = APIRouter()


# ============ Pydantic Schemas ============

class UserRegister(BaseModel):
    """User registration schema."""
    email: EmailStr
    password: str
    name: str
    phone: Optional[str] = None
    role: Optional[UserRole] = UserRole.CITIZEN
    preferred_language: Optional[str] = "en"


class UserLogin(BaseModel):
    """User login schema."""
    email: EmailStr
    password: str


class WardInfo(BaseModel):
    """Ward info schema for user response."""
    id: str
    code: str
    name: str


class UserResponse(BaseModel):
    """User response schema."""
    id: str
    email: str
    name: str
    phone: Optional[str]
    role: str
    trust_score: float
    total_reports: int
    verified_reports: int
    created_at: datetime
    ward_id: Optional[str] = None
    ward: Optional[WardInfo] = None
    
    class Config:
        from_attributes = True


class TokenResponse(BaseModel):
    """Token response schema."""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserUpdate(BaseModel):
    """User update schema."""
    name: Optional[str] = None
    phone: Optional[str] = None
    preferred_language: Optional[str] = None
    notification_enabled: Optional[bool] = None


# ============ Helper Functions ============

async def _get_user_by_email(db: AsyncSession, email: str) -> Optional[User]:
    result = await db.execute(
        select(User).where(User.email == email)
    )
    return result.scalar_one_or_none()


async def _build_token_response(user: User, db: AsyncSession = None) -> TokenResponse:
    access_token = create_access_token(
        data={
            "sub": str(user.id),
            "role": user.role,
            "email": user.email
        }
    )
    
    # Fetch ward info for engineers
    ward_id = None
    ward_info = None
    if user.role == UserRole.ENGINEER.value and user.assigned_ward_id and db:
        ward_id = user.assigned_ward_id
        from app.models.ward import Ward
        result = await db.execute(
            select(Ward).where(Ward.id == user.assigned_ward_id)
        )
        ward = result.scalar_one_or_none()
        if ward:
            ward_info = WardInfo(
                id=str(ward.id),
                code=ward.code,
                name=ward.name
            )

    return TokenResponse(
        access_token=access_token,
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            name=user.name,
            phone=user.phone,
            role=user.role,
            trust_score=user.trust_score,
            total_reports=user.total_reports,
            verified_reports=user.verified_reports,
            created_at=user.created_at,
            ward_id=ward_id,
            ward=ward_info
        )
    )


# ============ Endpoints ============

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    """Register a new user."""
    # Check if email already exists
    if await _get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if phone already exists
    if user_data.phone:
        result = await db.execute(
            select(User).where(User.phone == user_data.phone)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered"
            )
    
    # Create new user
    user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        name=user_data.name,
        phone=user_data.phone,
        role=user_data.role,
        preferred_language=user_data.preferred_language
    )
    
    db.add(user)
    await db.commit()
    await db.refresh(user)
    
    return await _build_token_response(user, db)


@router.post("/register/surveyor", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_surveyor(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    """Register a new surveyor user."""
    if await _get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    if user_data.phone:
        result = await db.execute(
            select(User).where(User.phone == user_data.phone)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered"
            )

    user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        name=user_data.name,
        phone=user_data.phone,
        role=UserRole.SURVEYOR.value,
        preferred_language=user_data.preferred_language
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return await _build_token_response(user, db)


@router.post("/register/engineer", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register_engineer(
    user_data: UserRegister,
    db: AsyncSession = Depends(get_db)
):
    """Register a new engineer user."""
    if await _get_user_by_email(db, user_data.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    if user_data.phone:
        result = await db.execute(
            select(User).where(User.phone == user_data.phone)
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered"
            )

    user = User(
        email=user_data.email,
        password_hash=get_password_hash(user_data.password),
        name=user_data.name,
        phone=user_data.phone,
        role=UserRole.ENGINEER.value,
        preferred_language=user_data.preferred_language
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return await _build_token_response(user, db)


@router.post("/login", response_model=TokenResponse)
async def login(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate user and return token."""
    # Find user by email
    user = await _get_user_by_email(db, credentials.email)
    
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )
    
    # Build token response BEFORE commit to access all attributes
    response = await _build_token_response(user, db)
    
    # Update last login and commit
    user.last_login = datetime.utcnow()
    await db.commit()
    
    return response


@router.post("/login/surveyor", response_model=TokenResponse)
async def login_surveyor(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate surveyor user and return token."""
    user = await _get_user_by_email(db, credentials.email)

    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if user.role != UserRole.SURVEYOR.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Surveyor account required"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )

    # Build token response BEFORE commit to access all attributes
    response = await _build_token_response(user, db)
    
    # Update last login and commit
    user.last_login = datetime.utcnow()
    await db.commit()

    return response


@router.post("/login/engineer", response_model=TokenResponse)
async def login_engineer(
    credentials: UserLogin,
    db: AsyncSession = Depends(get_db)
):
    """Authenticate engineer user and return token."""
    user = await _get_user_by_email(db, credentials.email)

    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )

    if user.role != UserRole.ENGINEER.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Engineer account required"
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is deactivated"
        )

    # Build token response BEFORE commit to access all attributes
    response = await _build_token_response(user, db)
    
    # Update last login and commit
    user.last_login = datetime.utcnow()
    await db.commit()

    return response


@router.get("/me", response_model=UserResponse)
async def get_profile(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get current user profile."""
    result = await db.execute(
        select(User).where(User.id == current_user["id"])
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        id=str(user.id),
        email=user.email,
        name=user.name,
        phone=user.phone,
        role=user.role,
        trust_score=user.trust_score,
        total_reports=user.total_reports,
        verified_reports=user.verified_reports,
        created_at=user.created_at
    )


@router.patch("/me", response_model=UserResponse)
async def update_profile(
    update_data: UserUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update current user profile."""
    result = await db.execute(
        select(User).where(User.id == current_user["id"])
    )
    user = result.scalar_one_or_none()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Update fields
    update_dict = update_data.model_dump(exclude_unset=True)
    for field, value in update_dict.items():
        setattr(user, field, value)
    
    await db.commit()
    await db.refresh(user)
    
    return UserResponse(
        id=str(user.id),
        email=user.email,
        name=user.name,
        phone=user.phone,
        role=user.role,
        trust_score=user.trust_score,
        total_reports=user.total_reports,
        verified_reports=user.verified_reports,
        created_at=user.created_at
    )
