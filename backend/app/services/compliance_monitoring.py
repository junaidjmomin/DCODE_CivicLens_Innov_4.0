"""
Compliance Monitoring Service

AI-powered continuous compliance monitoring system for budget disbursements,
spending pattern analysis, anomaly detection, and audit trail maintenance.
"""

import os
import json
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict
from dotenv import load_dotenv

from app.services.ai_integration import ai_integration_service
from app.services.budget_analysis import BudgetAnalysisService
from app.services.anomaly_detection import anomaly_detector
from app.services.error_handling import error_handler, ErrorCategory
from app.services.notification_service import notification_service

# Load environment variables
load_dotenv()

# Compliance thresholds and rules
COMPLIANCE_RULES = {
    "spending_limits": {
        "pothole": {"max_amount": 25000, "approval_threshold": 15000},
        "open_manhole": {"max_amount": 50000, "approval_threshold": 30000},
        "water_leakage": {"max_amount": 35000, "approval_threshold": 20000},
        "broken_streetlight": {"max_amount": 15000, "approval_threshold": 10000},
        "garbage_overflow": {"max_amount": 10000, "approval_threshold": 7000},
        "road_damage": {"max_amount": 75000, "approval_threshold": 40000},
        "drainage_block": {"max_amount": 30000, "approval_threshold": 18000},
        "illegal_construction": {"max_amount": 100000, "approval_threshold": 50000},
        "encroachment": {"max_amount": 40000, "approval_threshold": 25000},
        "other": {"max_amount": 25000, "approval_threshold": 15000}
    },
    "anomaly_thresholds": {
        "cost_deviation": 0.3,  # 30% deviation from average
        "frequency_threshold": 5,  # Max 5 similar issues per day
        "amount_spike": 2.0,  # 2x normal spending
        "contractor_concentration": 0.4  # Max 40% to single contractor
    },
    "governance_scores": {
        "minimum_compliance": 70.0,
        "warning_threshold": 80.0,
        "excellent_threshold": 90.0
    }
}

@dataclass
class ComplianceViolation:
    """Represents a compliance violation detected by the system."""
    violation_id: str
    violation_type: str
    severity: str  # low, medium, high, critical
    description: str
    affected_records: List[str]
    detected_at: datetime
    resolution_status: str = "open"  # open, investigating, resolved
    assigned_to: Optional[str] = None
    
    def __post_init__(self):
        if not self.violation_id:
            self.violation_id = f"CV-{datetime.utcnow().strftime('%Y%m%d')}-{hash(self.description) % 10000:04d}"

@dataclass
class SpendingAnomaly:
    """Represents a spending anomaly detected by AI analysis."""
    anomaly_id: str
    anomaly_type: str
    confidence_score: float
    description: str
    affected_disbursements: List[str]
    financial_impact: float
    detected_at: datetime
    ai_analysis: Dict[str, Any]
    investigation_status: str = "pending"  # pending, investigating, resolved, false_positive
    
    def __post_init__(self):
        if not self.anomaly_id:
            self.anomaly_id = f"SA-{datetime.utcnow().strftime('%Y%m%d')}-{hash(self.description) % 10000:04d}"

@dataclass
class AuditTrailEntry:
    """Represents an audit trail entry for disbursement decisions."""
    entry_id: str
    event_type: str
    disbursement_id: str
    user_id: Optional[str]
    action_taken: str
    decision_rationale: str
    ai_analysis_data: Dict[str, Any]
    timestamp: datetime
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    
    def __post_init__(self):
        if not self.entry_id:
            self.entry_id = f"AT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{hash(self.action_taken) % 1000:03d}"

@dataclass
class ComplianceReport:
    """Comprehensive compliance monitoring report."""
    report_id: str
    reporting_period: str
    overall_compliance_score: float
    violations_detected: List[ComplianceViolation]
    anomalies_detected: List[SpendingAnomaly]
    audit_summary: Dict[str, Any]
    recommendations: List[str]
    generated_at: datetime
    generated_by: str = "AI_COMPLIANCE_MONITOR"
    
    def __post_init__(self):
        if not self.report_id:
            self.report_id = f"CR-{datetime.utcnow().strftime('%Y%m%d')}-{hash(self.reporting_period) % 10000:04d}"

class ComplianceMonitoringService:
    """
    AI-powered continuous compliance monitoring system.
    
    This service provides:
    - Real-time spending pattern analysis
    - Anomaly detection and alert generation
    - Audit trail maintenance for all disbursements
    - Compliance violation tracking and reporting
    """
    
    def __init__(self):
        self.budget_analysis_service = BudgetAnalysisService()
        self.compliance_cache = {}
        self.violation_history = []
        self.anomaly_history = []
        self.audit_trail = []
        
    async def analyze_spending_patterns(
        self, 
        spending_data: List[Dict[str, Any]],
        analysis_period: str = "daily"
    ) -> Dict[str, Any]:
        """
        Analyze spending patterns using AI to detect compliance issues.
        
        Args:
            spending_data: List of spending records to analyze
            analysis_period: Period for analysis (daily, weekly, monthly)
            
        Returns:
            Dict with pattern analysis results and compliance insights
        """
        try:
            if not spending_data:
                return {
                    "status": "no_data",
                    "message": "No spending data provided for analysis",
                    "timestamp": datetime.utcnow().isoformat()
                }
            
            # Use AI integration service for governance analysis
            governance_analysis = await ai_integration_service.analyze_budget_governance(spending_data)
            
            # Perform rule-based compliance checks
            rule_based_analysis = await self._perform_rule_based_analysis(spending_data)
            
            # Detect spending anomalies
            anomalies = await self._detect_spending_anomalies(spending_data)
            
            # Generate compliance violations
            violations = await self._identify_compliance_violations(spending_data, rule_based_analysis)
            
            # Calculate overall compliance score
            overall_score = self._calculate_compliance_score(
                governance_analysis.compliance_score,
                rule_based_analysis["compliance_score"],
                len(violations),
                len(anomalies)
            )
            
            analysis_result = {
                "analysis_id": f"SPA-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}",
                "analysis_period": analysis_period,
                "overall_compliance_score": overall_score,
                "ai_governance_analysis": asdict(governance_analysis),
                "rule_based_analysis": rule_based_analysis,
                "anomalies_detected": [asdict(anomaly) for anomaly in anomalies],
                "violations_detected": [asdict(violation) for violation in violations],
                "recommendations": self._generate_compliance_recommendations(
                    governance_analysis, violations, anomalies
                ),
                "analyzed_at": datetime.utcnow().isoformat(),
                "records_analyzed": len(spending_data)
            }
            
            # Cache results for performance
            self.compliance_cache[analysis_result["analysis_id"]] = analysis_result
            
            # Generate alerts for critical issues
            await self._generate_compliance_alerts(violations, anomalies)
            
            return analysis_result
            
        except Exception as e:
            error_context = {
                "service_name": "compliance_monitoring",
                "operation": "analyze_spending_patterns",
                "records_count": len(spending_data) if spending_data else 0
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def detect_anomalies(
        self, 
        disbursement_data: Dict[str, Any],
        historical_data: List[Dict[str, Any]] = None
    ) -> List[SpendingAnomaly]:
        """
        Detect anomalies in disbursement using AI and statistical analysis.
        
        Args:
            disbursement_data: Current disbursement to analyze
            historical_data: Historical disbursements for comparison
            
        Returns:
            List of detected spending anomalies
        """
        try:
            anomalies = []
            
            # AI-powered anomaly detection
            ai_anomalies = await self._detect_ai_anomalies(disbursement_data, historical_data)
            anomalies.extend(ai_anomalies)
            
            # Statistical anomaly detection
            statistical_anomalies = await self._detect_statistical_anomalies(
                disbursement_data, historical_data
            )
            anomalies.extend(statistical_anomalies)
            
            # Pattern-based anomaly detection
            pattern_anomalies = await self._detect_pattern_anomalies(disbursement_data)
            anomalies.extend(pattern_anomalies)
            
            # Store anomalies in history
            self.anomaly_history.extend(anomalies)
            
            return anomalies
            
        except Exception as e:
            error_context = {
                "service_name": "compliance_monitoring",
                "operation": "detect_anomalies",
                "disbursement_id": disbursement_data.get("id")
            }
            
            await error_handler.handle_service_error(e, error_context)
            return []
    
    async def maintain_audit_trail(
        self,
        event_type: str,
        disbursement_id: str,
        user_id: Optional[str],
        action_taken: str,
        decision_rationale: str,
        ai_analysis_data: Dict[str, Any],
        request_metadata: Dict[str, Any] = None
    ) -> AuditTrailEntry:
        """
        Maintain comprehensive audit trail for all disbursement decisions.
        
        Args:
            event_type: Type of event (disbursement_created, approved, rejected, etc.)
            disbursement_id: ID of the disbursement
            user_id: ID of the user who performed the action
            action_taken: Description of the action taken
            decision_rationale: Rationale for the decision
            ai_analysis_data: AI analysis data that influenced the decision
            request_metadata: Additional request metadata (IP, user agent, etc.)
            
        Returns:
            AuditTrailEntry object
        """
        try:
            audit_entry = AuditTrailEntry(
                entry_id="",  # Will be auto-generated
                event_type=event_type,
                disbursement_id=disbursement_id,
                user_id=user_id,
                action_taken=action_taken,
                decision_rationale=decision_rationale,
                ai_analysis_data=ai_analysis_data,
                timestamp=datetime.utcnow(),
                ip_address=request_metadata.get("ip_address") if request_metadata else None,
                user_agent=request_metadata.get("user_agent") if request_metadata else None
            )
            
            # Store in audit trail
            self.audit_trail.append(audit_entry)
            
            # Log audit entry for external audit systems
            await self._log_audit_entry(audit_entry)
            
            return audit_entry
            
        except Exception as e:
            error_context = {
                "service_name": "compliance_monitoring",
                "operation": "maintain_audit_trail",
                "disbursement_id": disbursement_id,
                "event_type": event_type
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            # Return minimal audit entry on error
            return AuditTrailEntry(
                entry_id="",
                event_type=event_type,
                disbursement_id=disbursement_id,
                user_id=user_id,
                action_taken=action_taken,
                decision_rationale=f"Audit trail error: {str(e)}",
                ai_analysis_data={},
                timestamp=datetime.utcnow()
            )
    
    async def generate_compliance_alerts(
        self,
        violations: List[ComplianceViolation],
        anomalies: List[SpendingAnomaly]
    ) -> Dict[str, Any]:
        """
        Generate alerts for compliance violations and spending anomalies.
        
        Args:
            violations: List of compliance violations
            anomalies: List of spending anomalies
            
        Returns:
            Dict with alert generation results
        """
        try:
            alerts_generated = []
            
            # Generate alerts for critical violations
            critical_violations = [v for v in violations if v.severity == "critical"]
            for violation in critical_violations:
                alert = await self._create_violation_alert(violation)
                alerts_generated.append(alert)
            
            # Generate alerts for high-confidence anomalies
            high_confidence_anomalies = [a for a in anomalies if a.confidence_score >= 0.8]
            for anomaly in high_confidence_anomalies:
                alert = await self._create_anomaly_alert(anomaly)
                alerts_generated.append(alert)
            
            # Send notifications to administrators
            if alerts_generated:
                await self._send_admin_notifications(alerts_generated)
            
            return {
                "alerts_generated": len(alerts_generated),
                "critical_violations": len(critical_violations),
                "high_confidence_anomalies": len(high_confidence_anomalies),
                "notifications_sent": len(alerts_generated),
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            error_context = {
                "service_name": "compliance_monitoring",
                "operation": "generate_compliance_alerts",
                "violations_count": len(violations),
                "anomalies_count": len(anomalies)
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def get_compliance_report(
        self,
        reporting_period: str,
        department: Optional[str] = None
    ) -> ComplianceReport:
        """
        Generate comprehensive compliance report for a given period.
        
        Args:
            reporting_period: Period for the report (e.g., "2024-01", "Q1-2024")
            department: Optional department filter
            
        Returns:
            ComplianceReport with comprehensive compliance analysis
        """
        try:
            # Get violations for the period
            period_violations = self._get_violations_for_period(reporting_period, department)
            
            # Get anomalies for the period
            period_anomalies = self._get_anomalies_for_period(reporting_period, department)
            
            # Get audit trail summary
            audit_summary = self._get_audit_summary(reporting_period, department)
            
            # Calculate overall compliance score
            overall_score = self._calculate_period_compliance_score(
                period_violations, period_anomalies, audit_summary
            )
            
            # Generate recommendations
            recommendations = self._generate_period_recommendations(
                period_violations, period_anomalies, overall_score
            )
            
            report = ComplianceReport(
                report_id="",  # Will be auto-generated
                reporting_period=reporting_period,
                overall_compliance_score=overall_score,
                violations_detected=period_violations,
                anomalies_detected=period_anomalies,
                audit_summary=audit_summary,
                recommendations=recommendations,
                generated_at=datetime.utcnow()
            )
            
            return report
            
        except Exception as e:
            error_context = {
                "service_name": "compliance_monitoring",
                "operation": "get_compliance_report",
                "reporting_period": reporting_period,
                "department": department
            }
            
            await error_handler.handle_service_error(e, error_context)
            
            # Return minimal report on error
            return ComplianceReport(
                report_id="",
                reporting_period=reporting_period,
                overall_compliance_score=0.0,
                violations_detected=[],
                anomalies_detected=[],
                audit_summary={"error": str(e)},
                recommendations=["Manual review required due to system error"],
                generated_at=datetime.utcnow()
            )
    
    # Private helper methods
    
    async def _perform_rule_based_analysis(
        self, 
        spending_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform rule-based compliance analysis."""
        
        analysis = {
            "compliance_score": 100.0,
            "rule_violations": [],
            "spending_limit_violations": [],
            "approval_threshold_violations": [],
            "frequency_violations": []
        }
        
        # Check spending limits
        for record in spending_data:
            issue_type = record.get("issue_type", "other")
            amount = record.get("amount", 0)
            
            limits = COMPLIANCE_RULES["spending_limits"].get(issue_type, 
                COMPLIANCE_RULES["spending_limits"]["other"])
            
            if amount > limits["max_amount"]:
                analysis["spending_limit_violations"].append({
                    "record_id": record.get("id"),
                    "amount": amount,
                    "limit": limits["max_amount"],
                    "excess": amount - limits["max_amount"]
                })
                analysis["compliance_score"] -= 10
            
            if amount > limits["approval_threshold"] and not record.get("approved_by"):
                analysis["approval_threshold_violations"].append({
                    "record_id": record.get("id"),
                    "amount": amount,
                    "threshold": limits["approval_threshold"]
                })
                analysis["compliance_score"] -= 5
        
        # Check frequency violations
        issue_counts = defaultdict(int)
        for record in spending_data:
            issue_type = record.get("issue_type", "other")
            issue_counts[issue_type] += 1
        
        for issue_type, count in issue_counts.items():
            if count > COMPLIANCE_RULES["anomaly_thresholds"]["frequency_threshold"]:
                analysis["frequency_violations"].append({
                    "issue_type": issue_type,
                    "count": count,
                    "threshold": COMPLIANCE_RULES["anomaly_thresholds"]["frequency_threshold"]
                })
                analysis["compliance_score"] -= 3
        
        # Ensure score doesn't go below 0
        analysis["compliance_score"] = max(0, analysis["compliance_score"])
        
        return analysis
    
    async def _detect_spending_anomalies(
        self, 
        spending_data: List[Dict[str, Any]]
    ) -> List[SpendingAnomaly]:
        """Detect spending anomalies using statistical and AI analysis."""
        
        anomalies = []
        
        if not spending_data:
            return anomalies
        
        # Calculate spending statistics
        amounts = [record.get("amount", 0) for record in spending_data]
        avg_amount = sum(amounts) / len(amounts) if amounts else 0
        
        # Detect amount spikes
        spike_threshold = avg_amount * COMPLIANCE_RULES["anomaly_thresholds"]["amount_spike"]
        
        for record in spending_data:
            amount = record.get("amount", 0)
            if amount > spike_threshold and avg_amount > 0:
                anomaly = SpendingAnomaly(
                    anomaly_id="",
                    anomaly_type="amount_spike",
                    confidence_score=min(amount / spike_threshold, 1.0),
                    description=f"Disbursement amount ₹{amount:,.2f} is {amount/avg_amount:.1f}x higher than average",
                    affected_disbursements=[record.get("id", "unknown")],
                    financial_impact=amount - avg_amount,
                    detected_at=datetime.utcnow(),
                    ai_analysis={"average_amount": avg_amount, "spike_threshold": spike_threshold}
                )
                anomalies.append(anomaly)
        
        # Detect contractor concentration
        contractor_amounts = defaultdict(float)
        total_amount = sum(amounts)
        
        for record in spending_data:
            contractor = record.get("contractor_name", "unknown")
            contractor_amounts[contractor] += record.get("amount", 0)
        
        concentration_threshold = total_amount * COMPLIANCE_RULES["anomaly_thresholds"]["contractor_concentration"]
        
        for contractor, amount in contractor_amounts.items():
            if amount > concentration_threshold and total_amount > 0:
                percentage = (amount / total_amount) * 100
                anomaly = SpendingAnomaly(
                    anomaly_id="",
                    anomaly_type="contractor_concentration",
                    confidence_score=min(percentage / 40, 1.0),
                    description=f"Contractor '{contractor}' received {percentage:.1f}% of total disbursements",
                    affected_disbursements=[r.get("id", "unknown") for r in spending_data 
                                          if r.get("contractor_name") == contractor],
                    financial_impact=amount,
                    detected_at=datetime.utcnow(),
                    ai_analysis={"contractor_percentage": percentage, "threshold": 40.0}
                )
                anomalies.append(anomaly)
        
        return anomalies
    
    async def _identify_compliance_violations(
        self, 
        spending_data: List[Dict[str, Any]],
        rule_analysis: Dict[str, Any]
    ) -> List[ComplianceViolation]:
        """Identify compliance violations from analysis results."""
        
        violations = []
        
        # Convert spending limit violations
        for violation in rule_analysis.get("spending_limit_violations", []):
            cv = ComplianceViolation(
                violation_id="",
                violation_type="spending_limit_exceeded",
                severity="high",
                description=f"Disbursement exceeded spending limit by ₹{violation['excess']:,.2f}",
                affected_records=[violation["record_id"]],
                detected_at=datetime.utcnow()
            )
            violations.append(cv)
        
        # Convert approval threshold violations
        for violation in rule_analysis.get("approval_threshold_violations", []):
            cv = ComplianceViolation(
                violation_id="",
                violation_type="approval_required",
                severity="medium",
                description=f"Disbursement of ₹{violation['amount']:,.2f} requires approval",
                affected_records=[violation["record_id"]],
                detected_at=datetime.utcnow()
            )
            violations.append(cv)
        
        # Convert frequency violations
        for violation in rule_analysis.get("frequency_violations", []):
            cv = ComplianceViolation(
                violation_id="",
                violation_type="frequency_anomaly",
                severity="low",
                description=f"Unusual frequency of {violation['issue_type']} issues: {violation['count']} in period",
                affected_records=[],
                detected_at=datetime.utcnow()
            )
            violations.append(cv)
        
        return violations
    
    def _calculate_compliance_score(
        self,
        ai_score: float,
        rule_score: float,
        violation_count: int,
        anomaly_count: int
    ) -> float:
        """Calculate overall compliance score."""
        
        # Weight the scores
        weighted_score = (ai_score * 0.4) + (rule_score * 0.6)
        
        # Apply penalties for violations and anomalies
        violation_penalty = min(violation_count * 5, 30)
        anomaly_penalty = min(anomaly_count * 3, 20)
        
        final_score = weighted_score - violation_penalty - anomaly_penalty
        
        return max(0, min(100, final_score))
    
    def _generate_compliance_recommendations(
        self,
        governance_analysis,
        violations: List[ComplianceViolation],
        anomalies: List[SpendingAnomaly]
    ) -> List[str]:
        """Generate compliance recommendations based on analysis."""
        
        recommendations = []
        
        # Add AI recommendations
        if hasattr(governance_analysis, 'recommendations'):
            recommendations.extend(governance_analysis.recommendations)
        
        # Add violation-specific recommendations
        if violations:
            recommendations.append("Review and strengthen spending limit enforcement")
            recommendations.append("Implement automated approval workflows for high-value disbursements")
        
        # Add anomaly-specific recommendations
        if anomalies:
            recommendations.append("Investigate spending anomalies and implement preventive controls")
            recommendations.append("Diversify contractor selection to reduce concentration risk")
        
        # Add general recommendations
        recommendations.extend([
            "Implement real-time compliance monitoring dashboards",
            "Conduct regular compliance training for staff",
            "Establish clear escalation procedures for violations"
        ])
        
        return list(set(recommendations))  # Remove duplicates
    
    async def _generate_compliance_alerts(
        self,
        violations: List[ComplianceViolation],
        anomalies: List[SpendingAnomaly]
    ) -> None:
        """Generate and send compliance alerts."""
        
        # This would integrate with the notification service
        # For now, we'll just log the alerts
        
        for violation in violations:
            if violation.severity in ["high", "critical"]:
                print(f"COMPLIANCE ALERT: {violation.violation_type} - {violation.description}")
        
        for anomaly in anomalies:
            if anomaly.confidence_score >= 0.8:
                print(f"ANOMALY ALERT: {anomaly.anomaly_type} - {anomaly.description}")
    
    # Additional helper methods for audit trail and reporting
    
    async def _log_audit_entry(self, audit_entry: AuditTrailEntry) -> None:
        """Log audit entry to external systems."""
        # This would integrate with external audit logging systems
        # For now, we'll just store it locally
        pass
    
    async def _create_violation_alert(self, violation: ComplianceViolation) -> Dict[str, Any]:
        """Create alert for compliance violation."""
        return {
            "alert_type": "compliance_violation",
            "severity": violation.severity,
            "message": violation.description,
            "violation_id": violation.violation_id,
            "timestamp": violation.detected_at.isoformat()
        }
    
    async def _create_anomaly_alert(self, anomaly: SpendingAnomaly) -> Dict[str, Any]:
        """Create alert for spending anomaly."""
        return {
            "alert_type": "spending_anomaly",
            "confidence": anomaly.confidence_score,
            "message": anomaly.description,
            "anomaly_id": anomaly.anomaly_id,
            "timestamp": anomaly.detected_at.isoformat()
        }
    
    async def _send_admin_notifications(self, alerts: List[Dict[str, Any]]) -> None:
        """Send notifications to administrators."""
        # This would integrate with the notification service
        # For now, we'll just log the notifications
        for alert in alerts:
            print(f"ADMIN NOTIFICATION: {alert['alert_type']} - {alert['message']}")
    
    def _get_violations_for_period(
        self, 
        period: str, 
        department: Optional[str] = None
    ) -> List[ComplianceViolation]:
        """Get violations for a specific period."""
        # This would query the database for violations in the period
        # For now, return from in-memory history
        return [v for v in self.violation_history if period in str(v.detected_at)]
    
    def _get_anomalies_for_period(
        self, 
        period: str, 
        department: Optional[str] = None
    ) -> List[SpendingAnomaly]:
        """Get anomalies for a specific period."""
        # This would query the database for anomalies in the period
        # For now, return from in-memory history
        return [a for a in self.anomaly_history if period in str(a.detected_at)]
    
    def _get_audit_summary(
        self, 
        period: str, 
        department: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get audit trail summary for a period."""
        period_entries = [e for e in self.audit_trail if period in str(e.timestamp)]
        
        return {
            "total_entries": len(period_entries),
            "event_types": list(set(e.event_type for e in period_entries)),
            "users_involved": list(set(e.user_id for e in period_entries if e.user_id)),
            "period": period
        }
    
    def _calculate_period_compliance_score(
        self,
        violations: List[ComplianceViolation],
        anomalies: List[SpendingAnomaly],
        audit_summary: Dict[str, Any]
    ) -> float:
        """Calculate compliance score for a reporting period."""
        
        base_score = 100.0
        
        # Deduct points for violations
        for violation in violations:
            if violation.severity == "critical":
                base_score -= 15
            elif violation.severity == "high":
                base_score -= 10
            elif violation.severity == "medium":
                base_score -= 5
            else:
                base_score -= 2
        
        # Deduct points for anomalies
        for anomaly in anomalies:
            base_score -= anomaly.confidence_score * 5
        
        return max(0, base_score)
    
    def _generate_period_recommendations(
        self,
        violations: List[ComplianceViolation],
        anomalies: List[SpendingAnomaly],
        compliance_score: float
    ) -> List[str]:
        """Generate recommendations for a reporting period."""
        
        recommendations = []
        
        if compliance_score < 70:
            recommendations.append("Immediate compliance review required")
            recommendations.append("Implement enhanced monitoring controls")
        elif compliance_score < 85:
            recommendations.append("Strengthen compliance procedures")
            recommendations.append("Increase audit frequency")
        
        if violations:
            recommendations.append("Address identified compliance violations")
            recommendations.append("Review and update compliance policies")
        
        if anomalies:
            recommendations.append("Investigate spending anomalies")
            recommendations.append("Implement anomaly prevention measures")
        
        return recommendations
    
    # Placeholder methods for AI anomaly detection
    async def _detect_ai_anomalies(
        self, 
        disbursement_data: Dict[str, Any],
        historical_data: List[Dict[str, Any]] = None
    ) -> List[SpendingAnomaly]:
        """Detect anomalies using AI analysis."""
        # This would use the AI integration service for advanced anomaly detection
        # For now, return empty list
        return []
    
    async def _detect_statistical_anomalies(
        self, 
        disbursement_data: Dict[str, Any],
        historical_data: List[Dict[str, Any]] = None
    ) -> List[SpendingAnomaly]:
        """Detect anomalies using statistical analysis."""
        # This would implement statistical anomaly detection algorithms
        # For now, return empty list
        return []
    
    async def _detect_pattern_anomalies(
        self, 
        disbursement_data: Dict[str, Any]
    ) -> List[SpendingAnomaly]:
        """Detect anomalies using pattern analysis."""
        # This would implement pattern-based anomaly detection
        # For now, return empty list
        return []


# Global compliance monitoring service instance
compliance_monitoring_service = ComplianceMonitoringService()