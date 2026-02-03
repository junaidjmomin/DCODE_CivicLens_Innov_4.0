"""
CivicLens Blockchain Router

Smart contract interactions and blockchain verification.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.issue import Issue
from app.models.fund import Fund, FundStatus
from app.services.blockchain_service import (
    record_issue_on_chain,
    verify_transaction,
    get_issue_history,
    release_funds
)

router = APIRouter()


# ============ Pydantic Schemas ============

class TransactionRecord(BaseModel):
    """Blockchain transaction record."""
    tx_hash: str
    block_number: int
    timestamp: datetime
    action: str
    data: dict


class BlockchainVerification(BaseModel):
    """Blockchain verification result."""
    is_valid: bool
    tx_hash: str
    block_confirmations: int
    recorded_at: datetime
    data_hash: str


class FundReleaseRequest(BaseModel):
    """Fund release request."""
    issue_tracking_id: str
    verification_image_url: str
    verification_notes: Optional[str] = None


class FundReleaseResponse(BaseModel):
    """Fund release response."""
    fund_reference: str
    released_amount: float
    tx_hash: str
    status: str


class IssueBlockchainHistory(BaseModel):
    """Issue blockchain history."""
    tracking_id: str
    creation_tx: Optional[str]
    resolution_tx: Optional[str]
    fund_txs: List[str]
    history: List[TransactionRecord]


# ============ Endpoints ============

@router.get("/verify/{tx_hash}", response_model=BlockchainVerification)
async def verify_blockchain_transaction(
    tx_hash: str
):
    """
    Verify a blockchain transaction.
    """
    result = await verify_transaction(tx_hash)
    
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Transaction not found or not yet confirmed"
        )
    
    return BlockchainVerification(
        is_valid=result["is_valid"],
        tx_hash=tx_hash,
        block_confirmations=result["confirmations"],
        recorded_at=result["timestamp"],
        data_hash=result["data_hash"]
    )


@router.get("/issue/{tracking_id}/history", response_model=IssueBlockchainHistory)
async def get_issue_blockchain_history(
    tracking_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get complete blockchain history for an issue.
    """
    result = await db.execute(
        select(Issue).where(Issue.tracking_id == tracking_id)
    )
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found"
        )
    
    # Get blockchain history
    history = await get_issue_history(str(issue.id))
    
    # Get fund transactions
    fund_result = await db.execute(
        select(Fund).where(Fund.issue_id == issue.id)
    )
    fund = fund_result.scalar_one_or_none()
    
    fund_txs = []
    if fund:
        if fund.escrow_tx_hash:
            fund_txs.append(fund.escrow_tx_hash)
        if fund.release_tx_hash:
            fund_txs.append(fund.release_tx_hash)
        if fund.completion_tx_hash:
            fund_txs.append(fund.completion_tx_hash)
    
    return IssueBlockchainHistory(
        tracking_id=tracking_id,
        creation_tx=issue.blockchain_tx_create,
        resolution_tx=issue.blockchain_tx_resolve,
        fund_txs=fund_txs,
        history=[
            TransactionRecord(
                tx_hash=h["tx_hash"],
                block_number=h["block_number"],
                timestamp=h["timestamp"],
                action=h["action"],
                data=h["data"]
            )
            for h in history
        ]
    )


@router.post("/fund/release", response_model=FundReleaseResponse)
async def release_fund_for_issue(
    request: FundReleaseRequest,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Release funds after work verification (officials only).
    
    - Requires geo-verified proof of work
    - Updates smart contract
    - Records on blockchain
    """
    if current_user.get("role") not in ["official", "admin"]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only officials can release funds"
        )
    
    # Get issue
    result = await db.execute(
        select(Issue).where(Issue.tracking_id == request.issue_tracking_id)
    )
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found"
        )
    
    # Get fund allocation
    fund_result = await db.execute(
        select(Fund).where(Fund.issue_id == issue.id)
    )
    fund = fund_result.scalar_one_or_none()
    
    if not fund:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No fund allocation found for this issue"
        )
    
    if fund.status == FundStatus.RELEASED:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Funds already released"
        )
    
    # Release funds via smart contract
    release_result = await release_funds(
        fund_reference=fund.fund_reference,
        amount=fund.approved_amount,
        verification_image=request.verification_image_url
    )
    
    # Update fund record
    fund.status = FundStatus.RELEASED
    fund.released_amount = fund.approved_amount
    fund.release_tx_hash = release_result["tx_hash"]
    fund.released_at = datetime.utcnow()
    fund.work_verification_image = request.verification_image_url
    fund.verified_by = current_user["id"]
    fund.verification_timestamp = datetime.utcnow()
    
    if request.verification_notes:
        fund.audit_notes = request.verification_notes
    
    await db.commit()
    
    return FundReleaseResponse(
        fund_reference=fund.fund_reference,
        released_amount=fund.released_amount,
        tx_hash=release_result["tx_hash"],
        status=fund.status.value
    )


@router.get("/audit/{tracking_id}")
async def get_audit_trail(
    tracking_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get complete audit trail for RTI compliance.
    
    Returns all recorded actions with blockchain verification.
    """
    result = await db.execute(
        select(Issue).where(Issue.tracking_id == tracking_id)
    )
    issue = result.scalar_one_or_none()
    
    if not issue:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Issue not found"
        )
    
    # Get all updates
    from app.models.fund import IssueUpdate
    updates_result = await db.execute(
        select(IssueUpdate)
        .where(IssueUpdate.issue_id == issue.id)
        .order_by(IssueUpdate.created_at.asc())
    )
    updates = updates_result.scalars().all()
    
    # Get fund info
    fund_result = await db.execute(
        select(Fund).where(Fund.issue_id == issue.id)
    )
    fund = fund_result.scalar_one_or_none()
    
    return {
        "tracking_id": tracking_id,
        "issue_details": {
            "type": issue.issue_type.value,
            "status": issue.status.value,
            "priority": issue.priority.value,
            "created_at": issue.created_at.isoformat(),
            "resolved_at": issue.resolved_at.isoformat() if issue.resolved_at else None,
            "blockchain_tx_create": issue.blockchain_tx_create,
            "blockchain_tx_resolve": issue.blockchain_tx_resolve,
            "ipfs_hash": issue.ipfs_hash
        },
        "timeline": [
            {
                "action": update.action,
                "old_value": update.old_value,
                "new_value": update.new_value,
                "comment": update.comment,
                "timestamp": update.created_at.isoformat(),
                "blockchain_tx": update.blockchain_tx
            }
            for update in updates
        ],
        "fund_details": {
            "fund_reference": fund.fund_reference,
            "approved_amount": fund.approved_amount,
            "released_amount": fund.released_amount,
            "status": fund.status.value,
            "escrow_tx": fund.escrow_tx_hash,
            "release_tx": fund.release_tx_hash
        } if fund else None,
        "generated_at": datetime.utcnow().isoformat(),
        "compliance": {
            "rti_ready": True,
            "dpdp_compliant": True
        }
    }


@router.get("/contracts/status")
async def get_contract_status():
    """
    Get status of deployed smart contracts on Sepolia.
    """
    from app.services.blockchain_service import (
        w3, 
        ISSUE_LIFECYCLE_ADDRESS, 
        FUND_RELEASE_ADDRESS, 
        AUDIT_REGISTRY_ADDRESS,
        is_blockchain_configured
    )
    
    # Check if Web3 is connected
    connected = False
    block_number = 0
    try:
        connected = w3.is_connected()
        if connected:
            block_number = w3.eth.block_number
    except:
        pass
    
    return {
        "network": "Sepolia Testnet",
        "chain_id": 11155111,
        "connected": connected,
        "current_block": block_number,
        "configured": is_blockchain_configured(),
        "contracts": {
            "issue_lifecycle": {
                "address": ISSUE_LIFECYCLE_ADDRESS,
                "explorer": f"https://sepolia.etherscan.io/address/{ISSUE_LIFECYCLE_ADDRESS}"
            },
            "fund_release": {
                "address": FUND_RELEASE_ADDRESS,
                "explorer": f"https://sepolia.etherscan.io/address/{FUND_RELEASE_ADDRESS}"
            },
            "audit_registry": {
                "address": AUDIT_REGISTRY_ADDRESS,
                "explorer": f"https://sepolia.etherscan.io/address/{AUDIT_REGISTRY_ADDRESS}"
            }
        }
    }
