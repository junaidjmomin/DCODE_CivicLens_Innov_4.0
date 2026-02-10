"""
CivicLens Issues Router

Issue reporting, querying, status updates, and AI analysis.
"""

from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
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
    ward_id: Optional[str] = None
    department: Optional[str] = None
    risk_score: float
    ai_analysis: dict
    image_urls: List[str]
    ipfs_hash: Optional[str]
    blockchain_tx_create: Optional[str]
    reporter_id: str
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    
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


def create_issue_response(issue: Issue) -> IssueResponse:
    """Create IssueResponse from Issue model."""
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
        ward_id=str(issue.ward_id) if issue.ward_id else None,
        department=issue.department if hasattr(issue, 'department') and issue.department else _get_department_for_issue_type(issue.issue_type),
        risk_score=issue.risk_score,
        ai_analysis=issue.ai_analysis,
        image_urls=issue.image_urls,
        ipfs_hash=issue.ipfs_hash,
        blockchain_tx_create=issue.blockchain_tx_create,
        reporter_id=str(issue.reporter_id),
        created_at=issue.created_at,
        updated_at=issue.updated_at,
        resolved_at=issue.resolved_at
    )


# ============ Endpoints ============

@router.post("/analyze")
async def analyze_issue_image(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user)
):
    """
    Analyze an issue image using AI without saving it.
    Used for previewing analysis before submission.
    """
    try:
        content = await file.read()
        
        # Resize if too large (to avoid payload limits)
        try:
            img = Image.open(io.BytesIO(content))
            if img.width > 2048 or img.height > 2048:
                img.thumbnail((2048, 2048))
                buf = io.BytesIO()
                img.save(buf, format=img.format or 'JPEG', quality=85)
                content = buf.getvalue()
        except Exception as e:
            print(f"Image resize failed: {e}")

        # Analyzes image using computer vision
        result = await analyze_civic_issue(
            image_data=content,
            location=(0.0, 0.0) # Location optional for pure image analysis
        )
        
        # Normalize result keys for frontend
        return {
            "category": result.get("detected_type", "other"),
            "priority": result.get("severity_assessment", "medium"),
            "description": result.get("reasoning", ""),
            "confidence": result.get("confidence", 0.0),
            "estimated_cost": result.get("estimated_repair_cost", "0"),
            "estimated_repair_cost": result.get("estimated_repair_cost", "0"),
            "estimated_repair_days": result.get("estimated_repair_days", 0),
            "recommended_department": result.get("recommended_department", "Public Works"),
            "department": result.get("recommended_department", "Public Works"),
            "safety_risk": result.get("safety_risk", False),
            "recommendations": result.get("recommendations", []),
            "authenticity_score": result.get("authenticity_score", 0.0),
            "raw_analysis": result
        }
    except Exception as e:
        print(f"Analysis failed: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {str(e)}"
        )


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
    
    print(f"📸 Received {len(images)} image(s) for issue {tracking_id}")
    for idx, image in enumerate(images):
        print(f"  Image {idx}: filename={image.filename}, content_type={image.content_type}, size={image.size}")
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
            similarity_threshold=80.0,
            distance_threshold=500.0
        )
        
        if duplicate_result["is_duplicate"]:
            existing = duplicate_result["existing_issue"]
            existing_tid = existing["tracking_id"] if existing else "unknown"
            sim_pct = duplicate_result["similarity"]
            dist_m = existing.get("distance_meters", 0) if existing else 0
            
            print(f"🚫 DUPLICATE BLOCKED: {sim_pct:.1f}% similar to {existing_tid}, {dist_m}m away")
            
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "error": "duplicate_detected",
                    "message": f"This issue appears to be a duplicate of {existing_tid} ({sim_pct:.0f}% match, {dist_m:.0f}m away). Please check existing reports before submitting.",
                    "existing_tracking_id": existing_tid,
                    "similarity": sim_pct,
                    "distance_meters": dist_m
                }
            )
    
    # AI Analysis
    print(f"🔍 Starting AI analysis with image_data: {len(image_data) if image_data else 0} bytes")
    ai_result = await analyze_civic_issue(
        image_data=image_data,
        description=description,
        location=(latitude, longitude)
    )
    
    # Compute Perceptual Hash for storage and duplication detection
    phash = None
    if image_data:
        phash = perceptual_hasher._compute_phash(image_data)
    
    print(f"🤖 AI Analysis Result: {ai_result}")  # Debug logging
    
    # Determine issue type with fuzzy mapping for robustness
    # Handle possible string equivalents of None from various frontends
    if issue_type in ["None", "null", "undefined", "", None]:
        issue_type = None
        
    ai_detected = ai_result.get("detected_type", "other").lower()
    
    # Build search text from AI analysis, user description, and title
    search_text = (
        (ai_result.get("description", "") or "") + " " + 
        (description or "") + " " + 
        (title or "")
    ).lower()
    
    print(f"🔍 Detection summary: AI={ai_detected}, User={issue_type}, Search Text: {search_text[:100]}...")
    
    # ALWAYS apply fuzzy mapping on content first (description/title/AI analysis)
    fuzzy_detected = None
    if any(k in search_text for k in ["garbage", "trash", "waste", "debris", "refuse", "dump", "litter", "rubbish"]):
        fuzzy_detected = "garbage_overflow"
    elif any(k in search_text for k in ["pothole", "crater", "hole in road", "road hole", "pit"]):
        fuzzy_detected = "pothole"
    elif any(k in search_text for k in ["manhole", "drain cover", "sewer", "open drain"]):
        fuzzy_detected = "open_manhole"
    elif any(k in search_text for k in ["light", "lamp", "street illumination", "streetlight", "bulb"]):
        fuzzy_detected = "broken_streetlight"
    elif any(k in search_text for k in ["water", "leak", "pipe", "burst", "flooding"]):
        fuzzy_detected = "water_leakage"
    elif any(k in search_text for k in ["road", "pavement", "asphalt", "cracks", "surface"]):
        fuzzy_detected = "road_damage"
    elif any(k in search_text for k in ["drain", "sewage", "clog", "block", "overflow"]):
        fuzzy_detected = "drainage_block"
    
    # Priority: fuzzy_detected from content > AI detection > User selection > Default
    if fuzzy_detected:
        detected_type = fuzzy_detected
        print(f"🎯 Content fuzzy mapping: {fuzzy_detected}")
    elif ai_detected and ai_detected != "other":
        detected_type = ai_detected
        print(f"🤖 Using AI detection: {ai_detected}")
    elif issue_type and issue_type != "other":
        detected_type = issue_type
        print(f"✅ Using user-selected type: {issue_type}")
    else:
        detected_type = "other"
        print(f"⚠️ Using default type: other")
    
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
            
            # Find Ward Engineer (Engineer or Official assigned to this ward)
            eng_result = await db.execute(
                select(User).where(
                    and_(
                        or_(
                            User.role == UserRole.ENGINEER,
                            User.role == UserRole.OFFICIAL
                        ),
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
        "phash": phash, # Store for persistent state warm-up
        "duplicate_detection": duplicate_info,
        "priority_override": priority_override_info,
        "anomaly_check": {
            "spam_score": anomaly_result["spam_score"],
            "warnings": anomaly_result.get("warnings", [])
        }
    }
    
    # Determine department - prefer AI recommendation over static mapping
    ai_department = ai_result.get("recommended_department")
    if ai_department and ai_department not in ("General", "General Administration", "Public Works", ""):
        department = ai_department
    else:
        department = _get_department_for_issue_type(issue_type_enum.value)
    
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
        assigned_at=assigned_at,
        department=department
    )
    
    db.add(issue)
    await db.commit()
    await db.refresh(issue)
    
    # Register this issue for future duplicate detection
    if image_data and phash:
        perceptual_hasher.register_with_phash(
            phash=phash,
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
    
    return create_issue_response(issue)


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
    # Order by created_at first to show newest issues, then by risk score for same timestamp
    query = query.order_by(Issue.created_at.desc(), Issue.risk_score.desc())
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


# NOTE: These /my/* routes MUST be defined BEFORE /{tracking_id} to avoid route conflicts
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


@router.get("/my/tasks")
async def get_my_tasks(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get issues assigned to the current official/engineer or in their ward."""
    user_role = current_user.get("role", "").lower()
    
    # Allow officials, engineers, and admins
    if user_role not in ["official", "admin", "engineer"]:
        raise HTTPException(status_code=403, detail="Official or Engineer access required")
    
    # Get user's ward assignment if any
    user_id = current_user["id"]
    user_result = await db.execute(select(User).where(User.id == user_id))
    user_obj = user_result.scalar_one_or_none()
    
    # Build query - get issues assigned to user OR in user's ward
    conditions = []
    
    # Issues directly assigned to this user
    conditions.append(Issue.assignee_id == user_id)
    
    # If user has assigned ward, also get issues in that ward
    if user_obj and user_obj.assigned_ward_id:
        conditions.append(Issue.ward_id == user_obj.assigned_ward_id)
    
    # Use OR to combine conditions
    query = select(Issue).where(or_(*conditions)).order_by(Issue.created_at.desc())
    
    result = await db.execute(query)
    issues = result.scalars().all()
    
    # Convert to response format with department info
    return [
        {
            "id": str(issue.id),
            "tracking_id": issue.tracking_id,
            "title": issue.title,
            "description": issue.description,
            "issue_type": issue.issue_type,
            "status": issue.status,
            "priority": issue.priority,
            "latitude": issue.latitude,
            "longitude": issue.longitude,
            "address": issue.address,
            "risk_score": issue.risk_score,
            "ai_analysis": issue.ai_analysis,
            "image_urls": issue.image_urls,
            "ipfs_hash": issue.ipfs_hash,
            "reporter_id": str(issue.reporter_id) if issue.reporter_id else None,
            "ward_id": str(issue.ward_id) if issue.ward_id else None,
            "created_at": issue.created_at.isoformat() if issue.created_at else None,
            "updated_at": issue.updated_at.isoformat() if issue.updated_at else None,
            "resolved_at": issue.resolved_at.isoformat() if issue.resolved_at else None,
            "department": _get_department_for_issue_type(issue.issue_type),
            "before_image": issue.image_urls[0] if issue.image_urls else None,
            "after_image": issue.resolution_image_urls[0] if issue.resolution_image_urls else None,
        }
        for issue in issues
    ]


@router.get("/ward/{ward_id}")
async def get_ward_issues(
    ward_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all issues for a specific ward (for engineers)."""
    user_role = current_user.get("role", "").lower()
    
    # Allow officials, engineers, and admins
    if user_role not in ["official", "admin", "engineer"]:
        raise HTTPException(status_code=403, detail="Official or Engineer access required")
    
    query = select(Issue).where(Issue.ward_id == ward_id).order_by(Issue.created_at.desc())
    result = await db.execute(query)
    issues = result.scalars().all()
    
    return [
        {
            "id": str(issue.id),
            "tracking_id": issue.tracking_id,
            "title": issue.title,
            "description": issue.description,
            "issue_type": issue.issue_type,
            "status": issue.status,
            "priority": issue.priority,
            "latitude": issue.latitude,
            "longitude": issue.longitude,
            "address": issue.address,
            "risk_score": issue.risk_score,
            "ai_analysis": issue.ai_analysis,
            "image_urls": issue.image_urls,
            "ipfs_hash": issue.ipfs_hash,
            "reporter_id": str(issue.reporter_id) if issue.reporter_id else None,
            "ward_id": str(issue.ward_id) if issue.ward_id else None,
            "created_at": issue.created_at.isoformat() if issue.created_at else None,
            "updated_at": issue.updated_at.isoformat() if issue.updated_at else None,
            "resolved_at": issue.resolved_at.isoformat() if issue.resolved_at else None,
            "department": _get_department_for_issue_type(issue.issue_type),
            "before_image": issue.image_urls[0] if issue.image_urls else None,
            "after_image": issue.resolution_image_urls[0] if issue.resolution_image_urls else None,
        }
        for issue in issues
    ]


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
    
    return create_issue_response(issue)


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
    
    # 5. Enhanced Analysis Response
    enhanced_comparison = {
        **comparison,
        "before_image_analysis": {
            "description": "Original issue state showing the problem area",
            "key_features": _analyze_before_image(issue.issue_type, issue.description)
        },
        "after_image_analysis": {
            "description": "Current state after resolution work",
            "improvements_detected": _analyze_improvements(comparison)
        },
        "detailed_differences": _generate_detailed_differences(comparison, issue.issue_type),
        "resolution_quality": _assess_resolution_quality(comparison),
        "next_steps": _get_next_steps(comparison)
    }
    
    # 6. Determine resolution status from AI verification
    is_resolved = comparison.get("resolved", False)
    quality_score = comparison.get("quality_score", 0)
    confidence = comparison.get("resolution_confidence", 0.0)
    completion_pct = comparison.get("completion_percentage", 0)
    requires_manual = comparison.get("requires_manual_review", False)
    
    # Always save the after image as proof
    after_image_filename = f"after_{tracking_id}_{after_image.filename}"
    after_save_dir = Path("uploads") / tracking_id
    after_save_dir.mkdir(parents=True, exist_ok=True)
    after_save_path = after_save_dir / after_image_filename
    
    await after_image.seek(0)
    after_content = await after_image.read()
    with open(after_save_path, "wb") as f:
        f.write(after_content)
    
    if not issue.resolution_image_urls:
        issue.resolution_image_urls = []
    issue.resolution_image_urls.append(f"/uploads/{tracking_id}/{after_image_filename}")
    
    # Record AI verification in DB
    if not issue.ai_analysis:
        issue.ai_analysis = {}
    issue.ai_analysis["resolution_verification"] = enhanced_comparison
    
    # If AI explicitly says NOT resolved (incomplete work) → reject
    if not is_resolved and not requires_manual:
        await db.commit()  # Save after image and verification data
        
        rejection_reasons = []
        if completion_pct > 0 and completion_pct < 100:
            rejection_reasons.append(f"Work is only {completion_pct}% complete - must be fully resolved")
        else:
            rejection_reasons.append("AI detected the issue is NOT fully resolved")
        if quality_score > 0 and quality_score < 5:
            rejection_reasons.append(f"Repair quality insufficient (score: {quality_score}/10)")
        
        return {
            "status": "rejected", 
            "message": "Resolution rejected - the issue is not fully resolved",
            "rejection_reasons": rejection_reasons,
            "comparison": enhanced_comparison,
            "issue_status": issue.status.value if hasattr(issue.status, 'value') else str(issue.status),
            "can_close": False,
            "blockchain_recorded": False,
            "recommendations": [
                "Ensure the issue is 100% completely resolved before resubmitting",
                "Retake the after image clearly showing the fully resolved area",
                "Add detailed notes explaining all resolution work performed"
            ]
        }
    
    # AI says resolved OR AI unavailable → mark as completed
    issue.status = IssueStatus.WORK_COMPLETED
    issue.resolved_at = datetime.utcnow()
    issue.resolution_notes = notes or comparison.get("technical_assessment", "Resolved - verified by engineer")
    
    # Record completion on blockchain with metadata
    tx_hash = await update_issue_status_on_chain(
        tracking_id, 
        issue.status.value,
        proof_hash=None
    )
    
    enhanced_comparison["blockchain_tx"] = tx_hash
    enhanced_comparison["blockchain_recorded"] = True
    enhanced_comparison["requires_manual_review"] = requires_manual
    issue.ai_analysis["resolution_verification"] = enhanced_comparison
    
    await db.commit()
    
    return {
        "status": "success",
        "message": "Task marked as completed" + (" (pending supervisor review)" if requires_manual else " and verified by AI"),
        "comparison": enhanced_comparison,
        "issue_status": "work_completed",
        "resolved_at": issue.resolved_at.isoformat(),
        "blockchain_tx": tx_hash,
        "blockchain_recorded": True,
        "quality_score": quality_score,
        "can_close": True
    }


def _analyze_before_image(issue_type: str, description: str) -> list:
    """Analyze what should be visible in the before image."""
    analysis_map = {
        "garbage_overflow": [
            "Visible accumulation of waste materials",
            "Overflowing garbage bins or scattered debris",
            "Unsanitary conditions affecting public health",
            "Potential environmental contamination"
        ],
        "pothole": [
            "Depression or crater in road surface",
            "Damaged asphalt or concrete pavement",
            "Potential vehicle damage risk",
            "Traffic safety hazard"
        ],
        "water_leakage": [
            "Visible water flow or pooling",
            "Damaged pipes or infrastructure",
            "Potential flooding or water waste",
            "Public safety concern"
        ],
        "broken_streetlight": [
            "Non-functional lighting fixture",
            "Damaged electrical components",
            "Reduced visibility and safety",
            "Public infrastructure failure"
        ],
        "drainage_block": [
            "Clogged or obstructed drainage system",
            "Standing water or sewage backup",
            "Potential flooding risk",
            "Public health hazard"
        ]
    }
    
    return analysis_map.get(issue_type, [
        "Reported civic infrastructure issue",
        "Public safety or health concern",
        "Infrastructure maintenance required",
        "Community impact visible"
    ])


def _analyze_improvements(comparison: dict) -> list:
    """Analyze what improvements are detected in the after image."""
    if not comparison.get("resolved", False):
        return ["No clear improvements detected", "Issue may still be present", "Further work may be required"]
    
    quality_score = comparison.get("quality_score", 0)
    
    if quality_score >= 8:
        return [
            "Excellent resolution work completed",
            "Area appears fully restored",
            "Professional quality repair/cleanup",
            "No visible remnants of original issue"
        ]
    elif quality_score >= 6:
        return [
            "Good resolution work completed", 
            "Significant improvement visible",
            "Issue appears to be addressed",
            "Minor follow-up may be beneficial"
        ]
    elif quality_score >= 4:
        return [
            "Moderate improvement detected",
            "Some resolution work visible",
            "Issue partially addressed",
            "Additional work may be needed"
        ]
    else:
        return [
            "Minimal improvement detected",
            "Resolution work unclear",
            "Issue may not be fully resolved",
            "Recommend manual inspection"
        ]


def _generate_detailed_differences(comparison: dict, issue_type: str) -> dict:
    """Generate detailed analysis of differences between before and after images."""
    base_differences = {
        "visual_changes": [],
        "resolution_indicators": [],
        "quality_assessment": "",
        "confidence_level": comparison.get("resolution_confidence", 0.0)
    }
    
    if comparison.get("resolved", False):
        quality_score = comparison.get("quality_score", 0)
        
        if issue_type == "garbage_overflow":
            base_differences["visual_changes"] = [
                "Waste materials removed from area",
                "Surface cleaned and sanitized", 
                "Bins emptied or replaced",
                "Area restored to clean state"
            ]
            base_differences["resolution_indicators"] = [
                "No visible garbage or debris",
                "Clean surface area",
                "Proper waste management visible"
            ]
        elif issue_type == "pothole":
            base_differences["visual_changes"] = [
                "Road surface repaired and leveled",
                "New asphalt or concrete applied",
                "Smooth driving surface restored",
                "Traffic safety improved"
            ]
            base_differences["resolution_indicators"] = [
                "Level road surface",
                "No visible depressions",
                "Proper road markings if applicable"
            ]
        else:
            base_differences["visual_changes"] = [
                "Issue area shows improvement",
                "Infrastructure appears functional",
                "Safety concerns addressed",
                "Public access restored"
            ]
            base_differences["resolution_indicators"] = [
                "Visible repair work",
                "Functional infrastructure",
                "Safe public access"
            ]
        
        if quality_score >= 8:
            base_differences["quality_assessment"] = "Excellent - Professional quality resolution"
        elif quality_score >= 6:
            base_differences["quality_assessment"] = "Good - Satisfactory resolution work"
        elif quality_score >= 4:
            base_differences["quality_assessment"] = "Fair - Adequate resolution with room for improvement"
        else:
            base_differences["quality_assessment"] = "Poor - Resolution quality needs improvement"
    
    else:
        base_differences["visual_changes"] = ["No significant changes detected"]
        base_differences["resolution_indicators"] = ["Issue appears unresolved"]
        base_differences["quality_assessment"] = "Unresolved - No clear resolution work visible"
    
    return base_differences


def _assess_resolution_quality(comparison: dict) -> dict:
    """Assess the overall quality of the resolution work."""
    quality_score = comparison.get("quality_score", 0)
    resolved = comparison.get("resolved", False)
    confidence = comparison.get("resolution_confidence", 0.0)
    
    assessment = {
        "overall_rating": "Unresolved",
        "score": quality_score,
        "confidence": confidence,
        "grade": "F",
        "meets_standards": False
    }
    
    if resolved:
        if quality_score >= 9:
            assessment.update({
                "overall_rating": "Exceptional",
                "grade": "A+",
                "meets_standards": True
            })
        elif quality_score >= 8:
            assessment.update({
                "overall_rating": "Excellent", 
                "grade": "A",
                "meets_standards": True
            })
        elif quality_score >= 7:
            assessment.update({
                "overall_rating": "Good",
                "grade": "B",
                "meets_standards": True
            })
        elif quality_score >= 6:
            assessment.update({
                "overall_rating": "Satisfactory",
                "grade": "C",
                "meets_standards": True
            })
        elif quality_score >= 4:
            assessment.update({
                "overall_rating": "Needs Improvement",
                "grade": "D",
                "meets_standards": False
            })
        else:
            assessment.update({
                "overall_rating": "Poor",
                "grade": "F",
                "meets_standards": False
            })
    
    return assessment


def _get_next_steps(comparison: dict) -> list:
    """Get recommended next steps based on resolution analysis."""
    if comparison.get("resolved", False):
        quality_score = comparison.get("quality_score", 0)
        
        if quality_score >= 8:
            return [
                "✅ Issue successfully resolved",
                "✅ Quality meets municipal standards", 
                "✅ Ready for ticket closure",
                "📋 Update public records",
                "📧 Notify reporter of completion"
            ]
        elif quality_score >= 6:
            return [
                "✅ Issue resolved satisfactorily",
                "⚠️ Minor follow-up recommended",
                "✅ Ready for ticket closure",
                "📋 Schedule follow-up inspection in 30 days"
            ]
        else:
            return [
                "⚠️ Resolution needs improvement",
                "🔄 Consider additional work",
                "📋 Schedule re-inspection",
                "❌ Do not close ticket yet"
            ]
    else:
        return [
            "❌ Issue not resolved",
            "🔄 Additional work required",
            "📋 Schedule contractor follow-up",
            "📧 Notify supervisor",
            "❌ Keep ticket open"
        ]


@router.post("/{tracking_id}/close")
async def close_issue(
    tracking_id: str,
    closure_notes: Optional[str] = Form(None),
    gst_bill: Optional[UploadFile] = File(None),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Close a resolved issue ticket with automatic disbursement calculation (admin/official only).
    
    Enhanced with Smart Budget Management:
    - Processes GST bill for cost analysis
    - Calculates automatic disbursement using AI
    - Maintains backward compatibility
    """
    from app.services.budget_analysis import BudgetAnalysisService
    from app.services.fund_disbursement import FundDisbursementService
    import base64
    
    # Check permissions
    if current_user.get("role") not in ["official", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only officials and admins can close tickets"
        )
    
    # Fetch issue
    result = await db.execute(select(Issue).where(Issue.tracking_id == tracking_id))
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")
    
    # Check if issue can be closed
    if issue.status not in [IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED]:
        raise HTTPException(
            status_code=400, 
            detail=f"Cannot close issue with status '{issue.status}'. Issue must be resolved first."
        )
    
    # Initialize services for disbursement calculation
    budget_service = BudgetAnalysisService()
    disbursement_service = FundDisbursementService()
    
    # Process GST bill if provided for AI-powered cost analysis
    gst_analysis = None
    disbursement_result = None
    
    if gst_bill and gst_bill.content_type and (
        gst_bill.content_type.startswith("image/") or 
        gst_bill.content_type == "application/pdf"
    ):
        try:
            # Read and encode GST bill
            gst_content = await gst_bill.read()
            gst_base64 = base64.b64encode(gst_content).decode('utf-8')
            
            # Save GST bill for record keeping
            gst_save_dir = Path("uploads") / tracking_id
            gst_save_dir.mkdir(parents=True, exist_ok=True)
            gst_filename = f"gst_bill_{tracking_id}_{gst_bill.filename}"
            gst_save_path = gst_save_dir / gst_filename
            
            with open(gst_save_path, "wb") as f:
                f.write(gst_content)
            
            # Analyze GST bill using AI for cost extraction
            gst_analysis = await _analyze_gst_bill(gst_base64, issue.issue_type)
            
            # Prepare ticket data for disbursement calculation
            ticket_data = {
                "issue_id": str(issue.id),
                "tracking_id": issue.tracking_id,
                "issue_type": issue.issue_type,
                "severity": _extract_severity_from_ai_analysis(issue.ai_analysis),
                "location_type": _determine_location_type(issue.latitude, issue.longitude),
                "department": _determine_department(issue.issue_type),
                "status": issue.status.value,
                "gst_analysis": gst_analysis,
                "ai_confidence": issue.ai_analysis.get("confidence", 0.8) if issue.ai_analysis else 0.8
            }
            
            # Get before/after images for quality assessment
            before_image = None
            after_image = None
            
            if issue.image_urls:
                # Get before image (first image from original report)
                before_image_path = Path(issue.image_urls[0].lstrip('/'))
                if before_image_path.exists():
                    with open(before_image_path, "rb") as f:
                        before_image = base64.b64encode(f.read()).decode('utf-8')
            
            if hasattr(issue, 'resolution_image_urls') and issue.resolution_image_urls:
                # Get after image (from resolution)
                after_image_path = Path(issue.resolution_image_urls[0].lstrip('/'))
                if after_image_path.exists():
                    with open(after_image_path, "rb") as f:
                        after_image = base64.b64encode(f.read()).decode('utf-8')
            
            # Calculate disbursement amount using AI analysis
            disbursement_calculation = await budget_service.calculate_disbursement_amount(
                ticket_data=ticket_data,
                before_image=before_image,
                after_image=after_image
            )
            
            # Process automatic disbursement if calculation is confident
            if disbursement_calculation.confidence_score >= 0.7 and disbursement_calculation.governance_compliance:
                disbursement_result = await disbursement_service.process_automatic_disbursement(
                    issue_id=str(issue.id),
                    calculated_amount=disbursement_calculation.amount,
                    ticket_data=ticket_data,
                    verification_images={"before": before_image, "after": after_image} if before_image and after_image else None
                )
            
        except Exception as e:
            print(f"GST bill processing failed: {e}")
            # Continue with ticket closure even if disbursement fails
            gst_analysis = {"error": f"GST processing failed: {str(e)}"}
    
    # Close the issue (maintain backward compatibility)
    old_status = issue.status
    issue.status = IssueStatus.VERIFIED_RESOLVED
    issue.resolved_at = issue.resolved_at or datetime.utcnow()
    issue.resolution_verified = True
    
    if closure_notes:
        issue.resolution_notes = f"{issue.resolution_notes or ''}\n\nClosure Notes: {closure_notes}".strip()
    
    # Record closure in AI analysis with disbursement information
    if not issue.ai_analysis:
        issue.ai_analysis = {}
    
    issue.ai_analysis["ticket_closure"] = {
        "closed_by": current_user.get("name", "Unknown"),
        "closed_by_id": current_user["id"],
        "closed_at": datetime.utcnow().isoformat(),
        "closure_notes": closure_notes,
        "previous_status": old_status.value,
        "gst_analysis": gst_analysis,
        "disbursement_calculation": disbursement_calculation.__dict__ if disbursement_calculation else None,
        "disbursement_result": disbursement_result.__dict__ if disbursement_result else None
    }
    
    await db.commit()
    
    # Update blockchain
    try:
        await update_issue_status_on_chain(tracking_id, issue.status.value)
    except Exception as e:
        print(f"Blockchain update failed: {e}")
    
    # Prepare response with disbursement information
    response = {
        "status": "success",
        "message": "Issue ticket closed successfully",
        "tracking_id": tracking_id,
        "closed_at": issue.resolved_at.isoformat(),
        "closed_by": current_user.get("name", "Unknown"),
        "final_status": issue.status.value
    }
    
    # Add disbursement information if available
    if disbursement_result:
        response["disbursement"] = {
            "processed": disbursement_result.success,
            "amount": disbursement_result.amount,
            "status": disbursement_result.status,
            "transaction_hash": disbursement_result.transaction_hash,
            "requires_manual_review": disbursement_result.requires_manual_review,
            "confidence_score": disbursement_result.confidence_score
        }
        
        if not disbursement_result.success:
            response["disbursement"]["error"] = disbursement_result.error_message
    
    if gst_analysis and "error" not in gst_analysis:
        response["gst_analysis"] = {
            "processed": True,
            "total_amount": gst_analysis.get("total_amount", 0),
            "gst_number": gst_analysis.get("gst_number", ""),
            "confidence": gst_analysis.get("confidence", 0)
        }
    
    return response


def _get_department_for_issue_type(issue_type: str) -> str:
    """Map issue type to responsible department."""
    department_map = {
        "pothole": "Roads & Infrastructure",
        "road_damage": "Roads & Infrastructure", 
        "broken_streetlight": "Electrical Department",
        "open_manhole": "Sewage & Drainage",
        "drainage_block": "Sewage & Drainage",
        "garbage_overflow": "Sanitation Department",
        "water_leakage": "Water Supply",
        "illegal_construction": "Town Planning",
        "encroachment": "Town Planning",
        "noise_pollution": "Environmental Department",
        "air_pollution": "Environmental Department",
        "other": "General Administration",
    }
    return department_map.get(issue_type.lower(), "General Administration")


# ============ Smart Budget Management Helper Functions ============

async def _analyze_gst_bill(gst_base64: str, issue_type: str) -> Dict[str, Any]:
    """
    Analyze GST bill using AI to extract cost information and GST details.
    
    This function uses Gemini Vision AI to analyze uploaded GST bills and extract:
    - GST number and vendor details
    - Total amount and tax breakdown
    - Item-wise costs if available
    - Confidence score for the analysis
    
    Args:
        gst_base64: Base64 encoded GST bill image/PDF
        issue_type: Type of civic issue for context
        
    Returns:
        Dict containing extracted GST information and cost analysis
    """
    try:
        from app.services.ai_vision import analyze_with_gemini
        
        # Prepare prompt for GST bill analysis
        gst_analysis_prompt = f"""
        Analyze this GST bill/invoice for a {issue_type} civic issue repair work.
        
        Extract the following information:
        1. GST Number (GSTIN) of the vendor
        2. Vendor name and address
        3. Total amount (including GST)
        4. GST amount breakdown (CGST, SGST, IGST)
        5. Base amount (before GST)
        6. Item-wise breakdown if available
        7. Invoice date and number
        8. Any labor, material, or equipment costs mentioned
        
        Provide response in JSON format with:
        - "gst_number": GST number of vendor
        - "vendor_name": Name of the vendor
        - "vendor_address": Vendor address
        - "invoice_number": Invoice/bill number
        - "invoice_date": Date of invoice
        - "total_amount": Total amount including GST
        - "base_amount": Amount before GST
        - "gst_breakdown": Object with CGST, SGST, IGST amounts
        - "item_breakdown": Array of items with costs
        - "labor_cost": Labor cost if mentioned separately
        - "material_cost": Material cost if mentioned separately
        - "equipment_cost": Equipment cost if mentioned separately
        - "confidence": Confidence score 0.0-1.0 for extraction accuracy
        - "currency": Currency (should be INR)
        - "is_valid_gst_bill": Boolean indicating if this is a valid GST bill
        
        If any information is not clearly visible, use null for that field.
        """
        
        # Analyze using Gemini Vision
        analysis_result = await analyze_with_gemini(
            image_data=gst_base64,
            prompt=gst_analysis_prompt,
            model="gemini-2.0-flash-exp"
        )
        
        if analysis_result and "analysis" in analysis_result:
            try:
                import json
                # Try to parse JSON response
                gst_data = json.loads(analysis_result["analysis"])
                
                # Validate and enhance the extracted data
                enhanced_gst_data = _validate_and_enhance_gst_data(gst_data, issue_type)
                
                return enhanced_gst_data
                
            except json.JSONDecodeError:
                # If JSON parsing fails, create structured response from text
                return _extract_gst_info_from_text(analysis_result["analysis"], issue_type)
        
        # Fallback if Gemini analysis fails
        return {
            "error": "GST bill analysis failed",
            "confidence": 0.0,
            "is_valid_gst_bill": False,
            "fallback_used": True
        }
        
    except Exception as e:
        return {
            "error": f"GST analysis error: {str(e)}",
            "confidence": 0.0,
            "is_valid_gst_bill": False,
            "exception": True
        }


def _validate_and_enhance_gst_data(gst_data: Dict[str, Any], issue_type: str) -> Dict[str, Any]:
    """
    Validate and enhance extracted GST data with municipal guidelines.
    
    Args:
        gst_data: Raw GST data extracted from AI analysis
        issue_type: Type of civic issue for validation context
        
    Returns:
        Enhanced and validated GST data
    """
    try:
        # Validate GST number format (15 digits)
        gst_number = gst_data.get("gst_number", "")
        if gst_number and len(gst_number.replace(" ", "")) == 15:
            gst_data["gst_number_valid"] = True
        else:
            gst_data["gst_number_valid"] = False
        
        # Validate amounts
        total_amount = gst_data.get("total_amount", 0)
        base_amount = gst_data.get("base_amount", 0)
        
        if isinstance(total_amount, str):
            total_amount = float(total_amount.replace(",", "").replace("₹", "").strip())
            gst_data["total_amount"] = total_amount
            
        if isinstance(base_amount, str):
            base_amount = float(base_amount.replace(",", "").replace("₹", "").strip())
            gst_data["base_amount"] = base_amount
        
        # Calculate GST percentage
        if total_amount > 0 and base_amount > 0:
            gst_percentage = ((total_amount - base_amount) / base_amount) * 100
            gst_data["gst_percentage"] = round(gst_percentage, 2)
        
        # Add municipal validation flags
        gst_data["municipal_validation"] = {
            "amount_reasonable": _validate_amount_reasonableness(total_amount, issue_type),
            "vendor_registered": gst_data.get("gst_number_valid", False),
            "invoice_format_valid": _validate_invoice_format(gst_data),
            "cost_breakdown_available": bool(gst_data.get("item_breakdown"))
        }
        
        # Enhance confidence score based on validation
        original_confidence = gst_data.get("confidence", 0.5)
        validation_score = sum(gst_data["municipal_validation"].values()) / 4
        gst_data["enhanced_confidence"] = (original_confidence + validation_score) / 2
        
        return gst_data
        
    except Exception as e:
        gst_data["validation_error"] = str(e)
        return gst_data


def _extract_gst_info_from_text(analysis_text: str, issue_type: str) -> Dict[str, Any]:
    """
    Extract GST information from text analysis when JSON parsing fails.
    
    Args:
        analysis_text: Text analysis from AI
        issue_type: Type of civic issue
        
    Returns:
        Structured GST data extracted from text
    """
    import re
    
    gst_data = {
        "extraction_method": "text_parsing",
        "confidence": 0.3,  # Lower confidence for text parsing
        "is_valid_gst_bill": False
    }
    
    try:
        # Extract GST number using regex
        gst_pattern = r'[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}'
        gst_match = re.search(gst_pattern, analysis_text)
        if gst_match:
            gst_data["gst_number"] = gst_match.group()
            gst_data["gst_number_valid"] = True
            gst_data["is_valid_gst_bill"] = True
        
        # Extract amounts using regex
        amount_patterns = [
            r'₹\s*([0-9,]+\.?[0-9]*)',
            r'Rs\.?\s*([0-9,]+\.?[0-9]*)',
            r'INR\s*([0-9,]+\.?[0-9]*)'
        ]
        
        amounts = []
        for pattern in amount_patterns:
            matches = re.findall(pattern, analysis_text)
            for match in matches:
                try:
                    amount = float(match.replace(",", ""))
                    amounts.append(amount)
                except ValueError:
                    continue
        
        if amounts:
            gst_data["total_amount"] = max(amounts)  # Assume highest amount is total
            gst_data["confidence"] = 0.5
        
        return gst_data
        
    except Exception as e:
        gst_data["text_parsing_error"] = str(e)
        return gst_data


def _validate_amount_reasonableness(amount: float, issue_type: str) -> bool:
    """
    Validate if the GST bill amount is reasonable for the issue type.
    
    Args:
        amount: Total amount from GST bill
        issue_type: Type of civic issue
        
    Returns:
        Boolean indicating if amount is reasonable
    """
    # Define reasonable amount ranges for different issue types
    reasonable_ranges = {
        "pothole": (1000, 25000),
        "open_manhole": (5000, 50000),
        "water_leakage": (2000, 35000),
        "broken_streetlight": (500, 15000),
        "garbage_overflow": (500, 10000),
        "road_damage": (5000, 75000),
        "drainage_block": (1000, 30000),
        "illegal_construction": (10000, 100000),
        "encroachment": (2000, 40000),
        "other": (500, 25000)
    }
    
    min_amount, max_amount = reasonable_ranges.get(issue_type, reasonable_ranges["other"])
    return min_amount <= amount <= max_amount


def _validate_invoice_format(gst_data: Dict[str, Any]) -> bool:
    """
    Validate if the invoice has proper GST format.
    
    Args:
        gst_data: Extracted GST data
        
    Returns:
        Boolean indicating if invoice format is valid
    """
    required_fields = ["gst_number", "vendor_name", "total_amount", "invoice_number"]
    return all(gst_data.get(field) for field in required_fields)


def _extract_severity_from_ai_analysis(ai_analysis: Dict[str, Any]) -> str:
    """
    Extract severity level from existing AI analysis.
    
    Args:
        ai_analysis: AI analysis data from issue
        
    Returns:
        Severity level string
    """
    if not ai_analysis:
        return "medium"
    
    # Check for severity in various possible fields
    severity_fields = ["severity", "severity_assessment", "priority", "urgency"]
    
    for field in severity_fields:
        if field in ai_analysis:
            severity = str(ai_analysis[field]).lower()
            if severity in ["critical", "high", "medium", "low"]:
                return severity
    
    # Default to medium if not found
    return "medium"


def _determine_location_type(latitude: float, longitude: float) -> str:
    """
    Determine location type based on coordinates.
    
    Args:
        latitude: Latitude coordinate
        longitude: Longitude coordinate
        
    Returns:
        Location type string
    """
    # This is a simplified implementation
    # In production, this would use GIS data to determine location type
    
    # For Mumbai coordinates (rough approximation)
    if 19.0 <= latitude <= 19.3 and 72.7 <= longitude <= 73.0:
        # Central Mumbai - likely commercial
        if 18.9 <= latitude <= 19.1:
            return "commercial"
        else:
            return "residential"
    
    # Default to residential
    return "residential"


def _determine_department(issue_type: str) -> str:
    """
    Determine responsible department based on issue type.
    
    Args:
        issue_type: Type of civic issue
        
    Returns:
        Department name string
    """
    department_mapping = {
        "pothole": "PWD",
        "road_damage": "PWD",
        "open_manhole": "PWD",
        "water_leakage": "Water",
        "broken_streetlight": "Electrical",
        "garbage_overflow": "Sanitation",
        "drainage_block": "PWD",
        "illegal_construction": "PWD",
        "encroachment": "PWD"
    }
    
    return department_mapping.get(issue_type, "General")
