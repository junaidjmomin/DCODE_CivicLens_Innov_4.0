"""
CivicLens Fund Disbursement Service

Handles fund disbursement operations for civic issues.
"""

import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
from dataclasses import dataclass
from enum import Enum


class DisbursementStatus(str, Enum):
    """Fund disbursement status."""
    PENDING = "pending"
    APPROVED = "approved"
    PROCESSING = "processing"
    COMPLETED = "completed"
    REJECTED = "rejected"
    FAILED = "failed"


class DisbursementType(str, Enum):
    """Type of disbursement."""
    REPAIR = "repair"
    MAINTENANCE = "maintenance"
    EMERGENCY = "emergency"
    CONTRACTOR = "contractor"
    MATERIALS = "materials"
    LABOR = "labor"


@dataclass
class DisbursementRequest:
    """Fund disbursement request details."""
    issue_id: str
    amount: float
    disbursement_type: DisbursementType
    description: str
    requested_by: str
    ward_id: Optional[str] = None


@dataclass
class DisbursementResult:
    """Result of a disbursement operation."""
    success: bool
    disbursement_id: Optional[str] = None
    message: str = ""
    transaction_hash: Optional[str] = None


class FundDisbursementService:
    """Service for handling fund disbursements."""
    
    def __init__(self, db_session=None):
        """Initialize the fund disbursement service."""
        self.db = db_session
        self._disbursements: Dict[str, Dict[str, Any]] = {}
    
    async def create_disbursement(
        self,
        request: DisbursementRequest
    ) -> DisbursementResult:
        """
        Create a new fund disbursement request.
        """
        try:
            disbursement_id = str(uuid.uuid4())
            
            disbursement = {
                "id": disbursement_id,
                "issue_id": request.issue_id,
                "amount": request.amount,
                "disbursement_type": request.disbursement_type.value,
                "description": request.description,
                "requested_by": request.requested_by,
                "ward_id": request.ward_id,
                "status": DisbursementStatus.PENDING.value,
                "created_at": datetime.utcnow().isoformat(),
                "updated_at": datetime.utcnow().isoformat()
            }
            
            self._disbursements[disbursement_id] = disbursement
            
            return DisbursementResult(
                success=True,
                disbursement_id=disbursement_id,
                message="Disbursement request created successfully"
            )
            
        except Exception as e:
            return DisbursementResult(
                success=False,
                message=f"Failed to create disbursement: {str(e)}"
            )
    
    async def approve_disbursement(
        self,
        disbursement_id: str,
        approved_by: str
    ) -> DisbursementResult:
        """
        Approve a pending disbursement request.
        """
        try:
            if disbursement_id not in self._disbursements:
                return DisbursementResult(
                    success=False,
                    message="Disbursement not found"
                )
            
            disbursement = self._disbursements[disbursement_id]
            
            if disbursement["status"] != DisbursementStatus.PENDING.value:
                return DisbursementResult(
                    success=False,
                    message=f"Cannot approve disbursement with status: {disbursement['status']}"
                )
            
            disbursement["status"] = DisbursementStatus.APPROVED.value
            disbursement["approved_by"] = approved_by
            disbursement["approved_at"] = datetime.utcnow().isoformat()
            disbursement["updated_at"] = datetime.utcnow().isoformat()
            
            return DisbursementResult(
                success=True,
                disbursement_id=disbursement_id,
                message="Disbursement approved successfully"
            )
            
        except Exception as e:
            return DisbursementResult(
                success=False,
                message=f"Failed to approve disbursement: {str(e)}"
            )
    
    async def process_disbursement(
        self,
        disbursement_id: str
    ) -> DisbursementResult:
        """
        Process an approved disbursement (trigger blockchain transaction).
        """
        try:
            if disbursement_id not in self._disbursements:
                return DisbursementResult(
                    success=False,
                    message="Disbursement not found"
                )
            
            disbursement = self._disbursements[disbursement_id]
            
            if disbursement["status"] != DisbursementStatus.APPROVED.value:
                return DisbursementResult(
                    success=False,
                    message=f"Cannot process disbursement with status: {disbursement['status']}"
                )
            
            disbursement["status"] = DisbursementStatus.PROCESSING.value
            disbursement["updated_at"] = datetime.utcnow().isoformat()
            
            # Simulate blockchain transaction
            transaction_hash = f"0x{uuid.uuid4().hex}"
            
            disbursement["status"] = DisbursementStatus.COMPLETED.value
            disbursement["transaction_hash"] = transaction_hash
            disbursement["completed_at"] = datetime.utcnow().isoformat()
            disbursement["updated_at"] = datetime.utcnow().isoformat()
            
            return DisbursementResult(
                success=True,
                disbursement_id=disbursement_id,
                message="Disbursement processed successfully",
                transaction_hash=transaction_hash
            )
            
        except Exception as e:
            if disbursement_id in self._disbursements:
                self._disbursements[disbursement_id]["status"] = DisbursementStatus.FAILED.value
                self._disbursements[disbursement_id]["error"] = str(e)
            
            return DisbursementResult(
                success=False,
                message=f"Failed to process disbursement: {str(e)}"
            )
    
    async def get_disbursement(
        self,
        disbursement_id: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get disbursement details by ID.
        """
        return self._disbursements.get(disbursement_id)
    
    async def get_disbursements_by_issue(
        self,
        issue_id: str
    ) -> List[Dict[str, Any]]:
        """
        Get all disbursements for a specific issue.
        """
        return [
            d for d in self._disbursements.values()
            if d["issue_id"] == issue_id
        ]
    
    async def get_disbursements_by_status(
        self,
        status: DisbursementStatus
    ) -> List[Dict[str, Any]]:
        """
        Get all disbursements with a specific status.
        """
        return [
            d for d in self._disbursements.values()
            if d["status"] == status.value
        ]
    
    async def reject_disbursement(
        self,
        disbursement_id: str,
        rejected_by: str,
        reason: str
    ) -> DisbursementResult:
        """
        Reject a pending disbursement request.
        """
        try:
            if disbursement_id not in self._disbursements:
                return DisbursementResult(
                    success=False,
                    message="Disbursement not found"
                )
            
            disbursement = self._disbursements[disbursement_id]
            
            if disbursement["status"] != DisbursementStatus.PENDING.value:
                return DisbursementResult(
                    success=False,
                    message=f"Cannot reject disbursement with status: {disbursement['status']}"
                )
            
            disbursement["status"] = DisbursementStatus.REJECTED.value
            disbursement["rejected_by"] = rejected_by
            disbursement["rejection_reason"] = reason
            disbursement["rejected_at"] = datetime.utcnow().isoformat()
            disbursement["updated_at"] = datetime.utcnow().isoformat()
            
            return DisbursementResult(
                success=True,
                disbursement_id=disbursement_id,
                message="Disbursement rejected"
            )
            
        except Exception as e:
            return DisbursementResult(
                success=False,
                message=f"Failed to reject disbursement: {str(e)}"
            )
