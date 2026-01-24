"""
CivicLens Predictive Analytics Service

Historical analysis and infrastructure failure prediction.
"""

from typing import Dict, Any, List
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_

from app.models.issue import Issue, IssueType, IssueStatus
from app.models.ward import Ward


async def generate_predictions(db: AsyncSession) -> Dict[str, Any]:
    """
    Generate predictive analytics for all wards.
    
    Analyzes historical patterns, seasonal factors, and infrastructure age
    to predict future issues and recommend preventive maintenance.
    """
    
    # Get all wards
    result = await db.execute(select(Ward))
    wards = result.scalars().all()
    
    predictions_generated = 0
    
    for ward in wards:
        prediction = await _generate_ward_prediction(db, ward)
        
        # Update ward predictions
        ward.predictions = prediction
        ward.last_analytics_update = datetime.utcnow()
        
        # Update risk score based on predictions
        ward.current_risk_score = _calculate_ward_risk(prediction)
        
        predictions_generated += 1
    
    await db.commit()
    
    return {
        "wards_processed": predictions_generated,
        "timestamp": datetime.utcnow().isoformat()
    }


async def _generate_ward_prediction(db: AsyncSession, ward: Ward) -> Dict[str, Any]:
    """Generate prediction for a single ward."""
    
    now = datetime.utcnow()
    thirty_days_ago = now - timedelta(days=30)
    ninety_days_ago = now - timedelta(days=90)
    year_ago = now - timedelta(days=365)
    
    # Get issue statistics
    recent_issues = await _get_ward_issue_stats(db, ward.id, thirty_days_ago)
    quarterly_issues = await _get_ward_issue_stats(db, ward.id, ninety_days_ago)
    yearly_issues = await _get_ward_issue_stats(db, ward.id, year_ago)
    
    # Calculate trend
    if recent_issues["total"] > 0 and quarterly_issues["total"] > 0:
        monthly_avg_quarterly = quarterly_issues["total"] / 3
        trend = (recent_issues["total"] - monthly_avg_quarterly) / monthly_avg_quarterly if monthly_avg_quarterly > 0 else 0
    else:
        trend = 0
    
    # Get seasonal patterns
    current_month = now.month
    seasonal_risk = _calculate_seasonal_risk(current_month, yearly_issues)
    
    # Identify high-risk areas (would use actual geospatial clustering in production)
    high_risk_areas = await _identify_high_risk_areas(db, ward.id)
    
    # Calculate infrastructure degradation score
    degradation_score = _calculate_degradation(recent_issues, quarterly_issues)
    
    # Predict issues for next month
    predicted_issues = int(recent_issues["total"] * (1 + trend * 0.5) * seasonal_risk)
    
    # Determine priority maintenance areas
    priority_maintenance = _determine_priority_maintenance(recent_issues)
    
    return {
        "generated_at": now.isoformat(),
        "monsoon_risk": _get_monsoon_risk(current_month),
        "infrastructure_degradation": degradation_score,
        "predicted_issues_next_month": predicted_issues,
        "trend_direction": "increasing" if trend > 0.1 else "decreasing" if trend < -0.1 else "stable",
        "trend_percentage": round(trend * 100, 2),
        "high_risk_areas": high_risk_areas,
        "priority_maintenance": priority_maintenance,
        "seasonal_factors": {
            "current_season": _get_current_season(current_month),
            "risk_multiplier": seasonal_risk,
            "weather_advisory": _get_weather_advisory(current_month)
        },
        "issue_breakdown_30d": recent_issues,
        "historical_avg_monthly": round(yearly_issues["total"] / 12, 1) if yearly_issues["total"] > 0 else 0
    }


async def _get_ward_issue_stats(
    db: AsyncSession,
    ward_id: str,
    since: datetime
) -> Dict[str, Any]:
    """Get issue statistics for a ward since a given date."""
    
    # Total issues
    total_result = await db.execute(
        select(func.count(Issue.id))
        .where(and_(Issue.ward_id == ward_id, Issue.created_at >= since))
    )
    total = total_result.scalar() or 0
    
    # Critical issues
    critical_result = await db.execute(
        select(func.count(Issue.id))
        .where(and_(
            Issue.ward_id == ward_id,
            Issue.created_at >= since,
            Issue.priority == "critical"
        ))
    )
    critical = critical_result.scalar() or 0
    
    # Resolved issues
    resolved_result = await db.execute(
        select(func.count(Issue.id))
        .where(and_(
            Issue.ward_id == ward_id,
            Issue.created_at >= since,
            Issue.status == IssueStatus.VERIFIED_RESOLVED
        ))
    )
    resolved = resolved_result.scalar() or 0
    
    # Issue type breakdown
    type_result = await db.execute(
        select(Issue.issue_type, func.count(Issue.id))
        .where(and_(Issue.ward_id == ward_id, Issue.created_at >= since))
        .group_by(Issue.issue_type)
    )
    type_breakdown = {row[0].value: row[1] for row in type_result.all()}
    
    return {
        "total": total,
        "critical": critical,
        "resolved": resolved,
        "resolution_rate": round((resolved / total * 100) if total > 0 else 0, 2),
        "type_breakdown": type_breakdown
    }


async def _identify_high_risk_areas(
    db: AsyncSession,
    ward_id: str,
    limit: int = 5
) -> List[Dict[str, Any]]:
    """Identify high-risk areas within a ward based on issue clustering."""
    
    # In production, would use PostGIS ST_ClusterDBSCAN or similar
    # For now, return placeholder data
    
    return [
        {
            "area_name": "Central Junction Area",
            "risk_level": 0.85,
            "primary_issues": ["pothole", "drainage_block"],
            "recent_incidents": 8
        },
        {
            "area_name": "Market Road Section",
            "risk_level": 0.72,
            "primary_issues": ["garbage_overflow", "broken_streetlight"],
            "recent_incidents": 5
        }
    ]


def _calculate_degradation(
    recent: Dict[str, Any],
    quarterly: Dict[str, Any]
) -> float:
    """Calculate infrastructure degradation score."""
    
    # Higher recurring issues = higher degradation
    if quarterly["total"] == 0:
        return 0.1
    
    # Check for recurring issue types
    recurring_types = {
        "pothole": 0.2,
        "road_damage": 0.25,
        "drainage_block": 0.15,
        "water_leakage": 0.2
    }
    
    score = 0.1  # Base score
    
    type_breakdown = quarterly.get("type_breakdown", {})
    for issue_type, weight in recurring_types.items():
        if issue_type in type_breakdown and type_breakdown[issue_type] > 3:
            score += weight
    
    # Resolution rate affects degradation perception
    if quarterly["resolution_rate"] < 50:
        score += 0.2
    elif quarterly["resolution_rate"] < 75:
        score += 0.1
    
    return min(1.0, score)


def _calculate_seasonal_risk(month: int, yearly_stats: Dict) -> float:
    """Calculate seasonal risk multiplier based on historical patterns."""
    
    # Monsoon months have higher risk
    monsoon_months = [6, 7, 8, 9]
    if month in monsoon_months:
        return 1.5
    
    # Pre-monsoon buildup
    if month in [5, 10]:
        return 1.2
    
    return 1.0


def _get_monsoon_risk(month: int) -> float:
    """Get monsoon risk score for current month."""
    
    monsoon_risk = {
        1: 0.1, 2: 0.1, 3: 0.15, 4: 0.2, 5: 0.4,
        6: 0.8, 7: 0.95, 8: 0.9, 9: 0.7, 10: 0.4,
        11: 0.2, 12: 0.1
    }
    return monsoon_risk.get(month, 0.3)


def _get_current_season(month: int) -> str:
    """Get current season name."""
    
    if month in [6, 7, 8, 9]:
        return "monsoon"
    elif month in [11, 12, 1, 2]:
        return "winter"
    elif month in [3, 4, 5]:
        return "summer"
    else:
        return "transitional"


def _get_weather_advisory(month: int) -> str:
    """Get weather-related advisory for maintenance."""
    
    if month in [6, 7, 8, 9]:
        return "Heavy rainfall expected. Prioritize drainage and flood-prone areas."
    elif month in [3, 4, 5]:
        return "High temperatures. Focus on water infrastructure and road heat damage."
    elif month in [11, 12, 1, 2]:
        return "Reduced visibility due to fog. Prioritize streetlight maintenance."
    else:
        return "Normal conditions. Focus on preventive maintenance."


def _determine_priority_maintenance(stats: Dict[str, Any]) -> List[str]:
    """Determine priority maintenance areas based on issue patterns."""
    
    priorities = []
    type_breakdown = stats.get("type_breakdown", {})
    
    # Sort by frequency
    sorted_types = sorted(type_breakdown.items(), key=lambda x: x[1], reverse=True)
    
    # Map issue types to maintenance categories
    maintenance_map = {
        "pothole": "road_repair",
        "road_damage": "road_repair",
        "drainage_block": "drainage",
        "water_leakage": "water_supply",
        "garbage_overflow": "sanitation",
        "broken_streetlight": "electrical",
        "open_manhole": "sewage"
    }
    
    seen_categories = set()
    for issue_type, count in sorted_types[:4]:
        category = maintenance_map.get(issue_type, "general")
        if category not in seen_categories:
            priorities.append(category)
            seen_categories.add(category)
    
    return priorities


def _calculate_ward_risk(predictions: Dict[str, Any]) -> float:
    """Calculate overall ward risk score from predictions."""
    
    score = 20  # Base score
    
    # Monsoon risk contribution
    monsoon_risk = predictions.get("monsoon_risk", 0)
    score += monsoon_risk * 30
    
    # Infrastructure degradation
    degradation = predictions.get("infrastructure_degradation", 0)
    score += degradation * 25
    
    # Trend contribution
    trend_pct = predictions.get("trend_percentage", 0)
    if trend_pct > 20:
        score += 15
    elif trend_pct > 0:
        score += 10
    
    # High risk areas
    high_risk_areas = predictions.get("high_risk_areas", [])
    score += len(high_risk_areas) * 5
    
    return min(100, score)
