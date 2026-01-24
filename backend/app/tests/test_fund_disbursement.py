"""
Test Fund Disbursement Service

Tests for the fund disbursement service including automatic disbursement workflow,
fund availability checking, and spending limit enforcement.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from app.services.fund_disbursement import (
    FundDisbursementService, 
    DisbursementResult, 
    EscrowResult, 
    ReleaseResult
)


class TestFundDisbursementService:
    """Test cases for FundDisbursementService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.service = FundDisbursementService()
        self.mock_ticket_data = {
            "status": "work_completed",
            "department": "PWD",
            "requester_id": "user123",
            "ai_confidence": 0.85
        }
    
    @pytest.mark.asyncio
    async def test_process_automatic_disbursement_success(self):
        """Test successful automatic disbursement processing."""
        # Test data
        issue_id = "issue123"
        calculated_amount = 5000.0
        
        # Execute
        result = await self.service.process_automatic_disbursement(
            issue_id, calculated_amount, self.mock_ticket_data
        )
        
        # Verify
        assert isinstance(result, DisbursementResult)
        assert result.success == True
        assert result.amount == calculated_amount
        assert result.status == "escrowed"
        assert result.transaction_hash is not None
        assert result.confidence_score == 0.85
    
    @pytest.mark.asyncio
    async def test_process_disbursement_insufficient_funds(self):
        """Test disbursement failure due to insufficient funds."""
        # Test data - amount exceeding mock budget
        issue_id = "issue123"
        calculated_amount = 5000000.0  # Very large amount
        
        # Execute
        result = await self.service.process_automatic_disbursement(
            issue_id, calculated_amount, self.mock_ticket_data
        )
        
        # Verify
        assert isinstance(result, DisbursementResult)
        assert result.success == False
        assert result.status == "insufficient_funds"
        assert result.requires_manual_review == True
        assert "Insufficient funds" in result.error_message
    
    @pytest.mark.asyncio
    async def test_process_disbursement_requires_approval(self):
        """Test disbursement requiring approval due to spending limits."""
        # Test data - amount requiring approval
        issue_id = "issue123"
        calculated_amount = 25000.0  # Amount requiring department head approval
        
        # Execute
        result = await self.service.process_automatic_disbursement(
            issue_id, calculated_amount, self.mock_ticket_data
        )
        
        # Verify
        assert isinstance(result, DisbursementResult)
        assert result.success == False
        assert result.status == "approval_required"
        assert result.requires_manual_review == True
        assert "Approval required" in result.error_message
    
    @pytest.mark.asyncio
    async def test_create_escrow_success(self):
        """Test successful escrow creation."""
        # Test data
        contractor_address = "0x742d35Cc6634C0532925a3b8D4C9db96590c6C8C"
        amount = 5000.0
        
        # Execute
        result = await self.service.create_escrow(contractor_address, amount)
        
        # Verify
        assert isinstance(result, EscrowResult)
        assert result.success == True
        assert result.amount == amount
        assert result.contractor_address == contractor_address
        assert result.status == "escrowed"
        assert result.transaction_hash is not None
        assert result.expires_at > datetime.utcnow()
    
    @pytest.mark.asyncio
    async def test_verify_and_release_success(self):
        """Test successful fund release after verification."""
        # Test data
        verification_data = {
            "issue_id": "issue123",
            "verification_hash": "0x" + "a" * 64,
            "latitude": 19.0760,
            "longitude": 72.8777
        }
        
        # Execute
        result = await self.service.verify_and_release(verification_data)
        
        # Verify
        assert isinstance(result, ReleaseResult)
        assert result.success == True
        assert result.amount_released > 0
        assert result.status == "released"
        assert result.transaction_hash is not None
        assert result.verification_hash == verification_data["verification_hash"]
    
    @pytest.mark.asyncio
    async def test_check_spending_limits_automatic(self):
        """Test spending limits for automatic approval."""
        # Test data - small amount
        amount = 5000.0
        department = "PWD"
        
        # Execute
        result = await self.service._check_spending_limits(amount, department)
        
        # Verify
        assert result["required"] == False
        assert result["level"] == "automatic"
        assert result["approver"] == "system"
    
    @pytest.mark.asyncio
    async def test_check_spending_limits_department_head(self):
        """Test spending limits requiring department head approval."""
        # Test data - medium amount
        amount = 25000.0
        department = "PWD"
        
        # Execute
        result = await self.service._check_spending_limits(amount, department)
        
        # Verify
        assert result["required"] == True
        assert result["level"] == "department_head"
        assert result["approver"] == "PWD_head"
    
    @pytest.mark.asyncio
    async def test_check_spending_limits_commissioner(self):
        """Test spending limits requiring commissioner approval."""
        # Test data - large amount
        amount = 100000.0
        department = "PWD"
        
        # Execute
        result = await self.service._check_spending_limits(amount, department)
        
        # Verify
        assert result["required"] == True
        assert result["level"] == "commissioner"
        assert result["approver"] == "municipal_commissioner"
    
    @pytest.mark.asyncio
    async def test_enforce_spending_limits_automatic(self):
        """Test spending limit enforcement for automatic approval."""
        # Test data
        issue_id = "issue123"
        amount = 5000.0
        department = "PWD"
        
        # Execute
        result = await self.service.enforce_spending_limits(
            issue_id, amount, department
        )
        
        # Verify
        assert result["enforcement_result"] == "approved"
        assert result["approval_required"] == False
        assert result["next_steps"] == "proceed_with_disbursement"
    
    @pytest.mark.asyncio
    async def test_enforce_spending_limits_approval_required(self):
        """Test spending limit enforcement requiring approval."""
        # Test data
        issue_id = "issue123"
        amount = 25000.0
        department = "PWD"
        
        # Execute
        result = await self.service.enforce_spending_limits(
            issue_id, amount, department
        )
        
        # Verify
        assert result["enforcement_result"] == "approval_required"
        assert result["approval_required"] == True
        assert result["next_steps"] == "awaiting_approval"
        assert "workflow_id" in result
    
    @pytest.mark.asyncio
    async def test_reserve_funds_success(self):
        """Test successful fund reservation."""
        # Test data
        amount = 5000.0
        department = "PWD"
        issue_id = "issue123"
        
        # Execute
        result = await self.service.reserve_funds(amount, department, issue_id)
        
        # Verify
        assert result["success"] == True
        assert result["amount_reserved"] == amount
        assert result["reservation_id"] is not None
        assert result["expires_at"] > datetime.utcnow()
    
    @pytest.mark.asyncio
    async def test_reserve_funds_insufficient(self):
        """Test fund reservation failure due to insufficient funds."""
        # Test data - very large amount
        amount = 5000000.0
        department = "PWD"
        issue_id = "issue123"
        
        # Execute
        result = await self.service.reserve_funds(amount, department, issue_id)
        
        # Verify
        assert result["success"] == False
        assert result["reservation_id"] is None
        assert "Insufficient funds" in result["error"]
    
    @pytest.mark.asyncio
    async def test_release_fund_reservation_consume(self):
        """Test consuming a fund reservation."""
        # Test data
        reservation_id = "reservation123"
        
        # Execute
        result = await self.service.release_fund_reservation(
            reservation_id, consume_reservation=True
        )
        
        # Verify
        assert result["success"] == True
        assert result["action"] == "consumed"
    
    @pytest.mark.asyncio
    async def test_release_fund_reservation_release(self):
        """Test releasing a fund reservation."""
        # Test data
        reservation_id = "reservation123"
        
        # Execute
        result = await self.service.release_fund_reservation(
            reservation_id, consume_reservation=False
        )
        
        # Verify
        assert result["success"] == True
        assert result["action"] == "released"
    
    def test_get_current_fiscal_year(self):
        """Test fiscal year calculation."""
        # Execute
        fiscal_year = self.service._get_current_fiscal_year()
        
        # Verify
        assert isinstance(fiscal_year, str)
        assert "-" in fiscal_year
        assert len(fiscal_year.split("-")) == 2


if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])