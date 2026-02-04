"""
CivicLens Issue Model

Core model for civic issue tracking with AI analysis and blockchain references.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.sqlite import JSON
import enum

from app.core.database import Base


class IssueType(str, enum.Enum):
    """Types of civic issues."""
    POTHOLE = "pothole"
    OPEN_MANHOLE = "open_manhole"
    WATER_LEAKAGE = "water_leakage"
    BROKEN_STREETLIGHT = "broken_streetlight"
    GARBAGE_OVERFLOW = "garbage_overflow"
    ROAD_DAMAGE = "road_damage"
    DRAINAGE_BLOCK = "drainage_block"
    ILLEGAL_CONSTRUCTION = "illegal_construction"
    ENCROACHMENT = "encroachment"
    OTHER = "other"


class IssueStatus(str, enum.Enum):
    """Issue lifecycle status."""
    REPORTED = "reported"
    AI_VERIFIED = "ai_verified"
    UNDER_REVIEW = "under_review"
    ASSIGNED = "assigned"
    IN_PROGRESS = "in_progress"
    WORK_COMPLETED = "work_completed"
    VERIFIED_RESOLVED = "verified_resolved"
    REJECTED = "rejected"
    DUPLICATE = "duplicate"


class IssuePriority(str, enum.Enum):
    """Issue priority levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class Issue(Base):
    """Civic issue tracking model."""
    
    __tablename__ = "issues"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Reference numbers
    tracking_id = Column(String(20), unique=True, nullable=False, index=True)
    
    # Classification
    issue_type = Column(String(50), nullable=False)
    status = Column(String(30), default="reported", nullable=False)
    priority = Column(String(20), default="medium", nullable=False)
    
    # Location data (simple lat/lng for SQLite)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    address = Column(String(500), nullable=True)
    landmark = Column(String(255), nullable=True)
    ward_id = Column(String(36), ForeignKey("wards.id"), nullable=True)
    department = Column(String(100), nullable=True)  # Responsible department
    
    # Description
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    # Media (stored as JSON array)
    image_urls = Column(JSON, default=list)
    video_url = Column(String(500), nullable=True)
    
    # AI Analysis Results
    ai_analysis = Column(JSON, default=dict)
    
    # Risk Scoring
    risk_score = Column(Float, default=0.0)
    severity_score = Column(Float, default=0.0)
    location_risk_score = Column(Float, default=0.0)
    historical_score = Column(Float, default=0.0)
    seasonal_score = Column(Float, default=0.0)
    
    # IPFS & Blockchain
    ipfs_hash = Column(String(100), nullable=True)
    blockchain_tx_create = Column(String(100), nullable=True)
    blockchain_tx_resolve = Column(String(100), nullable=True)
    
    # Assignment
    reporter_id = Column(String(36), ForeignKey("users.id"), nullable=False)
    assignee_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    contractor_id = Column(String(36), nullable=True)
    
    # Resolution
    resolution_notes = Column(Text, nullable=True)
    resolution_image_urls = Column(JSON, default=list)
    resolution_verified = Column(Boolean, default=False)
    
    # Fund allocation
    estimated_cost = Column(Float, nullable=True)
    allocated_amount = Column(Float, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    assigned_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    
    # SLA tracking
    expected_resolution_date = Column(DateTime, nullable=True)
    sla_breached = Column(Boolean, default=False)
    
    # Relationships
    disbursements = relationship("FundDisbursement", back_populates="issue")
    
    def __repr__(self):
        return f"<Issue {self.tracking_id} - {self.issue_type} ({self.status})>"
