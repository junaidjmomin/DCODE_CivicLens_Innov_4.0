from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
import os
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.ward import Ward
from app.services.ward_service import ward_service

router = APIRouter()


# ============ Pydantic Schemas ============

class WardCreate(BaseModel):
    """Ward creation schema."""
    code: str
    name: str
    zone: Optional[str] = None
    city: str
    state: str
    population: Optional[int] = None
    area_sq_km: Optional[float] = None


class WardResponse(BaseModel):
    """Ward response schema."""
    id: str
    code: str
    name: str
    zone: Optional[str]
    city: str
    state: str
    population: Optional[int]
    area_sq_km: Optional[float]
    current_risk_score: float
    total_issues: int
    pending_issues: int
    resolved_issues: int
    critical_issues: int
    resolution_rate: float
    predictions: Dict[str, Any]
    
    class Config:
        from_attributes = True


@router.get("/kml")
async def get_ward_kml():
    """Serve the ward boundaries KML file."""
    kml_path = os.path.join("app", "data", "mumbai_wards.kml")
    if not os.path.exists(kml_path):
        # Try absolute path fallback if relative fails
        kml_path = os.path.abspath(os.path.join(os.getcwd(), "app", "data", "mumbai_wards.kml"))
        
    if not os.path.exists(kml_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="KML file not found"
        )
    return FileResponse(kml_path, media_type='application/vnd.google-earth.kml+xml')


class WardListResponse(BaseModel):
    """Ward list response."""
    items: List[WardResponse]
    total: int


# ============ Endpoints ============

@router.get("/identify")
async def identify_ward_by_location(
    lat: float,
    lng: float,
    db: AsyncSession = Depends(get_db)
):
    """Identify ward from GPS coordinates."""
    ward_name = ward_service.get_ward(lat, lng)
    
    if not ward_name:
        return {"ward": None, "message": "Location outside covered wards"}
        
    # Get ward details from DB
    result = await db.execute(select(Ward).where(Ward.name == ward_name))
    ward = result.scalar_one_or_none()
    
    if ward:
        return {
            "ward": ward_name,
            "ward_id": ward.id,
            "code": ward.code,
            "zone": ward.zone,
            "risk_score": ward.current_risk_score
        }
    
    return {
        "ward": ward_name, 
        "ward_id": None, 
        "message": "Ward detected but not registered in system"
    }

@router.get("/", response_model=WardListResponse)
async def list_wards(
    city: Optional[str] = None,
    zone: Optional[str] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    List all wards with optional filtering.
    """
    query = select(Ward)
    
    if city:
        query = query.where(Ward.city == city)
    if zone:
        query = query.where(Ward.zone == zone)
    
    query = query.order_by(Ward.current_risk_score.desc())
    
    result = await db.execute(query)
    wards = result.scalars().all()
    
    return WardListResponse(
        items=[
            WardResponse(
                id=str(ward.id),
                code=ward.code,
                name=ward.name,
                zone=ward.zone,
                city=ward.city,
                state=ward.state,
                population=ward.population,
                area_sq_km=ward.area_sq_km,
                current_risk_score=ward.current_risk_score,
                total_issues=ward.total_issues,
                pending_issues=ward.pending_issues,
                resolved_issues=ward.resolved_issues,
                critical_issues=ward.critical_issues,
                resolution_rate=ward.resolution_rate,
                predictions=ward.predictions or {}
            )
            for ward in wards
        ],
        total=len(wards)
    )


@router.get("/{ward_code}", response_model=WardResponse)
async def get_ward(
    ward_code: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get ward details by code.
    """
    result = await db.execute(
        select(Ward).where(Ward.code == ward_code)
    )
    ward = result.scalar_one_or_none()
    
    if not ward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ward not found"
        )
    
    return WardResponse(
        id=str(ward.id),
        code=ward.code,
        name=ward.name,
        zone=ward.zone,
        city=ward.city,
        state=ward.state,
        population=ward.population,
        area_sq_km=ward.area_sq_km,
        current_risk_score=ward.current_risk_score,
        total_issues=ward.total_issues,
        pending_issues=ward.pending_issues,
        resolved_issues=ward.resolved_issues,
        critical_issues=ward.critical_issues,
        resolution_rate=ward.resolution_rate,
        predictions=ward.predictions or {}
    )


@router.post("/", response_model=WardResponse, status_code=status.HTTP_201_CREATED)
async def create_ward(
    ward_data: WardCreate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new ward (admin only).
    """
    if current_user.get("role") != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required"
        )
    
    # Check if ward code exists
    result = await db.execute(
        select(Ward).where(Ward.code == ward_data.code)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ward code already exists"
        )
    
    ward = Ward(
        code=ward_data.code,
        name=ward_data.name,
        zone=ward_data.zone,
        city=ward_data.city,
        state=ward_data.state,
        population=ward_data.population,
        area_sq_km=ward_data.area_sq_km
    )
    
    db.add(ward)
    await db.commit()
    await db.refresh(ward)
    
    return WardResponse(
        id=str(ward.id),
        code=ward.code,
        name=ward.name,
        zone=ward.zone,
        city=ward.city,
        state=ward.state,
        population=ward.population,
        area_sq_km=ward.area_sq_km,
        current_risk_score=ward.current_risk_score,
        total_issues=ward.total_issues,
        pending_issues=ward.pending_issues,
        resolved_issues=ward.resolved_issues,
        critical_issues=ward.critical_issues,
        resolution_rate=ward.resolution_rate,
        predictions=ward.predictions or {}
    )


@router.get("/{ward_code}/issues")
async def get_ward_issues(
    ward_code: str,
    status: Optional[str] = None,
    page: int = 1,
    per_page: int = 20,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all issues in a ward.
    """
    from app.models.issue import Issue, IssueStatus
    
    # Get ward
    ward_result = await db.execute(
        select(Ward).where(Ward.code == ward_code)
    )
    ward = ward_result.scalar_one_or_none()
    
    if not ward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ward not found"
        )
    
    # Query issues
    query = select(Issue).where(Issue.ward_id == ward.id)
    
    if status:
        query = query.where(Issue.status == IssueStatus(status))
    
    query = query.order_by(Issue.risk_score.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    issues = result.scalars().all()
    
    return {
        "ward_code": ward_code,
        "ward_name": ward.name,
        "issues": [
            {
                "tracking_id": issue.tracking_id,
                "title": issue.title,
                "issue_type": issue.issue_type.value,
                "status": issue.status.value,
                "priority": issue.priority.value,
                "risk_score": issue.risk_score,
                "created_at": issue.created_at.isoformat()
            }
            for issue in issues
        ],
        "page": page,
        "per_page": per_page
    }


@router.get("/{ward_code}/predictions")
async def get_ward_predictions(
    ward_code: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get predictive analytics for a ward.
    """
    result = await db.execute(
        select(Ward).where(Ward.code == ward_code)
    )
    ward = result.scalar_one_or_none()
    
    if not ward:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ward not found"
        )
    
    predictions = ward.predictions or {}
    
    return {
        "ward_code": ward_code,
        "ward_name": ward.name,
        "current_risk_score": ward.current_risk_score,
        "predictions": {
            "monsoon_risk": predictions.get("monsoon_risk", 0),
            "infrastructure_degradation": predictions.get("infrastructure_degradation", 0),
            "predicted_issues_next_month": predictions.get("predicted_issues_next_month", 0),
            "high_risk_areas": predictions.get("high_risk_areas", []),
            "priority_maintenance": predictions.get("priority_maintenance", []),
            "seasonal_factors": predictions.get("seasonal_factors", {})
        },
        "last_updated": ward.last_analytics_update.isoformat() if ward.last_analytics_update else None
    }
