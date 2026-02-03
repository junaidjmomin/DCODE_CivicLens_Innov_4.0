"""
CivicLens Fund Model

Fund allocation and disbursement tracking with blockchain verification.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Text
from sqlalchemy.dialects.sqlite import JSON
import enum

from app.core.database import Base


class FundStatus(str, enum.Enum):
    """Fund disbursement status."""
    PENDING = "pending"
    ALLOCATED = "allocated"
    ESCROWED = "escrowed"
    WORK_VERIFIED = "work_verified"
    RELEASED = "released"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class Fund(Base):
    """Fund allocation and tracking model."""
    
    __tablename__ = "funds"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Reference
    fund_reference = Column(String(30), unique=True, nullable=False, index=True)
    issue_id = Column(String(36), ForeignKey("issues.id"), nullable=False)
    
    # Amount tracking
    estimated_amount = Column(Float, nullable=False)
    approved_amount = Column(Float, nullable=True)
    released_amount = Column(Float, default=0.0)
    
    # Status
    status = Column(String(20), default="pending", nullable=False)
    
    # Approval chain
    approved_by = Column(String(36), nullable=True)
    approval_date = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)
    
    # Contractor
    contractor_id = Column(String(36), nullable=True)
    contractor_name = Column(String(255), nullable=True)
    gst_number = Column(String(32), nullable=True)
    
    # Blockchain transactions
    escrow_tx_hash = Column(String(100), nullable=True)
    release_tx_hash = Column(String(100), nullable=True)
    completion_tx_hash = Column(String(100), nullable=True)
    
    # Smart contract reference
    escrow_contract_address = Column(String(100), nullable=True)
    
    # Verification
    work_verification_image = Column(String(500), nullable=True)
    work_verification_location = Column(String(255), nullable=True)
    verification_timestamp = Column(DateTime, nullable=True)
    verified_by = Column(String(36), nullable=True)
    
    # Audit trail
    audit_notes = Column(Text, nullable=True)

    # Bill extraction
    bill_date = Column(DateTime, nullable=True)
    bill_issue_type = Column(String(50), nullable=True)
    bill_total_amount = Column(Float, nullable=True)
    bill_tax_amount = Column(Float, nullable=True)
    bill_items = Column(JSON, default=list)
    bill_image_url = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    released_at = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<Fund {self.fund_reference} - ₹{self.approved_amount or 0} ({self.status})>"


class IssueUpdate(Base):
    """Issue update/activity log model."""
    
    __tablename__ = "issue_updates"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    issue_id = Column(String(36), ForeignKey("issues.id"), nullable=False)
    actor_id = Column(String(36), ForeignKey("users.id"), nullable=True)
    
    # Action details
    action = Column(String(100), nullable=False)
    old_value = Column(String(255), nullable=True)
    new_value = Column(String(255), nullable=True)
    comment = Column(Text, nullable=True)
    
    # Blockchain reference
    blockchain_tx = Column(String(100), nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<IssueUpdate {self.action} on {self.issue_id}>"
