"""
Budget Notification Service

Handles budget threshold monitoring and real-time notifications.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_

from app.models.budget import Budget, FundDisbursement
from app.services.websocket_service import (
    broadcast_threshold_warning,
    broadcast_budget_change,
    broadcast_disbursement_update,
    broadcast_fund_tracking_update
)


class BudgetNotificationService:
    """Service for monitoring budget thresholds and sending notifications."""
    
    def __init__(self):
        # Threshold levels for warnings
        self.WARNING_THRESHOLD = 75.0  # 75% utilization
        self.CRITICAL_THRESHOLD = 90.0  # 90% utilization
        self.DEPLETION_THRESHOLD = 100.0  # 100% utilization
        
        # Track last notification sent to avoid spam
        self._last_notifications: Dict[str, datetime] = {}
    
    async def check_budget_thresholds(self, db: AsyncSession, budget_id: str) -> None:
        """
        Check budget thresholds and send notifications if needed.
        Requirements: 3.3, 3.5
        """
        # Get budget data
        result = await db.execute(select(Budget).where(Budget.id == budget_id))
        budget = result.scalars().first()
        
        if not budget:
            return
        
        # Calculate utilization percentage
        utilization = (budget.spent_amount / budget.allocated_amount * 100) if budget.allocated_amount > 0 else 0
        
        # Determine threshold type
        threshold_type = None
        if utilization >= self.DEPLETION_THRESHOLD:
            threshold_type = "depleted"
        elif utilization >= self.CRITICAL_THRESHOLD:
            threshold_type = "critical"
        elif utilization >= self.WARNING_THRESHOLD:
            threshold_type = "warning"
        
        # Send notification if threshold crossed and not recently notified
        if threshold_type:
            notification_key = f"{budget_id}_{threshold_type}"
            last_notification = self._last_notifications.get(notification_key)
            
            # Only send if not notified in the last hour
            if not last_notification or (datetime.utcnow() - last_notification).total_seconds() > 3600:
                await self._send_threshold_notification(budget, threshold_type, utilization)
                self._last_notifications[notification_key] = datetime.utcnow()
    
    async def _send_threshold_notification(self, budget: Budget, threshold_type: str, utilization: float) -> None:
        """Send threshold warning notification."""
        messages = {
            "warning": f"Budget {budget.department}-{budget.category} is at {utilization:.1f}% utilization",
            "critical": f"CRITICAL: Budget {budget.department}-{budget.category} is at {utilization:.1f}% utilization",
            "depleted": f"DEPLETED: Budget {budget.department}-{budget.category} has no remaining funds"
        }
        
        warning_data = {
            "budget_id": budget.id,
            "department": budget.department,
            "category": budget.category,
            "threshold_type": threshold_type,
            "current_utilization": utilization,
            "allocated_amount": budget.allocated_amount,
            "spent_amount": budget.spent_amount,
            "available_amount": budget.available_amount,
            "message": messages.get(threshold_type, "Budget threshold exceeded")
        }
        
        await broadcast_threshold_warning(warning_data)
    
    async def notify_budget_change(self, budget_data: Dict[str, Any]) -> None:
        """
        Notify about budget changes for real-time updates.
        Requirements: 3.3
        """
        await broadcast_budget_change(budget_data)
    
    async def notify_disbursement_update(self, disbursement_data: Dict[str, Any]) -> None:
        """
        Notify about disbursement updates.
        Requirements: 3.3
        """
        await broadcast_disbursement_update(disbursement_data)
    
    async def notify_fund_tracking_update(self, fund_data: Dict[str, Any]) -> None:
        """
        Notify about fund tracking updates.
        Requirements: 3.3
        """
        await broadcast_fund_tracking_update(fund_data)
    
    async def get_budget_health_status(self, db: AsyncSession, budget_id: str) -> Dict[str, Any]:
        """
        Get current budget health status for real-time display.
        Requirements: 3.5
        """
        result = await db.execute(select(Budget).where(Budget.id == budget_id))
        budget = result.scalars().first()
        
        if not budget:
            return {"status": "not_found"}
        
        utilization = (budget.spent_amount / budget.allocated_amount * 100) if budget.allocated_amount > 0 else 0
        
        # Determine status
        if utilization >= self.DEPLETION_THRESHOLD:
            status = "depleted"
            status_color = "#ef4444"  # red
        elif utilization >= self.CRITICAL_THRESHOLD:
            status = "critical"
            status_color = "#f97316"  # orange
        elif utilization >= self.WARNING_THRESHOLD:
            status = "warning"
            status_color = "#f59e0b"  # yellow
        else:
            status = "healthy"
            status_color = "#22c55e"  # green
        
        return {
            "status": status,
            "status_color": status_color,
            "utilization_percentage": round(utilization, 2),
            "allocated_amount": budget.allocated_amount,
            "spent_amount": budget.spent_amount,
            "available_amount": budget.available_amount,
            "department": budget.department,
            "category": budget.category,
            "last_updated": budget.updated_at.isoformat() if budget.updated_at else None
        }
    
    async def get_all_budget_alerts(self, db: AsyncSession) -> List[Dict[str, Any]]:
        """
        Get all current budget alerts for dashboard display.
        Requirements: 3.5
        """
        # Get all budgets
        result = await db.execute(select(Budget))
        budgets = result.scalars().all()
        
        alerts = []
        
        for budget in budgets:
            utilization = (budget.spent_amount / budget.allocated_amount * 100) if budget.allocated_amount > 0 else 0
            
            # Only include budgets that need attention
            if utilization >= self.WARNING_THRESHOLD:
                alert_type = "depleted" if utilization >= self.DEPLETION_THRESHOLD else \
                           "critical" if utilization >= self.CRITICAL_THRESHOLD else "warning"
                
                alerts.append({
                    "budget_id": budget.id,
                    "department": budget.department,
                    "category": budget.category,
                    "alert_type": alert_type,
                    "utilization_percentage": round(utilization, 2),
                    "allocated_amount": budget.allocated_amount,
                    "spent_amount": budget.spent_amount,
                    "available_amount": budget.available_amount,
                    "message": f"{budget.department}-{budget.category} at {utilization:.1f}% utilization"
                })
        
        # Sort by severity (depleted > critical > warning)
        severity_order = {"depleted": 3, "critical": 2, "warning": 1}
        alerts.sort(key=lambda x: severity_order.get(x["alert_type"], 0), reverse=True)
        
        return alerts


# Global service instance
budget_notification_service = BudgetNotificationService()