"""
System Monitoring Service for Smart Budget Management

This service provides comprehensive system-wide error logging, monitoring,
and admin notification system for critical errors.
"""

import os
import json
import asyncio
import smtplib
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import logging
from pathlib import Path

try:
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
except ImportError:
    # Fallback for systems where email modules might not be available
    MIMEText = None
    MIMEMultipart = None

from app.services.error_handling import ErrorHandlingService, ErrorSeverity, ErrorCategory
from app.services.comprehensive_error_logging import ComprehensiveErrorLoggingService, LogLevel, LogCategory
from app.services.integration_service import IntegrationService


class AlertType(Enum):
    """Types of system alerts."""
    ERROR = "error"
    WARNING = "warning"
    PERFORMANCE = "performance"
    SECURITY = "security"
    HEALTH_CHECK = "health_check"
    DISBURSEMENT_FAILURE = "disbursement_failure"
    AI_SERVICE_FAILURE = "ai_service_failure"
    BLOCKCHAIN_FAILURE = "blockchain_failure"


class AlertSeverity(Enum):
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class SystemAlert:
    """System alert structure."""
    alert_id: str
    alert_type: AlertType
    severity: AlertSeverity
    title: str
    message: str
    details: Dict[str, Any]
    timestamp: datetime
    source_service: str
    affected_components: List[str]
    resolution_steps: List[str]
    auto_resolved: bool = False
    acknowledged: bool = False
    resolved: bool = False
    resolved_at: Optional[datetime] = None
    resolution_notes: Optional[str] = None


@dataclass
class HealthCheckResult:
    """Health check result structure."""
    service_name: str
    status: str  # healthy, degraded, unhealthy
    response_time_ms: float
    last_check: datetime
    details: Dict[str, Any]
    issues: List[str]
    recommendations: List[str]


@dataclass
class SystemMetrics:
    """System performance metrics."""
    timestamp: datetime
    cpu_usage_percent: float
    memory_usage_percent: float
    disk_usage_percent: float
    active_connections: int
    request_rate_per_minute: float
    error_rate_percent: float
    average_response_time_ms: float
    disbursement_processing_rate: float
    ai_service_success_rate: float
    blockchain_transaction_success_rate: float


class SystemMonitoringService:
    """
    Comprehensive system monitoring service.
    
    This service provides:
    - System-wide error logging and monitoring
    - Admin notification system for critical errors
    - Health checks for all integrated services
    - Performance monitoring and alerting
    - Automated issue detection and resolution
    - Dashboard for system status and metrics
    """
    
    def __init__(self):
        self.error_handler = ErrorHandlingService()
        self.logger = ComprehensiveErrorLoggingService()
        self.integration_service = IntegrationService()
        
        # Alert management
        self.active_alerts: List[SystemAlert] = []
        self.alert_history: List[SystemAlert] = []
        self.alert_cooldowns: Dict[str, datetime] = {}
        
        # Health monitoring
        self.health_check_interval = 300  # 5 minutes
        self.last_health_check = datetime.utcnow()
        self.health_results: Dict[str, HealthCheckResult] = {}
        
        # Performance monitoring
        self.metrics_history: List[SystemMetrics] = []
        self.performance_thresholds = {
            "cpu_usage_percent": 80.0,
            "memory_usage_percent": 85.0,
            "disk_usage_percent": 90.0,
            "error_rate_percent": 5.0,
            "average_response_time_ms": 2000.0
        }
        
        # Notification settings
        self.notification_settings = {
            "email_enabled": os.getenv("NOTIFICATIONS_EMAIL_ENABLED", "false").lower() == "true",
            "smtp_server": os.getenv("SMTP_SERVER", "localhost"),
            "smtp_port": int(os.getenv("SMTP_PORT", "587")),
            "smtp_username": os.getenv("SMTP_USERNAME", ""),
            "smtp_password": os.getenv("SMTP_PASSWORD", ""),
            "admin_emails": os.getenv("ADMIN_EMAILS", "").split(","),
            "webhook_url": os.getenv("ALERT_WEBHOOK_URL", ""),
            "cooldown_minutes": 15
        }
        
        # Setup logging
        self.setup_monitoring_logging()
        
        # Start background monitoring tasks
        self.start_background_monitoring()
    
    def setup_monitoring_logging(self):
        """Setup specialized logging for monitoring."""
        log_dir = Path("logs/monitoring")
        log_dir.mkdir(parents=True, exist_ok=True)
        
        # Create monitoring logger
        self.monitor_logger = logging.getLogger("system_monitoring")
        handler = logging.FileHandler(log_dir / "system_monitoring.log")
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        self.monitor_logger.addHandler(handler)
        self.monitor_logger.setLevel(logging.INFO)
    
    def start_background_monitoring(self):
        """Start background monitoring tasks."""
        # In a real implementation, this would start background tasks
        # For now, we'll just log that monitoring is starting
        self.monitor_logger.info("System monitoring service started")
    
    async def log_system_error(
        self,
        error: Exception,
        context: Dict[str, Any],
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        source_service: str = "unknown",
        user_id: Optional[str] = None,
        issue_id: Optional[str] = None
    ) -> str:
        """
        Log system error with comprehensive monitoring.
        
        Requirements: 8.4 - Implement system-wide error logging and monitoring
        
        Args:
            error: The exception that occurred
            context: Error context information
            severity: Error severity level
            source_service: Service where error occurred
            user_id: User ID if applicable
            issue_id: Issue ID if applicable
            
        Returns:
            Error ID for tracking
        """
        try:
            # Log error using comprehensive logging service
            log_id = await self.logger.log_error(
                error=error,
                category=LogCategory.SYSTEM,
                context=context,
                user_id=user_id,
                issue_id=issue_id
            )
            
            # Handle error using error handling service
            error_result = await self.error_handler.handle_disbursement_error(
                error=error,
                context=context
            )
            
            # Create system alert if severity is high or critical
            if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                alert = await self.create_system_alert(
                    alert_type=AlertType.ERROR,
                    severity=AlertSeverity.HIGH if severity == ErrorSeverity.HIGH else AlertSeverity.CRITICAL,
                    title=f"System Error in {source_service}",
                    message=str(error),
                    details={
                        "error_id": error_result["error_id"],
                        "log_id": log_id,
                        "context": context,
                        "source_service": source_service,
                        "error_type": type(error).__name__
                    },
                    source_service=source_service,
                    affected_components=[source_service],
                    resolution_steps=error_result.get("recovery_actions", [])
                )
                
                # Send notifications for critical errors
                if severity == ErrorSeverity.CRITICAL:
                    await self.send_admin_notification(alert)
            
            # Update system metrics
            await self.update_error_metrics(error, source_service)
            
            return error_result["error_id"]
            
        except Exception as monitoring_error:
            # Fallback logging
            self.monitor_logger.error(f"System error logging failed: {monitoring_error}")
            return "fallback_error_id"
    
    async def create_system_alert(
        self,
        alert_type: AlertType,
        severity: AlertSeverity,
        title: str,
        message: str,
        details: Dict[str, Any],
        source_service: str,
        affected_components: List[str],
        resolution_steps: List[str]
    ) -> SystemAlert:
        """
        Create system alert for monitoring and notification.
        
        Args:
            alert_type: Type of alert
            severity: Alert severity
            title: Alert title
            message: Alert message
            details: Additional details
            source_service: Service that generated the alert
            affected_components: List of affected components
            resolution_steps: Recommended resolution steps
            
        Returns:
            Created system alert
        """
        try:
            alert_id = f"ALERT-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{len(self.active_alerts):04d}"
            
            alert = SystemAlert(
                alert_id=alert_id,
                alert_type=alert_type,
                severity=severity,
                title=title,
                message=message,
                details=details,
                timestamp=datetime.utcnow(),
                source_service=source_service,
                affected_components=affected_components,
                resolution_steps=resolution_steps
            )
            
            # Add to active alerts
            self.active_alerts.append(alert)
            
            # Log alert creation
            await self.logger.log_security_event(
                event_type="system_alert_created",
                details={
                    "alert_id": alert_id,
                    "alert_type": alert_type.value,
                    "severity": severity.value,
                    "source_service": source_service
                },
                severity=LogLevel.WARNING if severity in [AlertSeverity.LOW, AlertSeverity.MEDIUM] else LogLevel.ERROR
            )
            
            self.monitor_logger.info(f"System alert created: {alert_id} - {title}")
            
            return alert
            
        except Exception as e:
            self.monitor_logger.error(f"Failed to create system alert: {e}")
            raise
    
    async def send_admin_notification(
        self,
        alert: SystemAlert,
        force: bool = False
    ) -> Dict[str, Any]:
        """
        Send notification to administrators for critical errors.
        
        Requirements: 8.5 - Add admin notification system for critical errors
        
        Args:
            alert: System alert to notify about
            force: Force notification even if in cooldown
            
        Returns:
            Notification result
        """
        try:
            # Check cooldown unless forced
            if not force:
                cooldown_key = f"{alert.alert_type.value}_{alert.severity.value}"
                if cooldown_key in self.alert_cooldowns:
                    cooldown_expires = self.alert_cooldowns[cooldown_key] + timedelta(
                        minutes=self.notification_settings["cooldown_minutes"]
                    )
                    if datetime.utcnow() < cooldown_expires:
                        return {
                            "sent": False,
                            "reason": "cooldown_active",
                            "cooldown_expires": cooldown_expires.isoformat()
                        }
            
            notification_results = {}
            
            # Send email notifications
            if self.notification_settings["email_enabled"] and self.notification_settings["admin_emails"]:
                email_result = await self.send_email_notification(alert)
                notification_results["email"] = email_result
            
            # Send webhook notifications
            if self.notification_settings["webhook_url"]:
                webhook_result = await self.send_webhook_notification(alert)
                notification_results["webhook"] = webhook_result
            
            # Update cooldown
            cooldown_key = f"{alert.alert_type.value}_{alert.severity.value}"
            self.alert_cooldowns[cooldown_key] = datetime.utcnow()
            
            # Log notification
            await self.logger.log_security_event(
                event_type="admin_notification_sent",
                details={
                    "alert_id": alert.alert_id,
                    "notification_channels": list(notification_results.keys()),
                    "results": notification_results
                },
                severity=LogLevel.INFO
            )
            
            return {
                "sent": True,
                "alert_id": alert.alert_id,
                "channels": notification_results,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            self.monitor_logger.error(f"Admin notification failed: {e}")
            return {
                "sent": False,
                "error": str(e)
            }
    
    async def send_email_notification(self, alert: SystemAlert) -> Dict[str, Any]:
        """Send email notification for system alert."""
        try:
            if not self.notification_settings["admin_emails"]:
                return {"sent": False, "reason": "no_admin_emails_configured"}
            
            # Prepare email content
            subject = f"[CivicLens Alert] {alert.severity.value.upper()}: {alert.title}"
            
            body = f"""
System Alert Notification

Alert ID: {alert.alert_id}
Severity: {alert.severity.value.upper()}
Type: {alert.alert_type.value}
Timestamp: {alert.timestamp.isoformat()}
Source Service: {alert.source_service}

Message:
{alert.message}

Affected Components:
{', '.join(alert.affected_components)}

Resolution Steps:
{chr(10).join(f"- {step}" for step in alert.resolution_steps)}

Details:
{json.dumps(alert.details, indent=2)}

This is an automated notification from the CivicLens monitoring system.
"""
            
            # Send email
            if MIMEMultipart is None or MIMEText is None:
                return {"sent": False, "reason": "email_modules_not_available"}
            
            msg = MIMEMultipart()
            msg['From'] = self.notification_settings["smtp_username"]
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            sent_count = 0
            failed_emails = []
            
            for admin_email in self.notification_settings["admin_emails"]:
                if admin_email.strip():
                    try:
                        msg['To'] = admin_email.strip()
                        
                        with smtplib.SMTP(
                            self.notification_settings["smtp_server"],
                            self.notification_settings["smtp_port"]
                        ) as server:
                            server.starttls()
                            server.login(
                                self.notification_settings["smtp_username"],
                                self.notification_settings["smtp_password"]
                            )
                            server.send_message(msg)
                        
                        sent_count += 1
                        
                    except Exception as e:
                        failed_emails.append({"email": admin_email, "error": str(e)})
            
            return {
                "sent": sent_count > 0,
                "sent_count": sent_count,
                "total_recipients": len(self.notification_settings["admin_emails"]),
                "failed_emails": failed_emails
            }
            
        except Exception as e:
            return {
                "sent": False,
                "error": str(e)
            }
    
    async def send_webhook_notification(self, alert: SystemAlert) -> Dict[str, Any]:
        """Send webhook notification for system alert."""
        try:
            import httpx
            
            webhook_payload = {
                "alert_id": alert.alert_id,
                "alert_type": alert.alert_type.value,
                "severity": alert.severity.value,
                "title": alert.title,
                "message": alert.message,
                "timestamp": alert.timestamp.isoformat(),
                "source_service": alert.source_service,
                "affected_components": alert.affected_components,
                "resolution_steps": alert.resolution_steps,
                "details": alert.details
            }
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    self.notification_settings["webhook_url"],
                    json=webhook_payload,
                    timeout=10.0
                )
                
                return {
                    "sent": response.status_code == 200,
                    "status_code": response.status_code,
                    "response": response.text[:500]  # Limit response text
                }
                
        except Exception as e:
            return {
                "sent": False,
                "error": str(e)
            }
    
    async def perform_health_checks(self) -> Dict[str, HealthCheckResult]:
        """
        Perform comprehensive health checks on all services.
        
        Requirements: 8.4 - Create health checks for all integrated services
        
        Returns:
            Dictionary of health check results by service
        """
        try:
            health_results = {}
            
            # Check integration service health
            integration_health = await self.integration_service.check_service_integration_health()
            
            for service_name, service_status in integration_health.services.items():
                health_result = HealthCheckResult(
                    service_name=service_name,
                    status=service_status["status"],
                    response_time_ms=service_status.get("response_time_ms", 0),
                    last_check=datetime.utcnow(),
                    details=service_status.get("details", {}),
                    issues=[],
                    recommendations=[]
                )
                
                # Add issues and recommendations based on status
                if service_status["status"] == "unhealthy":
                    health_result.issues.append(f"{service_name} service is not responding")
                    health_result.recommendations.append(f"Check {service_name} service configuration and connectivity")
                elif service_status["status"] == "degraded":
                    health_result.issues.append(f"{service_name} service is experiencing issues")
                    health_result.recommendations.append(f"Monitor {service_name} service performance")
                
                health_results[service_name] = health_result
            
            # Store health results
            self.health_results = health_results
            self.last_health_check = datetime.utcnow()
            
            # Create alerts for unhealthy services
            for service_name, result in health_results.items():
                if result.status == "unhealthy":
                    await self.create_system_alert(
                        alert_type=AlertType.HEALTH_CHECK,
                        severity=AlertSeverity.HIGH,
                        title=f"Service Health Check Failed: {service_name}",
                        message=f"Health check for {service_name} service failed",
                        details={"health_result": asdict(result)},
                        source_service="system_monitoring",
                        affected_components=[service_name],
                        resolution_steps=result.recommendations
                    )
            
            # Log health check completion
            await self.logger.log_performance_metrics(
                operation_name="system_health_check",
                metrics=self.logger.PerformanceMetrics(
                    operation_name="system_health_check",
                    start_time=datetime.utcnow() - timedelta(seconds=30),
                    end_time=datetime.utcnow(),
                    duration_ms=30000,  # Estimated duration
                    database_queries=len(health_results),
                    ai_service_calls=1,
                    blockchain_calls=1
                ),
                context={"services_checked": list(health_results.keys())}
            )
            
            return health_results
            
        except Exception as e:
            self.monitor_logger.error(f"Health check failed: {e}")
            
            # Create alert for health check failure
            await self.create_system_alert(
                alert_type=AlertType.HEALTH_CHECK,
                severity=AlertSeverity.CRITICAL,
                title="System Health Check Failed",
                message=f"Unable to perform system health checks: {str(e)}",
                details={"error": str(e)},
                source_service="system_monitoring",
                affected_components=["monitoring_system"],
                resolution_steps=["Check monitoring system configuration", "Verify service connectivity"]
            )
            
            return {}
    
    async def collect_system_metrics(self) -> SystemMetrics:
        """
        Collect comprehensive system performance metrics.
        
        Returns:
            Current system metrics
        """
        try:
            # In a real implementation, these would be actual system metrics
            # For now, we'll simulate with reasonable values
            
            metrics = SystemMetrics(
                timestamp=datetime.utcnow(),
                cpu_usage_percent=45.2,
                memory_usage_percent=62.8,
                disk_usage_percent=35.1,
                active_connections=25,
                request_rate_per_minute=120.5,
                error_rate_percent=1.2,
                average_response_time_ms=450.0,
                disbursement_processing_rate=0.85,
                ai_service_success_rate=0.92,
                blockchain_transaction_success_rate=0.88
            )
            
            # Add to metrics history
            self.metrics_history.append(metrics)
            
            # Keep only last 24 hours of metrics
            cutoff_time = datetime.utcnow() - timedelta(hours=24)
            self.metrics_history = [
                m for m in self.metrics_history
                if m.timestamp > cutoff_time
            ]
            
            # Check performance thresholds
            await self.check_performance_thresholds(metrics)
            
            # Log metrics
            await self.logger.log_performance_metrics(
                operation_name="system_metrics_collection",
                metrics=self.logger.PerformanceMetrics(
                    operation_name="system_metrics_collection",
                    start_time=datetime.utcnow() - timedelta(seconds=5),
                    end_time=datetime.utcnow(),
                    duration_ms=5000,
                    cpu_usage_percent=metrics.cpu_usage_percent,
                    memory_usage_mb=metrics.memory_usage_percent * 10  # Convert to MB estimate
                ),
                context={"metrics_collected": True}
            )
            
            return metrics
            
        except Exception as e:
            self.monitor_logger.error(f"Metrics collection failed: {e}")
            raise
    
    async def check_performance_thresholds(self, metrics: SystemMetrics) -> None:
        """Check performance metrics against thresholds and create alerts."""
        try:
            threshold_violations = []
            
            # Check each threshold
            if metrics.cpu_usage_percent > self.performance_thresholds["cpu_usage_percent"]:
                threshold_violations.append(f"CPU usage: {metrics.cpu_usage_percent}%")
            
            if metrics.memory_usage_percent > self.performance_thresholds["memory_usage_percent"]:
                threshold_violations.append(f"Memory usage: {metrics.memory_usage_percent}%")
            
            if metrics.disk_usage_percent > self.performance_thresholds["disk_usage_percent"]:
                threshold_violations.append(f"Disk usage: {metrics.disk_usage_percent}%")
            
            if metrics.error_rate_percent > self.performance_thresholds["error_rate_percent"]:
                threshold_violations.append(f"Error rate: {metrics.error_rate_percent}%")
            
            if metrics.average_response_time_ms > self.performance_thresholds["average_response_time_ms"]:
                threshold_violations.append(f"Response time: {metrics.average_response_time_ms}ms")
            
            # Create alert if thresholds are violated
            if threshold_violations:
                await self.create_system_alert(
                    alert_type=AlertType.PERFORMANCE,
                    severity=AlertSeverity.HIGH if len(threshold_violations) > 2 else AlertSeverity.MEDIUM,
                    title="Performance Threshold Violations",
                    message=f"Multiple performance thresholds exceeded: {', '.join(threshold_violations)}",
                    details={
                        "violations": threshold_violations,
                        "current_metrics": asdict(metrics),
                        "thresholds": self.performance_thresholds
                    },
                    source_service="system_monitoring",
                    affected_components=["system_performance"],
                    resolution_steps=[
                        "Monitor system resource usage",
                        "Check for resource-intensive processes",
                        "Consider scaling resources if needed",
                        "Review recent deployments or changes"
                    ]
                )
            
        except Exception as e:
            self.monitor_logger.error(f"Performance threshold check failed: {e}")
    
    async def update_error_metrics(self, error: Exception, source_service: str) -> None:
        """Update error metrics for monitoring."""
        try:
            # In a real implementation, this would update error counters
            # and calculate error rates for different services
            
            await self.logger.log_error(
                error=error,
                category=LogCategory.SYSTEM,
                context={
                    "source_service": source_service,
                    "error_type": type(error).__name__,
                    "timestamp": datetime.utcnow().isoformat()
                }
            )
            
        except Exception as e:
            self.monitor_logger.error(f"Error metrics update failed: {e}")
    
    async def get_system_status_dashboard(self) -> Dict[str, Any]:
        """
        Get comprehensive system status for dashboard display.
        
        Returns:
            System status dashboard data
        """
        try:
            # Get latest metrics
            latest_metrics = self.metrics_history[-1] if self.metrics_history else None
            
            # Count active alerts by severity
            alert_counts = {
                "critical": len([a for a in self.active_alerts if a.severity == AlertSeverity.CRITICAL]),
                "high": len([a for a in self.active_alerts if a.severity == AlertSeverity.HIGH]),
                "medium": len([a for a in self.active_alerts if a.severity == AlertSeverity.MEDIUM]),
                "low": len([a for a in self.active_alerts if a.severity == AlertSeverity.LOW])
            }
            
            # Get service health summary
            healthy_services = len([h for h in self.health_results.values() if h.status == "healthy"])
            total_services = len(self.health_results)
            
            # Calculate overall system status
            if alert_counts["critical"] > 0:
                overall_status = "critical"
            elif alert_counts["high"] > 0 or healthy_services < total_services * 0.8:
                overall_status = "warning"
            elif alert_counts["medium"] > 0 or healthy_services < total_services:
                overall_status = "degraded"
            else:
                overall_status = "healthy"
            
            dashboard_data = {
                "overall_status": overall_status,
                "last_updated": datetime.utcnow().isoformat(),
                "system_metrics": asdict(latest_metrics) if latest_metrics else None,
                "active_alerts": {
                    "total": len(self.active_alerts),
                    "by_severity": alert_counts,
                    "recent_alerts": [
                        {
                            "alert_id": alert.alert_id,
                            "title": alert.title,
                            "severity": alert.severity.value,
                            "timestamp": alert.timestamp.isoformat(),
                            "source_service": alert.source_service
                        }
                        for alert in sorted(self.active_alerts, key=lambda x: x.timestamp, reverse=True)[:5]
                    ]
                },
                "service_health": {
                    "healthy_services": healthy_services,
                    "total_services": total_services,
                    "health_percentage": (healthy_services / total_services * 100) if total_services > 0 else 0,
                    "services": {
                        name: {
                            "status": result.status,
                            "response_time_ms": result.response_time_ms,
                            "last_check": result.last_check.isoformat()
                        }
                        for name, result in self.health_results.items()
                    }
                },
                "performance_summary": {
                    "cpu_usage": latest_metrics.cpu_usage_percent if latest_metrics else 0,
                    "memory_usage": latest_metrics.memory_usage_percent if latest_metrics else 0,
                    "disk_usage": latest_metrics.disk_usage_percent if latest_metrics else 0,
                    "error_rate": latest_metrics.error_rate_percent if latest_metrics else 0,
                    "response_time": latest_metrics.average_response_time_ms if latest_metrics else 0
                }
            }
            
            return dashboard_data
            
        except Exception as e:
            self.monitor_logger.error(f"Dashboard data generation failed: {e}")
            return {
                "overall_status": "unknown",
                "error": str(e),
                "last_updated": datetime.utcnow().isoformat()
            }
    
    async def acknowledge_alert(self, alert_id: str, user_id: str, notes: str = "") -> bool:
        """Acknowledge a system alert."""
        try:
            for alert in self.active_alerts:
                if alert.alert_id == alert_id:
                    alert.acknowledged = True
                    
                    await self.logger.log_security_event(
                        event_type="alert_acknowledged",
                        details={
                            "alert_id": alert_id,
                            "acknowledged_by": user_id,
                            "notes": notes
                        },
                        user_id=user_id
                    )
                    
                    return True
            
            return False
            
        except Exception as e:
            self.monitor_logger.error(f"Alert acknowledgment failed: {e}")
            return False
    
    async def resolve_alert(self, alert_id: str, user_id: str, resolution_notes: str) -> bool:
        """Resolve a system alert."""
        try:
            for i, alert in enumerate(self.active_alerts):
                if alert.alert_id == alert_id:
                    alert.resolved = True
                    alert.resolved_at = datetime.utcnow()
                    alert.resolution_notes = resolution_notes
                    
                    # Move to history
                    self.alert_history.append(alert)
                    self.active_alerts.pop(i)
                    
                    await self.logger.log_security_event(
                        event_type="alert_resolved",
                        details={
                            "alert_id": alert_id,
                            "resolved_by": user_id,
                            "resolution_notes": resolution_notes
                        },
                        user_id=user_id
                    )
                    
                    return True
            
            return False
            
        except Exception as e:
            self.monitor_logger.error(f"Alert resolution failed: {e}")
            return False


# Global system monitoring service instance
system_monitoring_service = SystemMonitoringService()