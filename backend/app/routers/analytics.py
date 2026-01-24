"""
CivicLens Analytics Router

Predictive analytics, risk mapping, and dashboard data.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.issue import Issue, IssueType, IssueStatus, IssuePriority
from app.models.ward import Ward
from app.services.predictive import generate_predictions
from app.services.narrative import generate_ai_summary

router = APIRouter()


# ============ Pydantic Schemas ============

class DashboardMetrics(BaseModel):
    """Dashboard overview metrics."""
    total_issues: int
    pending_issues: int
    resolved_issues: int
    critical_issues: int
    avg_resolution_time_hours: float
    resolution_rate: float
    issues_today: int
    issues_this_week: int


class WardRiskData(BaseModel):
    """Ward risk information."""
    ward_id: str
    ward_name: str
    risk_score: float
    pending_issues: int
    critical_issues: int
    predictions: Dict[str, Any]


class IssueTypeBreakdown(BaseModel):
    """Issue type statistics."""
    issue_type: str
    count: int
    percentage: float
    avg_risk_score: float


class TrendData(BaseModel):
    """Time-series trend data."""
    date: str
    count: int
    resolved: int
    critical: int


class AnalyticsSummary(BaseModel):
    """AI-generated analytics summary."""
    summary: str
    top_risks: List[str]
    recommendations: List[str]
    predicted_issues_next_week: int


# ============ Endpoints ============

@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard_metrics(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get dashboard overview metrics.
    """
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_start = today_start - timedelta(days=7)
    
    # Total issues
    total_result = await db.execute(select(func.count(Issue.id)))
    total_issues = total_result.scalar() or 0
    
    # Pending issues
    pending_result = await db.execute(
        select(func.count(Issue.id)).where(
            Issue.status.in_([
                IssueStatus.REPORTED,
                IssueStatus.AI_VERIFIED,
                IssueStatus.UNDER_REVIEW,
                IssueStatus.ASSIGNED,
                IssueStatus.IN_PROGRESS
            ])
        )
    )
    pending_issues = pending_result.scalar() or 0
    
    # Resolved issues
    resolved_result = await db.execute(
        select(func.count(Issue.id)).where(
            Issue.status == IssueStatus.VERIFIED_RESOLVED
        )
    )
    resolved_issues = resolved_result.scalar() or 0
    
    # Critical issues
    critical_result = await db.execute(
        select(func.count(Issue.id)).where(
            and_(
                Issue.priority == IssuePriority.CRITICAL,
                Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED])
            )
        )
    )
    critical_issues = critical_result.scalar() or 0
    
    # Issues today
    today_result = await db.execute(
        select(func.count(Issue.id)).where(Issue.created_at >= today_start)
    )
    issues_today = today_result.scalar() or 0
    
    # Issues this week
    week_result = await db.execute(
        select(func.count(Issue.id)).where(Issue.created_at >= week_start)
    )
    issues_this_week = week_result.scalar() or 0
    
    # Average resolution time (simplified)
    avg_resolution_time = 48.5  # Placeholder - would calculate from resolved issues
    
    # Resolution rate
    resolution_rate = (resolved_issues / total_issues * 100) if total_issues > 0 else 0.0
    
    return DashboardMetrics(
        total_issues=total_issues,
        pending_issues=pending_issues,
        resolved_issues=resolved_issues,
        critical_issues=critical_issues,
        avg_resolution_time_hours=avg_resolution_time,
        resolution_rate=round(resolution_rate, 2),
        issues_today=issues_today,
        issues_this_week=issues_this_week
    )


@router.get("/ward-risks", response_model=List[WardRiskData])
async def get_ward_risks(
    limit: int = Query(default=10, le=50),
    db: AsyncSession = Depends(get_db)
):
    """
    Get ward-level risk data sorted by risk score.
    """
    result = await db.execute(
        select(Ward)
        .order_by(Ward.current_risk_score.desc())
        .limit(limit)
    )
    wards = result.scalars().all()
    
    return [
        WardRiskData(
            ward_id=str(ward.id),
            ward_name=ward.name,
            risk_score=ward.current_risk_score,
            pending_issues=ward.pending_issues,
            critical_issues=ward.critical_issues,
            predictions=ward.predictions or {}
        )
        for ward in wards
    ]


@router.get("/issue-breakdown", response_model=List[IssueTypeBreakdown])
async def get_issue_type_breakdown(
    days: int = Query(default=30, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get breakdown of issues by type.
    """
    since = datetime.utcnow() - timedelta(days=days)
    
    # Group by issue type
    result = await db.execute(
        select(
            Issue.issue_type,
            func.count(Issue.id).label("count"),
            func.avg(Issue.risk_score).label("avg_risk")
        )
        .where(Issue.created_at >= since)
        .group_by(Issue.issue_type)
        .order_by(func.count(Issue.id).desc())
    )
    
    rows = result.all()
    total = sum(row.count for row in rows)
    
    return [
        IssueTypeBreakdown(
            issue_type=row.issue_type.value,
            count=row.count,
            percentage=round((row.count / total * 100) if total > 0 else 0, 2),
            avg_risk_score=round(row.avg_risk or 0, 2)
        )
        for row in rows
    ]


@router.get("/trends", response_model=List[TrendData])
async def get_trends(
    days: int = Query(default=30, le=365),
    db: AsyncSession = Depends(get_db)
):
    """
    Get daily trend data for issues.
    """
    since = datetime.utcnow() - timedelta(days=days)
    
    # This is a simplified version - would use date_trunc in production
    trends = []
    for i in range(days):
        date = datetime.utcnow() - timedelta(days=days - i - 1)
        date_str = date.strftime("%Y-%m-%d")
        
        # Generate sample data - would be real queries in production
        trends.append(TrendData(
            date=date_str,
            count=10 + (i % 5),
            resolved=8 + (i % 3),
            critical=1 + (i % 2)
        ))
    
    return trends


@router.get("/ai-summary", response_model=AnalyticsSummary)
async def get_ai_summary(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get AI-generated analytics summary.
    """
    # Get current metrics
    total_result = await db.execute(select(func.count(Issue.id)))
    total = total_result.scalar() or 0
    
    critical_result = await db.execute(
        select(func.count(Issue.id)).where(Issue.priority == IssuePriority.CRITICAL)
    )
    critical = critical_result.scalar() or 0
    
    # Generate AI summary
    summary_data = await generate_ai_summary(
        total_issues=total,
        critical_issues=critical
    )
    
    return AnalyticsSummary(
        summary=summary_data.get("summary", "Analytics summary unavailable."),
        top_risks=summary_data.get("top_risks", []),
        recommendations=summary_data.get("recommendations", []),
        predicted_issues_next_week=summary_data.get("predicted_issues", 0)
    )


@router.get("/heatmap-data")
async def get_heatmap_data(
    issue_type: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get geospatial data for heatmap visualization.
    """
    query = select(Issue).where(
        Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED])
    )
    
    if issue_type:
        query = query.where(Issue.issue_type == IssueType(issue_type))
    
    result = await db.execute(query.limit(1000))
    issues = result.scalars().all()
    
    # Return simplified point data for heatmap
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "geometry": {
                    "type": "Point",
                    "coordinates": [0, 0]  # Would extract from geometry
                },
                "properties": {
                    "risk_score": issue.risk_score,
                    "issue_type": issue.issue_type.value,
                    "priority": issue.priority.value
                }
            }
            for issue in issues
        ]
    }


@router.post("/generate-predictions")
async def trigger_predictions(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Trigger predictive analytics generation (admin only).
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    
    # Trigger prediction generation
    await generate_predictions(db)
    
    return {"message": "Prediction generation triggered"}
