"""
System Monitoring Router

API endpoints for system monitoring, health checks, and admin notifications.
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.user import UserRole
from app.services.system_monitoring import (
    system_monitoring_service,
    AlertType,
    AlertSeverity,
    SystemAlert,
    HealthCheckResult,
    SystemMetrics
)
from app.services.integration_service import integration_service

router = APIRouter()


# ============ Pydantic Schemas ============

class AlertAcknowledgment(BaseModel):
    """Alert acknowledgment request."""
    notes: Optional[str] = ""


class AlertResolution(BaseModel):
    """Alert resolution request."""
    resolution_notes: str


class SystemStatusResponse(BaseModel):
    """System status dashboard response."""
    overall_status: str
    last_updated: str
    system_metrics: Optional[Dict[str, Any]]
    active_alerts: Dict[str, Any]
    service_health: Dict[str, Any]
    performance_summary: Dict[str, Any]


class DisbursementRecordResponse(BaseModel):
    """Disbursement record with drill-down response."""
    disbursement_id: str
    issue_id: str
    tracking_id: str
    amount: float
    status: str
    disbursement_type: str
    created_at: str
    disbursed_at: Optional[str]
    issue_details: Dict[str, Any]
    budget_details: Dict[str, Any]
    ai_analysis: Dict[str, Any]
    transaction_details: Dict[str, Any]
    approval_workflow: Optional[Dict[str, Any]]
    performance_metrics: Dict[str, Any]
    accessible_by_user: bool
    user_permissions: List[str]


class DisbursementListResponse(BaseModel):
    """Paginated disbursement list response."""
    disbursements: List[Dict[str, Any]]
    total: int
    page: int
    per_page: int
    total_pages: int
    user_role: str
    access_level: str


# ============ System Monitoring Endpoints ============

@router.get("/system-status", response_model=SystemStatusResponse)
async def get_system_status(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get comprehensive system status dashboard.
    
    Requirements: 8.4 - System-wide error logging and monitoring
    """
    try:
        # Check if user has admin privileges
        if current_user.get("role") not in [UserRole.ADMIN.value, UserRole.OFFICIAL.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to view system status"
            )
        
        # Get system status dashboard
        dashboard_data = await system_monitoring_service.get_system_status_dashboard()
        
        return SystemStatusResponse(**dashboard_data)
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "system_status", "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system status"
        )


@router.get("/health-checks")
async def get_health_checks(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get health check results for all services.
    
    Requirements: 8.4 - Create health checks for all integrated services
    """
    try:
        # Check admin privileges
        if current_user.get("role") != UserRole.ADMIN.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required for health checks"
            )
        
        # Perform health checks
        health_results = await system_monitoring_service.perform_health_checks()
        
        # Format response
        formatted_results = {}
        for service_name, result in health_results.items():
            formatted_results[service_name] = {
                "service_name": result.service_name,
                "status": result.status,
                "response_time_ms": result.response_time_ms,
                "last_check": result.last_check.isoformat(),
                "details": result.details,
                "issues": result.issues,
                "recommendations": result.recommendations
            }
        
        return {
            "health_checks": formatted_results,
            "overall_status": "healthy" if all(r.status == "healthy" for r in health_results.values()) else "degraded",
            "total_services": len(health_results),
            "healthy_services": len([r for r in health_results.values() if r.status == "healthy"]),
            "last_check": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "health_checks", "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to perform health checks"
        )


@router.post("/health-checks/trigger")
async def trigger_health_checks(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Manually trigger health checks for all services.
    
    Requirements: 8.4 - Create health checks for all integrated services
    """
    try:
        # Check admin privileges
        if current_user.get("role") != UserRole.ADMIN.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required to trigger health checks"
            )
        
        # Trigger health checks
        health_results = await system_monitoring_service.perform_health_checks()
        
        return {
            "message": "Health checks triggered successfully",
            "services_checked": list(health_results.keys()),
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "trigger_health_checks", "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to trigger health checks"
        )


@router.get("/alerts")
async def get_system_alerts(
    severity: Optional[str] = Query(None, description="Filter by severity: low, medium, high, critical"),
    alert_type: Optional[str] = Query(None, description="Filter by alert type"),
    limit: int = Query(50, le=100, description="Maximum number of alerts to return"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get system alerts with filtering options.
    
    Requirements: 8.5 - Admin notification system for critical errors
    """
    try:
        # Check admin privileges
        if current_user.get("role") not in [UserRole.ADMIN.value, UserRole.OFFICIAL.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to view system alerts"
            )
        
        # Get active alerts
        active_alerts = system_monitoring_service.active_alerts
        
        # Apply filters
        filtered_alerts = active_alerts
        
        if severity:
            try:
                severity_enum = AlertSeverity(severity.lower())
                filtered_alerts = [a for a in filtered_alerts if a.severity == severity_enum]
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid severity: {severity}"
                )
        
        if alert_type:
            try:
                type_enum = AlertType(alert_type.lower())
                filtered_alerts = [a for a in filtered_alerts if a.alert_type == type_enum]
            except ValueError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid alert type: {alert_type}"
                )
        
        # Sort by timestamp (newest first) and limit
        filtered_alerts = sorted(filtered_alerts, key=lambda x: x.timestamp, reverse=True)[:limit]
        
        # Format response
        formatted_alerts = []
        for alert in filtered_alerts:
            formatted_alerts.append({
                "alert_id": alert.alert_id,
                "alert_type": alert.alert_type.value,
                "severity": alert.severity.value,
                "title": alert.title,
                "message": alert.message,
                "timestamp": alert.timestamp.isoformat(),
                "source_service": alert.source_service,
                "affected_components": alert.affected_components,
                "resolution_steps": alert.resolution_steps,
                "acknowledged": alert.acknowledged,
                "resolved": alert.resolved,
                "resolved_at": alert.resolved_at.isoformat() if alert.resolved_at else None,
                "auto_resolved": alert.auto_resolved
            })
        
        return {
            "alerts": formatted_alerts,
            "total_active": len(system_monitoring_service.active_alerts),
            "filtered_count": len(formatted_alerts),
            "filters_applied": {
                "severity": severity,
                "alert_type": alert_type,
                "limit": limit
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "get_alerts", "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system alerts"
        )


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    acknowledgment: AlertAcknowledgment,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Acknowledge a system alert.
    
    Requirements: 8.5 - Admin notification system for critical errors
    """
    try:
        # Check admin privileges
        if current_user.get("role") not in [UserRole.ADMIN.value, UserRole.OFFICIAL.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to acknowledge alerts"
            )
        
        # Acknowledge alert
        success = await system_monitoring_service.acknowledge_alert(
            alert_id=alert_id,
            user_id=current_user["id"],
            notes=acknowledgment.notes
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found or already resolved"
            )
        
        return {
            "message": "Alert acknowledged successfully",
            "alert_id": alert_id,
            "acknowledged_by": current_user.get("name", "Unknown"),
            "acknowledged_at": datetime.utcnow().isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "acknowledge_alert", "alert_id": alert_id, "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to acknowledge alert"
        )


@router.post("/alerts/{alert_id}/resolve")
async def resolve_alert(
    alert_id: str,
    resolution: AlertResolution,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Resolve a system alert.
    
    Requirements: 8.5 - Admin notification system for critical errors
    """
    try:
        # Check admin privileges
        if current_user.get("role") != UserRole.ADMIN.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required to resolve alerts"
            )
        
        # Resolve alert
        success = await system_monitoring_service.resolve_alert(
            alert_id=alert_id,
            user_id=current_user["id"],
            resolution_notes=resolution.resolution_notes
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Alert not found"
            )
        
        return {
            "message": "Alert resolved successfully",
            "alert_id": alert_id,
            "resolved_by": current_user.get("name", "Unknown"),
            "resolved_at": datetime.utcnow().isoformat(),
            "resolution_notes": resolution.resolution_notes
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "resolve_alert", "alert_id": alert_id, "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to resolve alert"
        )


@router.get("/metrics")
async def get_system_metrics(
    hours: int = Query(24, le=168, description="Number of hours of metrics to retrieve"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get system performance metrics.
    
    Requirements: 8.4 - System-wide error logging and monitoring
    """
    try:
        # Check admin privileges
        if current_user.get("role") not in [UserRole.ADMIN.value, UserRole.OFFICIAL.value]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to view system metrics"
            )
        
        # Get recent metrics
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        recent_metrics = [
            m for m in system_monitoring_service.metrics_history
            if m.timestamp > cutoff_time
        ]
        
        # Format metrics for response
        formatted_metrics = []
        for metric in recent_metrics:
            formatted_metrics.append({
                "timestamp": metric.timestamp.isoformat(),
                "cpu_usage_percent": metric.cpu_usage_percent,
                "memory_usage_percent": metric.memory_usage_percent,
                "disk_usage_percent": metric.disk_usage_percent,
                "active_connections": metric.active_connections,
                "request_rate_per_minute": metric.request_rate_per_minute,
                "error_rate_percent": metric.error_rate_percent,
                "average_response_time_ms": metric.average_response_time_ms,
                "disbursement_processing_rate": metric.disbursement_processing_rate,
                "ai_service_success_rate": metric.ai_service_success_rate,
                "blockchain_transaction_success_rate": metric.blockchain_transaction_success_rate
            })
        
        # Calculate summary statistics
        if formatted_metrics:
            latest_metric = formatted_metrics[-1]
            avg_cpu = sum(m["cpu_usage_percent"] for m in formatted_metrics) / len(formatted_metrics)
            avg_memory = sum(m["memory_usage_percent"] for m in formatted_metrics) / len(formatted_metrics)
            avg_response_time = sum(m["average_response_time_ms"] for m in formatted_metrics) / len(formatted_metrics)
        else:
            latest_metric = None
            avg_cpu = avg_memory = avg_response_time = 0
        
        return {
            "metrics": formatted_metrics,
            "summary": {
                "total_data_points": len(formatted_metrics),
                "time_range_hours": hours,
                "latest_metric": latest_metric,
                "averages": {
                    "cpu_usage_percent": round(avg_cpu, 2),
                    "memory_usage_percent": round(avg_memory, 2),
                    "average_response_time_ms": round(avg_response_time, 2)
                }
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "get_metrics", "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve system metrics"
        )


# ============ Integration Service Endpoints ============

@router.get("/disbursements/{disbursement_id}", response_model=DisbursementRecordResponse)
async def get_disbursement_with_drilldown(
    disbursement_id: str,
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get disbursement record with comprehensive drill-down functionality.
    
    Requirements: 3.4 - Add drill-down functionality for disbursement records
    """
    try:
        # Get disbursement record with drill-down
        disbursement_record = await integration_service.get_disbursement_record_with_drilldown(
            disbursement_id=disbursement_id,
            user=current_user,
            db=db
        )
        
        return DisbursementRecordResponse(
            disbursement_id=disbursement_record.disbursement_id,
            issue_id=disbursement_record.issue_id,
            tracking_id=disbursement_record.tracking_id,
            amount=disbursement_record.amount,
            status=disbursement_record.status,
            disbursement_type=disbursement_record.disbursement_type,
            created_at=disbursement_record.created_at.isoformat(),
            disbursed_at=disbursement_record.disbursed_at.isoformat() if disbursement_record.disbursed_at else None,
            issue_details=disbursement_record.issue_details,
            budget_details=disbursement_record.budget_details,
            ai_analysis=disbursement_record.ai_analysis,
            transaction_details=disbursement_record.transaction_details,
            approval_workflow=disbursement_record.approval_workflow,
            performance_metrics=disbursement_record.performance_metrics,
            accessible_by_user=disbursement_record.accessible_by_user,
            user_permissions=disbursement_record.user_permissions
        )
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "get_disbursement_drilldown", "disbursement_id": disbursement_id, "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve disbursement details"
        )


@router.get("/disbursements", response_model=DisbursementListResponse)
async def get_user_accessible_disbursements(
    page: int = Query(1, ge=1, description="Page number"),
    per_page: int = Query(20, ge=1, le=100, description="Items per page"),
    status: Optional[str] = Query(None, description="Filter by disbursement status"),
    disbursement_type: Optional[str] = Query(None, description="Filter by disbursement type"),
    min_amount: Optional[float] = Query(None, description="Minimum disbursement amount"),
    max_amount: Optional[float] = Query(None, description="Maximum disbursement amount"),
    date_from: Optional[datetime] = Query(None, description="Filter from date"),
    date_to: Optional[datetime] = Query(None, description="Filter to date"),
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get disbursements accessible to the current user with proper authorization.
    
    Requirements: 7.5 - Ensure all authentication and authorization mechanisms work
    """
    try:
        # Prepare filters
        filters = {}
        if status:
            filters["status"] = status
        if disbursement_type:
            filters["disbursement_type"] = disbursement_type
        if min_amount is not None:
            filters["min_amount"] = min_amount
        if max_amount is not None:
            filters["max_amount"] = max_amount
        if date_from:
            filters["date_from"] = date_from
        if date_to:
            filters["date_to"] = date_to
        
        # Get accessible disbursements
        result = await integration_service.get_user_accessible_disbursements(
            user=current_user,
            db=db,
            filters=filters,
            page=page,
            per_page=per_page
        )
        
        return DisbursementListResponse(**result)
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "get_accessible_disbursements", "user_id": current_user.get("id"), "filters": filters},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve accessible disbursements"
        )


@router.get("/integration-health")
async def get_integration_health(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Get integration health status for all services.
    
    Requirements: 8.4 - Create health checks for all integrated services
    """
    try:
        # Check admin privileges
        if current_user.get("role") != UserRole.ADMIN.value:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required for integration health status"
            )
        
        # Get integration health
        health_status = await integration_service.check_service_integration_health()
        
        return {
            "overall_status": health_status.overall_status,
            "last_check": health_status.last_check.isoformat(),
            "services": health_status.services,
            "issues": health_status.issues,
            "recommendations": health_status.recommendations,
            "summary": {
                "total_services": len(health_status.services),
                "healthy_services": len([s for s in health_status.services.values() if s["status"] == "healthy"]),
                "degraded_services": len([s for s in health_status.services.values() if s["status"] == "degraded"]),
                "unhealthy_services": len([s for s in health_status.services.values() if s["status"] == "unhealthy"])
            }
        }
        
    except HTTPException:
        raise
    except Exception as e:
        await system_monitoring_service.log_system_error(
            error=e,
            context={"endpoint": "get_integration_health", "user_id": current_user.get("id")},
            source_service="system_monitoring_router",
            user_id=current_user.get("id")
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve integration health status"
        )