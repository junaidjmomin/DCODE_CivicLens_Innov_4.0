"""
CivicLens Analytics Router

Predictive analytics, risk mapping, dashboard data, and enhanced budget analytics.
"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, text
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user
from app.models.issue import Issue, IssueType, IssueStatus, IssuePriority
from app.models.ward import Ward
from app.models.budget import Budget, FundDisbursement, BudgetAnalysis
from app.services.predictive import generate_predictions
from app.services.narrative import generate_ai_summary
from app.services.budget_notifications import budget_notification_service
from app.services.spending_analytics import SpendingAnalyticsService
from app.services.report_generation import ReportGenerationService

router = APIRouter()

# Initialize services
spending_analytics_service = SpendingAnalyticsService()
report_generation_service = ReportGenerationService()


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


# ============ Enhanced Budget Analytics Schemas ============

class EnhancedFundData(BaseModel):
    """Enhanced fund tracking data with AI insights."""
    total_allocated: float
    total_spent: float
    total_reserved: float
    total_available: float
    utilization_percentage: float
    efficiency_score: Optional[float]
    governance_rating: Optional[float]
    spending_by_category: Dict[str, float]
    spending_by_department: Dict[str, float]
    ai_predictions: Optional[Dict[str, Any]]
    budget_health_status: str  # healthy, warning, critical


class DisbursementAnalytics(BaseModel):
    """Disbursement analytics data."""
    total_disbursements: int
    total_amount_disbursed: float
    average_disbursement_amount: float
    disbursements_by_status: Dict[str, int]
    disbursements_by_type: Dict[str, int]
    ai_approval_rate: float
    average_processing_time_hours: float
    top_categories: List[Dict[str, Any]]


class AIGeneratedReport(BaseModel):
    """AI-generated budget report."""
    report_type: str
    generated_at: datetime
    summary: str
    key_insights: List[str]
    recommendations: List[str]
    data_points: Dict[str, Any]
    confidence_score: float


class BudgetStatusData(BaseModel):
    """Real-time budget status data."""
    budget_id: str
    department: str
    category: str
    allocated_amount: float
    spent_amount: float
    available_amount: float
    utilization_percentage: float
    status: str  # healthy, warning, critical, depleted
    recent_activity: List[Dict[str, Any]]
    ai_insights: Optional[Dict[str, Any]]


# ============ Spending Analytics Schemas ============

class SpendingPatternResponse(BaseModel):
    """Spending pattern tracking response."""
    by_issue_type: Dict[str, Dict[str, Any]]
    by_location: Dict[str, Dict[str, Any]]
    by_time_period: Dict[str, Dict[str, Any]]
    by_department: Dict[str, Dict[str, Any]]
    total_spending: float
    total_issues: int
    analysis_period: str
    generated_at: datetime


class TrendAnalysisResponse(BaseModel):
    """Trend analysis response."""
    spending_trend: str
    efficiency_trend: str
    seasonal_patterns: Dict[str, Any]
    growth_rate: float
    efficiency_change: float
    trend_confidence: float
    analysis_period: str
    generated_at: datetime


class EfficiencyMetricsResponse(BaseModel):
    """Efficiency metrics response."""
    cost_per_issue: float
    resolution_efficiency: float
    budget_utilization_efficiency: float
    time_to_resolution_avg: float
    cost_effectiveness_score: float
    department_efficiency_scores: Dict[str, float]
    location_efficiency_scores: Dict[str, float]
    analysis_period: str
    generated_at: datetime


class ComparativeAnalysisResponse(BaseModel):
    """Comparative analysis response."""
    current_period: Dict[str, Any]
    previous_period: Dict[str, Any]
    percentage_changes: Dict[str, float]
    significant_changes: List[Dict[str, Any]]
    improvement_areas: List[str]
    concern_areas: List[str]
    analysis_summary: str
    generated_at: datetime


# ============ Report Generation Schemas ============

class ROIMetricsResponse(BaseModel):
    """ROI metrics response."""
    total_investment: float
    issues_resolved: int
    cost_per_resolution: float
    citizen_satisfaction_score: float
    infrastructure_improvement_score: float
    time_savings_value: float
    economic_impact_value: float
    social_impact_score: float
    overall_roi_percentage: float
    roi_category: str
    calculation_period: str
    generated_at: datetime


class GovernanceReportResponse(BaseModel):
    """Governance report response."""
    governance_score: float
    transparency_score: float
    accountability_score: float
    efficiency_score: float
    compliance_violations: List[Dict[str, Any]]
    spending_anomalies: List[Dict[str, Any]]
    audit_findings: List[Dict[str, Any]]
    recommendations: List[str]
    compliance_percentage: float
    risk_assessment: Dict[str, Any]
    fiscal_year: str
    generated_at: datetime


# ============ Endpoints ============

@router.get("/dashboard", response_model=DashboardMetrics)
async def get_dashboard_metrics(
    current_user: Optional[dict] = Depends(get_optional_user),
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
    
    # Resolved issues (including work completed and verified resolved)
    resolved_result = await db.execute(
        select(func.count(Issue.id)).where(
            Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED])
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
    Calculates risk from actual issue data if not pre-computed.
    """
    # First get all wards
    result = await db.execute(select(Ward).limit(limit))
    wards = result.scalars().all()
    
    ward_data = []
    
    for ward in wards:
        # Calculate actual pending and critical issues from database
        pending_result = await db.execute(
            select(func.count(Issue.id)).where(
                and_(
                    Issue.ward_id == ward.id,
                    Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED])
                )
            )
        )
        pending_count = pending_result.scalar() or 0
        
        critical_result = await db.execute(
            select(func.count(Issue.id)).where(
                and_(
                    Issue.ward_id == ward.id,
                    Issue.priority == IssuePriority.CRITICAL,
                    Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED])
                )
            )
        )
        critical_count = critical_result.scalar() or 0
        
        # Calculate dynamic risk score based on actual issues
        # Weight: critical issues contribute more to risk
        calculated_risk = min(100, (pending_count * 5) + (critical_count * 20))
        
        # Use stored risk score if available and higher, otherwise use calculated
        risk_score = max(ward.current_risk_score or 0, calculated_risk)
        
        ward_data.append(WardRiskData(
            ward_id=str(ward.id),
            ward_name=ward.name,
            risk_score=risk_score,
            pending_issues=pending_count,
            critical_issues=critical_count,
            predictions=ward.predictions or {}
        ))
    
    # Sort by risk score descending
    ward_data.sort(key=lambda x: x.risk_score, reverse=True)
    
    return ward_data[:limit]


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
            issue_type=row.issue_type.value if hasattr(row.issue_type, 'value') else str(row.issue_type),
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
    Get daily trend data for issues from real database.
    """
    since = datetime.utcnow() - timedelta(days=days)
    
    # Fetch all issues in the date range
    result = await db.execute(
        select(Issue).where(Issue.created_at >= since)
    )
    issues = result.scalars().all()
    
    # Group issues by date
    daily_data = {}
    for i in range(days):
        date = datetime.utcnow() - timedelta(days=days - i - 1)
        date_str = date.strftime("%Y-%m-%d")
        daily_data[date_str] = {"count": 0, "resolved": 0, "critical": 0}
    
    for issue in issues:
        date_str = issue.created_at.strftime("%Y-%m-%d")
        if date_str in daily_data:
            daily_data[date_str]["count"] += 1
            if issue.status in [IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED]:
                daily_data[date_str]["resolved"] += 1
            if issue.priority == IssuePriority.CRITICAL:
                daily_data[date_str]["critical"] += 1
    
    # Convert to list of TrendData
    trends = [
        TrendData(
            date=date_str,
            count=data["count"],
            resolved=data["resolved"],
            critical=data["critical"]
        )
        for date_str, data in sorted(daily_data.items())
    ]
    
    return trends


@router.get("/ai-summary", response_model=AnalyticsSummary)
async def get_ai_summary(
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get AI-generated analytics summary based on actual issues.
    Uses Llama via Groq for intelligent analysis.
    """
    # Get current metrics
    total_result = await db.execute(select(func.count(Issue.id)))
    total = total_result.scalar() or 0
    
    critical_result = await db.execute(
        select(func.count(Issue.id)).where(
            and_(
                Issue.priority == IssuePriority.CRITICAL,
                Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED])
            )
        )
    )
    critical = critical_result.scalar() or 0
    
    # Get resolved count
    resolved_result = await db.execute(
        select(func.count(Issue.id)).where(
            Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED])
        )
    )
    resolved = resolved_result.scalar() or 0
    
    # Get issue type breakdown
    type_result = await db.execute(
        select(
            Issue.issue_type,
            func.count(Issue.id).label("count")
        )
        .where(Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED]))
        .group_by(Issue.issue_type)
        .order_by(func.count(Issue.id).desc())
    )
    top_issue_types = [
        {"type": row.issue_type.value if hasattr(row.issue_type, 'value') else str(row.issue_type), "count": row.count}
        for row in type_result.all()
    ]
    
    # Get recent issues with descriptions for AI analysis
    recent_result = await db.execute(
        select(Issue)
        .where(Issue.status.notin_([IssueStatus.VERIFIED_RESOLVED, IssueStatus.REJECTED]))
        .order_by(Issue.created_at.desc())
        .limit(20)
    )
    recent_issues = recent_result.scalars().all()
    
    # Prepare issue details for AI
    issue_details = []
    for issue in recent_issues:
        details = {
            "type": issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type),
            "title": issue.title,
            "description": issue.description[:200] if issue.description else "",
            "priority": issue.priority.value if hasattr(issue.priority, 'value') else str(issue.priority),
            "status": issue.status.value if hasattr(issue.status, 'value') else str(issue.status),
            "address": issue.address or "",
            "risk_score": issue.risk_score or 0
        }
        issue_details.append(details)
    
    # Get ward data for highest risk ward
    ward_result = await db.execute(
        select(Ward)
        .order_by(Ward.current_risk_score.desc())
        .limit(1)
    )
    top_ward = ward_result.scalars().first()
    ward_data = None
    if top_ward:
        ward_data = {
            "name": top_ward.name,
            "risk_score": top_ward.current_risk_score,
            "pending_issues": top_ward.pending_issues
        }
    
    # Generate AI summary with detailed context
    summary_data = await generate_ai_summary(
        total_issues=total,
        critical_issues=critical,
        resolved_issues=resolved,
        top_issue_types=top_issue_types,
        ward_data=ward_data,
        issue_details=issue_details  # Pass detailed issues for AI analysis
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
                    "issue_type": issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type),
                    "priority": issue.priority.value if hasattr(issue.priority, 'value') else str(issue.priority)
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


@router.get("/resolved-issues", response_model=List[dict])
async def get_resolved_issues(
    page: int = 1,
    per_page: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """
    Get resolved issues for admin dashboard.
    """
    # Query resolved issues with resolution details
    query = select(Issue).where(
        Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED])
    ).order_by(Issue.resolved_at.desc())
    
    # Apply pagination
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    issues = result.scalars().all()
    
    resolved_issues_data = []
    for issue in issues:
        # Extract resolution verification data
        resolution_verification = {}
        if issue.ai_analysis and "resolution_verification" in issue.ai_analysis:
            verification = issue.ai_analysis["resolution_verification"]
            resolution_verification = {
                "quality_score": verification.get("quality_score", 0),
                "resolution_confidence": verification.get("resolution_confidence", 0.0),
                "technical_assessment": verification.get("technical_assessment", ""),
                "detailed_differences": verification.get("detailed_differences", {}),
                "resolution_quality": verification.get("resolution_quality", {})
            }
        
        # Extract closure information
        closure_info = {}
        if issue.ai_analysis and "ticket_closure" in issue.ai_analysis:
            closure = issue.ai_analysis["ticket_closure"]
            closure_info = {
                "closed_by": closure.get("closed_by", "Unknown"),
                "closed_at": closure.get("closed_at"),
                "closure_notes": closure.get("closure_notes")
            }
        
        resolved_issues_data.append({
            "id": str(issue.id),
            "tracking_id": issue.tracking_id,
            "title": issue.title,
            "issue_type": issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type),
            "status": issue.status.value if hasattr(issue.status, 'value') else str(issue.status),
            "priority": issue.priority.value if hasattr(issue.priority, 'value') else str(issue.priority),
            "location": {
                "latitude": issue.latitude,
                "longitude": issue.longitude,
                "address": issue.address
            },
            "reporter_id": str(issue.reporter_id),
            "assignee_id": str(issue.assignee_id) if issue.assignee_id else None,
            "created_at": issue.created_at.isoformat(),
            "resolved_at": issue.resolved_at.isoformat() if issue.resolved_at else None,
            "resolution_notes": issue.resolution_notes,
            "resolution_verified": issue.resolution_verified,
            "before_images": issue.image_urls or [],
            "after_images": issue.resolution_image_urls or [],
            "resolution_verification": resolution_verification,
            "closure_info": closure_info,
            "risk_score": issue.risk_score,
            "estimated_cost": issue.estimated_cost,
            "allocated_amount": issue.allocated_amount
        })
    
    return resolved_issues_data


@router.get("/resolution-analytics")
async def get_resolution_analytics(db: AsyncSession = Depends(get_db)):
    """
    Get detailed resolution analytics for admin dashboard.
    """
    # Get total resolved issues count
    total_resolved_result = await db.execute(
        select(func.count(Issue.id)).where(
            Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED])
        )
    )
    total_resolved = total_resolved_result.scalar() or 0
    
    # Resolution time analysis
    resolution_times = await db.execute(
        select(
            func.avg(
                func.julianday(Issue.resolved_at) - func.julianday(Issue.created_at)
            ).label("avg_days")
        ).where(
            and_(
                Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED]),
                Issue.resolved_at.isnot(None)
            )
        )
    )
    avg_resolution_days = resolution_times.scalar() or 0
    
    # Issue type resolution rates
    type_stats = await db.execute(
        select(
            Issue.issue_type,
            func.count(Issue.id).label("total"),
            func.sum(
                func.case(
                    (Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED]), 1),
                    else_=0
                )
            ).label("resolved")
        ).group_by(Issue.issue_type)
    )
    
    type_resolution_rates = []
    for row in type_stats:
        total = row.total
        resolved = row.resolved or 0
        rate = (resolved / total * 100) if total > 0 else 0
        type_resolution_rates.append({
            "issue_type": row.issue_type.value if hasattr(row.issue_type, 'value') else str(row.issue_type),
            "total_issues": total,
            "resolved_issues": resolved,
            "resolution_rate": round(rate, 2)
        })
    
    return {
        "total_resolved": total_resolved,
        "average_resolution_days": round(avg_resolution_days, 1),
        "resolution_by_type": type_resolution_rates,
        "summary": {
            "total_resolved_issues": total_resolved,
            "avg_resolution_time_days": round(avg_resolution_days, 1),
            "resolution_efficiency": "Good" if avg_resolution_days <= 7 else "Needs Improvement"
        }
    }


# ============ Enhanced Budget Analytics Endpoints ============

@router.get("/enhanced-fund-tracking", response_model=EnhancedFundData)
async def get_enhanced_fund_tracking(
    department: Optional[str] = Query(None, description="Filter by department"),
    fiscal_year: Optional[str] = Query(None, description="Filter by fiscal year"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get enhanced fund tracking data with AI insights.
    Requirements: 3.1, 3.2, 7.4
    """
    # Build query for budgets
    query = select(Budget)
    
    if department:
        query = query.where(Budget.department == department)
    if fiscal_year:
        query = query.where(Budget.fiscal_year == fiscal_year)
    else:
        # Default to current fiscal year
        current_year = datetime.now().year
        query = query.where(Budget.fiscal_year == str(current_year))
    
    result = await db.execute(query)
    budgets = result.scalars().all()
    
    if not budgets:
        return EnhancedFundData(
            total_allocated=0.0,
            total_spent=0.0,
            total_reserved=0.0,
            total_available=0.0,
            utilization_percentage=0.0,
            efficiency_score=None,
            governance_rating=None,
            spending_by_category={},
            spending_by_department={},
            ai_predictions=None,
            budget_health_status="healthy"
        )
    
    # Calculate aggregated metrics
    total_allocated = sum(b.allocated_amount for b in budgets)
    total_spent = sum(b.spent_amount for b in budgets)
    total_reserved = sum(b.reserved_amount for b in budgets)
    total_available = sum(b.available_amount for b in budgets)
    
    utilization_percentage = (total_spent / total_allocated * 100) if total_allocated > 0 else 0
    
    # Calculate average AI scores
    efficiency_scores = [b.efficiency_score for b in budgets if b.efficiency_score is not None]
    governance_ratings = [b.governance_rating for b in budgets if b.governance_rating is not None]
    
    avg_efficiency = sum(efficiency_scores) / len(efficiency_scores) if efficiency_scores else None
    avg_governance = sum(governance_ratings) / len(governance_ratings) if governance_ratings else None
    
    # Group spending by category and department
    spending_by_category = {}
    spending_by_department = {}
    
    for budget in budgets:
        spending_by_category[budget.category] = spending_by_category.get(budget.category, 0) + budget.spent_amount
        spending_by_department[budget.department] = spending_by_department.get(budget.department, 0) + budget.spent_amount
    
    # Aggregate AI predictions
    ai_predictions = {}
    for budget in budgets:
        if budget.ai_spending_prediction:
            for key, value in budget.ai_spending_prediction.items():
                if key not in ai_predictions:
                    ai_predictions[key] = []
                ai_predictions[key].append(value)
    
    # Determine budget health status
    if utilization_percentage >= 90:
        health_status = "critical"
    elif utilization_percentage >= 75:
        health_status = "warning"
    else:
        health_status = "healthy"
    
    return EnhancedFundData(
        total_allocated=total_allocated,
        total_spent=total_spent,
        total_reserved=total_reserved,
        total_available=total_available,
        utilization_percentage=round(utilization_percentage, 2),
        efficiency_score=round(avg_efficiency, 2) if avg_efficiency else None,
        governance_rating=round(avg_governance, 2) if avg_governance else None,
        spending_by_category=spending_by_category,
        spending_by_department=spending_by_department,
        ai_predictions=ai_predictions if ai_predictions else None,
        budget_health_status=health_status
    )


@router.get("/disbursement-analytics", response_model=DisbursementAnalytics)
async def get_disbursement_analytics(
    time_period: str = Query("30d", description="Time period: 7d, 30d, 90d, 1y"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get disbursement analytics with AI insights.
    Requirements: 3.1, 3.2
    """
    # Parse time period
    days_map = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
    days = days_map.get(time_period, 30)
    since = datetime.utcnow() - timedelta(days=days)
    
    # Build query for disbursements
    query = select(FundDisbursement).where(FundDisbursement.created_at >= since)
    
    if department:
        # Join with Budget to filter by department
        query = query.join(Budget).where(Budget.department == department)
    
    result = await db.execute(query)
    disbursements = result.scalars().all()
    
    if not disbursements:
        return DisbursementAnalytics(
            total_disbursements=0,
            total_amount_disbursed=0.0,
            average_disbursement_amount=0.0,
            disbursements_by_status={},
            disbursements_by_type={},
            ai_approval_rate=0.0,
            average_processing_time_hours=0.0,
            top_categories=[]
        )
    
    # Calculate metrics
    total_disbursements = len(disbursements)
    total_amount = sum(d.amount for d in disbursements)
    avg_amount = total_amount / total_disbursements if total_disbursements > 0 else 0
    
    # Group by status and type
    status_counts = {}
    type_counts = {}
    
    for disbursement in disbursements:
        status_counts[disbursement.status] = status_counts.get(disbursement.status, 0) + 1
        type_counts[disbursement.disbursement_type] = type_counts.get(disbursement.disbursement_type, 0) + 1
    
    # Calculate AI approval rate (disbursements with AI scores)
    ai_scored_disbursements = [d for d in disbursements if d.ai_approval_score is not None]
    ai_approval_rate = len(ai_scored_disbursements) / total_disbursements * 100 if total_disbursements > 0 else 0
    
    # Calculate average processing time
    completed_disbursements = [d for d in disbursements if d.disbursed_at and d.created_at]
    if completed_disbursements:
        processing_times = [(d.disbursed_at - d.created_at).total_seconds() / 3600 for d in completed_disbursements]
        avg_processing_time = sum(processing_times) / len(processing_times)
    else:
        avg_processing_time = 0.0
    
    # Get top categories (would need to join with issues and categorize)
    top_categories = [
        {"category": "Infrastructure", "count": len([d for d in disbursements if d.disbursement_type == "automatic"]), "amount": sum(d.amount for d in disbursements if d.disbursement_type == "automatic")},
        {"category": "Emergency", "count": len([d for d in disbursements if d.disbursement_type == "emergency"]), "amount": sum(d.amount for d in disbursements if d.disbursement_type == "emergency")},
        {"category": "Manual", "count": len([d for d in disbursements if d.disbursement_type == "manual"]), "amount": sum(d.amount for d in disbursements if d.disbursement_type == "manual")}
    ]
    
    return DisbursementAnalytics(
        total_disbursements=total_disbursements,
        total_amount_disbursed=round(total_amount, 2),
        average_disbursement_amount=round(avg_amount, 2),
        disbursements_by_status=status_counts,
        disbursements_by_type=type_counts,
        ai_approval_rate=round(ai_approval_rate, 2),
        average_processing_time_hours=round(avg_processing_time, 2),
        top_categories=top_categories
    )


@router.get("/ai-powered-reports", response_model=AIGeneratedReport)
async def get_ai_powered_reports(
    report_type: str = Query(..., description="Report type: spending_analysis, efficiency_report, governance_audit"),
    filters: Optional[str] = Query(None, description="JSON string of filters"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate AI-powered budget reports.
    Requirements: 3.1, 3.2
    """
    # Parse filters if provided
    import json
    filter_dict = {}
    if filters:
        try:
            filter_dict = json.loads(filters)
        except json.JSONDecodeError:
            raise HTTPException(status_code=400, detail="Invalid filters JSON")
    
    # Get budget analysis data
    query = select(BudgetAnalysis).where(BudgetAnalysis.analysis_type == report_type)
    
    if filter_dict.get("department"):
        query = query.where(BudgetAnalysis.department == filter_dict["department"])
    if filter_dict.get("fiscal_year"):
        query = query.where(BudgetAnalysis.fiscal_year == filter_dict["fiscal_year"])
    
    # Get most recent analysis
    query = query.order_by(desc(BudgetAnalysis.created_at)).limit(1)
    
    result = await db.execute(query)
    analysis = result.scalars().first()
    
    if not analysis:
        # Generate a basic report if no AI analysis exists
        return AIGeneratedReport(
            report_type=report_type,
            generated_at=datetime.utcnow(),
            summary=f"No {report_type.replace('_', ' ')} data available for the specified criteria.",
            key_insights=["Insufficient data for analysis"],
            recommendations=["Ensure budget data is properly recorded", "Run AI analysis to generate insights"],
            data_points={},
            confidence_score=0.0
        )
    
    # Extract insights from analysis
    key_insights = []
    recommendations = analysis.recommendations or []
    
    if analysis.spending_efficiency:
        key_insights.append(f"Spending efficiency score: {analysis.spending_efficiency:.1f}/100")
    if analysis.budget_utilization:
        key_insights.append(f"Budget utilization: {analysis.budget_utilization:.1f}%")
    if analysis.governance_score:
        key_insights.append(f"Governance compliance: {analysis.governance_score:.1f}/100")
    
    # Compile data points
    data_points = {
        "spending_efficiency": analysis.spending_efficiency,
        "budget_utilization": analysis.budget_utilization,
        "cost_per_issue": analysis.cost_per_issue,
        "governance_score": analysis.governance_score,
        "citizen_impact_score": analysis.citizen_impact_score
    }
    
    # Generate summary based on report type
    if report_type == "spending_analysis":
        summary = f"Spending analysis shows {analysis.budget_utilization:.1f}% budget utilization with efficiency score of {analysis.spending_efficiency:.1f}/100."
    elif report_type == "efficiency_report":
        summary = f"Efficiency analysis indicates {analysis.spending_efficiency:.1f}/100 performance with cost per issue at ₹{analysis.cost_per_issue:.2f}."
    elif report_type == "governance_audit":
        summary = f"Governance audit reveals {analysis.governance_score:.1f}/100 compliance score with citizen impact rating of {analysis.citizen_impact_score:.1f}/100."
    else:
        summary = "Comprehensive budget analysis completed with AI insights."
    
    return AIGeneratedReport(
        report_type=report_type,
        generated_at=analysis.created_at,
        summary=summary,
        key_insights=key_insights,
        recommendations=recommendations,
        data_points=data_points,
        confidence_score=analysis.confidence_score or 0.0
    )


@router.get("/budget-status", response_model=List[BudgetStatusData])
async def get_real_time_budget_status(
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get real-time budget status for all budgets.
    Requirements: 3.3, 3.5
    """
    # Build query for budgets
    query = select(Budget)
    
    if department:
        query = query.where(Budget.department == department)
    
    # Order by most recently updated
    query = query.order_by(desc(Budget.updated_at))
    
    result = await db.execute(query)
    budgets = result.scalars().all()
    
    budget_status_list = []
    
    for budget in budgets:
        utilization_percentage = (budget.spent_amount / budget.allocated_amount * 100) if budget.allocated_amount > 0 else 0
        
        # Determine status based on utilization and availability
        if budget.available_amount <= 0:
            status = "depleted"
        elif utilization_percentage >= 90:
            status = "critical"
        elif utilization_percentage >= 75:
            status = "warning"
        else:
            status = "healthy"
        
        # Get recent disbursement activity for this budget
        recent_disbursements_query = select(FundDisbursement).where(
            and_(
                FundDisbursement.budget_id == budget.id,
                FundDisbursement.created_at >= datetime.utcnow() - timedelta(days=7)
            )
        ).order_by(desc(FundDisbursement.created_at)).limit(5)
        
        recent_result = await db.execute(recent_disbursements_query)
        recent_disbursements = recent_result.scalars().all()
        
        recent_activity = []
        for disbursement in recent_disbursements:
            recent_activity.append({
                "type": "disbursement",
                "amount": disbursement.amount,
                "status": disbursement.status,
                "created_at": disbursement.created_at.isoformat(),
                "disbursement_type": disbursement.disbursement_type
            })
        
        # Compile AI insights
        ai_insights = {}
        if budget.efficiency_score:
            ai_insights["efficiency_score"] = budget.efficiency_score
        if budget.governance_rating:
            ai_insights["governance_rating"] = budget.governance_rating
        if budget.ai_spending_prediction:
            ai_insights["spending_prediction"] = budget.ai_spending_prediction
        
        budget_status_list.append(BudgetStatusData(
            budget_id=budget.id,
            department=budget.department,
            category=budget.category,
            allocated_amount=budget.allocated_amount,
            spent_amount=budget.spent_amount,
            available_amount=budget.available_amount,
            utilization_percentage=round(utilization_percentage, 2),
            status=status,
            recent_activity=recent_activity,
            ai_insights=ai_insights if ai_insights else None
        ))
    
    return budget_status_list


@router.get("/budget-alerts")
async def get_budget_alerts(
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get current budget alerts for threshold warnings.
    Requirements: 3.5
    """
    alerts = await budget_notification_service.get_all_budget_alerts(db)
    return {"alerts": alerts, "count": len(alerts)}


@router.get("/budget-health/{budget_id}")
async def get_budget_health(
    budget_id: str,
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get real-time budget health status for a specific budget.
    Requirements: 3.5
    """
    health_status = await budget_notification_service.get_budget_health_status(db, budget_id)
    return health_status


@router.post("/trigger-budget-check/{budget_id}")
async def trigger_budget_threshold_check(
    budget_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Manually trigger budget threshold check (admin only).
    Requirements: 3.3, 3.5
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Admin access required"
        )
    
    await budget_notification_service.check_budget_thresholds(db, budget_id)
    return {"message": "Budget threshold check triggered", "budget_id": budget_id}


# ============ Spending Analytics Endpoints ============

@router.get("/spending-patterns", response_model=SpendingPatternResponse)
async def get_spending_patterns(
    time_period: str = Query("30d", description="Time period: 7d, 30d, 90d, 1y"),
    department: Optional[str] = Query(None, description="Filter by department"),
    fiscal_year: Optional[str] = Query(None, description="Filter by fiscal year"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive spending pattern tracking by issue type, location, and time period.
    Requirements: 4.1
    """
    try:
        patterns = await spending_analytics_service.track_spending_patterns(
            db, time_period, department, fiscal_year
        )
        
        return SpendingPatternResponse(
            by_issue_type=patterns.by_issue_type,
            by_location=patterns.by_location,
            by_time_period=patterns.by_time_period,
            by_department=patterns.by_department,
            total_spending=patterns.total_spending,
            total_issues=patterns.total_issues,
            analysis_period=patterns.analysis_period,
            generated_at=patterns.generated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate spending patterns: {str(e)}"
        )


@router.get("/spending-trends", response_model=TrendAnalysisResponse)
async def get_spending_trends(
    time_period: str = Query("90d", description="Time period for trend analysis: 30d, 90d, 1y"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get spending trend analysis with efficiency metrics.
    Requirements: 4.2
    """
    try:
        trends = await spending_analytics_service.analyze_spending_trends(
            db, time_period, department
        )
        
        return TrendAnalysisResponse(
            spending_trend=trends.spending_trend,
            efficiency_trend=trends.efficiency_trend,
            seasonal_patterns=trends.seasonal_patterns,
            growth_rate=trends.growth_rate,
            efficiency_change=trends.efficiency_change,
            trend_confidence=trends.trend_confidence,
            analysis_period=trends.analysis_period,
            generated_at=trends.generated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate spending trends: {str(e)}"
        )


@router.get("/efficiency-metrics", response_model=EfficiencyMetricsResponse)
async def get_efficiency_metrics(
    time_period: str = Query("30d", description="Time period: 7d, 30d, 90d, 1y"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive efficiency metrics calculation.
    Requirements: 4.2
    """
    try:
        metrics = await spending_analytics_service.calculate_efficiency_metrics(
            db, time_period, department
        )
        
        return EfficiencyMetricsResponse(
            cost_per_issue=metrics.cost_per_issue,
            resolution_efficiency=metrics.resolution_efficiency,
            budget_utilization_efficiency=metrics.budget_utilization_efficiency,
            time_to_resolution_avg=metrics.time_to_resolution_avg,
            cost_effectiveness_score=metrics.cost_effectiveness_score,
            department_efficiency_scores=metrics.department_efficiency_scores,
            location_efficiency_scores=metrics.location_efficiency_scores,
            analysis_period=metrics.analysis_period,
            generated_at=metrics.generated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate efficiency metrics: {str(e)}"
        )


@router.get("/comparative-analysis", response_model=ComparativeAnalysisResponse)
async def get_comparative_analysis(
    current_period: str = Query("30d", description="Current time period: 7d, 30d, 90d, 1y"),
    comparison_period: str = Query("30d", description="Previous time period for comparison"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comparative analysis between time periods.
    Requirements: 4.3
    """
    try:
        analysis = await spending_analytics_service.generate_comparative_analysis(
            db, current_period, comparison_period, department
        )
        
        return ComparativeAnalysisResponse(
            current_period=analysis.current_period,
            previous_period=analysis.previous_period,
            percentage_changes=analysis.percentage_changes,
            significant_changes=analysis.significant_changes,
            improvement_areas=analysis.improvement_areas,
            concern_areas=analysis.concern_areas,
            analysis_summary=analysis.analysis_summary,
            generated_at=analysis.generated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate comparative analysis: {str(e)}"
        )


# ============ Report Generation Endpoints ============

@router.get("/generate-report")
async def generate_report(
    report_type: str = Query(..., description="Report type: spending_analysis, roi_metrics, governance_audit"),
    format_type: str = Query("json", description="Format: pdf, csv, json"),
    time_period: Optional[str] = Query("30d", description="Time period for analysis"),
    department: Optional[str] = Query(None, description="Filter by department"),
    fiscal_year: Optional[str] = Query(None, description="Fiscal year for governance reports"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate comprehensive reports in multiple formats.
    Requirements: 4.4
    """
    try:
        # Prepare filters
        filters = {
            "time_period": time_period,
            "department": department,
            "fiscal_year": fiscal_year
        }
        
        # Generate report
        report_data = await report_generation_service.generate_report(
            db, report_type, format_type, filters
        )
        
        # Return appropriate response based on format
        if format_type.lower() == "pdf":
            from fastapi.responses import Response
            return Response(
                content=report_data,
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename={report_type}_report.pdf"}
            )
        elif format_type.lower() == "csv":
            from fastapi.responses import Response
            return Response(
                content=report_data,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename={report_type}_report.csv"}
            )
        else:  # JSON
            return report_data
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate {report_type} report: {str(e)}"
        )


@router.get("/roi-metrics", response_model=ROIMetricsResponse)
async def get_roi_metrics(
    time_period: str = Query("1y", description="Time period: 30d, 90d, 1y"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Calculate comprehensive ROI metrics for civic issues.
    Requirements: 4.5
    """
    try:
        roi_metrics = await report_generation_service.calculate_roi_metrics(
            db, time_period, department
        )
        
        return ROIMetricsResponse(
            total_investment=roi_metrics.total_investment,
            issues_resolved=roi_metrics.issues_resolved,
            cost_per_resolution=roi_metrics.cost_per_resolution,
            citizen_satisfaction_score=roi_metrics.citizen_satisfaction_score,
            infrastructure_improvement_score=roi_metrics.infrastructure_improvement_score,
            time_savings_value=roi_metrics.time_savings_value,
            economic_impact_value=roi_metrics.economic_impact_value,
            social_impact_score=roi_metrics.social_impact_score,
            overall_roi_percentage=roi_metrics.overall_roi_percentage,
            roi_category=roi_metrics.roi_category,
            calculation_period=roi_metrics.calculation_period,
            generated_at=roi_metrics.generated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to calculate ROI metrics: {str(e)}"
        )


@router.get("/governance-report", response_model=GovernanceReportResponse)
async def get_governance_report(
    fiscal_year: str = Query(..., description="Fiscal year for governance analysis"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Generate governance report with compliance scores.
    Requirements: 6.4
    """
    try:
        governance_report = await report_generation_service.generate_governance_report(
            db, fiscal_year, department
        )
        
        return GovernanceReportResponse(
            governance_score=governance_report.governance_score,
            transparency_score=governance_report.transparency_score,
            accountability_score=governance_report.accountability_score,
            efficiency_score=governance_report.efficiency_score,
            compliance_violations=governance_report.compliance_violations,
            spending_anomalies=governance_report.spending_anomalies,
            audit_findings=governance_report.audit_findings,
            recommendations=governance_report.recommendations,
            compliance_percentage=governance_report.compliance_percentage,
            risk_assessment=governance_report.risk_assessment,
            fiscal_year=governance_report.fiscal_year,
            generated_at=governance_report.generated_at
        )
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate governance report: {str(e)}"
        )


@router.post("/export-report")
async def export_report(
    report_type: str,
    format_type: str,
    filters: Optional[Dict[str, Any]] = None,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Export report with custom filters and format.
    Requirements: 4.4
    """
    try:
        # Generate report with custom filters
        report_data = await report_generation_service.generate_report(
            db, report_type, format_type, filters
        )
        
        # Generate filename with timestamp
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = f"{report_type}_report_{timestamp}"
        
        # Return appropriate response
        if format_type.lower() == "pdf":
            from fastapi.responses import Response
            return Response(
                content=report_data,
                media_type="application/pdf",
                headers={"Content-Disposition": f"attachment; filename={filename}.pdf"}
            )
        elif format_type.lower() == "csv":
            from fastapi.responses import Response
            return Response(
                content=report_data,
                media_type="text/csv",
                headers={"Content-Disposition": f"attachment; filename={filename}.csv"}
            )
        else:  # JSON
            return {
                "report_data": report_data,
                "filename": f"{filename}.json",
                "export_timestamp": datetime.utcnow().isoformat()
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to export {report_type} report: {str(e)}"
        )


# ============ Public Fund Data Endpoints ============

@router.get("/fund-requests")
async def get_fund_requests(
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(50, le=100),
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of fund requests for public dashboard display.
    This is a public endpoint that doesn't require authentication.
    """
    from app.models.fund import Fund
    
    query = select(Fund, Issue.tracking_id).join(Issue, Fund.issue_id == Issue.id)
    
    if status:
        query = query.where(Fund.status == status)
    
    query = query.order_by(Fund.created_at.desc()).limit(limit)
    
    result = await db.execute(query)
    rows = result.all()
    
    funds = []
    for fund_obj, tracking_id in rows:
        funds.append({
            "id": fund_obj.id,
            "fund_reference": fund_obj.fund_reference,
            "issue_id": fund_obj.issue_id,
            "issue_tracking_id": tracking_id,
            "estimated_amount": fund_obj.estimated_amount,
            "approved_amount": fund_obj.approved_amount,
            "released_amount": fund_obj.released_amount,
            "status": fund_obj.status,
            "contractor_name": fund_obj.contractor_name,
            "escrow_tx_hash": fund_obj.escrow_tx_hash,
            "release_tx_hash": fund_obj.release_tx_hash,
            "created_at": fund_obj.created_at.isoformat() if fund_obj.created_at else None,
            "released_at": fund_obj.released_at.isoformat() if fund_obj.released_at else None
        })
    
    return funds


@router.get("/fund-stats-public")
async def get_fund_stats_public(
    current_user: Optional[dict] = Depends(get_optional_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get overall fund management statistics - public endpoint.
    """
    from app.models.fund import Fund
    
    # Total allocated
    total_result = await db.execute(select(func.sum(Fund.approved_amount)))
    total_allocated = total_result.scalar() or 0.0
    
    # Total released
    released_result = await db.execute(select(func.sum(Fund.released_amount)))
    total_released = released_result.scalar() or 0.0
    
    # Count in escrow
    escrow_result = await db.execute(select(func.count(Fund.id)).where(Fund.status == "escrowed"))
    in_escrow_count = escrow_result.scalar() or 0
    
    # Total fund count
    total_funds_result = await db.execute(select(func.count(Fund.id)))
    total_funds = total_funds_result.scalar() or 0
    
    # Count by status
    status_counts_result = await db.execute(
        select(Fund.status, func.count(Fund.id)).group_by(Fund.status)
    )
    status_counts = {row[0]: row[1] for row in status_counts_result.all()}
    
    return {
        "total_allocated": total_allocated,
        "total_released": total_released,
        "in_escrow_count": in_escrow_count,
        "total_funds": total_funds,
        "verification_rate": 100.0,
        "status_breakdown": status_counts
    }

