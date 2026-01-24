"""
Spending Pattern Tracking and Analytics Service

This service provides comprehensive spending pattern analysis, trend tracking,
and efficiency metrics calculation for the Smart Budget Management System.
"""

import os
import json
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc, text
from dotenv import load_dotenv

from app.models.budget import Budget, FundDisbursement, BudgetAnalysis
from app.models.issue import Issue, IssueType, IssueStatus
from app.models.ward import Ward
from app.services.budget_analysis import BudgetAnalysisService

# Load environment variables
load_dotenv()

@dataclass
class SpendingPatternData:
    """Spending pattern data by various dimensions."""
    by_issue_type: Dict[str, Dict[str, Any]]
    by_location: Dict[str, Dict[str, Any]]
    by_time_period: Dict[str, Dict[str, Any]]
    by_department: Dict[str, Dict[str, Any]]
    total_spending: float
    total_issues: int
    analysis_period: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()

@dataclass
class TrendAnalysis:
    """Trend analysis results."""
    spending_trend: str  # increasing, decreasing, stable
    efficiency_trend: str  # improving, declining, stable
    seasonal_patterns: Dict[str, Any]
    growth_rate: float
    efficiency_change: float
    trend_confidence: float
    analysis_period: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()

@dataclass
class EfficiencyMetrics:
    """Efficiency metrics calculation results."""
    cost_per_issue: float
    resolution_efficiency: float
    budget_utilization_efficiency: float
    time_to_resolution_avg: float
    cost_effectiveness_score: float
    department_efficiency_scores: Dict[str, float]
    location_efficiency_scores: Dict[str, float]
    analysis_period: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()

@dataclass
class ComparativeAnalysis:
    """Comparative analysis between time periods."""
    current_period: Dict[str, Any]
    previous_period: Dict[str, Any]
    percentage_changes: Dict[str, float]
    significant_changes: List[Dict[str, Any]]
    improvement_areas: List[str]
    concern_areas: List[str]
    analysis_summary: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()


class SpendingAnalyticsService:
    """
    Service for comprehensive spending pattern tracking and analytics.
    
    Implements tracking by issue type, location, and time period with
    trend analysis and efficiency metrics calculation.
    """
    
    def __init__(self):
        self.budget_analysis_service = BudgetAnalysisService()
    
    async def track_spending_patterns(
        self,
        db: AsyncSession,
        time_period: str = "30d",
        department: Optional[str] = None,
        fiscal_year: Optional[str] = None
    ) -> SpendingPatternData:
        """
        Track spending patterns by issue type, location, and time period.
        
        Args:
            db: Database session
            time_period: Time period for analysis (7d, 30d, 90d, 1y)
            department: Optional department filter
            fiscal_year: Optional fiscal year filter
            
        Returns:
            SpendingPatternData with comprehensive pattern analysis
            
        Requirements: 4.1
        """
        # Parse time period
        days_map = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
        days = days_map.get(time_period, 30)
        since = datetime.utcnow() - timedelta(days=days)
        
        # Get disbursements with related data
        query = select(FundDisbursement, Budget, Issue).join(
            Budget, FundDisbursement.budget_id == Budget.id
        ).join(
            Issue, FundDisbursement.issue_id == Issue.id
        ).where(FundDisbursement.created_at >= since)
        
        if department:
            query = query.where(Budget.department == department)
        if fiscal_year:
            query = query.where(Budget.fiscal_year == fiscal_year)
        
        result = await db.execute(query)
        disbursement_data = result.all()
        
        # Initialize pattern tracking dictionaries
        by_issue_type = defaultdict(lambda: {"total_amount": 0, "count": 0, "avg_amount": 0, "issues": []})
        by_location = defaultdict(lambda: {"total_amount": 0, "count": 0, "avg_amount": 0, "issues": []})
        by_time_period = defaultdict(lambda: {"total_amount": 0, "count": 0, "avg_amount": 0, "issues": []})
        by_department = defaultdict(lambda: {"total_amount": 0, "count": 0, "avg_amount": 0, "issues": []})
        
        total_spending = 0
        total_issues = 0
        
        # Process each disbursement
        for disbursement, budget, issue in disbursement_data:
            amount = disbursement.amount
            total_spending += amount
            total_issues += 1
            
            # Track by issue type
            issue_type = issue.issue_type.value if hasattr(issue.issue_type, 'value') else str(issue.issue_type)
            by_issue_type[issue_type]["total_amount"] += amount
            by_issue_type[issue_type]["count"] += 1
            by_issue_type[issue_type]["issues"].append({
                "issue_id": str(issue.id),
                "amount": amount,
                "date": disbursement.created_at.isoformat()
            })
            
            # Track by location (ward)
            ward_name = issue.ward_id or "Unknown"
            by_location[ward_name]["total_amount"] += amount
            by_location[ward_name]["count"] += 1
            by_location[ward_name]["issues"].append({
                "issue_id": str(issue.id),
                "amount": amount,
                "date": disbursement.created_at.isoformat()
            })
            
            # Track by time period (monthly)
            month_key = disbursement.created_at.strftime("%Y-%m")
            by_time_period[month_key]["total_amount"] += amount
            by_time_period[month_key]["count"] += 1
            by_time_period[month_key]["issues"].append({
                "issue_id": str(issue.id),
                "amount": amount,
                "date": disbursement.created_at.isoformat()
            })
            
            # Track by department
            dept = budget.department
            by_department[dept]["total_amount"] += amount
            by_department[dept]["count"] += 1
            by_department[dept]["issues"].append({
                "issue_id": str(issue.id),
                "amount": amount,
                "date": disbursement.created_at.isoformat()
            })
        
        # Calculate averages
        for category_dict in [by_issue_type, by_location, by_time_period, by_department]:
            for key, data in category_dict.items():
                if data["count"] > 0:
                    data["avg_amount"] = round(data["total_amount"] / data["count"], 2)
        
        return SpendingPatternData(
            by_issue_type=dict(by_issue_type),
            by_location=dict(by_location),
            by_time_period=dict(by_time_period),
            by_department=dict(by_department),
            total_spending=round(total_spending, 2),
            total_issues=total_issues,
            analysis_period=time_period
        )
    
    async def analyze_spending_trends(
        self,
        db: AsyncSession,
        time_period: str = "90d",
        department: Optional[str] = None
    ) -> TrendAnalysis:
        """
        Analyze spending trends and identify patterns.
        
        Args:
            db: Database session
            time_period: Time period for trend analysis
            department: Optional department filter
            
        Returns:
            TrendAnalysis with trend insights
            
        Requirements: 4.2
        """
        # Get current period data
        current_patterns = await self.track_spending_patterns(db, time_period, department)
        
        # Get previous period data for comparison
        days_map = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
        days = days_map.get(time_period, 90)
        
        # Calculate previous period dates
        current_end = datetime.utcnow()
        current_start = current_end - timedelta(days=days)
        previous_end = current_start
        previous_start = previous_end - timedelta(days=days)
        
        # Get previous period disbursements
        prev_query = select(FundDisbursement, Budget).join(
            Budget, FundDisbursement.budget_id == Budget.id
        ).where(
            and_(
                FundDisbursement.created_at >= previous_start,
                FundDisbursement.created_at < previous_end
            )
        )
        
        if department:
            prev_query = prev_query.where(Budget.department == department)
        
        prev_result = await db.execute(prev_query)
        prev_disbursements = prev_result.all()
        
        # Calculate previous period totals
        prev_total_spending = sum(d.amount for d, _ in prev_disbursements)
        prev_total_issues = len(prev_disbursements)
        
        # Calculate growth rate
        if prev_total_spending > 0:
            growth_rate = ((current_patterns.total_spending - prev_total_spending) / prev_total_spending) * 100
        else:
            growth_rate = 0.0
        
        # Determine spending trend
        if abs(growth_rate) < 5:
            spending_trend = "stable"
        elif growth_rate > 0:
            spending_trend = "increasing"
        else:
            spending_trend = "decreasing"
        
        # Calculate efficiency change (cost per issue)
        current_cost_per_issue = current_patterns.total_spending / current_patterns.total_issues if current_patterns.total_issues > 0 else 0
        prev_cost_per_issue = prev_total_spending / prev_total_issues if prev_total_issues > 0 else 0
        
        if prev_cost_per_issue > 0:
            efficiency_change = ((current_cost_per_issue - prev_cost_per_issue) / prev_cost_per_issue) * 100
        else:
            efficiency_change = 0.0
        
        # Determine efficiency trend (lower cost per issue is better)
        if abs(efficiency_change) < 5:
            efficiency_trend = "stable"
        elif efficiency_change < 0:
            efficiency_trend = "improving"
        else:
            efficiency_trend = "declining"
        
        # Analyze seasonal patterns
        seasonal_patterns = self._analyze_seasonal_patterns(current_patterns.by_time_period)
        
        # Calculate trend confidence based on data volume
        trend_confidence = min(1.0, (current_patterns.total_issues + prev_total_issues) / 100)
        
        return TrendAnalysis(
            spending_trend=spending_trend,
            efficiency_trend=efficiency_trend,
            seasonal_patterns=seasonal_patterns,
            growth_rate=round(growth_rate, 2),
            efficiency_change=round(efficiency_change, 2),
            trend_confidence=round(trend_confidence, 2),
            analysis_period=time_period
        )
    
    async def calculate_efficiency_metrics(
        self,
        db: AsyncSession,
        time_period: str = "30d",
        department: Optional[str] = None
    ) -> EfficiencyMetrics:
        """
        Calculate comprehensive efficiency metrics.
        
        Args:
            db: Database session
            time_period: Time period for metrics calculation
            department: Optional department filter
            
        Returns:
            EfficiencyMetrics with detailed efficiency analysis
            
        Requirements: 4.2
        """
        # Get spending patterns
        patterns = await self.track_spending_patterns(db, time_period, department)
        
        # Calculate basic efficiency metrics
        cost_per_issue = patterns.total_spending / patterns.total_issues if patterns.total_issues > 0 else 0
        
        # Get resolution data for efficiency calculation
        days_map = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
        days = days_map.get(time_period, 30)
        since = datetime.utcnow() - timedelta(days=days)
        
        # Query resolved issues in the period
        resolved_query = select(Issue).where(
            and_(
                Issue.resolved_at >= since,
                Issue.status.in_([IssueStatus.WORK_COMPLETED, IssueStatus.VERIFIED_RESOLVED])
            )
        )
        
        if department:
            # This would need a join with disbursements to filter by department
            # For now, we'll use all resolved issues
            pass
        
        resolved_result = await db.execute(resolved_query)
        resolved_issues = resolved_result.scalars().all()
        
        # Calculate resolution efficiency
        total_issues_in_period = patterns.total_issues
        resolved_count = len(resolved_issues)
        resolution_efficiency = (resolved_count / total_issues_in_period * 100) if total_issues_in_period > 0 else 0
        
        # Calculate average resolution time
        resolution_times = []
        for issue in resolved_issues:
            if issue.resolved_at and issue.created_at:
                resolution_time = (issue.resolved_at - issue.created_at).total_seconds() / 3600  # hours
                resolution_times.append(resolution_time)
        
        avg_resolution_time = sum(resolution_times) / len(resolution_times) if resolution_times else 0
        
        # Calculate budget utilization efficiency
        # Get budget data for the period
        budget_query = select(Budget)
        if department:
            budget_query = budget_query.where(Budget.department == department)
        
        budget_result = await db.execute(budget_query)
        budgets = budget_result.scalars().all()
        
        total_allocated = sum(b.allocated_amount for b in budgets)
        total_spent = sum(b.spent_amount for b in budgets)
        budget_utilization_efficiency = (total_spent / total_allocated * 100) if total_allocated > 0 else 0
        
        # Calculate cost effectiveness score (composite metric)
        # Lower cost per issue + higher resolution efficiency = better score
        normalized_cost = min(100, (10000 / cost_per_issue)) if cost_per_issue > 0 else 0
        cost_effectiveness_score = (normalized_cost + resolution_efficiency) / 2
        
        # Calculate department efficiency scores
        department_efficiency_scores = {}
        for dept, data in patterns.by_department.items():
            dept_cost_per_issue = data["avg_amount"]
            dept_normalized_cost = min(100, (10000 / dept_cost_per_issue)) if dept_cost_per_issue > 0 else 0
            department_efficiency_scores[dept] = round(dept_normalized_cost, 2)
        
        # Calculate location efficiency scores
        location_efficiency_scores = {}
        for location, data in patterns.by_location.items():
            loc_cost_per_issue = data["avg_amount"]
            loc_normalized_cost = min(100, (10000 / loc_cost_per_issue)) if loc_cost_per_issue > 0 else 0
            location_efficiency_scores[location] = round(loc_normalized_cost, 2)
        
        return EfficiencyMetrics(
            cost_per_issue=round(cost_per_issue, 2),
            resolution_efficiency=round(resolution_efficiency, 2),
            budget_utilization_efficiency=round(budget_utilization_efficiency, 2),
            time_to_resolution_avg=round(avg_resolution_time, 2),
            cost_effectiveness_score=round(cost_effectiveness_score, 2),
            department_efficiency_scores=department_efficiency_scores,
            location_efficiency_scores=location_efficiency_scores,
            analysis_period=time_period
        )
    
    async def generate_comparative_analysis(
        self,
        db: AsyncSession,
        current_period: str = "30d",
        comparison_period: str = "30d",
        department: Optional[str] = None
    ) -> ComparativeAnalysis:
        """
        Generate comparative analysis between time periods.
        
        Args:
            db: Database session
            current_period: Current time period for comparison
            comparison_period: Previous time period for comparison
            department: Optional department filter
            
        Returns:
            ComparativeAnalysis with detailed comparison
            
        Requirements: 4.3
        """
        # Get current period data
        current_patterns = await self.track_spending_patterns(db, current_period, department)
        current_efficiency = await self.calculate_efficiency_metrics(db, current_period, department)
        
        # Calculate previous period dates
        days_map = {"7d": 7, "30d": 30, "90d": 90, "1y": 365}
        days = days_map.get(comparison_period, 30)
        
        current_end = datetime.utcnow()
        current_start = current_end - timedelta(days=days)
        previous_end = current_start
        previous_start = previous_end - timedelta(days=days)
        
        # Get previous period disbursements for comparison
        prev_query = select(FundDisbursement, Budget, Issue).join(
            Budget, FundDisbursement.budget_id == Budget.id
        ).join(
            Issue, FundDisbursement.issue_id == Issue.id
        ).where(
            and_(
                FundDisbursement.created_at >= previous_start,
                FundDisbursement.created_at < previous_end
            )
        )
        
        if department:
            prev_query = prev_query.where(Budget.department == department)
        
        prev_result = await db.execute(prev_query)
        prev_disbursements = prev_result.all()
        
        # Calculate previous period metrics
        prev_total_spending = sum(d.amount for d, _, _ in prev_disbursements)
        prev_total_issues = len(prev_disbursements)
        prev_cost_per_issue = prev_total_spending / prev_total_issues if prev_total_issues > 0 else 0
        
        # Compile period data
        current_period_data = {
            "total_spending": current_patterns.total_spending,
            "total_issues": current_patterns.total_issues,
            "cost_per_issue": current_efficiency.cost_per_issue,
            "resolution_efficiency": current_efficiency.resolution_efficiency,
            "budget_utilization": current_efficiency.budget_utilization_efficiency
        }
        
        previous_period_data = {
            "total_spending": prev_total_spending,
            "total_issues": prev_total_issues,
            "cost_per_issue": prev_cost_per_issue,
            "resolution_efficiency": 0,  # Would need to calculate
            "budget_utilization": 0  # Would need to calculate
        }
        
        # Calculate percentage changes
        percentage_changes = {}
        for key in current_period_data:
            current_val = current_period_data[key]
            prev_val = previous_period_data[key]
            
            if prev_val > 0:
                change = ((current_val - prev_val) / prev_val) * 100
            else:
                change = 0.0
            
            percentage_changes[key] = round(change, 2)
        
        # Identify significant changes (>10% change)
        significant_changes = []
        for key, change in percentage_changes.items():
            if abs(change) > 10:
                direction = "increased" if change > 0 else "decreased"
                significant_changes.append({
                    "metric": key,
                    "change_percentage": change,
                    "direction": direction,
                    "significance": "high" if abs(change) > 25 else "moderate"
                })
        
        # Identify improvement and concern areas
        improvement_areas = []
        concern_areas = []
        
        if percentage_changes.get("cost_per_issue", 0) < -5:
            improvement_areas.append("Cost per issue reduced")
        elif percentage_changes.get("cost_per_issue", 0) > 10:
            concern_areas.append("Cost per issue increased significantly")
        
        if percentage_changes.get("resolution_efficiency", 0) > 5:
            improvement_areas.append("Resolution efficiency improved")
        elif percentage_changes.get("resolution_efficiency", 0) < -5:
            concern_areas.append("Resolution efficiency declined")
        
        if percentage_changes.get("total_spending", 0) > 20:
            concern_areas.append("Total spending increased significantly")
        
        # Generate analysis summary
        spending_change = percentage_changes.get("total_spending", 0)
        efficiency_change = percentage_changes.get("cost_per_issue", 0)
        
        if abs(spending_change) < 5 and abs(efficiency_change) < 5:
            summary = "Spending patterns remain stable with minimal changes from the previous period."
        elif spending_change > 10 and efficiency_change > 10:
            summary = "Both spending and cost per issue have increased, indicating potential efficiency concerns."
        elif spending_change > 10 and efficiency_change < 0:
            summary = "Spending increased but cost per issue improved, suggesting better resource utilization."
        else:
            summary = f"Spending changed by {spending_change:.1f}% with cost efficiency changing by {efficiency_change:.1f}%."
        
        return ComparativeAnalysis(
            current_period=current_period_data,
            previous_period=previous_period_data,
            percentage_changes=percentage_changes,
            significant_changes=significant_changes,
            improvement_areas=improvement_areas,
            concern_areas=concern_areas,
            analysis_summary=summary
        )
    
    def _analyze_seasonal_patterns(self, time_period_data: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze seasonal spending patterns from time period data."""
        if not time_period_data:
            return {}
        
        # Group by month to identify seasonal patterns
        monthly_spending = {}
        for period, data in time_period_data.items():
            try:
                month = int(period.split("-")[1])
                if month not in monthly_spending:
                    monthly_spending[month] = []
                monthly_spending[month].append(data["total_amount"])
            except (ValueError, IndexError):
                continue
        
        # Calculate average spending by month
        seasonal_averages = {}
        for month, amounts in monthly_spending.items():
            seasonal_averages[month] = sum(amounts) / len(amounts)
        
        # Identify peak and low seasons
        if seasonal_averages:
            peak_month = max(seasonal_averages, key=seasonal_averages.get)
            low_month = min(seasonal_averages, key=seasonal_averages.get)
            
            month_names = {
                1: "January", 2: "February", 3: "March", 4: "April",
                5: "May", 6: "June", 7: "July", 8: "August",
                9: "September", 10: "October", 11: "November", 12: "December"
            }
            
            return {
                "peak_month": month_names.get(peak_month, "Unknown"),
                "low_month": month_names.get(low_month, "Unknown"),
                "peak_spending": seasonal_averages[peak_month],
                "low_spending": seasonal_averages[low_month],
                "seasonal_variation": seasonal_averages[peak_month] - seasonal_averages[low_month],
                "monthly_averages": {month_names.get(k, str(k)): v for k, v in seasonal_averages.items()}
            }
        
        return {}