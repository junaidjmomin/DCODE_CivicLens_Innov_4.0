"""
CivicLens User Model

Defines citizen, surveyor, and official user types.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Enum, DateTime, Boolean, Float, Integer
from sqlalchemy.dialects.sqlite import JSON
from sqlalchemy.orm import relationship
import enum

from app.core.database import Base


class UserRole(str, enum.Enum):
    """User role enumeration."""
    CITIZEN = "citizen"
    SURVEYOR = "surveyor"
    ENGINEER = "engineer"
    OFFICIAL = "official"
    ADMIN = "admin"


class User(Base):
    """User model for all platform users."""
    
    __tablename__ = "users"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email = Column(String(255), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=False)
    
    # Profile information
    name = Column(String(255), nullable=False)
    role = Column(String(20), default="citizen", nullable=False)
    avatar_url = Column(String(500), nullable=True)
    
    # Location (for officials - assigned ward/zone)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    assigned_ward_id = Column(String(36), nullable=True)
    
    # Preferences
    preferred_language = Column(String(10), default="en")
    notification_enabled = Column(Boolean, default=True)
    
    # Trust score for citizens (based on valid reports)
    trust_score = Column(Float, default=50.0)
    total_reports = Column(Integer, default=0)
    verified_reports = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    
    def __repr__(self):
        return f"<User {self.email} ({self.role})>"
