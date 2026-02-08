from fastapi import APIRouter, Depends, Query, HTTPException, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from pydantic import BaseModel
from datetime import datetime
from pathlib import Path

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.fund import Fund, FundStatus
from app.models.issue import Issue

router = APIRouter()

class FundSchema(BaseModel):
    id: str
    fund_reference: str
    issue_id: str
    issue_tracking_id: Optional[str]
    estimated_amount: float
    approved_amount: Optional[float]
    released_amount: float
    status: str
    contractor_name: Optional[str]
    gst_number: Optional[str]
    bill_date: Optional[datetime]
    bill_issue_type: Optional[str]
    bill_total_amount: Optional[float]
    bill_tax_amount: Optional[float]
    bill_items: Optional[list]
    bill_image_url: Optional[str]
    escrow_tx_hash: Optional[str]
    release_tx_hash: Optional[str]
    created_at: datetime
    released_at: Optional[datetime]

    class Config:
        from_attributes = True

@router.get("/", response_model=List[FundSchema])
async def list_funds(
    status: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """List all fund allocations."""
    query = select(Fund, Issue.tracking_id).join(Issue, Fund.issue_id == Issue.id)
    
    if status:
        query = query.where(Fund.status == status)
        
    result = await db.execute(query.order_by(Fund.created_at.desc()))
    rows = result.all()
    
    funds = []
    for fund_obj, tracking_id in rows:
        fund_dict = FundSchema.from_orm(fund_obj)
        fund_dict.issue_tracking_id = tracking_id
        funds.append(fund_dict)
        
    return funds

@router.get("/stats")
async def get_fund_stats(
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """Get overall fund management statistics."""
    # Total allocated
    total_result = await db.execute(select(func.sum(Fund.approved_amount)))
    total_allocated = total_result.scalar() or 0.0
    
    # Total released
    released_result = await db.execute(select(func.sum(Fund.released_amount)))
    total_released = released_result.scalar() or 0.0
    
    # Count in escrow
    escrow_result = await db.execute(select(func.count(Fund.id)).where(Fund.status == "escrowed"))
    in_escrow_count = escrow_result.scalar() or 0
    
    return {
        "total_allocated": total_allocated,
        "total_released": total_released,
        "in_escrow_count": in_escrow_count,
        "verification_rate": 100.0  # Constant for demo
    }

@router.post("/upload-bill")
async def upload_bill(
    issue_tracking_id: str = Form(...),
    bill_file: UploadFile = File(...),
    amount: Optional[float] = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Upload and AI-analyze a contractor bill.
    Creates a fund request in the system.
    """
    from app.services.ai_vision import analyze_bill
    import uuid

    # 1. Fetch issue
    issue_result = await db.execute(select(Issue).where(Issue.tracking_id == issue_tracking_id))
    issue = issue_result.scalar_one_or_none()
    if not issue:
        raise HTTPException(status_code=404, detail="Issue not found")

    # 2. Analyze bill with AI
    bill_content = await bill_file.read()
    audit_data = await analyze_bill(bill_content)

    # Save bill image for audit trail
    bill_dir = Path("uploads") / "bills" / issue_tracking_id
    bill_dir.mkdir(parents=True, exist_ok=True)
    bill_path = bill_dir / (bill_file.filename or "bill.jpg")
    with open(bill_path, "wb") as f:
        f.write(bill_content)
    bill_image_url = f"/uploads/bills/{issue_tracking_id}/{bill_path.name}"

    # 3. Create or Update Fund record
    fund_result = await db.execute(select(Fund).where(Fund.issue_id == issue.id))
    fund = fund_result.scalar_one_or_none()

    if not fund:
        fund = Fund(
            fund_reference=f"FND-{datetime.now().year}-{str(uuid.uuid4())[:8].upper()}",
            issue_id=issue.id,
            estimated_amount=issue.risk_score * 1000, # Initial estimation
            status="audit_pending"
        )
        db.add(fund)

    # Update with AI extracted details
    total_amount = amount if amount is not None else audit_data.get("total_amount", 0.0)
    fund.contractor_name = audit_data.get("contractor_name", "Unknown Contractor")
    fund.gst_number = audit_data.get("gst_number", "N/A")
    fund.approved_amount = total_amount
    fund.bill_total_amount = audit_data.get("total_amount", total_amount)
    fund.bill_tax_amount = audit_data.get("tax_amount", 0.0)
    fund.bill_issue_type = audit_data.get("issue_type") or issue.issue_type
    fund.bill_items = audit_data.get("items", [])
    fund.bill_image_url = bill_image_url
    if audit_data.get("date"):
        try:
            fund.bill_date = datetime.fromisoformat(audit_data["date"])
        except Exception:
            fund.bill_date = None
    fund.audit_notes = (
        f"AI Audit: GST {audit_data.get('gst_number', 'N/A')}. "
        f"Items: {len(audit_data.get('items', []))}. "
        f"Valid: {audit_data.get('is_valid', False)}"
    )
    fund.status = "audit_pending"
    
    # Auto-release funds on blockchain when a bill is uploaded
    release_tx = None
    if total_amount and total_amount > 0:
        from app.services.blockchain_service import release_funds
        release_result = await release_funds(
            fund_reference=fund.fund_reference,
            amount=total_amount,
            verification_image=bill_image_url
        )
        release_tx = release_result.get("tx_hash")
        fund.release_tx_hash = release_tx
        fund.released_amount = total_amount
        fund.status = "released"
        fund.released_at = datetime.utcnow()

    await db.commit()
    await db.refresh(fund)

    # 4. Broadcast real-time update to dashboard
    try:
        from app.services.websocket_service import broadcast_fund_tracking_update, broadcast_disbursement_update
        
        # Fundamental tracking update
        await broadcast_fund_tracking_update({
            "id": str(fund.id),
            "fund_reference": fund.fund_reference,
            "issue_tracking_id": issue_tracking_id,
            "status": fund.status,
            "amount": fund.released_amount or fund.approved_amount or fund.estimated_amount,
            "contractor": fund.contractor_name
        })
        
        # If funds were released, broadcast disbursement
        if release_tx:
            await broadcast_disbursement_update({
                "fund_reference": fund.fund_reference,
                "amount": fund.released_amount,
                "status": "released",
                "tx_hash": release_tx,
                "department": issue.department,
                "ward_id": str(issue.ward_id) if issue.ward_id else None
            })
    except Exception as e:
        print(f"⚠️ WebSocket broadcast failed: {e}")

    return {
        "status": "success",
        "fund_reference": fund.fund_reference,
        "audit_data": audit_data,
        "bill_image_url": bill_image_url,
        "release_tx_hash": release_tx,
        "released_amount": fund.released_amount,
        "message": "Bill uploaded, AI-audited, and funds released" if release_tx else "Bill uploaded and AI-audited successfully"
    }


@router.post("/{fund_id}/approve")
async def approve_fund(
    fund_id: str,
    approved_amount: float,
    notes: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
    current_user: dict = Depends(get_current_user)
):
    """
    Approve fund request and release amount.
    Administrators can edit the final approved amount.
    """
    if current_user.get("role") not in ["admin", "official"]:
        raise HTTPException(status_code=403, detail="Admin access required")

    result = await db.execute(select(Fund).where(Fund.id == fund_id))
    fund = result.scalar_one_or_none()
    
    if not fund:
        raise HTTPException(status_code=404, detail="Fund record not found")

    # Update fund details
    fund.approved_amount = approved_amount
    fund.released_amount = approved_amount
    fund.status = "released"
    fund.released_at = datetime.utcnow()
    
    # Simulate blockchain release tx
    import uuid
    fund.release_tx_hash = f"0x{uuid.uuid4().hex}{uuid.uuid4().hex}"[:66]

    await db.commit()
    await db.refresh(fund)

    # Broadcast approval to dashboards
    try:
        from app.services.websocket_service import broadcast_fund_tracking_update
        await broadcast_fund_tracking_update({
            "id": str(fund.id),
            "fund_reference": fund.fund_reference,
            "status": fund.status,
            "amount": fund.released_amount,
            "tx_hash": fund.release_tx_hash
        })
    except Exception as e:
        print(f"⚠️ WebSocket broadcast failed: {e}")

    return {
        "status": "success",
        "message": f"Fund {fund.fund_reference} approved for ₹{approved_amount}",
        "released_amount": fund.released_amount,
        "tx_hash": fund.release_tx_hash
    }
