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
    """Serve the merged ward boundaries KML file."""
    import xml.etree.ElementTree as ET
    from fastapi.responses import Response
    
    data_dir = os.path.join("app", "data")
    if not os.path.exists(data_dir):
        data_dir = os.path.abspath(os.path.join(os.getcwd(), "app", "data"))
        
    if not os.path.exists(data_dir):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Data directory not found"
        )
        
    kml_files = [f for f in os.listdir(data_dir) if f.endswith('.kml')]
    if not kml_files:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No KML files found"
        )
        
    # Create merged KML
    # KML namespace
    ns = 'http://www.opengis.net/kml/2.2'
    ET.register_namespace('', ns)
    
    root = ET.Element(f'{{{ns}}}kml')
    document = ET.SubElement(root, f'{{{ns}}}Document')
    name = ET.SubElement(document, f'{{{ns}}}name')
    name.text = "All Wards"
    
    for kml_file in kml_files:
        file_path = os.path.join(data_dir, kml_file)
        try:
            tree = ET.parse(file_path)
            file_root = tree.getroot()
            
            # Find all Placemarks and copy them
            for placemark in file_root.findall('.//{http://www.opengis.net/kml/2.2}Placemark'):
                name_node = placemark.find('{http://www.opengis.net/kml/2.2}name')
                ward_name = None
                
                if name_node is not None and name_node.text:
                    ward_name = name_node.text.strip()
                else:
                    # Look in ExtendedData
                    schema_data = placemark.find('.//{http://www.opengis.net/kml/2.2}SchemaData')
                    if schema_data is not None:
                        for simple_data in schema_data.findall('{http://www.opengis.net/kml/2.2}SimpleData'):
                            if simple_data.get('name') in ['ward_lgd_name', 'NAME', 'WARD_NAME', 'ward_name']:
                                ward_name = simple_data.text.strip()
                                break
                
                if not ward_name:
                    ward_name = "Unnamed Ward"
                    
                if "navi_mumbai" in kml_file:
                    display_name = f"Navi Mumbai - {ward_name}"
                else:
                    display_name = ward_name
                    
                # Ensure name node exists and has correct text
                if name_node is None:
                    name_node = ET.SubElement(placemark, '{http://www.opengis.net/kml/2.2}name')
                name_node.text = display_name
                
                document.append(placemark)
        except Exception as e:
            print(f"Error merging {kml_file}: {e}")
            
    kml_string = ET.tostring(root, encoding='utf-8', method='xml')
    return Response(content=kml_string, media_type='application/vnd.google-earth.kml+xml')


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
    """Identify ward from GPS coordinates. Auto-creates ward if outside defined boundaries."""
    import httpx
    
    ward_name = ward_service.get_ward(lat, lng)
    
    # If ward found from KML, use it
    if ward_name:
        result = await db.execute(select(Ward).where(Ward.name == ward_name))
        ward = result.scalar_one_or_none()
        
        if ward:
            return {
                "ward": ward_name,
                "ward_id": ward.id,
                "id": ward.id,  # Alias for compatibility  
                "code": ward.code,
                "zone": ward.zone,
                "risk_score": ward.current_risk_score,
                "source": "kml_boundary"
            }
    
    # Location outside KML boundaries - try to identify city and create/find default ward
    city_name = "General"
    try:
        # Quick reverse geocode to get city
        async with httpx.AsyncClient(timeout=5.0) as client:
            response = await client.get(
                f"https://nominatim.openstreetmap.org/reverse",
                params={"format": "json", "lat": lat, "lon": lng, "zoom": 10},
                headers={"User-Agent": "CivicLens-Backend"}
            )
            if response.status_code == 200:
                data = response.json()
                address = data.get("address", {})
                city_name = (
                    address.get("city") or 
                    address.get("town") or 
                    address.get("village") or 
                    address.get("county") or 
                    address.get("state_district") or
                    "General"
                )
    except Exception as e:
        print(f"Reverse geocode failed: {e}")
    
    # Sanitize city name for ward code
    ward_code = city_name.upper().replace(" ", "_")[:20]
    default_ward_name = f"{city_name} Ward"
    
    # Check if we already have this default ward
    result = await db.execute(select(Ward).where(Ward.code == ward_code))
    ward = result.scalar_one_or_none()
    
    if not ward:
        # Create new ward for this city
        ward = Ward(
            code=ward_code,
            name=default_ward_name,
            zone="General",
            city=city_name,
            state="India",
            population=0,
            area_sq_km=0.0
        )
        db.add(ward)
        await db.commit()
        await db.refresh(ward)
        print(f"✨ Created new ward for {city_name}: {ward.id}")
    
    return {
        "ward": ward.name,
        "ward_id": ward.id,
        "id": ward.id,  # Alias for compatibility
        "code": ward.code,
        "zone": ward.zone or "General",
        "risk_score": ward.current_risk_score,
        "source": "auto_created",
        "message": f"Location mapped to {city_name} (outside predefined boundaries)"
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
