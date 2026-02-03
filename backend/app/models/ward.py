"""
CivicLens Ward Model

Administrative ward and zone definitions with risk analytics.
"""

import uuid
from datetime import datetime
from sqlalchemy import Column, String, Float, DateTime, Integer
from sqlalchemy.dialects.sqlite import JSON

from app.core.database import Base


class Ward(Base):
    """Administrative ward model with risk analytics."""
    
    __tablename__ = "wards"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    
    # Identification
    code = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    zone = Column(String(100), nullable=True)
    city = Column(String(100), nullable=False, default="Default City")
    state = Column(String(100), nullable=False, default="Default State")
    
    # Center point (simple lat/lng)
    center_lat = Column(Float, nullable=True)
    center_lng = Column(Float, nullable=True)
    area_sq_km = Column(Float, nullable=True)
    
    # Demographics
    population = Column(Integer, nullable=True)
    households = Column(Integer, nullable=True)
    
    # Infrastructure
    road_length_km = Column(Float, nullable=True)
    streetlights_count = Column(Integer, nullable=True)
    drainage_length_km = Column(Float, nullable=True)
    
    # Risk Analytics
    current_risk_score = Column(Float, default=0.0)
    historical_issues_count = Column(Integer, default=0)
    avg_resolution_time_hours = Column(Float, nullable=True)
    
    # Predictions (JSON)
    predictions = Column(JSON, default=dict)
    
    # Performance metrics
    total_issues = Column(Integer, default=0)
    resolved_issues = Column(Integer, default=0)
    pending_issues = Column(Integer, default=0)
    critical_issues = Column(Integer, default=0)
    
    # Budget
    annual_budget = Column(Float, nullable=True)
    utilized_budget = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_analytics_update = Column(DateTime, nullable=True)
    
    def __repr__(self):
        return f"<Ward {self.code} - {self.name}>"
    
    @property
    def resolution_rate(self) -> float:
        """Calculate issue resolution rate."""
        if self.total_issues == 0:
            return 0.0
        return (self.resolved_issues / self.total_issues) * 100
