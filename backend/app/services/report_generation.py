"""
Multi-Format Report Generation Service

This service provides comprehensive report generation in multiple formats (PDF, CSV, JSON)
with ROI metrics calculation and governance reports with compliance scores.
"""

import os
import json
import csv
import io
import asyncio
from typing import Dict, Any, List, Optional, Union, BinaryIO, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from dotenv import load_dotenv

# PDF generation imports
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

from app.models.budget import Budget, FundDisbursement, BudgetAnalysis
from app.models.issue import Issue, IssueType, IssueStatus
from app.models.ward import Ward
from app.services.spending_analytics import SpendingAnalyticsService
from app.services.budget_analysis import BudgetAnalysisService

# Load environment variables
load_dotenv()

@dataclass
class ROIMetrics:
    """ROI metrics for civic issues."""
    total_investment: float
    issues_resolved: int
    cost_per_resolution: float
    citizen_satisfaction_score: float
    infrastructure_improvement_score: float
    time_savings_value: float
    economic_impact_value: float
    social_impact_score: float
    overall_roi_percentage: float
    roi_category: str  # excellent, good, fair, poor
    calculation_period: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()

@dataclass
class GovernanceReport:
    """Governance report with compliance scores."""
    governance_score: float
    transparency_score: float
    accountability_score: float
    efficiency_score: float
    compliance_violations: List[Dict[str, Any]]
    spending_anomalies: List[Dict[str, Any]]
    audit_findings: List[Dict[str, Any]]
    recommendations: List[str]
    compliance_percentage: float
    risk_assessment: Dict[str, Any]
    fiscal_year: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()

@dataclass
class ReportData:
    """Comprehensive report data structure."""
    report_type: str
    title: str
    summary: str
    data_sections: Dict[str, Any]
    metrics: Dict[str, float]
    charts_data: Dict[str, Any]
    recommendations: List[str]
    metadata: Dict[str, Any]
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()


class ReportGenerationService:
    """
    Service for multi-format report generation with ROI metrics and governance reports.
    
    Supports PDF, CSV, and JSON formats with comprehensive analytics and compliance scoring.
    """
    
    def __init__(self):
        self.spending_analytics_service = SpendingAnalyticsService()
        self.budget_analysis_service = BudgetAnalysisService()
    
    async def generate_report(
        self,
        db: AsyncSession,
        report_type: str,
        format_type: str,
        filters: Optional[Dict[str, Any]] = None
    ) -> Union[bytes, str, Dict[str, Any]]:
        """
        Generate report in specified format.
        
        Args:
            db: Database session
            report_type: Type of report (spending_analysis, roi_metrics, governance_audit)
            format_type: Output format (pdf, csv, json)
            filters: Optional filters for report data
            
        Returns:
            Report data in requested format
            
        Requirements: 4.4
        """
        # Generate report data based on type
        if report_type == "spending_analysis":
            report_data = await self._generate_spending_analysis_report(db, filters)
        elif report_type == "roi_metrics":
            report_data = await self._generate_roi_metrics_report(db, filters)
        elif report_type == "governance_audit":
            report_data = await self._generate_governance_audit_report(db, filters)
        else:
            raise ValueError(f"Unsupported report type: {report_type}")
        
        # Convert to requested format
        if format_type.lower() == "pdf":
            return await self._generate_pdf_report(report_data)
        elif format_type.lower() == "csv":
            return await self._generate_csv_report(report_data)
        elif format_type.lower() == "json":
            return await self._generate_json_report(report_data)
        else:
            raise ValueError(f"Unsupported format type: {format_type}")
    
    async def calculate_roi_metrics(
        self,
        db: AsyncSession,
        time_period: str = "1y",
        department: Optional[str] = None
    ) -> ROIMetrics:
        """
        Calculate comprehensive ROI metrics for civic issues.
        
        Args:
            db: Database session
            time_period: Time period for ROI calculation
            department: Optional department filter
            
        Returns:
            ROIMetrics with detailed ROI analysis
            
        Requirements: 4.5
        """
        # Parse time period
        days_map = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
        days = days_map.get(time_period, 365)
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get total investment (disbursements)
        disbursement_query = select(FundDisbursement, Budget).join(
            Budget, FundDisbursement.budget_id == Budget.id
        ).where(FundDisbursement.created_at >= since)
        
        if department:
            disbursement_query = disbursement_query.where(Budget.department == department)
        
        disbursement_result = await db.execute(disbursement_query)
        disbursements = disbursement_result.all()
        
        total_investment = sum(d.amount for d, _ in disbursements)
        
        # Get resolved issues count
        resolved_query = select(Issue).where(
            and_(
                Issue.resolved_at >= since,
                Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED])
            )
        )
        
        resolved_result = await db.execute(resolved_query)
        resolved_issues = resolved_result.scalars().all()
        issues_resolved = len(resolved_issues)
        
        # Calculate cost per resolution
        cost_per_resolution = total_investment / issues_resolved if issues_resolved > 0 else 0
        
        # Calculate citizen satisfaction score (based on resolution quality)
        quality_scores = []
        for issue in resolved_issues:
            if issue.ai_analysis and "resolution_verification" in issue.ai_analysis:
                quality_score = issue.ai_analysis["resolution_verification"].get("quality_score", 5)
                quality_scores.append(quality_score)
        
        citizen_satisfaction_score = (sum(quality_scores) / len(quality_scores) * 10) if quality_scores else 70
        
        # Calculate infrastructure improvement score
        # Based on issue types resolved and their impact
        infrastructure_impact_weights = {
            "pothole": 8,
            "road_damage": 9,
            "water_leakage": 7,
            "drainage_block": 6,
            "broken_streetlight": 5,
            "open_manhole": 9,
            "illegal_construction": 8,
            "encroachment": 6,
            "garbage_overflow": 4,
            "other": 5
        }
        
        infrastructure_scores = []
        for issue in resolved_issues:
            issue_type = issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type)
            impact_weight = infrastructure_impact_weights.get(issue_type, 5)
            infrastructure_scores.append(impact_weight)
        
        infrastructure_improvement_score = (sum(infrastructure_scores) / len(infrastructure_scores) * 10) if infrastructure_scores else 60
        
        # Calculate time savings value (estimated)
        # Based on average resolution time improvement
        avg_resolution_times = []
        for issue in resolved_issues:
            if issue.resolved_at and issue.created_at:
                resolution_time = (issue.resolved_at - issue.created_at).total_seconds() / 3600  # hours
                avg_resolution_times.append(resolution_time)
        
        avg_resolution_time = sum(avg_resolution_times) / len(avg_resolution_times) if avg_resolution_times else 48
        
        # Estimate time savings value (faster resolution = higher value)
        baseline_resolution_time = 72  # 3 days baseline
        time_savings_hours = max(0, baseline_resolution_time - avg_resolution_time) * issues_resolved
        time_savings_value = time_savings_hours * 500  # ₹500 per hour saved (estimated)
        
        # Calculate economic impact value
        # Based on infrastructure improvements and prevented damages
        economic_impact_per_issue = {
            "pothole": 15000,  # Prevented vehicle damage
            "road_damage": 25000,
            "water_leakage": 20000,  # Prevented water waste
            "drainage_block": 18000,  # Prevented flooding
            "broken_streetlight": 8000,  # Safety improvement
            "open_manhole": 30000,  # Safety and liability
            "illegal_construction": 50000,  # Legal and safety
            "encroachment": 20000,
            "garbage_overflow": 10000,  # Health improvement
            "other": 12000
        }
        
        economic_impact_value = 0
        for issue in resolved_issues:
            issue_type = issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type)
            impact_value = economic_impact_per_issue.get(issue_type, 12000)
            economic_impact_value += impact_value
        
        # Calculate social impact score
        # Based on issue types and their social benefits
        social_impact_weights = {
            "pothole": 6,
            "road_damage": 7,
            "water_leakage": 8,
            "drainage_block": 7,
            "broken_streetlight": 9,  # Safety
            "open_manhole": 10,  # Safety
            "illegal_construction": 8,
            "encroachment": 6,
            "garbage_overflow": 9,  # Health
            "other": 6
        }
        
        social_scores = []
        for issue in resolved_issues:
            issue_type = issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type)
            social_weight = social_impact_weights.get(issue_type, 6)
            social_scores.append(social_weight)
        
        social_impact_score = (sum(social_scores) / len(social_scores) * 10) if social_scores else 65
        
        # Calculate overall ROI percentage
        total_benefits = time_savings_value + economic_impact_value
        roi_percentage = ((total_benefits - total_investment) / total_investment * 100) if total_investment > 0 else 0
        
        # Determine ROI category
        if roi_percentage >= 200:
            roi_category = "excellent"
        elif roi_percentage >= 100:
            roi_category = "good"
        elif roi_percentage >= 50:
            roi_category = "fair"
        else:
            roi_category = "poor"
        
        return ROIMetrics(
            total_investment=round(total_investment, 2),
            issues_resolved=issues_resolved,
            cost_per_resolution=round(cost_per_resolution, 2),
            citizen_satisfaction_score=round(citizen_satisfaction_score, 2),
            infrastructure_improvement_score=round(infrastructure_improvement_score, 2),
            time_savings_value=round(time_savings_value, 2),
            economic_impact_value=round(economic_impact_value, 2),
            social_impact_score=round(social_impact_score, 2),
            overall_roi_percentage=round(roi_percentage, 2),
            roi_category=roi_category,
            calculation_period=time_period
        )
    
    async def generate_governance_report(
        self,
        db: AsyncSession,
        fiscal_year: str,
        department: Optional[str] = None
    ) -> GovernanceReport:
        """
        Generate governance report with compliance scores.
        
        Args:
            db: Database session
            fiscal_year: Fiscal year for governance analysis
            department: Optional department filter
            
        Returns:
            GovernanceReport with compliance analysis
            
        Requirements: 6.4
        """
        # Get budget data for the fiscal year
        budget_query = select(Budget).where(Budget.fiscal_year == fiscal_year)
        if department:
            budget_query = budget_query.where(Budget.department == department)
        
        budget_result = await db.execute(budget_query)
        budgets = budget_result.scalars().all()
        
        # Get disbursements for the fiscal year
        disbursement_query = select(FundDisbursement, Budget).join(
            Budget, FundDisbursement.budget_id == Budget.id
        ).where(Budget.fiscal_year == fiscal_year)
        
        if department:
            disbursement_query = disbursement_query.where(Budget.department == department)
        
        disbursement_result = await db.execute(disbursement_query)
        disbursements = disbursement_result.all()
        
        # Calculate governance scores
        governance_score = await self._calculate_governance_score(budgets, disbursements)
        transparency_score = await self._calculate_transparency_score(budgets, disbursements)
        accountability_score = await self._calculate_accountability_score(disbursements)
        efficiency_score = await self._calculate_efficiency_score(budgets, disbursements)
        
        # Identify compliance violations
        compliance_violations = await self._identify_compliance_violations(budgets, disbursements)
        
        # Detect spending anomalies
        spending_anomalies = await self._detect_spending_anomalies(disbursements)
        
        # Generate audit findings
        audit_findings = await self._generate_audit_findings(budgets, disbursements)
        
        # Generate recommendations
        recommendations = await self._generate_governance_recommendations(
            governance_score, transparency_score, accountability_score, efficiency_score,
            compliance_violations, spending_anomalies
        )
        
        # Calculate overall compliance percentage
        total_disbursements = len(disbursements)
        compliant_disbursements = total_disbursements - len(compliance_violations)
        compliance_percentage = (compliant_disbursements / total_disbursements * 100) if total_disbursements > 0 else 100
        
        # Generate risk assessment
        risk_assessment = {
            "overall_risk_level": "low" if governance_score >= 80 else "medium" if governance_score >= 60 else "high",
            "financial_risk": len(spending_anomalies),
            "compliance_risk": len(compliance_violations),
            "operational_risk": 100 - efficiency_score,
            "reputation_risk": 100 - transparency_score
        }
        
        return GovernanceReport(
            governance_score=round(governance_score, 2),
            transparency_score=round(transparency_score, 2),
            accountability_score=round(accountability_score, 2),
            efficiency_score=round(efficiency_score, 2),
            compliance_violations=compliance_violations,
            spending_anomalies=spending_anomalies,
            audit_findings=audit_findings,
            recommendations=recommendations,
            compliance_percentage=round(compliance_percentage, 2),
            risk_assessment=risk_assessment,
            fiscal_year=fiscal_year
        )
    
    # Private helper methods for report generation
    
    async def _generate_spending_analysis_report(
        self,
        db: AsyncSession,
        filters: Optional[Dict[str, Any]]
    ) -> ReportData:
        """Generate spending analysis report data."""
        time_period = filters.get("time_period", "30d") if filters else "30d"
        department = filters.get("department") if filters else None
        
        # Get spending patterns and trends
        patterns = await self.spending_analytics_service.track_spending_patterns(
            db, time_period, department
        )
        trends = await self.spending_analytics_service.analyze_spending_trends(
            db, time_period, department
        )
        efficiency = await self.spending_analytics_service.calculate_efficiency_metrics(
            db, time_period, department
        )
        
        return ReportData(
            report_type="spending_analysis",
            title=f"Spending Analysis Report - {time_period}",
            summary=f"Comprehensive spending analysis for {time_period} period showing {patterns.total_spending:,.2f} total spending across {patterns.total_issues} issues.",
            data_sections={
                "spending_patterns": asdict(patterns),
                "trends": asdict(trends),
                "efficiency_metrics": asdict(efficiency)
            },
            metrics={
                "total_spending": patterns.total_spending,
                "total_issues": patterns.total_issues,
                "cost_per_issue": efficiency.cost_per_issue,
                "efficiency_score": efficiency.cost_effectiveness_score
            },
            charts_data={
                "spending_by_type": patterns.by_issue_type,
                "spending_by_department": patterns.by_department,
                "monthly_trends": patterns.by_time_period
            },
            recommendations=[
                f"Focus on {trends.efficiency_trend} efficiency trend",
                "Optimize spending in high-cost categories",
                "Implement preventive measures for recurring issues"
            ],
            metadata={
                "time_period": time_period,
                "department": department,
                "analysis_confidence": trends.trend_confidence
            }
        )
    
    async def _generate_roi_metrics_report(
        self,
        db: AsyncSession,
        filters: Optional[Dict[str, Any]]
    ) -> ReportData:
        """Generate ROI metrics report data."""
        time_period = filters.get("time_period", "1y") if filters else "1y"
        department = filters.get("department") if filters else None
        
        roi_metrics = await self.calculate_roi_metrics(db, time_period, department)
        
        return ReportData(
            report_type="roi_metrics",
            title=f"ROI Metrics Report - {time_period}",
            summary=f"ROI analysis shows {roi_metrics.overall_roi_percentage:.1f}% return on investment with {roi_metrics.issues_resolved} issues resolved.",
            data_sections={
                "roi_metrics": asdict(roi_metrics)
            },
            metrics={
                "total_investment": roi_metrics.total_investment,
                "issues_resolved": roi_metrics.issues_resolved,
                "roi_percentage": roi_metrics.overall_roi_percentage,
                "citizen_satisfaction": roi_metrics.citizen_satisfaction_score
            },
            charts_data={
                "roi_breakdown": {
                    "investment": roi_metrics.total_investment,
                    "time_savings": roi_metrics.time_savings_value,
                    "economic_impact": roi_metrics.economic_impact_value
                },
                "impact_scores": {
                    "citizen_satisfaction": roi_metrics.citizen_satisfaction_score,
                    "infrastructure_improvement": roi_metrics.infrastructure_improvement_score,
                    "social_impact": roi_metrics.social_impact_score
                }
            },
            recommendations=[
                f"ROI category: {roi_metrics.roi_category}",
                "Focus on high-impact issue types",
                "Improve resolution efficiency to increase ROI"
            ],
            metadata={
                "time_period": time_period,
                "department": department,
                "roi_category": roi_metrics.roi_category
            }
        )
    
    async def _generate_governance_audit_report(
        self,
        db: AsyncSession,
        filters: Optional[Dict[str, Any]]
    ) -> ReportData:
        """Generate governance audit report data."""
        fiscal_year = filters.get("fiscal_year", str(datetime.now().year)) if filters else str(datetime.now().year)
        department = filters.get("department") if filters else None
        
        governance_report = await self.generate_governance_report(db, fiscal_year, department)
        
        return ReportData(
            report_type="governance_audit",
            title=f"Governance Audit Report - FY {fiscal_year}",
            summary=f"Governance audit shows {governance_report.governance_score:.1f}/100 overall score with {governance_report.compliance_percentage:.1f}% compliance rate.",
            data_sections={
                "governance_metrics": asdict(governance_report)
            },
            metrics={
                "governance_score": governance_report.governance_score,
                "transparency_score": governance_report.transparency_score,
                "compliance_percentage": governance_report.compliance_percentage,
                "violations_count": len(governance_report.compliance_violations)
            },
            charts_data={
                "governance_scores": {
                    "governance": governance_report.governance_score,
                    "transparency": governance_report.transparency_score,
                    "accountability": governance_report.accountability_score,
                    "efficiency": governance_report.efficiency_score
                },
                "risk_assessment": governance_report.risk_assessment
            },
            recommendations=governance_report.recommendations,
            metadata={
                "fiscal_year": fiscal_year,
                "department": department,
                "audit_date": datetime.utcnow().isoformat()
            }
        )
    
    async def _generate_pdf_report(self, report_data: ReportData) -> bytes:
        """Generate PDF report from report data."""
        if not PDF_AVAILABLE:
            raise ImportError("ReportLab is required for PDF generation. Install with: pip install reportlab")
        
        buffer = io.BytesIO()
        doc = SimpleDocTemplate(buffer, pagesize=letter)
        styles = getSampleStyleSheet()
        story = []
        
        # Title
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=18,
            spaceAfter=30,
            alignment=TA_CENTER
        )
        story.append(Paragraph(report_data.title, title_style))
        story.append(Spacer(1, 12))
        
        # Summary
        story.append(Paragraph("Executive Summary", styles['Heading2']))
        story.append(Paragraph(report_data.summary, styles['Normal']))
        story.append(Spacer(1, 12))
        
        # Key Metrics
        story.append(Paragraph("Key Metrics", styles['Heading2']))
        metrics_data = [["Metric", "Value"]]
        for key, value in report_data.metrics.items():
            formatted_value = f"{value:,.2f}" if isinstance(value, float) else str(value)
            metrics_data.append([key.replace("_", " ").title(), formatted_value])
        
        metrics_table = Table(metrics_data)
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 14),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
            ('GRID', (0, 0), (-1, -1), 1, colors.black)
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 12))
        
        # Recommendations
        if report_data.recommendations:
            story.append(Paragraph("Recommendations", styles['Heading2']))
            for i, rec in enumerate(report_data.recommendations, 1):
                story.append(Paragraph(f"{i}. {rec}", styles['Normal']))
            story.append(Spacer(1, 12))
        
        # Metadata
        story.append(Paragraph("Report Metadata", styles['Heading2']))
        for key, value in report_data.metadata.items():
            story.append(Paragraph(f"<b>{key.replace('_', ' ').title()}:</b> {value}", styles['Normal']))
        
        # Generation timestamp
        story.append(Spacer(1, 12))
        story.append(Paragraph(f"Generated on: {report_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
        
        doc.build(story)
        buffer.seek(0)
        return buffer.getvalue()
    
    async def _generate_csv_report(self, report_data: ReportData) -> str:
        """Generate CSV report from report data."""
        output = io.StringIO()
        writer = csv.writer(output)
        
        # Write header
        writer.writerow([f"Report: {report_data.title}"])
        writer.writerow([f"Generated: {report_data.generated_at.strftime('%Y-%m-%d %H:%M:%S')}"])
        writer.writerow([])
        
        # Write summary
        writer.writerow(["Summary"])
        writer.writerow([report_data.summary])
        writer.writerow([])
        
        # Write metrics
        writer.writerow(["Key Metrics"])
        writer.writerow(["Metric", "Value"])
        for key, value in report_data.metrics.items():
            writer.writerow([key.replace("_", " ").title(), value])
        writer.writerow([])
        
        # Write recommendations
        if report_data.recommendations:
            writer.writerow(["Recommendations"])
            for i, rec in enumerate(report_data.recommendations, 1):
                writer.writerow([f"{i}", rec])
            writer.writerow([])
        
        # Write metadata
        writer.writerow(["Metadata"])
        for key, value in report_data.metadata.items():
            writer.writerow([key.replace("_", " ").title(), value])
        
        return output.getvalue()
    
    async def _generate_json_report(self, report_data: ReportData) -> Dict[str, Any]:
        """Generate JSON report from report data."""
        return {
            "report": asdict(report_data),
            "format": "json",
            "version": "1.0"
        }
    
    # Governance calculation helper methods
    
    async def _calculate_governance_score(self, budgets: List[Budget], disbursements: List[Tuple]) -> float:
        """Calculate overall governance score."""
        # Base score
        score = 80.0
        
        # Deduct for budget overruns
        for budget in budgets:
            if budget.spent_amount > budget.allocated_amount:
                score -= 5
        
        # Add for AI analysis usage
        ai_analyzed_count = sum(1 for d, _ in disbursements if d.ai_approval_score is not None)
        total_disbursements = len(disbursements)
        if total_disbursements > 0:
            ai_usage_rate = ai_analyzed_count / total_disbursements
            score += ai_usage_rate * 10
        
        return max(0, min(100, score))
    
    async def _calculate_transparency_score(self, budgets: List[Budget], disbursements: List[Tuple]) -> float:
        """Calculate transparency score."""
        score = 85.0
        
        # Check for complete documentation
        documented_disbursements = sum(1 for d, _ in disbursements if d.notes)
        total_disbursements = len(disbursements)
        if total_disbursements > 0:
            documentation_rate = documented_disbursements / total_disbursements
            score = 60 + (documentation_rate * 40)
        
        return max(0, min(100, score))
    
    async def _calculate_accountability_score(self, disbursements: List[Tuple]) -> float:
        """Calculate accountability score."""
        score = 75.0
        
        # Check for proper approval workflow
        approved_disbursements = sum(1 for d, _ in disbursements if d.approved_by)
        total_disbursements = len(disbursements)
        if total_disbursements > 0:
            approval_rate = approved_disbursements / total_disbursements
            score = 50 + (approval_rate * 50)
        
        return max(0, min(100, score))
    
    async def _calculate_efficiency_score(self, budgets: List[Budget], disbursements: List[Tuple]) -> float:
        """Calculate efficiency score."""
        if not budgets:
            return 70.0
        
        # Calculate average efficiency score from AI analysis
        efficiency_scores = [b.efficiency_score for b in budgets if b.efficiency_score is not None]
        if efficiency_scores:
            return sum(efficiency_scores) / len(efficiency_scores)
        
        return 70.0
    
    async def _identify_compliance_violations(self, budgets: List[Budget], disbursements: List[Tuple]) -> List[Dict[str, Any]]:
        """Identify compliance violations."""
        violations = []
        
        # Check for budget overruns
        for budget in budgets:
            if budget.spent_amount > budget.allocated_amount:
                violations.append({
                    "type": "budget_overrun",
                    "severity": "high",
                    "description": f"Budget {budget.id} exceeded allocation by ₹{budget.spent_amount - budget.allocated_amount:,.2f}",
                    "budget_id": budget.id,
                    "department": budget.department
                })
        
        # Check for large disbursements without approval
        for disbursement, budget in disbursements:
            if disbursement.amount > 50000 and not disbursement.approved_by:
                violations.append({
                    "type": "unapproved_large_disbursement",
                    "severity": "medium",
                    "description": f"Disbursement of ₹{disbursement.amount:,.2f} lacks proper approval",
                    "disbursement_id": disbursement.id,
                    "amount": disbursement.amount
                })
        
        return violations
    
    async def _detect_spending_anomalies(self, disbursements: List[Tuple]) -> List[Dict[str, Any]]:
        """Detect spending anomalies."""
        anomalies = []
        
        if not disbursements:
            return anomalies
        
        # Calculate average disbursement amount
        amounts = [d.amount for d, _ in disbursements]
        avg_amount = sum(amounts) / len(amounts)
        
        # Identify outliers (amounts > 3x average)
        for disbursement, budget in disbursements:
            if disbursement.amount > avg_amount * 3:
                anomalies.append({
                    "type": "high_amount_outlier",
                    "severity": "medium",
                    "description": f"Disbursement amount ₹{disbursement.amount:,.2f} is {disbursement.amount/avg_amount:.1f}x the average",
                    "disbursement_id": disbursement.id,
                    "amount": disbursement.amount,
                    "average_amount": avg_amount
                })
        
        return anomalies
    
    async def _generate_audit_findings(self, budgets: List[Budget], disbursements: List[Tuple]) -> List[Dict[str, Any]]:
        """Generate audit findings."""
        findings = []
        
        # Check AI analysis coverage
        ai_analyzed_count = sum(1 for d, _ in disbursements if d.ai_approval_score is not None)
        total_disbursements = len(disbursements)
        
        if total_disbursements > 0:
            ai_coverage = ai_analyzed_count / total_disbursements
            if ai_coverage < 0.8:
                findings.append({
                    "category": "process_improvement",
                    "finding": f"Only {ai_coverage*100:.1f}% of disbursements have AI analysis",
                    "recommendation": "Increase AI analysis coverage for better decision making"
                })
        
        # Check budget utilization
        underutilized_budgets = [b for b in budgets if b.spent_amount / b.allocated_amount < 0.5]
        if underutilized_budgets:
            findings.append({
                "category": "budget_utilization",
                "finding": f"{len(underutilized_budgets)} budgets are underutilized (<50% spent)",
                "recommendation": "Review budget allocation and redistribute unused funds"
            })
        
        return findings
    
    async def _generate_governance_recommendations(
        self,
        governance_score: float,
        transparency_score: float,
        accountability_score: float,
        efficiency_score: float,
        violations: List[Dict[str, Any]],
        anomalies: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate governance recommendations."""
        recommendations = []
        
        if governance_score < 70:
            recommendations.append("Implement comprehensive governance framework to improve overall score")
        
        if transparency_score < 80:
            recommendations.append("Enhance documentation and public disclosure of disbursement decisions")
        
        if accountability_score < 75:
            recommendations.append("Strengthen approval workflows and responsibility assignment")
        
        if efficiency_score < 70:
            recommendations.append("Focus on improving operational efficiency and cost-effectiveness")
        
        if violations:
            recommendations.append(f"Address {len(violations)} compliance violations identified in the audit")
        
        if anomalies:
            recommendations.append(f"Investigate {len(anomalies)} spending anomalies for potential process improvements")
        
        if not recommendations:
            recommendations.append("Maintain current governance standards and continue monitoring")
        
        return recommendations