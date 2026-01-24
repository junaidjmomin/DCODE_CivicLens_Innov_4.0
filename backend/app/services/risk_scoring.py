"""
CivicLens Risk Scoring Service

Multi-factor risk prioritization algorithm for civic issues.
"""

from typing import Dict, Any, Tuple, Optional
from datetime import datetime
from app.models.issue import IssueType


# Risk weights as per implementation plan
WEIGHTS = {
    "severity": 0.30,
    "location": 0.25,
    "historical": 0.20,
    "seasonal": 0.15,
    "density": 0.10
}

# Base severity scores by issue type
ISSUE_TYPE_SEVERITY = {
    IssueType.OPEN_MANHOLE: 95,      # Extremely dangerous
    IssueType.POTHOLE: 70,            # High traffic hazard
    IssueType.ROAD_DAMAGE: 65,        # Vehicle damage risk
    IssueType.WATER_LEAKAGE: 60,      # Infrastructure damage
    IssueType.DRAINAGE_BLOCK: 55,     # Flooding risk
    IssueType.BROKEN_STREETLIGHT: 45, # Night safety
    IssueType.GARBAGE_OVERFLOW: 40,   # Health hazard
    IssueType.ILLEGAL_CONSTRUCTION: 35,
    IssueType.ENCROACHMENT: 30,
    IssueType.OTHER: 25
}

# AI severity multipliers
AI_SEVERITY_MULTIPLIERS = {
    "critical": 1.5,
    "high": 1.2,
    "medium": 1.0,
    "low": 0.7
}

# Hazard factor scores
HAZARD_SCORES = {
    "traffic_density": 15,
    "pedestrian_risk": 12,
    "vehicle_risk": 10,
    "flooding_risk": 12,
    "structural_risk": 14,
    "health_hazard": 10,
    "night_visibility": 8
}

# Contextual risk scores
CONTEXT_SCORES = {
    "near_school": 20,
    "hospital_area": 18,
    "bus_route": 15,
    "main_road": 12,
    "residential": 10,
    "commercial": 8,
    "industrial": 5
}


async def calculate_risk_score(
    ai_analysis: Dict[str, Any],
    location: Tuple[float, float],
    issue_type: IssueType,
    ward_data: Optional[Dict] = None,
    historical_data: Optional[Dict] = None
) -> Dict[str, float]:
    """
    Calculate composite risk score for a civic issue.
    
    Formula:
    risk_score = (severity × 0.30) + (location_risk × 0.25) + 
                 (historical × 0.20) + (seasonal × 0.15) + 
                 (density × 0.10)
    
    Args:
        ai_analysis: AI vision analysis results
        location: (latitude, longitude) tuple
        issue_type: Type of civic issue
        ward_data: Optional ward-level data
        historical_data: Optional historical issue data
    
    Returns:
        Dictionary with individual and total risk scores
    """
    
    # 1. Calculate Severity Score (30%)
    severity_score = _calculate_severity_score(ai_analysis, issue_type)
    
    # 2. Calculate Location Risk Score (25%)
    location_score = _calculate_location_score(ai_analysis, location)
    
    # 3. Calculate Historical Score (20%)
    historical_score = _calculate_historical_score(historical_data, location)
    
    # 4. Calculate Seasonal Score (15%)
    seasonal_score = _calculate_seasonal_score(issue_type)
    
    # 5. Calculate Population Density Score (10%)
    density_score = _calculate_density_score(ward_data)
    
    # Composite score
    total_score = (
        (severity_score * WEIGHTS["severity"]) +
        (location_score * WEIGHTS["location"]) +
        (historical_score * WEIGHTS["historical"]) +
        (seasonal_score * WEIGHTS["seasonal"]) +
        (density_score * WEIGHTS["density"])
    )
    
    # Normalize to 0-100 range
    total_score = min(100, max(0, total_score))
    
    return {
        "total": round(total_score, 2),
        "severity": round(severity_score, 2),
        "location": round(location_score, 2),
        "historical": round(historical_score, 2),
        "seasonal": round(seasonal_score, 2),
        "density": round(density_score, 2),
        "factors": _get_contributing_factors(ai_analysis)
    }


def _calculate_severity_score(
    ai_analysis: Dict[str, Any],
    issue_type: IssueType
) -> float:
    """Calculate severity score based on AI analysis and issue type."""
    
    # Base score from issue type
    base_score = ISSUE_TYPE_SEVERITY.get(issue_type, 25)
    
    # Apply AI severity multiplier
    ai_severity = ai_analysis.get("severity_assessment", "medium")
    multiplier = AI_SEVERITY_MULTIPLIERS.get(ai_severity, 1.0)
    
    # Size adjustment
    size_adjustments = {
        "small": -10,
        "medium": 0,
        "large": 15,
        "extensive": 25
    }
    size = ai_analysis.get("size_estimate", "medium")
    size_adjustment = size_adjustments.get(size, 0)
    
    # Confidence adjustment (lower confidence = slightly lower score)
    confidence = ai_analysis.get("confidence", 0.5)
    confidence_factor = 0.7 + (confidence * 0.3)  # Range: 0.7 - 1.0
    
    # Calculate final severity
    severity = (base_score * multiplier + size_adjustment) * confidence_factor
    
    return min(100, max(0, severity))


def _calculate_location_score(
    ai_analysis: Dict[str, Any],
    location: Tuple[float, float]
) -> float:
    """Calculate location-based risk score."""
    
    score = 30  # Base location score
    
    # Add hazard factor scores
    hazard_factors = ai_analysis.get("hazard_factors", [])
    for hazard in hazard_factors:
        score += HAZARD_SCORES.get(hazard, 0)
    
    # Add contextual risk scores
    contextual_risks = ai_analysis.get("contextual_risks", [])
    for context in contextual_risks:
        score += CONTEXT_SCORES.get(context, 0)
    
    # In production, would also check:
    # - Proximity to schools, hospitals using geospatial queries
    # - Traffic density from external APIs
    # - Time of day risk factors
    
    return min(100, score)


def _calculate_historical_score(
    historical_data: Optional[Dict],
    location: Tuple[float, float]
) -> float:
    """Calculate score based on historical issues in the area."""
    
    if not historical_data:
        return 30  # Default moderate score
    
    score = 20  # Base historical score
    
    # Recurring issues in location
    recurring_count = historical_data.get("recurring_issues", 0)
    if recurring_count > 5:
        score += 30
    elif recurring_count > 2:
        score += 20
    elif recurring_count > 0:
        score += 10
    
    # Recent issues (last 30 days)
    recent_count = historical_data.get("recent_issues", 0)
    if recent_count > 10:
        score += 25
    elif recent_count > 5:
        score += 15
    elif recent_count > 0:
        score += 5
    
    # SLA breaches in area
    sla_breaches = historical_data.get("sla_breaches", 0)
    if sla_breaches > 3:
        score += 20
    elif sla_breaches > 0:
        score += 10
    
    return min(100, score)


def _calculate_seasonal_score(issue_type: IssueType) -> float:
    """Calculate risk based on current season and issue type."""
    
    current_month = datetime.now().month
    
    # Define seasons in India
    # Monsoon: June - September (6-9)
    # Winter: November - February (11-2)
    # Summer: March - May (3-5)
    
    monsoon_months = [6, 7, 8, 9]
    winter_months = [11, 12, 1, 2]
    summer_months = [3, 4, 5]
    
    # Issue types affected by monsoon
    monsoon_risk_types = {
        IssueType.DRAINAGE_BLOCK: 40,
        IssueType.POTHOLE: 35,
        IssueType.ROAD_DAMAGE: 30,
        IssueType.WATER_LEAKAGE: 25,
        IssueType.OPEN_MANHOLE: 45  # Flooded manholes are deadly
    }
    
    # Issue types affected by summer
    summer_risk_types = {
        IssueType.WATER_LEAKAGE: 30,
        IssueType.GARBAGE_OVERFLOW: 35  # Faster decomposition
    }
    
    score = 30  # Base seasonal score
    
    if current_month in monsoon_months:
        score += monsoon_risk_types.get(issue_type, 10)
    elif current_month in summer_months:
        score += summer_risk_types.get(issue_type, 5)
    elif current_month in winter_months:
        # Fog-related visibility issues with streetlights
        if issue_type == IssueType.BROKEN_STREETLIGHT:
            score += 25
    
    return min(100, score)


def _calculate_density_score(ward_data: Optional[Dict]) -> float:
    """Calculate score based on population density."""
    
    if not ward_data:
        return 40  # Default moderate density
    
    population = ward_data.get("population", 0)
    area = ward_data.get("area_sq_km", 1)
    
    if area <= 0:
        area = 1
    
    density = population / area  # People per sq km
    
    # Indian city density benchmarks
    # Low: < 5,000/sq km
    # Medium: 5,000 - 15,000/sq km
    # High: 15,000 - 30,000/sq km
    # Very High: > 30,000/sq km
    
    if density >= 30000:
        return 90
    elif density >= 15000:
        return 70
    elif density >= 5000:
        return 50
    else:
        return 30


def _get_contributing_factors(ai_analysis: Dict[str, Any]) -> list:
    """Extract key contributing factors from analysis."""
    
    factors = []
    
    # Severity
    severity = ai_analysis.get("severity_assessment", "medium")
    if severity in ["critical", "high"]:
        factors.append(f"Severity: {severity}")
    
    # Hazards
    hazards = ai_analysis.get("hazard_factors", [])
    for hazard in hazards[:3]:  # Top 3 hazards
        factors.append(f"Hazard: {hazard.replace('_', ' ').title()}")
    
    # Contextual risks
    contexts = ai_analysis.get("contextual_risks", [])
    for context in contexts[:2]:  # Top 2 contexts
        factors.append(f"Near: {context.replace('_', ' ').title()}")
    
    return factors


def get_priority_from_risk_score(risk_score: float) -> str:
    """Determine priority level from risk score."""
    
    if risk_score >= 80:
        return "critical"
    elif risk_score >= 60:
        return "high"
    elif risk_score >= 40:
        return "medium"
    else:
        return "low"


def calculate_sla_hours(priority: str, issue_type: IssueType) -> int:
    """Calculate expected resolution time in hours based on priority."""
    
    # Base SLA by priority
    base_sla = {
        "critical": 4,    # 4 hours
        "high": 24,       # 24 hours
        "medium": 72,     # 3 days
        "low": 168        # 7 days
    }
    
    # Issue type adjustments
    type_multipliers = {
        IssueType.OPEN_MANHOLE: 0.5,      # Faster resolution required
        IssueType.WATER_LEAKAGE: 0.75,
        IssueType.GARBAGE_OVERFLOW: 0.5,  # Quick cleanup needed
    }
    
    base = base_sla.get(priority, 72)
    multiplier = type_multipliers.get(issue_type, 1.0)
    
    return int(base * multiplier)
