"""
Comprehensive Error Logging Service

This service provides detailed error logging for debugging and audit purposes,
integrating with the transaction consistency service and blockchain audit trail.
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, List, Optional, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path
import traceback
import hashlib
import uuid

from app.services.blockchain_service import create_audit_record
from app.services.error_handling import ErrorRecord, ErrorSeverity, ErrorCategory


class LogLevel(Enum):
    """Enhanced log levels for comprehensive logging."""
    TRACE = "trace"
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"
    AUDIT = "audit"


class LogCategory(Enum):
    """Categories for log organization and filtering."""
    SYSTEM = "system"
    TRANSACTION = "transaction"
    BLOCKCHAIN = "blockchain"
    AI_SERVICE = "ai_service"
    DATABASE = "database"
    SECURITY = "security"
    PERFORMANCE = "performance"
    USER_ACTION = "user_action"
    DISBURSEMENT = "disbursement"
    COMPLIANCE = "compliance"


@dataclass
class LogEntry:
    """Comprehensive log entry structure."""
    log_id: str
    timestamp: datetime
    level: LogLevel
    category: LogCategory
    message: str
    details: Dict[str, Any]
    context: Dict[str, Any]
    source: str
    user_id: Optional[str] = None
    issue_id: Optional[str] = None
    transaction_id: Optional[str] = None
    session_id: Optional[str] = None
    correlation_id: Optional[str] = None
    stack_trace: Optional[str] = None
    performance_metrics: Optional[Dict[str, Any]] = None
    blockchain_reference: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert log entry to dictionary for serialization."""
        return {
            "log_id": self.log_id,
            "timestamp": self.timestamp.isoformat(),
            "level": self.level.value,
            "category": self.category.value,
            "message": self.message,
            "details": self.details,
            "context": self.context,
            "source": self.source,
            "user_id": self.user_id,
            "issue_id": self.issue_id,
            "transaction_id": self.transaction_id,
            "session_id": self.session_id,
            "correlation_id": self.correlation_id,
            "stack_trace": self.stack_trace,
            "performance_metrics": self.performance_metrics,
            "blockchain_reference": self.blockchain_reference
        }


@dataclass
class PerformanceMetrics:
    """Performance metrics for operations."""
    operation_name: str
    start_time: datetime
    end_time: datetime
    duration_ms: float
    memory_usage_mb: Optional[float] = None
    cpu_usage_percent: Optional[float] = None
    database_queries: int = 0
    blockchain_calls: int = 0
    ai_service_calls: int = 0
    cache_hits: int = 0
    cache_misses: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert performance metrics to dictionary."""
        return {
            "operation_name": self.operation_name,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "duration_ms": self.duration_ms,
            "memory_usage_mb": self.memory_usage_mb,
            "cpu_usage_percent": self.cpu_usage_percent,
            "database_queries": self.database_queries,
            "blockchain_calls": self.blockchain_calls,
            "ai_service_calls": self.ai_service_calls,
            "cache_hits": self.cache_hits,
            "cache_misses": self.cache_misses
        }


class ComprehensiveErrorLoggingService:
    """
    Comprehensive error logging service with blockchain integration.
    
    This service provides:
    - Structured logging with multiple output formats
    - Blockchain audit trail integration
    - Performance monitoring and metrics
    - Error correlation and tracking
    - Compliance and audit logging
    - Real-time log streaming and alerting
    """
    
    def __init__(self):
        self.log_storage: List[LogEntry] = []
        self.performance_tracker: Dict[str, PerformanceMetrics] = {}
        self.correlation_tracker: Dict[str, List[str]] = {}
        self.log_directory = Path("logs")
        self.log_directory.mkdir(exist_ok=True)
        
        # Configure structured logging
        self._setup_logging()
        
        # Initialize blockchain audit integration
        self.blockchain_audit_enabled = True
        
        # Performance monitoring
        self.performance_monitoring_enabled = True
        
        # Log retention settings
        self.log_retention_days = 90
        self.audit_log_retention_days = 365
    
    def _setup_logging(self):
        """Setup structured logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler(self.log_directory / "application.log"),
                logging.StreamHandler()
            ]
        )
        
        # Create specialized loggers
        self.system_logger = logging.getLogger("system")
        self.transaction_logger = logging.getLogger("transaction")
        self.blockchain_logger = logging.getLogger("blockchain")
        self.audit_logger = logging.getLogger("audit")
        self.performance_logger = logging.getLogger("performance")
    
    async def log_error(
        self,
        error: Exception,
        category: LogCategory,
        context: Dict[str, Any],
        user_id: Optional[str] = None,
        issue_id: Optional[str] = None,
        transaction_id: Optional[str] = None,
        correlation_id: Optional[str] = None
    ) -> str:
        """
        Log an error with comprehensive details and blockchain audit trail.
        
        Args:
            error: The exception to log
            category: Log category for organization
            context: Additional context information
            user_id: User ID if applicable
            issue_id: Issue ID if applicable
            transaction_id: Transaction ID if applicable
            correlation_id: Correlation ID for tracking related events
            
        Returns:
            Log ID for reference
        """
        try:
            log_id = self._generate_log_id()
            
            # Create comprehensive log entry
            log_entry = LogEntry(
                log_id=log_id,
                timestamp=datetime.utcnow(),
                level=LogLevel.ERROR,
                category=category,
                message=str(error),
                details={
                    "error_type": type(error).__name__,
                    "error_args": error.args,
                    "error_module": getattr(error, "__module__", "unknown")
                },
                context=context,
                source=self._get_caller_info(),
                user_id=user_id,
                issue_id=issue_id,
                transaction_id=transaction_id,
                correlation_id=correlation_id,
                stack_trace=traceback.format_exc()
            )
            
            # Store log entry
            await self._store_log_entry(log_entry)
            
            # Create blockchain audit record for critical errors
            if category in [LogCategory.TRANSACTION, LogCategory.BLOCKCHAIN, LogCategory.DISBURSEMENT]:
                await self._create_blockchain_audit_log(log_entry)
            
            # Update correlation tracking
            if correlation_id:
                await self._update_correlation_tracking(correlation_id, log_id)
            
            # Log to appropriate logger
            self._log_to_structured_logger(log_entry)
            
            return log_id
            
        except Exception as logging_error:
            # Fallback logging
            self.system_logger.error(f"Error logging failed: {logging_error}")
            return "fallback_log_id"
    
    async def log_transaction_event(
        self,
        event_type: str,
        transaction_id: str,
        details: Dict[str, Any],
        level: LogLevel = LogLevel.INFO,
        user_id: Optional[str] = None,
        issue_id: Optional[str] = None
    ) -> str:
        """
        Log transaction-related events with detailed tracking.
        
        Args:
            event_type: Type of transaction event
            transaction_id: Transaction ID
            details: Event details
            level: Log level
            user_id: User ID if applicable
            issue_id: Issue ID if applicable
            
        Returns:
            Log ID for reference
        """
        try:
            log_id = self._generate_log_id()
            
            log_entry = LogEntry(
                log_id=log_id,
                timestamp=datetime.utcnow(),
                level=level,
                category=LogCategory.TRANSACTION,
                message=f"Transaction event: {event_type}",
                details={
                    "event_type": event_type,
                    "transaction_details": details
                },
                context={
                    "transaction_id": transaction_id,
                    "event_timestamp": datetime.utcnow().isoformat()
                },
                source=self._get_caller_info(),
                user_id=user_id,
                issue_id=issue_id,
                transaction_id=transaction_id
            )
            
            await self._store_log_entry(log_entry)
            
            # Always create blockchain audit for transaction events
            await self._create_blockchain_audit_log(log_entry)
            
            self._log_to_structured_logger(log_entry)
            
            return log_id
            
        except Exception as e:
            self.transaction_logger.error(f"Transaction event logging failed: {e}")
            return "fallback_tx_log_id"
    
    async def log_disbursement_event(
        self,
        event_type: str,
        disbursement_id: str,
        amount: float,
        details: Dict[str, Any],
        user_id: Optional[str] = None,
        issue_id: Optional[str] = None
    ) -> str:
        """
        Log disbursement-related events with audit trail.
        
        Args:
            event_type: Type of disbursement event
            disbursement_id: Disbursement ID
            amount: Disbursement amount
            details: Event details
            user_id: User ID if applicable
            issue_id: Issue ID if applicable
            
        Returns:
            Log ID for reference
        """
        try:
            log_id = self._generate_log_id()
            
            log_entry = LogEntry(
                log_id=log_id,
                timestamp=datetime.utcnow(),
                level=LogLevel.AUDIT,
                category=LogCategory.DISBURSEMENT,
                message=f"Disbursement event: {event_type}",
                details={
                    "event_type": event_type,
                    "disbursement_id": disbursement_id,
                    "amount": amount,
                    "disbursement_details": details
                },
                context={
                    "disbursement_id": disbursement_id,
                    "amount_inr": amount,
                    "event_timestamp": datetime.utcnow().isoformat()
                },
                source=self._get_caller_info(),
                user_id=user_id,
                issue_id=issue_id
            )
            
            await self._store_log_entry(log_entry)
            
            # Always create blockchain audit for disbursement events
            await self._create_blockchain_audit_log(log_entry)
            
            self._log_to_structured_logger(log_entry)
            
            return log_id
            
        except Exception as e:
            self.audit_logger.error(f"Disbursement event logging failed: {e}")
            return "fallback_disbursement_log_id"
    
    async def log_performance_metrics(
        self,
        operation_name: str,
        metrics: PerformanceMetrics,
        context: Dict[str, Any] = None
    ) -> str:
        """
        Log performance metrics for operations.
        
        Args:
            operation_name: Name of the operation
            metrics: Performance metrics
            context: Additional context
            
        Returns:
            Log ID for reference
        """
        try:
            if not self.performance_monitoring_enabled:
                return "performance_disabled"
            
            log_id = self._generate_log_id()
            
            log_entry = LogEntry(
                log_id=log_id,
                timestamp=datetime.utcnow(),
                level=LogLevel.INFO,
                category=LogCategory.PERFORMANCE,
                message=f"Performance metrics for {operation_name}",
                details={
                    "operation_name": operation_name,
                    "metrics": metrics.to_dict()
                },
                context=context or {},
                source=self._get_caller_info(),
                performance_metrics=metrics.to_dict()
            )
            
            await self._store_log_entry(log_entry)
            self._log_to_structured_logger(log_entry)
            
            # Check for performance issues
            await self._check_performance_thresholds(metrics)
            
            return log_id
            
        except Exception as e:
            self.performance_logger.error(f"Performance metrics logging failed: {e}")
            return "fallback_perf_log_id"
    
    async def log_security_event(
        self,
        event_type: str,
        details: Dict[str, Any],
        severity: LogLevel = LogLevel.WARNING,
        user_id: Optional[str] = None
    ) -> str:
        """
        Log security-related events.
        
        Args:
            event_type: Type of security event
            details: Event details
            severity: Event severity
            user_id: User ID if applicable
            
        Returns:
            Log ID for reference
        """
        try:
            log_id = self._generate_log_id()
            
            log_entry = LogEntry(
                log_id=log_id,
                timestamp=datetime.utcnow(),
                level=severity,
                category=LogCategory.SECURITY,
                message=f"Security event: {event_type}",
                details={
                    "event_type": event_type,
                    "security_details": details
                },
                context={
                    "event_timestamp": datetime.utcnow().isoformat(),
                    "source_ip": details.get("source_ip"),
                    "user_agent": details.get("user_agent")
                },
                source=self._get_caller_info(),
                user_id=user_id
            )
            
            await self._store_log_entry(log_entry)
            
            # Create blockchain audit for high-severity security events
            if severity in [LogLevel.ERROR, LogLevel.CRITICAL]:
                await self._create_blockchain_audit_log(log_entry)
            
            self._log_to_structured_logger(log_entry)
            
            return log_id
            
        except Exception as e:
            self.audit_logger.error(f"Security event logging failed: {e}")
            return "fallback_security_log_id"
    
    async def log_compliance_event(
        self,
        event_type: str,
        compliance_details: Dict[str, Any],
        user_id: Optional[str] = None,
        issue_id: Optional[str] = None
    ) -> str:
        """
        Log compliance-related events for audit purposes.
        
        Args:
            event_type: Type of compliance event
            compliance_details: Compliance event details
            user_id: User ID if applicable
            issue_id: Issue ID if applicable
            
        Returns:
            Log ID for reference
        """
        try:
            log_id = self._generate_log_id()
            
            log_entry = LogEntry(
                log_id=log_id,
                timestamp=datetime.utcnow(),
                level=LogLevel.AUDIT,
                category=LogCategory.COMPLIANCE,
                message=f"Compliance event: {event_type}",
                details={
                    "event_type": event_type,
                    "compliance_details": compliance_details
                },
                context={
                    "compliance_timestamp": datetime.utcnow().isoformat(),
                    "regulatory_framework": compliance_details.get("framework", "municipal")
                },
                source=self._get_caller_info(),
                user_id=user_id,
                issue_id=issue_id
            )
            
            await self._store_log_entry(log_entry)
            
            # Always create blockchain audit for compliance events
            await self._create_blockchain_audit_log(log_entry)
            
            self._log_to_structured_logger(log_entry)
            
            return log_id
            
        except Exception as e:
            self.audit_logger.error(f"Compliance event logging failed: {e}")
            return "fallback_compliance_log_id"
    
    async def get_logs_by_correlation_id(
        self,
        correlation_id: str,
        limit: int = 100
    ) -> List[LogEntry]:
        """
        Get all logs related to a correlation ID.
        
        Args:
            correlation_id: Correlation ID to search for
            limit: Maximum number of logs to return
            
        Returns:
            List of related log entries
        """
        try:
            related_logs = [
                log for log in self.log_storage
                if log.correlation_id == correlation_id
            ]
            
            return sorted(related_logs, key=lambda x: x.timestamp)[:limit]
            
        except Exception as e:
            self.system_logger.error(f"Correlation log retrieval failed: {e}")
            return []
    
    async def get_logs_by_transaction_id(
        self,
        transaction_id: str,
        limit: int = 100
    ) -> List[LogEntry]:
        """
        Get all logs related to a transaction ID.
        
        Args:
            transaction_id: Transaction ID to search for
            limit: Maximum number of logs to return
            
        Returns:
            List of related log entries
        """
        try:
            transaction_logs = [
                log for log in self.log_storage
                if log.transaction_id == transaction_id
            ]
            
            return sorted(transaction_logs, key=lambda x: x.timestamp)[:limit]
            
        except Exception as e:
            self.system_logger.error(f"Transaction log retrieval failed: {e}")
            return []
    
    async def generate_audit_report(
        self,
        start_date: datetime,
        end_date: datetime,
        categories: List[LogCategory] = None
    ) -> Dict[str, Any]:
        """
        Generate comprehensive audit report for a date range.
        
        Args:
            start_date: Start date for the report
            end_date: End date for the report
            categories: Log categories to include
            
        Returns:
            Comprehensive audit report
        """
        try:
            # Filter logs by date range and categories
            filtered_logs = [
                log for log in self.log_storage
                if start_date <= log.timestamp <= end_date
                and (not categories or log.category in categories)
            ]
            
            # Generate report statistics
            report = {
                "report_id": str(uuid.uuid4()),
                "generated_at": datetime.utcnow().isoformat(),
                "period": {
                    "start_date": start_date.isoformat(),
                    "end_date": end_date.isoformat()
                },
                "summary": {
                    "total_logs": len(filtered_logs),
                    "by_level": self._count_by_level(filtered_logs),
                    "by_category": self._count_by_category(filtered_logs),
                    "error_rate": self._calculate_error_rate(filtered_logs),
                    "critical_events": len([
                        log for log in filtered_logs
                        if log.level == LogLevel.CRITICAL
                    ])
                },
                "performance_summary": self._generate_performance_summary(filtered_logs),
                "security_summary": self._generate_security_summary(filtered_logs),
                "compliance_summary": self._generate_compliance_summary(filtered_logs),
                "top_errors": self._get_top_errors(filtered_logs),
                "blockchain_audit_coverage": self._calculate_blockchain_coverage(filtered_logs)
            }
            
            # Store report
            await self._store_audit_report(report)
            
            return report
            
        except Exception as e:
            self.audit_logger.error(f"Audit report generation failed: {e}")
            return {
                "error": "Report generation failed",
                "message": str(e)
            }
    
    # Private helper methods
    
    def _generate_log_id(self) -> str:
        """Generate unique log ID."""
        timestamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        random_part = str(uuid.uuid4())[:8].upper()
        return f"LOG-{timestamp}-{random_part}"
    
    def _get_caller_info(self) -> str:
        """Get information about the calling function."""
        try:
            frame = traceback.extract_stack()[-3]  # Skip current and calling frame
            return f"{frame.filename}:{frame.lineno}:{frame.name}"
        except:
            return "unknown"
    
    async def _store_log_entry(self, log_entry: LogEntry) -> None:
        """Store log entry in memory and persistent storage."""
        try:
            # Add to in-memory storage
            self.log_storage.append(log_entry)
            
            # Write to file
            log_file = self.log_directory / f"{log_entry.category.value}_{datetime.utcnow().strftime('%Y%m%d')}.json"
            
            with open(log_file, "a") as f:
                f.write(json.dumps(log_entry.to_dict()) + "\n")
            
            # Cleanup old logs if needed
            await self._cleanup_old_logs()
            
        except Exception as e:
            self.system_logger.error(f"Log storage failed: {e}")
    
    async def _create_blockchain_audit_log(self, log_entry: LogEntry) -> None:
        """Create blockchain audit record for the log entry."""
        try:
            if not self.blockchain_audit_enabled:
                return
            
            audit_data = {
                "log_id": log_entry.log_id,
                "timestamp": log_entry.timestamp.isoformat(),
                "level": log_entry.level.value,
                "category": log_entry.category.value,
                "message_hash": hashlib.sha256(log_entry.message.encode()).hexdigest(),
                "context_hash": hashlib.sha256(json.dumps(log_entry.context, sort_keys=True).encode()).hexdigest(),
                "user_id": log_entry.user_id,
                "issue_id": log_entry.issue_id,
                "transaction_id": log_entry.transaction_id
            }
            
            tx_hash = await create_audit_record(
                record_type=f"log_{log_entry.category.value}",
                data=audit_data,
                metadata=f"Audit log for {log_entry.log_id}"
            )
            
            if tx_hash:
                log_entry.blockchain_reference = tx_hash
            
        except Exception as e:
            self.blockchain_logger.error(f"Blockchain audit logging failed: {e}")
    
    async def _update_correlation_tracking(self, correlation_id: str, log_id: str) -> None:
        """Update correlation tracking for related events."""
        try:
            if correlation_id not in self.correlation_tracker:
                self.correlation_tracker[correlation_id] = []
            
            self.correlation_tracker[correlation_id].append(log_id)
            
        except Exception as e:
            self.system_logger.error(f"Correlation tracking update failed: {e}")
    
    def _log_to_structured_logger(self, log_entry: LogEntry) -> None:
        """Log to appropriate structured logger."""
        try:
            logger_map = {
                LogCategory.SYSTEM: self.system_logger,
                LogCategory.TRANSACTION: self.transaction_logger,
                LogCategory.BLOCKCHAIN: self.blockchain_logger,
                LogCategory.SECURITY: self.audit_logger,
                LogCategory.COMPLIANCE: self.audit_logger,
                LogCategory.PERFORMANCE: self.performance_logger
            }
            
            logger = logger_map.get(log_entry.category, self.system_logger)
            
            level_map = {
                LogLevel.TRACE: logging.DEBUG,
                LogLevel.DEBUG: logging.DEBUG,
                LogLevel.INFO: logging.INFO,
                LogLevel.WARNING: logging.WARNING,
                LogLevel.ERROR: logging.ERROR,
                LogLevel.CRITICAL: logging.CRITICAL,
                LogLevel.AUDIT: logging.INFO
            }
            
            log_level = level_map.get(log_entry.level, logging.INFO)
            
            logger.log(log_level, f"[{log_entry.log_id}] {log_entry.message}")
            
        except Exception as e:
            self.system_logger.error(f"Structured logging failed: {e}")
    
    async def _check_performance_thresholds(self, metrics: PerformanceMetrics) -> None:
        """Check performance metrics against thresholds and alert if needed."""
        try:
            # Define performance thresholds
            thresholds = {
                "duration_ms": 5000,  # 5 seconds
                "memory_usage_mb": 500,  # 500 MB
                "cpu_usage_percent": 80,  # 80%
                "database_queries": 50,  # 50 queries
                "blockchain_calls": 10   # 10 blockchain calls
            }
            
            alerts = []
            
            if metrics.duration_ms > thresholds["duration_ms"]:
                alerts.append(f"High duration: {metrics.duration_ms}ms")
            
            if metrics.memory_usage_mb and metrics.memory_usage_mb > thresholds["memory_usage_mb"]:
                alerts.append(f"High memory usage: {metrics.memory_usage_mb}MB")
            
            if metrics.cpu_usage_percent and metrics.cpu_usage_percent > thresholds["cpu_usage_percent"]:
                alerts.append(f"High CPU usage: {metrics.cpu_usage_percent}%")
            
            if metrics.database_queries > thresholds["database_queries"]:
                alerts.append(f"High database queries: {metrics.database_queries}")
            
            if metrics.blockchain_calls > thresholds["blockchain_calls"]:
                alerts.append(f"High blockchain calls: {metrics.blockchain_calls}")
            
            if alerts:
                await self.log_error(
                    Exception(f"Performance threshold exceeded: {', '.join(alerts)}"),
                    LogCategory.PERFORMANCE,
                    {"operation": metrics.operation_name, "metrics": metrics.to_dict()}
                )
            
        except Exception as e:
            self.performance_logger.error(f"Performance threshold check failed: {e}")
    
    async def _cleanup_old_logs(self) -> None:
        """Clean up old log files based on retention policy."""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=self.log_retention_days)
            audit_cutoff_date = datetime.utcnow() - timedelta(days=self.audit_log_retention_days)
            
            # Clean up in-memory logs
            self.log_storage = [
                log for log in self.log_storage
                if log.timestamp > cutoff_date or (
                    log.category in [LogCategory.COMPLIANCE, LogCategory.SECURITY] and
                    log.timestamp > audit_cutoff_date
                )
            ]
            
            # Clean up log files (simplified for this implementation)
            # In production, this would clean up actual log files
            
        except Exception as e:
            self.system_logger.error(f"Log cleanup failed: {e}")
    
    def _count_by_level(self, logs: List[LogEntry]) -> Dict[str, int]:
        """Count logs by level."""
        counts = {}
        for log in logs:
            level = log.level.value
            counts[level] = counts.get(level, 0) + 1
        return counts
    
    def _count_by_category(self, logs: List[LogEntry]) -> Dict[str, int]:
        """Count logs by category."""
        counts = {}
        for log in logs:
            category = log.category.value
            counts[category] = counts.get(category, 0) + 1
        return counts
    
    def _calculate_error_rate(self, logs: List[LogEntry]) -> float:
        """Calculate error rate as percentage."""
        if not logs:
            return 0.0
        
        error_logs = [log for log in logs if log.level in [LogLevel.ERROR, LogLevel.CRITICAL]]
        return (len(error_logs) / len(logs)) * 100
    
    def _generate_performance_summary(self, logs: List[LogEntry]) -> Dict[str, Any]:
        """Generate performance summary from logs."""
        perf_logs = [log for log in logs if log.category == LogCategory.PERFORMANCE]
        
        if not perf_logs:
            return {"no_performance_data": True}
        
        durations = [
            log.performance_metrics.get("duration_ms", 0)
            for log in perf_logs
            if log.performance_metrics
        ]
        
        return {
            "total_operations": len(perf_logs),
            "average_duration_ms": sum(durations) / len(durations) if durations else 0,
            "max_duration_ms": max(durations) if durations else 0,
            "min_duration_ms": min(durations) if durations else 0
        }
    
    def _generate_security_summary(self, logs: List[LogEntry]) -> Dict[str, Any]:
        """Generate security summary from logs."""
        security_logs = [log for log in logs if log.category == LogCategory.SECURITY]
        
        return {
            "total_security_events": len(security_logs),
            "critical_security_events": len([
                log for log in security_logs
                if log.level == LogLevel.CRITICAL
            ]),
            "security_event_types": list(set([
                log.details.get("event_type", "unknown")
                for log in security_logs
            ]))
        }
    
    def _generate_compliance_summary(self, logs: List[LogEntry]) -> Dict[str, Any]:
        """Generate compliance summary from logs."""
        compliance_logs = [log for log in logs if log.category == LogCategory.COMPLIANCE]
        
        return {
            "total_compliance_events": len(compliance_logs),
            "compliance_frameworks": list(set([
                log.context.get("regulatory_framework", "unknown")
                for log in compliance_logs
            ])),
            "compliance_event_types": list(set([
                log.details.get("event_type", "unknown")
                for log in compliance_logs
            ]))
        }
    
    def _get_top_errors(self, logs: List[LogEntry], limit: int = 10) -> List[Dict[str, Any]]:
        """Get top errors by frequency."""
        error_logs = [log for log in logs if log.level in [LogLevel.ERROR, LogLevel.CRITICAL]]
        
        error_counts = {}
        for log in error_logs:
            error_type = log.details.get("error_type", "unknown")
            if error_type not in error_counts:
                error_counts[error_type] = {"count": 0, "latest": log.timestamp}
            error_counts[error_type]["count"] += 1
            if log.timestamp > error_counts[error_type]["latest"]:
                error_counts[error_type]["latest"] = log.timestamp
        
        sorted_errors = sorted(
            error_counts.items(),
            key=lambda x: x[1]["count"],
            reverse=True
        )
        
        return [
            {
                "error_type": error_type,
                "count": data["count"],
                "latest_occurrence": data["latest"].isoformat()
            }
            for error_type, data in sorted_errors[:limit]
        ]
    
    def _calculate_blockchain_coverage(self, logs: List[LogEntry]) -> Dict[str, Any]:
        """Calculate blockchain audit coverage."""
        total_logs = len(logs)
        blockchain_audited = len([log for log in logs if log.blockchain_reference])
        
        return {
            "total_logs": total_logs,
            "blockchain_audited": blockchain_audited,
            "coverage_percentage": (blockchain_audited / total_logs * 100) if total_logs > 0 else 0
        }
    
    async def _store_audit_report(self, report: Dict[str, Any]) -> None:
        """Store audit report to file."""
        try:
            report_file = self.log_directory / f"audit_report_{report['report_id']}.json"
            
            with open(report_file, "w") as f:
                json.dump(report, f, indent=2)
            
        except Exception as e:
            self.audit_logger.error(f"Audit report storage failed: {e}")


# Global service instance
comprehensive_error_logger = ComprehensiveErrorLoggingService()