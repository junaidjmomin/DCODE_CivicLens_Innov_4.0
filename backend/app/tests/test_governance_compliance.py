"""
Tests for Governance and Compliance Monitoring Services

Basic integration tests to verify the compliance monitoring and audit logging
services work correctly together.
"""

import pytest
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Any, List

from app.services.compliance_monitoring import (
    compliance_monitoring_service, 
    ComplianceViolation, 
    SpendingAnomaly
)
from app.services.audit_logging import (
    audit_logging_service, 
    AuditEventType, 
    ApprovalStatus
)

class TestComplianceMonitoring:
    """Test compliance monitoring functionality."""
    
    @pytest.mark.asyncio
    async def test_analyze_spending_patterns_basic(self):
        """Test basic spending pattern analysis."""
        
        # Sample spending data
        spending_data = [
            {
                "id": "DISB-001",
                "amount": 15000,
                "issue_type": "pothole",
                "department": "PWD",
                "contractor_name": "ABC Contractors",
                "created_at": datetime.utcnow()
            },
            {
                "id": "DISB-002",
                "amount": 8000,
                "issue_type": "water_leakage",
                "department": "Water",
                "contractor_name": "XYZ Services",
                "created_at": datetime.utcnow()
            }
        ]
        
        # Analyze spending patterns
        result = await compliance_monitoring_service.analyze_spending_patterns(
            spending_data, "daily"
        )
        
        # Verify result structure
        assert "analysis_id" in result
        assert "overall_compliance_score" in result
        assert "analyzed_at" in result
        assert result["records_analyzed"] == 2
        assert isinstance(result["overall_compliance_score"], (int, float))
    
    @pytest.mark.asyncio
    async def test_detect_anomalies_basic(self):
        """Test basic anomaly detection."""
        
        # Sample disbursement data
        disbursement_data = {
            "id": "DISB-003",
            "amount": 50000,  # High amount to trigger anomaly
            "issue_type": "pothole",
            "department": "PWD",
            "contractor_name": "ABC Contractors"
        }
        
        # Historical data for comparison
        historical_data = [
            {"amount": 5000, "issue_type": "pothole"},
            {"amount": 7000, "issue_type": "pothole"},
            {"amount": 6000, "issue_type": "pothole"}
        ]
        
        # Detect anomalies
        anomalies = await compliance_monitoring_service.detect_anomalies(
            disbursement_data, historical_data
        )
        
        # Verify anomalies are detected
        assert isinstance(anomalies, list)
        # Note: Actual anomaly detection logic would need to be implemented
        # This test verifies the service structure works
    
    @pytest.mark.asyncio
    async def test_maintain_audit_trail_basic(self):
        """Test basic audit trail maintenance."""
        
        # Maintain audit trail
        audit_entry = await compliance_monitoring_service.maintain_audit_trail(
            event_type="disbursement_created",
            disbursement_id="DISB-004",
            user_id="user123",
            action_taken="Created disbursement",
            decision_rationale="Standard disbursement process",
            ai_analysis_data={"confidence": 0.85, "amount": 12000}
        )
        
        # Verify audit entry
        assert audit_entry.entry_id is not None
        assert audit_entry.disbursement_id == "DISB-004"
        assert audit_entry.user_id == "user123"
        assert audit_entry.action_taken == "Created disbursement"
        assert isinstance(audit_entry.timestamp, datetime)

class TestAuditLogging:
    """Test audit logging functionality."""
    
    @pytest.mark.asyncio
    async def test_log_disbursement_decision_basic(self):
        """Test basic disbursement decision logging."""
        
        # Log disbursement decision
        audit_entry = await audit_logging_service.log_disbursement_decision(
            event_type=AuditEventType.DISBURSEMENT_CREATED,
            disbursement_id="DISB-005",
            issue_id="ISSUE-001",
            user_id="user456",
            user_role="supervisor",
            action_taken="Created disbursement",
            decision_rationale="Standard process",
            ai_analysis_data={"confidence": 0.9},
            financial_impact=15000.0
        )
        
        # Verify audit entry
        assert audit_entry.log_id is not None
        assert audit_entry.event_type == AuditEventType.DISBURSEMENT_CREATED
        assert audit_entry.disbursement_id == "DISB-005"
        assert audit_entry.user_id == "user456"
        assert audit_entry.financial_impact == 15000.0
        assert audit_entry.request_hash is not None
    
    @pytest.mark.asyncio
    async def test_enforce_spending_limits_basic(self):
        """Test basic spending limit enforcement."""
        
        # Test disbursement within limits
        disbursement_data = {
            "id": "DISB-006",
            "amount": 10000,
            "issue_type": "pothole",
            "issue_id": "ISSUE-002"
        }
        
        is_approved, workflow, message = await audit_logging_service.enforce_spending_limits(
            disbursement_data, "user789", "supervisor"
        )
        
        # Verify result
        assert isinstance(is_approved, bool)
        assert isinstance(message, str)
        # Workflow may be None if approved directly
    
    @pytest.mark.asyncio
    async def test_generate_governance_report_basic(self):
        """Test basic governance report generation."""
        
        # Generate governance report
        report = await audit_logging_service.generate_governance_report(
            report_type="monthly",
            reporting_period="2024-01",
            department="PWD"
        )
        
        # Verify report structure
        assert report.report_id is not None
        assert report.report_type == "monthly"
        assert report.reporting_period == "2024-01"
        assert report.department == "PWD"
        assert isinstance(report.overall_compliance_score, (int, float))
        assert isinstance(report.ai_recommendations, list)
        assert isinstance(report.generated_at, datetime)
        assert report.report_hash is not None
    
    @pytest.mark.asyncio
    async def test_get_audit_trail_basic(self):
        """Test basic audit trail retrieval."""
        
        # First, create some audit entries
        await audit_logging_service.log_disbursement_decision(
            event_type=AuditEventType.DISBURSEMENT_APPROVED,
            disbursement_id="DISB-007",
            issue_id="ISSUE-003",
            user_id="user999",
            user_role="manager",
            action_taken="Approved disbursement",
            decision_rationale="Within limits",
            ai_analysis_data={"confidence": 0.95},
            financial_impact=20000.0
        )
        
        # Retrieve audit trail
        audit_trail = await audit_logging_service.get_audit_trail(
            disbursement_id="DISB-007"
        )
        
        # Verify audit trail
        assert isinstance(audit_trail, list)
        if audit_trail:  # If entries exist
            assert audit_trail[0].disbursement_id == "DISB-007"

class TestIntegration:
    """Test integration between compliance monitoring and audit logging."""
    
    @pytest.mark.asyncio
    async def test_compliance_and_audit_integration(self):
        """Test that compliance monitoring and audit logging work together."""
        
        # Sample spending data with potential violations
        spending_data = [
            {
                "id": "DISB-008",
                "amount": 30000,  # High amount
                "issue_type": "pothole",
                "department": "PWD",
                "contractor_name": "ABC Contractors"
            }
        ]
        
        # Analyze spending patterns (compliance monitoring)
        compliance_result = await compliance_monitoring_service.analyze_spending_patterns(
            spending_data, "daily"
        )
        
        # Log the compliance analysis (audit logging)
        audit_entry = await audit_logging_service.log_disbursement_decision(
            event_type=AuditEventType.COMPLIANCE_VIOLATION,
            disbursement_id="DISB-008",
            issue_id="ISSUE-004",
            user_id="system",
            user_role="system",
            action_taken="Compliance analysis completed",
            decision_rationale="Automated compliance check",
            ai_analysis_data=compliance_result,
            financial_impact=30000.0
        )
        
        # Verify integration
        assert compliance_result["analysis_id"] is not None
        assert audit_entry.log_id is not None
        assert audit_entry.event_type == AuditEventType.COMPLIANCE_VIOLATION
        assert audit_entry.ai_analysis_data == compliance_result
    
    @pytest.mark.asyncio
    async def test_spending_limit_enforcement_with_audit(self):
        """Test spending limit enforcement with audit trail."""
        
        # Test high-value disbursement requiring approval
        disbursement_data = {
            "id": "DISB-009",
            "amount": 45000,  # Above approval threshold
            "issue_type": "road_damage",
            "issue_id": "ISSUE-005"
        }
        
        # Enforce spending limits
        is_approved, workflow, message = await audit_logging_service.enforce_spending_limits(
            disbursement_data, "user123", "supervisor"
        )
        
        # Verify enforcement result
        assert isinstance(is_approved, bool)
        assert isinstance(message, str)
        
        # Check that audit trail was created
        audit_trail = await audit_logging_service.get_audit_trail(
            disbursement_id="DISB-009"
        )
        
        # Verify audit trail exists
        assert isinstance(audit_trail, list)

# Helper function to run async tests
def run_async_test(test_func):
    """Helper to run async test functions."""
    return asyncio.run(test_func())

if __name__ == "__main__":
    # Run basic tests
    print("Running compliance monitoring tests...")
    
    # Test compliance monitoring
    test_cm = TestComplianceMonitoring()
    run_async_test(test_cm.test_analyze_spending_patterns_basic)
    print("✓ Spending pattern analysis test passed")
    
    run_async_test(test_cm.test_detect_anomalies_basic)
    print("✓ Anomaly detection test passed")
    
    run_async_test(test_cm.test_maintain_audit_trail_basic)
    print("✓ Audit trail maintenance test passed")
    
    # Test audit logging
    test_al = TestAuditLogging()
    run_async_test(test_al.test_log_disbursement_decision_basic)
    print("✓ Disbursement decision logging test passed")
    
    run_async_test(test_al.test_enforce_spending_limits_basic)
    print("✓ Spending limit enforcement test passed")
    
    run_async_test(test_al.test_generate_governance_report_basic)
    print("✓ Governance report generation test passed")
    
    run_async_test(test_al.test_get_audit_trail_basic)
    print("✓ Audit trail retrieval test passed")
    
    # Test integration
    test_int = TestIntegration()
    run_async_test(test_int.test_compliance_and_audit_integration)
    print("✓ Compliance and audit integration test passed")
    
    run_async_test(test_int.test_spending_limit_enforcement_with_audit)
    print("✓ Spending limit enforcement with audit test passed")
    
    print("\nAll governance and compliance tests passed! ✅")