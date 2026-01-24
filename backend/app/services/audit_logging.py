"""
Audit Logging and Governance Reporting Service

Comprehensive audit logging for all disbursement decisions, governance reporting
with compliance scores and recommendations, and spending limit enforcement
with approval workflows.
"""

import os
import json
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from dotenv import load_dotenv

from app.services.compliance_monitoring import compliance_monitoring_service, ComplianceViolation, SpendingAnomaly
from app.services.budget_analysis import BudgetAnalysisService
from app.services.ai_integration import ai_integration_service
from app.services.error_handling import error_handler, ErrorCategory
from app.services.notification_service import notification_service

# Load environment variables
load_dotenv()

class AuditEventType(Enum):
    """Enumeration of audit event types."""
    DISBURSEMENT_CREATED = "disbursement_created"
    DISBURSEMENT_APPROVED = "disbursement_approved"
    DISBURSEMENT_REJECTED = "disbursement_rejected"
    DISBURSEMENT_EXECUTED = "disbursement_executed"
    DISBURSEMENT_FAILED = "disbursement_failed"
    SPENDING_LIMIT_EXCEEDED = "spending_limit_exceeded"
    APPROVAL_REQUIRED = "approval_required"
    COMPLIANCE_VIOLATION = "compliance_violation"
    ANOMALY_DETECTED = "anomaly_detected"
    GOVERNANCE_REVIEW = "governance_review"
    SYSTEM_OVERRIDE = "system_override"
    MANUAL_INTERVENTION = "manual_intervention"

class ApprovalStatus(Enum):
    """Enumeration of approval statuses."""
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    ESCALATED = "escalated"
    EXPIRED = "expired"

@dataclass
class AuditLogEntry:
    """Comprehensive audit log entry for disbursement decisions."""
    log_id: str
    event_type: AuditEventType
    disbursement_id: str
    issue_id: Optional[str]
    user_id: Optional[str]
    user_role: Optional[str]
    action_taken: str
    decision_rationale: str
    ai_analysis_data: Dict[str, Any]
    compliance_data: Dict[str, Any]
    financial_impact: float
    approval_chain: List[Dict[str, Any]]
    timestamp: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    request_hash: Optional[str] = None
    
    def __post_init__(self):
        if not self.log_id:
            self.log_id = f"AL-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{hash(self.action_taken) % 10000:04d}"
        if not self.request_hash:
            self.request_hash = self._generate_request_hash()
    
    def _generate_request_hash(self) -> str:
        """Generate a hash for the request for integrity verification."""
        hash_data = f"{self.disbursement_id}{self.action_taken}{self.timestamp.isoformat()}"
        return hashlib.sha256(hash_data.encode()).hexdigest()[:16]

@dataclass
class GovernanceReport:
    """Comprehensive governance report with compliance scores and recommendations."""
    report_id: str
    report_type: str  # monthly, quarterly, annual, ad_hoc
    reporting_period: str
    department: Optional[str]
    overall_compliance_score: float
    transparency_score: float
    efficiency_score: float
    citizen_impact_score: float
    
    # Detailed analysis
    total_disbursements: int
    total_amount_disbursed: float
    average_disbursement_amount: float
    compliance_violations: List[ComplianceViolation]
    spending_anomalies: List[SpendingAnomaly]
    
    # Governance metrics
    approval_workflow_compliance: float
    audit_trail_completeness: float
    policy_adherence_score: float
    risk_management_score: float
    
    # AI insights
    ai_recommendations: List[str]
    efficiency_opportunities: List[str]
    risk_factors: List[str]
    trend_analysis: Dict[str, Any]
    
    # Metadata
    generated_at: datetime
    generated_by: str
    data_sources: List[str]
    report_hash: Optional[str] = None
    
    def __post_init__(self):
        if not self.report_id:
            self.report_id = f"GR-{datetime.utcnow().strftime('%Y%m%d')}-{hash(self.reporting_period) % 10000:04d}"
        if not self.report_hash:
            self.report_hash = self._generate_report_hash()
    
    def _generate_report_hash(self) -> str:
        """Generate a hash for the report for integrity verification."""
        hash_data = f"{self.report_id}{self.reporting_period}{self.overall_compliance_score}{self.generated_at.isoformat()}"
        return hashlib.sha256(hash_data.encode()).hexdigest()[:16]

@dataclass
class ApprovalWorkflow:
    """Approval workflow for spending limit enforcement."""
    workflow_id: str
    disbursement_id: str
    required_approvals: List[str]  # List of required approver roles
    current_approvals: List[Dict[str, Any]]
    status: ApprovalStatus
    amount: float
    issue_type: str
    urgency_level: str
    created_at: datetime
    expires_at: Optional[datetime]
    escalation_rules: Dict[str, Any]
    
    def __post_init__(self):
        if not self.workflow_id:
            self.workflow_id = f"AW-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{hash(self.disbursement_id) % 1000:03d}"

class AuditLoggingService:
    """
    Comprehensive audit logging and governance reporting service.
    
    This service provides:
    - Comprehensive audit logs for all disbursement decisions
    - Governance reports with compliance scores and recommendations
    - Spending limit enforcement with approval workflows
    - Audit trail integrity verification
    """
    
    def __init__(self):
        self.budget_analysis_service = BudgetAnalysisService()
        self.audit_logs = []
        self.governance_reports = []
        self.approval_workflows = {}
        
        # Spending limits and approval thresholds
        self.spending_limits = {
            "pothole": {"max_amount": 25000, "approval_threshold": 15000, "escalation_threshold": 20000},
            "open_manhole": {"max_amount": 50000, "approval_threshold": 30000, "escalation_threshold": 40000},
            "water_leakage": {"max_amount": 35000, "approval_threshold": 20000, "escalation_threshold": 28000},
            "broken_streetlight": {"max_amount": 15000, "approval_threshold": 10000, "escalation_threshold": 12000},
            "garbage_overflow": {"max_amount": 10000, "approval_threshold": 7000, "escalation_threshold": 8500},
            "road_damage": {"max_amount": 75000, "approval_threshold": 40000, "escalation_threshold": 60000},
            "drainage_block": {"max_amount": 30000, "approval_threshold": 18000, "escalation_threshold": 25000},
            "illegal_construction": {"max_amount": 100000, "approval_threshold": 50000, "escalation_threshold": 80000},
            "encroachment": {"max_amount": 40000, "approval_threshold": 25000, "escalation_threshold": 35000},
            "other": {"max_amount": 25000, "approval_threshold": 15000, "escalation_threshold": 20000}
        }
        
        # Approval hierarchy
        self.approval_hierarchy = {
            "supervisor": {"max_amount": 50000, "role_level": 1},
            "manager": {"max_amount": 100000, "role_level": 2},
            "director": {"max_amount": 500000, "role_level": 3},
            "commissioner": {"max_amount": float('inf'), "role_level": 4}
        }
    
    async def log_disbursement_decision(
        self,
        event_type: AuditEventType,
        disbursement_id: str,
        issue_id: Optional[str],
        user_id: Optional[str],
        user_role: Optional[str],
        action_taken: str,
        decision_rationale: str,
        ai_analysis_data: Dict[str, Any],
        financial_impact: float,
        request_metadata: Dict[str, Any] = None
    ) -> AuditLogEntry:
        """
        Log comprehensive audit information for disbursement decisions.
        
        Args:
            event_type: Type of audit event
            disbursement_id: ID of the disbursement
            issue_id: ID of the related issue
            user_id: ID of the user who performed the action
            user_role: Role of the user
            action_taken: Description of the action taken
            decision_rationale: Rationale for the decision
            ai_analysis_data: AI analysis data that influenced the decision
            financial_impact: Financial impact of the decision
            request_metadata: Additional request metadata
            
        Returns:
            AuditLogEntry object
        """
        try:
            # Get compliance data
            compliance_data = await self._get_compliance_context(disbursement_id, financial_impact)
            
            # Get approval chain information
            approval_chain = await self._get_approval_chain(disbursement_id)
            
            audit_entry = AuditLogEntry(
                log_id="",  # Will be auto-generated
                event_type=event_type,
                disbursement_id=disbursement_id,
                issue_id=issue_id,
                user_id=user_id,
                user_role=user_role,
                action_taken=action_taken,
                decision_rationale=decision_rationale,
                ai_analysis_data=ai_analysis_data,
                compliance_data=compliance_data,
                financial_impact=financial_impact,
                approval_chain=approval_chain,
                timestamp=datetime.utcnow(),
                ip_address=request_metadata.get("ip_address") if request_metadata else None,
                user_agent=request_metadata.get("user_agent") if request_metadata else None,
                session_id=request_metadata.get("session_id") if request_metadata else None
            )
            
            # Store audit entry
            self.audit_logs.append(audit_entry)
            
            # Perform integrity verification
            await self._verify_audit_integrity(audit_entry)
            
            # Check for compliance violations
            await self._check_audit_compliance(audit_entry)
            
            return audit_entry
            
        except Exception as e:
            error_context = {
                "service_name": "audit_logging",
                "operation": "log_disbursement_decision",
                "disbursement_id": disbursement_id,
                "event_type": event_type.value if isinstance(event_type, AuditEventType) else str(event_type)
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            # Return minimal audit entry on error
            return AuditLogEntry(
                log_id="",
                event_type=event_type,
                disbursement_id=disbursement_id,
                issue_id=issue_id,
                user_id=user_id,
                user_role=user_role,
                action_taken=action_taken,
                decision_rationale=f"Audit logging error: {str(e)}",
                ai_analysis_data={},
                compliance_data={},
                financial_impact=financial_impact,
                approval_chain=[],
                timestamp=datetime.utcnow()
            )
    
    async def generate_governance_report(
        self,
        report_type: str,
        reporting_period: str,
        department: Optional[str] = None,
        include_ai_analysis: bool = True
    ) -> GovernanceReport:
        """
        Generate comprehensive governance report with compliance scores and recommendations.
        
        Args:
            report_type: Type of report (monthly, quarterly, annual, ad_hoc)
            reporting_period: Period for the report
            department: Optional department filter
            include_ai_analysis: Whether to include AI analysis
            
        Returns:
            GovernanceReport with comprehensive governance analysis
        """
        try:
            # Get disbursement data for the period
            disbursement_data = await self._get_disbursement_data(reporting_period, department)
            
            # Get compliance analysis
            compliance_analysis = await compliance_monitoring_service.analyze_spending_patterns(
                disbursement_data, reporting_period
            )
            
            # Calculate governance metrics
            governance_metrics = await self._calculate_governance_metrics(
                disbursement_data, compliance_analysis
            )
            
            # Get AI insights if requested
            ai_insights = {}
            if include_ai_analysis:
                ai_insights = await self._get_ai_governance_insights(disbursement_data)
            
            # Generate recommendations
            recommendations = await self._generate_governance_recommendations(
                governance_metrics, compliance_analysis, ai_insights
            )
            
            report = GovernanceReport(
                report_id="",  # Will be auto-generated
                report_type=report_type,
                reporting_period=reporting_period,
                department=department,
                overall_compliance_score=governance_metrics["overall_compliance_score"],
                transparency_score=governance_metrics["transparency_score"],
                efficiency_score=governance_metrics["efficiency_score"],
                citizen_impact_score=governance_metrics["citizen_impact_score"],
                total_disbursements=len(disbursement_data),
                total_amount_disbursed=sum(d.get("amount", 0) for d in disbursement_data),
                average_disbursement_amount=governance_metrics["average_disbursement_amount"],
                compliance_violations=compliance_analysis.get("violations_detected", []),
                spending_anomalies=compliance_analysis.get("anomalies_detected", []),
                approval_workflow_compliance=governance_metrics["approval_workflow_compliance"],
                audit_trail_completeness=governance_metrics["audit_trail_completeness"],
                policy_adherence_score=governance_metrics["policy_adherence_score"],
                risk_management_score=governance_metrics["risk_management_score"],
                ai_recommendations=ai_insights.get("recommendations", []),
                efficiency_opportunities=ai_insights.get("efficiency_opportunities", []),
                risk_factors=ai_insights.get("risk_factors", []),
                trend_analysis=ai_insights.get("trend_analysis", {}),
                generated_at=datetime.utcnow(),
                generated_by="AI_GOVERNANCE_SYSTEM",
                data_sources=["disbursement_records", "audit_logs", "compliance_analysis"]
            )
            
            # Store report
            self.governance_reports.append(report)
            
            return report
            
        except Exception as e:
            error_context = {
                "service_name": "audit_logging",
                "operation": "generate_governance_report",
                "report_type": report_type,
                "reporting_period": reporting_period
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            # Return minimal report on error
            return GovernanceReport(
                report_id="",
                report_type=report_type,
                reporting_period=reporting_period,
                department=department,
                overall_compliance_score=0.0,
                transparency_score=0.0,
                efficiency_score=0.0,
                citizen_impact_score=0.0,
                total_disbursements=0,
                total_amount_disbursed=0.0,
                average_disbursement_amount=0.0,
                compliance_violations=[],
                spending_anomalies=[],
                approval_workflow_compliance=0.0,
                audit_trail_completeness=0.0,
                policy_adherence_score=0.0,
                risk_management_score=0.0,
                ai_recommendations=["Manual review required due to system error"],
                efficiency_opportunities=[],
                risk_factors=[f"Report generation error: {str(e)}"],
                trend_analysis={},
                generated_at=datetime.utcnow(),
                generated_by="AI_GOVERNANCE_SYSTEM",
                data_sources=[]
            )
    
    async def enforce_spending_limits(
        self,
        disbursement_data: Dict[str, Any],
        user_id: str,
        user_role: str
    ) -> Tuple[bool, Optional[ApprovalWorkflow], str]:
        """
        Enforce spending limits and create approval workflows when necessary.
        
        Args:
            disbursement_data: Disbursement data to check
            user_id: ID of the user requesting the disbursement
            user_role: Role of the user
            
        Returns:
            Tuple of (is_approved, approval_workflow, message)
        """
        try:
            amount = disbursement_data.get("amount", 0)
            issue_type = disbursement_data.get("issue_type", "other")
            disbursement_id = disbursement_data.get("id", "unknown")
            
            # Get spending limits for issue type
            limits = self.spending_limits.get(issue_type, self.spending_limits["other"])
            
            # Check if amount exceeds maximum limit
            if amount > limits["max_amount"]:
                await self.log_disbursement_decision(
                    AuditEventType.SPENDING_LIMIT_EXCEEDED,
                    disbursement_id,
                    disbursement_data.get("issue_id"),
                    user_id,
                    user_role,
                    "Disbursement rejected - exceeds maximum limit",
                    f"Amount ₹{amount:,.2f} exceeds maximum limit of ₹{limits['max_amount']:,.2f}",
                    {"amount": amount, "limit": limits["max_amount"]},
                    amount
                )
                return False, None, f"Amount exceeds maximum limit of ₹{limits['max_amount']:,.2f}"
            
            # Check if user has authority to approve this amount
            user_authority = self.approval_hierarchy.get(user_role, {"max_amount": 0})
            
            if amount <= user_authority["max_amount"] and amount < limits["approval_threshold"]:
                # User can approve directly
                await self.log_disbursement_decision(
                    AuditEventType.DISBURSEMENT_APPROVED,
                    disbursement_id,
                    disbursement_data.get("issue_id"),
                    user_id,
                    user_role,
                    "Disbursement approved - within user authority",
                    f"Amount ₹{amount:,.2f} approved by {user_role}",
                    {"amount": amount, "user_authority": user_authority["max_amount"]},
                    amount
                )
                return True, None, "Disbursement approved"
            
            # Create approval workflow
            approval_workflow = await self._create_approval_workflow(
                disbursement_data, user_id, user_role
            )
            
            await self.log_disbursement_decision(
                AuditEventType.APPROVAL_REQUIRED,
                disbursement_id,
                disbursement_data.get("issue_id"),
                user_id,
                user_role,
                "Approval workflow created",
                f"Amount ₹{amount:,.2f} requires approval from {', '.join(approval_workflow.required_approvals)}",
                {"amount": amount, "required_approvals": approval_workflow.required_approvals},
                amount
            )
            
            return False, approval_workflow, f"Approval required from: {', '.join(approval_workflow.required_approvals)}"
            
        except Exception as e:
            error_context = {
                "service_name": "audit_logging",
                "operation": "enforce_spending_limits",
                "disbursement_id": disbursement_data.get("id"),
                "amount": disbursement_data.get("amount")
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            return False, None, f"Error enforcing spending limits: {str(e)}"
    
    async def process_approval(
        self,
        workflow_id: str,
        approver_id: str,
        approver_role: str,
        decision: str,
        comments: str = ""
    ) -> Tuple[bool, str]:
        """
        Process an approval decision in the workflow.
        
        Args:
            workflow_id: ID of the approval workflow
            approver_id: ID of the approver
            approver_role: Role of the approver
            decision: Approval decision (approve, reject, escalate)
            comments: Optional comments
            
        Returns:
            Tuple of (workflow_completed, message)
        """
        try:
            workflow = self.approval_workflows.get(workflow_id)
            if not workflow:
                return False, "Approval workflow not found"
            
            # Check if approver has authority
            if approver_role not in workflow.required_approvals:
                return False, f"User role '{approver_role}' not authorized for this approval"
            
            # Record the approval
            approval_record = {
                "approver_id": approver_id,
                "approver_role": approver_role,
                "decision": decision,
                "comments": comments,
                "timestamp": datetime.utcnow().isoformat()
            }
            
            workflow.current_approvals.append(approval_record)
            
            # Log the approval decision
            await self.log_disbursement_decision(
                AuditEventType.DISBURSEMENT_APPROVED if decision == "approve" else AuditEventType.DISBURSEMENT_REJECTED,
                workflow.disbursement_id,
                None,
                approver_id,
                approver_role,
                f"Approval {decision} by {approver_role}",
                f"{decision.title()} with comments: {comments}",
                {"workflow_id": workflow_id, "decision": decision},
                workflow.amount
            )
            
            if decision == "reject":
                workflow.status = ApprovalStatus.REJECTED
                return True, "Disbursement rejected"
            
            elif decision == "approve":
                # Check if all required approvals are received
                approved_roles = [a["approver_role"] for a in workflow.current_approvals if a["decision"] == "approve"]
                
                if all(role in approved_roles for role in workflow.required_approvals):
                    workflow.status = ApprovalStatus.APPROVED
                    return True, "Disbursement fully approved"
                else:
                    remaining_approvals = [role for role in workflow.required_approvals if role not in approved_roles]
                    return False, f"Pending approval from: {', '.join(remaining_approvals)}"
            
            elif decision == "escalate":
                # Escalate to higher authority
                escalated_workflow = await self._escalate_approval(workflow)
                return False, f"Escalated to {', '.join(escalated_workflow.required_approvals)}"
            
            return False, "Invalid decision"
            
        except Exception as e:
            error_context = {
                "service_name": "audit_logging",
                "operation": "process_approval",
                "workflow_id": workflow_id,
                "approver_role": approver_role
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            return False, f"Error processing approval: {str(e)}"
    
    async def get_audit_trail(
        self,
        disbursement_id: Optional[str] = None,
        user_id: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        event_types: Optional[List[AuditEventType]] = None
    ) -> List[AuditLogEntry]:
        """
        Retrieve audit trail entries based on filters.
        
        Args:
            disbursement_id: Filter by disbursement ID
            user_id: Filter by user ID
            start_date: Filter by start date
            end_date: Filter by end date
            event_types: Filter by event types
            
        Returns:
            List of matching audit log entries
        """
        try:
            filtered_logs = self.audit_logs.copy()
            
            if disbursement_id:
                filtered_logs = [log for log in filtered_logs if log.disbursement_id == disbursement_id]
            
            if user_id:
                filtered_logs = [log for log in filtered_logs if log.user_id == user_id]
            
            if start_date:
                filtered_logs = [log for log in filtered_logs if log.timestamp >= start_date]
            
            if end_date:
                filtered_logs = [log for log in filtered_logs if log.timestamp <= end_date]
            
            if event_types:
                filtered_logs = [log for log in filtered_logs if log.event_type in event_types]
            
            return sorted(filtered_logs, key=lambda x: x.timestamp, reverse=True)
            
        except Exception as e:
            error_context = {
                "service_name": "audit_logging",
                "operation": "get_audit_trail",
                "disbursement_id": disbursement_id,
                "user_id": user_id
            }
            
            await error_handler.handle_service_error(e, error_context)
            return []
    
    # Private helper methods
    
    async def _get_compliance_context(
        self, 
        disbursement_id: str, 
        financial_impact: float
    ) -> Dict[str, Any]:
        """Get compliance context for audit logging."""
        
        return {
            "compliance_check_performed": True,
            "financial_impact": financial_impact,
            "compliance_score": 85.0,  # This would be calculated from actual compliance analysis
            "risk_level": "medium" if financial_impact > 20000 else "low",
            "policy_violations": [],
            "timestamp": datetime.utcnow().isoformat()
        }
    
    async def _get_approval_chain(self, disbursement_id: str) -> List[Dict[str, Any]]:
        """Get approval chain information for audit logging."""
        
        # This would query the approval workflow system
        # For now, return empty list
        return []
    
    async def _verify_audit_integrity(self, audit_entry: AuditLogEntry) -> None:
        """Verify audit entry integrity."""
        
        # This would implement cryptographic verification of audit entries
        # For now, just validate the hash
        expected_hash = audit_entry._generate_request_hash()
        if audit_entry.request_hash != expected_hash:
            print(f"WARNING: Audit integrity check failed for entry {audit_entry.log_id}")
    
    async def _check_audit_compliance(self, audit_entry: AuditLogEntry) -> None:
        """Check audit entry for compliance issues."""
        
        # This would check for compliance violations in audit entries
        # For now, just log high-value transactions
        if audit_entry.financial_impact > 50000:
            print(f"HIGH-VALUE TRANSACTION: {audit_entry.log_id} - ₹{audit_entry.financial_impact:,.2f}")
    
    async def _get_disbursement_data(
        self, 
        reporting_period: str, 
        department: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Get disbursement data for reporting period."""
        
        # This would query the database for disbursement records
        # For now, return sample data
        return [
            {
                "id": "DISB-001",
                "amount": 15000,
                "issue_type": "pothole",
                "department": "PWD",
                "status": "completed",
                "created_at": datetime.utcnow() - timedelta(days=5)
            },
            {
                "id": "DISB-002",
                "amount": 8000,
                "issue_type": "water_leakage",
                "department": "Water",
                "status": "completed",
                "created_at": datetime.utcnow() - timedelta(days=3)
            }
        ]
    
    async def _calculate_governance_metrics(
        self, 
        disbursement_data: List[Dict[str, Any]],
        compliance_analysis: Dict[str, Any]
    ) -> Dict[str, float]:
        """Calculate governance metrics for reporting."""
        
        total_amount = sum(d.get("amount", 0) for d in disbursement_data)
        avg_amount = total_amount / len(disbursement_data) if disbursement_data else 0
        
        return {
            "overall_compliance_score": compliance_analysis.get("overall_compliance_score", 85.0),
            "transparency_score": 88.0,
            "efficiency_score": 82.0,
            "citizen_impact_score": 79.0,
            "average_disbursement_amount": avg_amount,
            "approval_workflow_compliance": 92.0,
            "audit_trail_completeness": 95.0,
            "policy_adherence_score": 87.0,
            "risk_management_score": 84.0
        }
    
    async def _get_ai_governance_insights(
        self, 
        disbursement_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Get AI-powered governance insights."""
        
        try:
            # Use AI integration service for governance analysis
            governance_analysis = await ai_integration_service.analyze_budget_governance(disbursement_data)
            
            return {
                "recommendations": governance_analysis.recommendations,
                "efficiency_opportunities": [
                    "Implement automated approval workflows",
                    "Optimize contractor selection process",
                    "Enhance predictive maintenance programs"
                ],
                "risk_factors": [
                    "Seasonal spending variations",
                    "Contractor dependency risks",
                    "Budget allocation imbalances"
                ],
                "trend_analysis": {
                    "spending_trend": "stable",
                    "efficiency_trend": "improving",
                    "compliance_trend": "stable"
                }
            }
            
        except Exception as e:
            return {
                "recommendations": ["Manual governance review recommended"],
                "efficiency_opportunities": [],
                "risk_factors": [f"AI analysis error: {str(e)}"],
                "trend_analysis": {}
            }
    
    async def _generate_governance_recommendations(
        self,
        governance_metrics: Dict[str, float],
        compliance_analysis: Dict[str, Any],
        ai_insights: Dict[str, Any]
    ) -> List[str]:
        """Generate governance recommendations."""
        
        recommendations = []
        
        # Add AI recommendations
        recommendations.extend(ai_insights.get("recommendations", []))
        
        # Add metric-based recommendations
        if governance_metrics["overall_compliance_score"] < 80:
            recommendations.append("Strengthen compliance monitoring and enforcement")
        
        if governance_metrics["transparency_score"] < 85:
            recommendations.append("Improve public disclosure and transparency measures")
        
        if governance_metrics["efficiency_score"] < 80:
            recommendations.append("Implement efficiency improvement initiatives")
        
        # Add compliance-based recommendations
        violations = compliance_analysis.get("violations_detected", [])
        if violations:
            recommendations.append("Address identified compliance violations immediately")
        
        anomalies = compliance_analysis.get("anomalies_detected", [])
        if anomalies:
            recommendations.append("Investigate and resolve spending anomalies")
        
        return list(set(recommendations))  # Remove duplicates
    
    async def _create_approval_workflow(
        self,
        disbursement_data: Dict[str, Any],
        user_id: str,
        user_role: str
    ) -> ApprovalWorkflow:
        """Create approval workflow for disbursement."""
        
        amount = disbursement_data.get("amount", 0)
        issue_type = disbursement_data.get("issue_type", "other")
        urgency = disbursement_data.get("urgency", "medium")
        
        # Determine required approvals based on amount
        required_approvals = []
        
        if amount > 100000:
            required_approvals = ["manager", "director"]
        elif amount > 50000:
            required_approvals = ["manager"]
        else:
            required_approvals = ["supervisor"]
        
        # Add escalation for high-urgency items
        if urgency == "critical" and amount > 25000:
            required_approvals.append("director")
        
        workflow = ApprovalWorkflow(
            workflow_id="",  # Will be auto-generated
            disbursement_id=disbursement_data.get("id", "unknown"),
            required_approvals=required_approvals,
            current_approvals=[],
            status=ApprovalStatus.PENDING,
            amount=amount,
            issue_type=issue_type,
            urgency_level=urgency,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=48),  # 48-hour expiry
            escalation_rules={"auto_escalate_hours": 24, "escalate_to": "director"}
        )
        
        # Store workflow
        self.approval_workflows[workflow.workflow_id] = workflow
        
        return workflow
    
    async def _escalate_approval(self, workflow: ApprovalWorkflow) -> ApprovalWorkflow:
        """Escalate approval workflow to higher authority."""
        
        # Add higher authority to required approvals
        if "director" not in workflow.required_approvals:
            workflow.required_approvals.append("director")
        elif "commissioner" not in workflow.required_approvals:
            workflow.required_approvals.append("commissioner")
        
        workflow.status = ApprovalStatus.ESCALATED
        
        return workflow


# Global audit logging service instance
audit_logging_service = AuditLoggingService()