"""
Budget and Fund Management Models
"""

from sqlalchemy import Column, String, Float, Integer, DateTime, Boolean, Text, JSON, ForeignKey, CheckConstraint
from sqlalchemy.orm import relationship, validates
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime
from dataclasses import dataclass
from typing import Dict, Any, List, Optional
import uuid

from app.core.database import Base

class Budget(Base):
    """Municipal budget allocation model."""
    __tablename__ = "budgets"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Budget details
    fiscal_year = Column(String, nullable=False)
    department = Column(String, nullable=False)  # PWD, Sanitation, Water, etc.
    category = Column(String, nullable=False)    # Infrastructure, Maintenance, Emergency
    
    # Financial details
    allocated_amount = Column(Float, nullable=False)
    spent_amount = Column(Float, default=0.0)
    reserved_amount = Column(Float, default=0.0)  # Reserved for ongoing issues
    available_amount = Column(Float, nullable=False)
    
    # Smart contract details
    wallet_address = Column(String, nullable=True)
    contract_address = Column(String, nullable=True)
    
    # Metadata
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # AI analysis (existing)
    ai_recommendations = Column(JSON, nullable=True)
    spending_pattern = Column(JSON, nullable=True)
    
    # New AI-powered fields for enhanced analysis
    ai_spending_prediction = Column(JSON, nullable=True)  # Predicted spending patterns and amounts
    efficiency_score = Column(Float, nullable=True)       # AI-calculated efficiency score (0-100)
    governance_rating = Column(Float, nullable=True)      # AI governance compliance rating (0-100)
    last_ai_analysis = Column(DateTime, nullable=True)    # Timestamp of last AI analysis
    
    # Add constraints for score fields
    __table_args__ = (
        CheckConstraint('efficiency_score >= 0 AND efficiency_score <= 100', name='check_efficiency_score_range'),
        CheckConstraint('governance_rating >= 0 AND governance_rating <= 100', name='check_governance_rating_range'),
        CheckConstraint('allocated_amount >= 0', name='check_allocated_amount_positive'),
        CheckConstraint('spent_amount >= 0', name='check_spent_amount_positive'),
        CheckConstraint('reserved_amount >= 0', name='check_reserved_amount_positive'),
        CheckConstraint('available_amount >= 0', name='check_available_amount_positive'),
    )
    
    @validates('efficiency_score')
    def validate_efficiency_score(self, key, value):
        """Validate efficiency score is between 0 and 100."""
        if value is not None and (value < 0 or value > 100):
            raise ValueError("Efficiency score must be between 0 and 100")
        return value
    
    @validates('governance_rating')
    def validate_governance_rating(self, key, value):
        """Validate governance rating is between 0 and 100."""
        if value is not None and (value < 0 or value > 100):
            raise ValueError("Governance rating must be between 0 and 100")
        return value
    
    @validates('ai_spending_prediction')
    def validate_ai_spending_prediction(self, key, value):
        """Validate AI spending prediction JSON structure."""
        if value is not None:
            if not isinstance(value, dict):
                raise ValueError("AI spending prediction must be a JSON object")
            # Validate required fields if present
            if 'predictions' in value and not isinstance(value['predictions'], list):
                raise ValueError("AI spending prediction 'predictions' must be a list")
        return value
    
    def __repr__(self):
        return f"<Budget {self.department}-{self.category} FY{self.fiscal_year}>"


class FundDisbursement(Base):
    """Fund disbursement tracking model."""
    __tablename__ = "fund_disbursements"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Reference to issue and budget
    issue_id = Column(String, ForeignKey("issues.id"), nullable=False)
    budget_id = Column(String, ForeignKey("budgets.id"), nullable=False)
    
    # Disbursement details
    amount = Column(Float, nullable=False)
    disbursement_type = Column(String, nullable=False)  # automatic, manual, emergency
    status = Column(String, default="pending")  # pending, approved, disbursed, failed
    
    # Smart contract transaction
    transaction_hash = Column(String, nullable=True)
    block_number = Column(Integer, nullable=True)
    gas_used = Column(Integer, nullable=True)
    
    # AI analysis (existing)
    ai_cost_estimate = Column(JSON, nullable=True)
    ai_approval_score = Column(Float, nullable=True)
    ai_risk_assessment = Column(JSON, nullable=True)
    
    # Enhanced AI analysis fields
    gemini_quality_score = Column(Float, nullable=True)    # Gemini 2.5 Flash image analysis quality score (0-100)
    llama_governance_score = Column(Float, nullable=True)  # LLaMA governance compliance score (0-100)
    cost_breakdown = Column(JSON, nullable=True)           # Detailed cost breakdown by category
    verification_images = Column(JSON, nullable=True)      # Before/after images for verification
    
    # Approval workflow
    approved_by = Column(String, nullable=True)
    approved_at = Column(DateTime, nullable=True)
    disbursed_at = Column(DateTime, nullable=True)
    
    # Metadata
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    issue = relationship("Issue", back_populates="disbursements")
    budget = relationship("Budget")
    
    # Add constraints for score fields
    __table_args__ = (
        CheckConstraint('gemini_quality_score >= 0 AND gemini_quality_score <= 100', name='check_gemini_quality_score_range'),
        CheckConstraint('llama_governance_score >= 0 AND llama_governance_score <= 100', name='check_llama_governance_score_range'),
        CheckConstraint('ai_approval_score >= 0 AND ai_approval_score <= 100', name='check_ai_approval_score_range'),
        CheckConstraint('amount > 0', name='check_disbursement_amount_positive'),
    )
    
    @validates('gemini_quality_score')
    def validate_gemini_quality_score(self, key, value):
        """Validate Gemini quality score is between 0 and 100."""
        if value is not None and (value < 0 or value > 100):
            raise ValueError("Gemini quality score must be between 0 and 100")
        return value
    
    @validates('llama_governance_score')
    def validate_llama_governance_score(self, key, value):
        """Validate LLaMA governance score is between 0 and 100."""
        if value is not None and (value < 0 or value > 100):
            raise ValueError("LLaMA governance score must be between 0 and 100")
        return value
    
    @validates('cost_breakdown')
    def validate_cost_breakdown(self, key, value):
        """Validate cost breakdown JSON structure."""
        if value is not None:
            if not isinstance(value, dict):
                raise ValueError("Cost breakdown must be a JSON object")
            # Validate that all values are numeric
            for category, cost in value.items():
                if not isinstance(cost, (int, float)):
                    raise ValueError(f"Cost breakdown value for '{category}' must be numeric")
                if cost < 0:
                    raise ValueError(f"Cost breakdown value for '{category}' must be non-negative")
        return value
    
    @validates('verification_images')
    def validate_verification_images(self, key, value):
        """Validate verification images JSON structure."""
        if value is not None:
            if not isinstance(value, dict):
                raise ValueError("Verification images must be a JSON object")
            # Validate expected structure
            expected_keys = ['before_images', 'after_images']
            for expected_key in expected_keys:
                if expected_key in value and not isinstance(value[expected_key], list):
                    raise ValueError(f"Verification images '{expected_key}' must be a list")
        return value
    
    @validates('disbursement_type')
    def validate_disbursement_type(self, key, value):
        """Validate disbursement type is one of allowed values."""
        allowed_types = ['automatic', 'manual', 'emergency']
        if value not in allowed_types:
            raise ValueError(f"Disbursement type must be one of: {', '.join(allowed_types)}")
        return value
    
    @validates('status')
    def validate_status(self, key, value):
        """Validate status is one of allowed values."""
        allowed_statuses = ['pending', 'approved', 'disbursed', 'failed', 'cancelled']
        if value not in allowed_statuses:
            raise ValueError(f"Status must be one of: {', '.join(allowed_statuses)}")
        return value
    
    def __repr__(self):
        return f"<FundDisbursement {self.amount} for Issue {self.issue_id}>"


class BudgetAnalysis(Base):
    """AI-powered budget analysis and recommendations."""
    __tablename__ = "budget_analyses"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Analysis scope
    analysis_type = Column(String, nullable=False)  # monthly, quarterly, annual, real-time
    fiscal_year = Column(String, nullable=False)
    department = Column(String, nullable=True)
    
    # AI Analysis Results
    spending_efficiency = Column(Float, nullable=True)  # 0-100 score
    budget_utilization = Column(Float, nullable=True)   # Percentage used
    cost_per_issue = Column(Float, nullable=True)
    
    # Predictions and recommendations
    predicted_spending = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)
    risk_factors = Column(JSON, nullable=True)
    optimization_opportunities = Column(JSON, nullable=True)
    
    # Governance insights
    governance_score = Column(Float, nullable=True)  # Smart governance rating
    transparency_metrics = Column(JSON, nullable=True)
    citizen_impact_score = Column(Float, nullable=True)
    
    # Metadata
    generated_by = Column(String, default="AI_LLAMA")
    confidence_score = Column(Float, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    def __repr__(self):
        return f"<BudgetAnalysis {self.analysis_type} FY{self.fiscal_year}>"


# New dataclass models for AI-powered budget analysis

@dataclass
class DisbursementCalculation:
    """Result of AI-powered disbursement calculation."""
    amount: float
    confidence_score: float
    cost_breakdown: Dict[str, float]
    quality_assessment: Dict[str, Any]
    governance_compliance: bool
    justification: str


@dataclass
class SpendingAnalysis:
    """Result of AI-powered spending pattern analysis."""
    total_spent: float
    efficiency_metrics: Dict[str, float]
    trend_analysis: Dict[str, Any]
    optimization_opportunities: List[str]
    comparative_analysis: Dict[str, Any]


@dataclass
class QualityAssessment:
    """Gemini AI quality assessment of work completion."""
    overall_score: float
    completion_percentage: float
    quality_indicators: Dict[str, float]
    image_analysis: Dict[str, Any]
    recommendations: List[str]


@dataclass
class CostEstimate:
    """AI-generated cost estimate with breakdown."""
    base_cost: float
    complexity_multiplier: float
    quality_adjustment: float
    final_amount: float
    confidence_level: float
    factors_considered: List[str]


@dataclass
class GovernanceAnalysis:
    """LLaMA governance and compliance analysis."""
    compliance_score: float
    risk_factors: List[str]
    policy_violations: List[str]
    recommendations: List[str]
    audit_trail: Dict[str, Any]