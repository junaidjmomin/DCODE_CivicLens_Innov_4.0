"""
CivicLens Issues Router

Issue reporting, querying, status updates, and AI analysis.
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
import uuid
import random
import string
import io
import os
from pathlib import Path
from PIL import Image

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.issue import Issue, IssueType, IssueStatus, IssuePriority
from app.models.user import User
from app.services.ai_vision import analyze_civic_issue
from app.services.risk_scoring import calculate_risk_score
from app.services.ipfs_service import upload_issue_to_ipfs
from app.services.blockchain_service import record_issue_on_chain, update_issue_status_on_chain
from app.services.ward_service import ward_service
from app.services.anomaly_detection import anomaly_detector
from app.services.websocket_service import broadcast_new_issue, broadcast_status_update, broadcast_priority_alert
from app.services.notification_service import notification_service
from app.services.duplicate_detection import perceptual_hasher
from app.services.priority_override import priority_override_service
from app.models.ward import Ward
from app.models.user import User, UserRole

router = APIRouter()


# ============ Pydantic Schemas ============

class IssueCreate(BaseModel):
    """Issue creation schema."""
    title: str
    description: Optional[str] = None
    latitude: float
    longitude: float
    address: Optional[str] = None
    landmark: Optional[str] = None
    issue_type: Optional[IssueType] = None  # Will be detected by AI if not provided


class IssueResponse(BaseModel):
    """Issue response schema."""
    id: str
    tracking_id: str
    title: str
    description: Optional[str]
    issue_type: str
    status: str
    priority: str
    latitude: float
    longitude: float
    address: Optional[str]
    risk_score: float
    ai_analysis: dict
    image_urls: List[str]
    ipfs_hash: Optional[str]
    blockchain_tx_create: Optional[str]
    reporter_id: str
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class IssueListResponse(BaseModel):
    """Paginated issue list response."""
    items: List[IssueResponse]
    total: int
    page: int
    per_page: int
    total_pages: int


class IssueStatusUpdate(BaseModel):
    """Issue status update schema."""
    status: IssueStatus
    notes: Optional[str] = None


class IssueFilters(BaseModel):
    """Issue query filters."""
    status: Optional[IssueStatus] = None
    issue_type: Optional[IssueType] = None
    priority: Optional[IssuePriority] = None
    ward_id: Optional[str] = None
    min_risk_score: Optional[float] = None


# ============ Helper Functions ============

def generate_tracking_id() -> str:
    """Generate unique tracking ID like CL-2024-ABCD12."""
    year = datetime.now().year
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
    return f"CL-{year}-{suffix}"


def extract_coordinates(location_geom) -> tuple:
    """Extract lat/lng from PostGIS geometry."""
    if location_geom:
        # This is simplified - actual implementation would use ST_AsGeoJSON
        return (0.0, 0.0)  # Placeholder
    return (0.0, 0.0)


# ============ Endpoints ============

@router.post("/", response_model=IssueResponse, status_code=status.HTTP_201_CREATED)
async def create_issue(
    title: str = Form(...),
    latitude: float = Form(...),
    longitude: float = Form(...),
    description: Optional[str] = Form(None),
    address: Optional[str] = Form(None),
    landmark: Optional[str] = Form(None),
    issue_type: Optional[str] = Form(None),
    ward_id: Optional[str] = Form(None),
    images: List[UploadFile] = File(default=[]),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Create a new civic issue report.
    
    - Accepts geo-tagged images
    - AI analyzes images for issue type and severity
    - Calculates risk score
    - Performs anomaly/spam detection
    - Records on blockchain
    - Broadcasts real-time updates
    """
    
    # ===== ANOMALY DETECTION =====
    anomaly_result = await anomaly_detector.analyze_submission(
        user_id=current_user["id"],
        title=title,
        description=description,
        lat=latitude,
        lng=longitude
    )
    
    if not anomaly_result["is_allowed"]:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS if "Rate limit" in str(anomaly_result["blocks"]) else status.HTTP_400_BAD_REQUEST,
            detail={
                "message": "Submission blocked",
                "reasons": anomaly_result["blocks"],
                "spam_score": anomaly_result["spam_score"]
            }
        )
    
    # Record successful submission for rate limiting
    anomaly_detector.record_submission(current_user["id"])
    anomaly_detector.record_location_submission(latitude, longitude)
    
    # Process uploaded images FIRST (needed for duplicate detection and AI)
    image_urls = []
    image_data = None
    tracking_id = generate_tracking_id()
    
    for image in images:
        if image.content_type and image.content_type.startswith("image/"):
            # Ensure local storage directory exists
            save_dir = Path("uploads") / tracking_id
            save_dir.mkdir(parents=True, exist_ok=True)
            save_path = save_dir / image.filename
            
            # Read first image for AI analysis and duplicate detection
            if image_data is None:
                content = await image.read()
                try:
                    img = Image.open(io.BytesIO(content))
                    if img.width > 2048 or img.height > 2048:
                        img.thumbnail((2048, 2048))
                        buf = io.BytesIO()
                        img.save(buf, format=img.format or 'JPEG', quality=85)
                        image_data = buf.getvalue()
                    else:
                        image_data = content
                except Exception as e:
                    print(f"Image processing failed: {e}")
                    image_data = content
                await image.seek(0)
            
            # Save to local disk for static serving
            file_content = await image.read()
            with open(save_path, "wb") as f:
                f.write(file_content)
            await image.seek(0)
            
            image_urls.append(f"/uploads/{tracking_id}/{image.filename}")
    
    # ===== DUPLICATE DETECTION =====
    duplicate_info = None
    if image_data:
        duplicate_result = await perceptual_hasher.find_duplicates(
            image_bytes=image_data,
            location=(latitude, longitude),
            similarity_threshold=85.0,
            distance_threshold=100.0
        )
        
        if duplicate_result["is_duplicate"]:
            duplicate_info = {
                "is_duplicate": True,
                "similarity": duplicate_result["similarity"],
                "existing_issue_id": duplicate_result["existing_issue"]["tracking_id"] if duplicate_result["existing_issue"] else None,
                "recommendation": duplicate_result["recommendation"]
            }
            print(f"⚠️ Duplicate detected: {duplicate_result['similarity']:.1f}% similar to {duplicate_info['existing_issue_id']}")
    
    # AI Analysis
    ai_result = await analyze_civic_issue(
        image_data=image_data,
        description=description,
        location=(latitude, longitude)
    )
    
    print(f"🤖 AI Analysis Result: {ai_result}")  # Debug logging
    
    # Determine issue type with fuzzy mapping for robustness
    # Handle possible string equivalents of None from various frontends
    if issue_type in ["None", "null", "undefined", "", None]:
        issue_type = None
        
    ai_detected = ai_result.get("detected_type", "other").lower()
    
    # Priority: User selection > AI detection > Fuzzy mapping > Default
    if issue_type and issue_type != "other":
        # User explicitly selected a type - trust it
        detected_type = issue_type
        print(f"✅ Using user-selected type: {detected_type}")
    else:
        # Use AI detection or apply fuzzy mapping
        detected_type = ai_detected
        print(f"🤖 Using AI detection: {detected_type}")
    
    print(f"🔍 Detection summary: AI={ai_detected}, User={issue_type}, Selected={detected_type}")  # Debug logging
    
    # Enhanced Fuzzy mapping on detected type, description, AND title
    search_text = (
        detected_type + " " + 
        (ai_result.get("description", "") or "") + " " + 
        (description or "") + " " + 
        (title or "")
    ).lower()
    
    print(f"🔎 Search text for fuzzy mapping: {search_text[:100]}...")  # Debug logging
    
    original_type = detected_type
    if any(k in search_text for k in ["garbage", "trash", "waste", "debris", "refuse", "dump", "litter", "rubbish"]):
        detected_type = "garbage_overflow"
    elif any(k in search_text for k in ["pothole", "crater", "hole in road", "road hole", "pit"]):
        detected_type = "pothole"
    elif any(k in search_text for k in ["manhole", "drain cover", "sewer", "open drain"]):
        detected_type = "open_manhole"
    elif any(k in search_text for k in ["light", "lamp", "street illumination", "streetlight", "bulb"]):
        detected_type = "broken_streetlight"
    elif any(k in search_text for k in ["water", "leak", "pipe", "burst", "flooding"]):
        detected_type = "water_leakage"
    elif any(k in search_text for k in ["road", "pavement", "asphalt", "cracks", "surface"]):
        detected_type = "road_damage"
    elif any(k in search_text for k in ["drain", "sewage", "clog", "block", "overflow"]):
        detected_type = "drainage_block"
    
    if original_type != detected_type:
        print(f"🎯 Fuzzy mapping applied: {original_type} → {detected_type}")  # Debug logging
    elif any(k in search_text for k in ["water", "leak", "pipe", "burst"]):
        detected_type = "water_leakage"
    elif any(k in search_text for k in ["road", "pavement", "asphalt", "cracks"]):
        detected_type = "road_damage"
    elif any(k in search_text for k in ["drain", "sewage", "clog"]):
        detected_type = "drainage_block"
    
    print(f"DEBUG: AI Detected: {ai_detected}, Final Type: {detected_type}")
    
    try:
        issue_type_enum = IssueType(detected_type)
    except ValueError:
        issue_type_enum = IssueType.OTHER
    
    # Determine priority based on AI analysis
    severity = ai_result.get("severity_assessment", "medium")
    priority_map = {
        "critical": IssuePriority.CRITICAL,
        "high": IssuePriority.HIGH,
        "medium": IssuePriority.MEDIUM,
        "low": IssuePriority.LOW
    }
    priority = priority_map.get(severity, IssuePriority.MEDIUM)
    
    # Calculate risk score
    risk_scores = await calculate_risk_score(
        ai_analysis=ai_result,
        location=(latitude, longitude),
        issue_type=issue_type_enum
    )
    
    # ===== PRIORITY OVERRIDE =====
    # Check if issue is near sensitive locations (hospitals, schools, etc.)
    # Map priority enum to int (1-10) for the override service
    priority_map_int = {
        IssuePriority.CRITICAL: 8,
        IssuePriority.HIGH: 6,
        IssuePriority.MEDIUM: 4,
        IssuePriority.LOW: 2
    }
    base_priority_int = priority_map_int.get(priority, 4)
    
    priority_override_result = priority_override_service.calculate_priority_override(
        base_priority=base_priority_int,
        issue_type=issue_type_enum.value,
        latitude=latitude,
        longitude=longitude
    )
    
    # Apply priority override if boosted
    priority_override_info = None
    if priority_override_result["boost_applied"] > 0:
        final_priority = priority_override_result["final_priority"]
        override_priority_map = {
            10: IssuePriority.CRITICAL,
            9: IssuePriority.CRITICAL,
            8: IssuePriority.HIGH,
            7: IssuePriority.HIGH,
            6: IssuePriority.MEDIUM,
            5: IssuePriority.MEDIUM,
            4: IssuePriority.LOW,
            3: IssuePriority.LOW,
            2: IssuePriority.LOW,
            1: IssuePriority.LOW
        }
        priority = override_priority_map.get(final_priority, priority)
        
        priority_override_info = {
            "original_priority": priority_override_result["original_priority"],
            "final_priority": final_priority,
            "boost_applied": priority_override_result["boost_applied"],
            "boost_reasons": priority_override_result["boost_reasons"],
            "reasoning": priority_override_result["override_reasoning"]
        }
        print(f"🚨 Priority Override: {priority_override_result['original_priority']} → {final_priority}")
        print(f"   Reasoning: {priority_override_result['override_reasoning']}")
    
    # Identify Ward & Assign Engineer
    # Prioritize provided ward_id if available, otherwise use geolocation
    ward_name = None
    if ward_id:
        result = await db.execute(select(Ward).where(Ward.id == ward_id))
        ward = result.scalar_one_or_none()
        if ward:
            ward_name = ward.name
    
    if not ward_name:
        ward_name = ward_service.get_ward(latitude, longitude)
    
    assignee_id = None
    assigned_at = None
    
    if ward_name:
        # Find ward in DB
        # Note: In production, wards should be seeded in DB matching KML names
        result = await db.execute(select(Ward).where(Ward.name == ward_name))
        ward = result.scalar_one_or_none()
        
        if ward:
            ward_id = ward.id
            
            # Find Ward Engineer (Official assigned to this ward)
            eng_result = await db.execute(
                select(User).where(
                    and_(
                        User.role == UserRole.OFFICIAL,
                        User.assigned_ward_id == ward.id
                    )
                )
            )
            engineer = eng_result.scalars().first()
            if engineer:
                assignee_id = engineer.id
                assigned_at = datetime.utcnow()
    
    # Create issue with direct lat/lng
    # Enhance AI analysis with duplicate and priority override info
    enhanced_ai_analysis = {
        **ai_result,
        "duplicate_detection": duplicate_info,
        "priority_override": priority_override_info,
        "anomaly_check": {
            "spam_score": anomaly_result["spam_score"],
            "warnings": anomaly_result.get("warnings", [])
        }
    }
    
    issue = Issue(
        tracking_id=tracking_id,
        title=title,
        description=description,
        issue_type=issue_type_enum.value,
        status="ai_verified" if ai_result.get("confidence", 0) > 0.7 else "reported",
        priority=priority.value,
        latitude=latitude,
        longitude=longitude,
        address=address,
        landmark=landmark,
        image_urls=image_urls,
        ai_analysis=enhanced_ai_analysis,
        risk_score=risk_scores["total"],
        severity_score=risk_scores["severity"],
        location_risk_score=risk_scores["location"],
        historical_score=risk_scores["historical"],
        seasonal_score=risk_scores["seasonal"],
        reporter_id=current_user["id"],
        ward_id=ward_id,
        assignee_id=assignee_id,
        assigned_at=assigned_at
    )
    
    db.add(issue)
    await db.commit()
    await db.refresh(issue)
    
    # Register this issue for future duplicate detection
    if image_data:
        perceptual_hasher.register_issue(
            image_bytes=image_data,
            issue_id=str(issue.id),
            tracking_id=tracking_id,
            issue_type=issue_type_enum.value,
            status=issue.status,
            location=(latitude, longitude)
        )
    
    # Upload to IPFS
    ipfs_result = await upload_issue_to_ipfs(
        tracking_id=tracking_id,
        issue_type=issue_type_enum.value,
        description=description or "",
        latitude=latitude,
        longitude=longitude,
        image_data=image_data,
        ai_analysis=ai_result
    )
    
    if ipfs_result:
        issue.ipfs_hash = ipfs_result.get("metadata_hash")
        
    # Record on Blockchain (Sepolia)
    tx_hash = await record_issue_on_chain(
        tracking_id=tracking_id,
        ipfs_hash=issue.ipfs_hash or "",
        reporter_address=current_user.get("wallet_address", ""),
        risk_score=int(risk_scores["total"]),
        issue_data={
            "type": issue_type_enum.value,
            "lat": latitude,
            "lng": longitude
        }
    )
    
    if tx_hash:
        issue.blockchain_tx_create = tx_hash
        
    await db.commit()
    
    # ===== REAL-TIME BROADCASTING =====
    issue_data_for_broadcast = {
        "id": str(issue.id),
        "tracking_id": issue.tracking_id,
        "title": issue.title,
        "issue_type": issue.issue_type,
        "status": issue.status,
        "priority": issue.priority,
        "latitude": issue.latitude,
        "longitude": issue.longitude,
        "address": issue.address,
        "risk_score": issue.risk_score,
        "ward_id": str(ward_id) if ward_id else None,
        "reporter_id": str(issue.reporter_id),
        "created_at": issue.created_at.isoformat(),
        "duplicate_info": duplicate_info,
        "priority_override": priority_override_info
    }
    
    # Broadcast new issue to dashboards and ward subscribers
    await broadcast_new_issue(issue_data_for_broadcast)
    
    # Send priority alert if critical/high priority OR if priority was overridden
    if priority in [IssuePriority.CRITICAL, IssuePriority.HIGH] or priority_override_info:
        await broadcast_priority_alert(issue_data_for_broadcast)
    
    # Send notification to user (async, don't wait)
    try:
        await notification_service.notify_issue_created(
            user_email=current_user.get("email", ""),
            user_phone=current_user.get("phone"),
            user_name=current_user.get("name", "Citizen"),
            issue_data=issue_data_for_broadcast
        )
    except Exception as e:
        print(f"Notification failed: {e}")  # Don't fail the request
    
    return IssueResponse(
        id=str(issue.id),
        tracking_id=issue.tracking_id,
        title=issue.title,
        description=issue.description,
        issue_type=issue.issue_type,
        status=issue.status,
        priority=issue.priority,
        latitude=issue.latitude,
        longitude=issue.longitude,
        address=issue.address,
        risk_score=issue.risk_score,
        ai_analysis=issue.ai_analysis,
        image_urls=issue.image_urls,
        ipfs_hash=issue.ipfs_hash,
        blockchain_tx_create=issue.blockchain_tx_create,
        reporter_id=str(issue.reporter_id),
        created_at=issue.created_at,
        updated_at=issue.updated_at
    )


@router.get("/", response_model=IssueListResponse)
async def list_issues(
    page: int = 1,
    per_page: int = 20,
    status: Optional[str] = None,
    issue_type: Optional[str] = None,
    priority: Optional[str] = None,
    min_risk_score: Optional[float] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    List all civic issues with filtering and pagination.
    """
    # Build query
    query = select(Issue)
    
    # Apply filters
    conditions = []
    if status:
        conditions.append(Issue.status == IssueStatus(status))
    if issue_type:
        conditions.append(Issue.issue_type == IssueType(issue_type))
    if priority:
        conditions.append(Issue.priority == IssuePriority(priority))
    if min_risk_score:
        conditions.append(Issue.risk_score >= min_risk_score)
    
    if conditions:
        query = query.where(and_(*conditions))
    
    # Get total count
    count_query = select(func.count(Issue.id))
    if conditions:
        count_query = count_query.where(and_(*conditions))
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply pagination
    query = query.order_by(Issue.risk_score.desc(), Issue.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    issues = result.scalars().all()
    
    # Calculate total pages
    total_pages = (total + per_page - 1) // per_page
    
    return IssueListResponse(
        items=[
            IssueResponse(
                id=str(issue.id),
                tracking_id=issue.tracking_id,
                title=issue.title,
                description=issue.description,
                issue_type=issue.issue_type,
                status=issue.status,
                priority=issue.priority,
                latitude=issue.latitude,
                longitude=issue.longitude,
                address=issue.address,
                risk_score=issue.risk_score,
                ai_analysis=issue.ai_analysis,
                image_urls=issue.image_urls,
                ipfs_hash=issue.ipfs_hash,
                blockchain_tx_create=issue.blockchain_tx_create,
                reporter_id=str(issue.reporter_id),
                created_at=issue.created_at,
                updated_at=issue.updated_at
            )
            for issue in issues
        ],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )


@router.get("/{tracking_id}", response_model=IssueResponse)
async def get_issue(
    tracking_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get issue details by tracking ID."""
    result = await db.execute(
        select(Issue).where(Issue.tracking_id == tracking_id)
    )
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found"
        )
    
    return IssueResponse(
        id=str(issue.id),
        tracking_id=issue.tracking_id,
        title=issue.title,
        description=issue.description,
        issue_type=issue.issue_type,
        status=issue.status,
        priority=issue.priority,
        latitude=issue.latitude,
        longitude=issue.longitude,
        address=issue.address,
        risk_score=issue.risk_score,
        ai_analysis=issue.ai_analysis,
        image_urls=issue.image_urls,
        ipfs_hash=issue.ipfs_hash,
        blockchain_tx_create=issue.blockchain_tx_create,
        reporter_id=str(issue.reporter_id),
        created_at=issue.created_at,
        updated_at=issue.updated_at
    )


@router.patch("/{tracking_id}/status")
async def update_issue_status(
    tracking_id: str,
    status_update: IssueStatusUpdate,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update issue status (officials only).
    Records status change on blockchain.
    """
    # Check if user is official
    if current_user.get("role") not in ["official", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only officials can update issue status"
        )
    
    result = await db.execute(
        select(Issue).where(Issue.tracking_id == tracking_id)
    )
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found"
        )
    
    # Update status
    old_status = issue.status
    issue.status = status_update.status
    
    if status_update.status == IssueStatus.ASSIGNED:
        issue.assignee_id = current_user["id"]
        issue.assigned_at = datetime.utcnow()
    
    if status_update.status in [IssueStatus.VERIFIED_RESOLVED, IssueStatus.WORK_COMPLETED]:
        issue.resolved_at = datetime.utcnow()
        if status_update.notes:
            issue.resolution_notes = status_update.notes
    
    await db.commit()
    
    # Record status update on Blockchain
    tx_hash = await update_issue_status_on_chain(
        tracking_id=tracking_id,
        new_status=status_update.status.value
    )
    
    return {
        "message": "Status updated successfully",
        "tracking_id": tracking_id,
        "old_status": old_status.value,
        "new_status": status_update.status.value,
        "blockchain_tx": tx_hash
    }


@router.get("/my/reports", response_model=IssueListResponse)
async def get_my_reports(
    page: int = 1,
    per_page: int = 20,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get issues reported by current user."""
    query = select(Issue).where(Issue.reporter_id == current_user["id"])
    
    # Get total count
    count_query = select(func.count(Issue.id)).where(Issue.reporter_id == current_user["id"])
    total_result = await db.execute(count_query)
    total = total_result.scalar()
    
    # Apply pagination
    query = query.order_by(Issue.created_at.desc())
    query = query.offset((page - 1) * per_page).limit(per_page)
    
    result = await db.execute(query)
    issues = result.scalars().all()
    
    total_pages = (total + per_page - 1) // per_page
    
    return IssueListResponse(
        items=[
            IssueResponse(
                id=str(issue.id),
                tracking_id=issue.tracking_id,
                title=issue.title,
                description=issue.description,
                issue_type=issue.issue_type,
                status=issue.status,
                priority=issue.priority,
                latitude=issue.latitude,
                longitude=issue.longitude,
                address=issue.address,
                risk_score=issue.risk_score,
                ai_analysis=issue.ai_analysis,
                image_urls=issue.image_urls,
                ipfs_hash=issue.ipfs_hash,
                blockchain_tx_create=issue.blockchain_tx_create,
                reporter_id=str(issue.reporter_id),
                created_at=issue.created_at,
                updated_at=issue.updated_at
            )
            for issue in issues
        ],
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )


@router.post("/{tracking_id}/resolve")
async def resolve_issue(
    tracking_id: str,
    after_image: UploadFile = File(...),
    notes: Optional[str] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Resolve an issue with 'Before and After' AI verification.
    """
    from app.services.ai_vision import compare_before_after
    import base64
    import os

    # 1. Fetch the issue
    result = await db.execute(select(Issue).where(Issue.tracking_id == tracking_id))
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    # 2. Get the 'Before' image
    if not issue.image_urls:
        raise HTTPException(status_code=400, detail="No 'before' image found for this issue")
    
    before_image_path = os.path.join(os.getcwd(), issue.image_urls[0].lstrip('/'))
    before_image_base64 = ""
    try:
        # For simplicity in demo, we'll try to find any image if path fails
        if os.path.exists(before_image_path):
            with open(before_image_path, "rb") as f:
                before_image_base64 = base64.b64encode(f.read()).decode('utf-8')
    except:
        pass

    # 3. Read the 'After' image
    after_content = await after_image.read()
    after_image_base64 = base64.b64encode(after_content).decode('utf-8')

    # 4. Compare using AI
    comparison = await compare_before_after(before_image_base64, after_image_base64)
    
    # 5. Update Issue
    if comparison.get("resolved"):
        issue.status = IssueStatus.WORK_COMPLETED
        issue.resolved_at = datetime.utcnow()
        issue.resolution_notes = notes or comparison.get("technical_assessment", "Resolved by AI verification")
        
        # 6. Blockchain status update
        await update_issue_status_on_chain(tracking_id, issue.status.value)
        
        # 7. Record verification in DB
        if not issue.ai_analysis:
            issue.ai_analysis = {}
        issue.ai_analysis["resolution_verification"] = comparison
        
        await db.commit()
        return {
            "status": "success",
            "message": "Issue resolved and verified by AI",
            "comparison": comparison
        }
    else:
        return {
            "status": "failed",
            "message": "AI could not verify resolution",
            "comparison": comparison
        }


@router.get("/my/tasks")
async def get_my_tasks(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get issues assigned to the current official."""
    if current_user.get("role") not in ["official", "admin"]:
        raise HTTPException(status_code=403, detail="Official access required")
        
    query = select(Issue).where(Issue.assignee_id == current_user["id"])
    result = await db.execute(query)
    issues = result.scalars().all()
    
    return issues
