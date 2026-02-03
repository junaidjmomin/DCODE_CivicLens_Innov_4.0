"""
Error Handling and Retry Service for Smart Budget Management

This service provides comprehensive error handling, retry mechanisms,
and admin notification system for disbursement failures and critical errors.
"""

import os
import json
import asyncio
import logging
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import traceback
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ErrorSeverity(Enum):
    """Error severity levels for classification and handling."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class ErrorCategory(Enum):
    """Error categories for better classification and handling."""
    DISBURSEMENT_FAILURE = "disbursement_failure"
    SMART_CONTRACT_FAILURE = "smart_contract_failure"
    AI_SERVICE_FAILURE = "ai_service_failure"
    DATABASE_FAILURE = "database_failure"
    NETWORK_FAILURE = "network_failure"
    VALIDATION_FAILURE = "validation_failure"
    AUTHENTICATION_FAILURE = "authentication_failure"
    EXTERNAL_API_FAILURE = "external_api_failure"

@dataclass
class ErrorRecord:
    """Comprehensive error record for logging and tracking."""
    error_id: str
    category: ErrorCategory
    severity: ErrorSeverity
    message: str
    details: Dict[str, Any]
    context: Dict[str, Any]
    timestamp: datetime
    stack_trace: Optional[str] = None
    user_id: Optional[str] = None
    issue_id: Optional[str] = None
    retry_count: int = 0
    resolved: bool = False
    resolution_notes: Optional[str] = None

@dataclass
class RetryConfig:
    """Configuration for retry mechanisms."""
    max_attempts: int = 3
    base_delay: float = 1.0
    max_delay: float = 60.0
    exponential_base: float = 2.0
    jitter: bool = True
    retry_on_exceptions: List[type] = None

@dataclass
class NotificationConfig:
    """Configuration for admin notifications."""
    email_enabled: bool = True
    sms_enabled: bool = False
    webhook_enabled: bool = False
    severity_threshold: ErrorSeverity = ErrorSeverity.HIGH
    notification_cooldown_minutes: int = 15

class ErrorHandlingService:
    """
    Comprehensive error handling service with retry mechanisms and notifications.
    
    This service provides:
    - Structured error logging with categorization
    - Exponential backoff retry mechanisms
    - Admin notification system for critical errors
    - Error recovery workflows
    - Performance monitoring and alerting
    """
    
    def __init__(self):
        self.error_log: List[ErrorRecord] = []
        self.notification_config = NotificationConfig()
        self.last_notification_times: Dict[str, datetime] = {}
        
    async def handle_disbursement_error(
        self,
        error: Exception,
        context: Dict[str, Any],
        retry_config: Optional[RetryConfig] = None
    ) -> Dict[str, Any]:
        """
        Handle disbursement-related errors with retry logic.
        
        Args:
            error: The exception that occurred
            context: Context information about the disbursement
            retry_config: Optional retry configuration
            
        Returns:
            Dict with error handling result and next steps
        """
        try:
            error_id = self._generate_error_id()
            
            # Determine error severity and category
            severity = self._classify_error_severity(error, context)
            category = ErrorCategory.DISBURSEMENT_FAILURE
            
            # Create error record
            error_record = ErrorRecord(
                error_id=error_id,
                category=category,
                severity=severity,
                message=str(error),
                details={"error_type": type(error).__name__, "args": error.args},
                context=context,
                timestamp=datetime.utcnow(),
                stack_trace=traceback.format_exc(),
                user_id=context.get("user_id"),
                issue_id=context.get("issue_id")
            )
            
            # Log the error
            await self._log_error(error_record)
            
            # Determine if retry is appropriate
            retry_result = await self._handle_retry_logic(
                error, context, retry_config or RetryConfig()
            )
            
            # Send notifications if needed
            if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                await self._send_admin_notification(error_record)
            
            return {
                "error_id": error_id,
                "handled": True,
                "severity": severity.value,
                "category": category.value,
                "retry_recommended": retry_result["should_retry"],
                "retry_delay": retry_result["delay_seconds"],
                "notification_sent": severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL],
                "recovery_actions": self._get_recovery_actions(category, severity),
                "timestamp": error_record.timestamp.isoformat()
            }
            
        except Exception as handling_error:
            # Fallback error handling
            logger.error(f"Error handling failed: {handling_error}")
            return {
                "error_id": "fallback",
                "handled": False,
                "error": "Error handling system failure",
                "original_error": str(error)
            }
    
    async def handle_smart_contract_error(
        self,
        error: Exception,
        transaction_context: Dict[str, Any],
        retry_config: Optional[RetryConfig] = None
    ) -> Dict[str, Any]:
        """
        Handle smart contract failures with specialized retry logic.
        
        Args:
            error: The smart contract exception
            transaction_context: Context about the failed transaction
            retry_config: Optional retry configuration
            
        Returns:
            Dict with error handling result and recovery options
        """
        try:
            error_id = self._generate_error_id()
            
            # Classify smart contract error
            severity = self._classify_smart_contract_error_severity(error, transaction_context)
            category = ErrorCategory.SMART_CONTRACT_FAILURE
            
            # Create detailed error record
            error_record = ErrorRecord(
                error_id=error_id,
                category=category,
                severity=severity,
                message=str(error),
                details={
                    "error_type": type(error).__name__,
                    "transaction_hash": transaction_context.get("transaction_hash"),
                    "contract_address": transaction_context.get("contract_address"),
                    "gas_used": transaction_context.get("gas_used"),
                    "gas_limit": transaction_context.get("gas_limit")
                },
                context=transaction_context,
                timestamp=datetime.utcnow(),
                stack_trace=traceback.format_exc(),
                issue_id=transaction_context.get("issue_id")
            )
            
            await self._log_error(error_record)
            
            # Smart contract specific retry logic
            retry_result = await self._handle_smart_contract_retry(
                error, transaction_context, retry_config or RetryConfig(max_attempts=5, base_delay=2.0)
            )
            
            # Queue for manual intervention if critical
            if severity == ErrorSeverity.CRITICAL:
                await self._queue_for_manual_intervention(error_record)
            
            # Send notifications
            if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                await self._send_admin_notification(error_record)
            
            return {
                "error_id": error_id,
                "handled": True,
                "severity": severity.value,
                "category": category.value,
                "retry_recommended": retry_result["should_retry"],
                "retry_delay": retry_result["delay_seconds"],
                "manual_intervention_required": severity == ErrorSeverity.CRITICAL,
                "recovery_actions": self._get_smart_contract_recovery_actions(error, transaction_context),
                "blockchain_status": await self._check_blockchain_status(),
                "timestamp": error_record.timestamp.isoformat()
            }
            
        except Exception as handling_error:
            logger.error(f"Smart contract error handling failed: {handling_error}")
            return {
                "error_id": "sc_fallback",
                "handled": False,
                "error": "Smart contract error handling failure",
                "original_error": str(error)
            }
    
    async def handle_transaction_error(
        self,
        error: Exception,
        transaction_context: Dict[str, Any],
        retry_config: Optional[RetryConfig] = None
    ) -> Dict[str, Any]:
        """
        Handle distributed transaction errors with comprehensive recovery planning.
        
        Args:
            error: The transaction exception
            transaction_context: Context about the failed transaction
            retry_config: Optional retry configuration
            
        Returns:
            Dict with error handling result and recovery plan
        """
        try:
            error_id = self._generate_error_id()
            
            # Classify transaction error
            severity = self._classify_transaction_error_severity(error, transaction_context)
            category = ErrorCategory.DATABASE_FAILURE  # Default, may be overridden
            
            # Determine specific category based on error context
            if "blockchain" in str(error).lower():
                category = ErrorCategory.SMART_CONTRACT_FAILURE
            elif "database" in str(error).lower():
                category = ErrorCategory.DATABASE_FAILURE
            elif "network" in str(error).lower():
                category = ErrorCategory.NETWORK_FAILURE
            
            # Create comprehensive error record
            error_record = ErrorRecord(
                error_id=error_id,
                category=category,
                severity=severity,
                message=str(error),
                details={
                    "error_type": type(error).__name__,
                    "transaction_id": transaction_context.get("transaction_id"),
                    "operation_type": transaction_context.get("operation_type"),
                    "database_operations_count": len(transaction_context.get("database_operations", [])),
                    "blockchain_operations_count": len(transaction_context.get("blockchain_operations", [])),
                    "retry_count": transaction_context.get("retry_count", 0),
                    "transaction_state": transaction_context.get("transaction_state")
                },
                context=transaction_context,
                timestamp=datetime.utcnow(),
                stack_trace=traceback.format_exc(),
                issue_id=transaction_context.get("issue_id")
            )
            
            await self._log_error(error_record)
            
            # Create recovery plan for transaction
            recovery_plan = await self._create_transaction_recovery_plan(error, transaction_context)
            
            # Determine if automatic recovery is possible
            auto_recovery_possible = self._can_auto_recover_transaction(error, transaction_context)
            
            # Send notifications for critical transaction failures
            if severity in [ErrorSeverity.HIGH, ErrorSeverity.CRITICAL]:
                await self._send_admin_notification(error_record)
            
            return {
                "error_id": error_id,
                "handled": True,
                "severity": severity.value,
                "category": category.value,
                "recovery_plan": recovery_plan,
                "auto_recovery_possible": auto_recovery_possible,
                "requires_manual_intervention": severity == ErrorSeverity.CRITICAL or not auto_recovery_possible,
                "transaction_state": transaction_context.get("transaction_state", "unknown"),
                "rollback_required": self._requires_rollback(error, transaction_context),
                "compensation_required": self._requires_compensation(error, transaction_context),
                "timestamp": error_record.timestamp.isoformat()
            }
            
        except Exception as handling_error:
            logger.error(f"Transaction error handling failed: {handling_error}")
            return {
                "error_id": "tx_fallback",
                "handled": False,
                "error": "Transaction error handling failure",
                "original_error": str(error)
            }
    
    def _classify_transaction_error_severity(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> ErrorSeverity:
        """Classify transaction error severity based on impact and recoverability."""
        error_message = str(error).lower()
        
        # Critical errors that affect data consistency
        if any(keyword in error_message for keyword in [
            "constraint violation", "foreign key", "deadlock", "corruption"
        ]):
            return ErrorSeverity.CRITICAL
        
        # High severity for blockchain-related failures
        if any(keyword in error_message for keyword in [
            "blockchain", "smart contract", "transaction failed", "revert"
        ]):
            return ErrorSeverity.HIGH
        
        # Check transaction complexity
        db_ops = len(context.get("database_operations", []))
        bc_ops = len(context.get("blockchain_operations", []))
        
        if db_ops > 5 or bc_ops > 2:  # Complex transactions
            return ErrorSeverity.HIGH
        
        return ErrorSeverity.MEDIUM
    
    async def _create_transaction_recovery_plan(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create a comprehensive recovery plan for failed transactions."""
        try:
            recovery_plan = {
                "transaction_id": context.get("transaction_id"),
                "failure_analysis": {
                    "error_type": type(error).__name__,
                    "error_message": str(error),
                    "failure_point": self._identify_transaction_failure_point(error, context),
                    "affected_operations": self._identify_affected_operations(error, context)
                },
                "recovery_options": [],
                "rollback_plan": None,
                "compensation_plan": None,
                "retry_strategy": None,
                "manual_steps": []
            }
            
            # Determine recovery options
            if self._can_retry_transaction(error, context):
                recovery_plan["recovery_options"].append("retry")
                recovery_plan["retry_strategy"] = self._create_transaction_retry_strategy(error, context)
            
            if self._should_rollback_transaction(error, context):
                recovery_plan["recovery_options"].append("rollback")
                recovery_plan["rollback_plan"] = self._create_rollback_plan(context)
            
            if self._needs_compensation(error, context):
                recovery_plan["recovery_options"].append("compensate")
                recovery_plan["compensation_plan"] = self._create_compensation_plan(context)
            
            # Add manual steps if needed
            if not recovery_plan["recovery_options"]:
                recovery_plan["manual_steps"] = self._create_manual_recovery_steps(error, context)
            
            return recovery_plan
            
        except Exception as e:
            logger.error(f"Recovery plan creation failed: {e}")
            return {
                "error": "Failed to create recovery plan",
                "manual_intervention_required": True
            }
    
    def _identify_transaction_failure_point(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> str:
        """Identify where in the transaction the failure occurred."""
        error_message = str(error).lower()
        
        if "prepare" in error_message:
            return "preparation_phase"
        elif "commit" in error_message:
            return "commit_phase"
        elif "rollback" in error_message:
            return "rollback_phase"
        elif "database" in error_message:
            return "database_operation"
        elif "blockchain" in error_message:
            return "blockchain_operation"
        else:
            return "unknown"
    
    def _identify_affected_operations(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> List[str]:
        """Identify which operations were affected by the failure."""
        affected = []
        
        # Check database operations
        for db_op in context.get("database_operations", []):
            if db_op.get("committed", False):
                affected.append(f"database_{db_op.get('type', 'unknown')}")
        
        # Check blockchain operations
        for bc_op in context.get("blockchain_operations", []):
            if bc_op.get("committed", False):
                affected.append(f"blockchain_{bc_op.get('type', 'unknown')}")
        
        return affected
    
    def _can_retry_transaction(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Determine if transaction can be retried."""
        retry_count = context.get("retry_count", 0)
        max_retries = context.get("max_retries", 3)
        
        if retry_count >= max_retries:
            return False
        
        # Check if error is retryable
        retryable_errors = [
            "timeout", "network", "temporary", "connection", "unavailable"
        ]
        
        error_message = str(error).lower()
        return any(keyword in error_message for keyword in retryable_errors)
    
    def _should_rollback_transaction(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Determine if transaction should be rolled back."""
        # Always rollback for data consistency errors
        consistency_errors = [
            "constraint", "foreign key", "deadlock", "corruption"
        ]
        
        error_message = str(error).lower()
        return any(keyword in error_message for keyword in consistency_errors)
    
    def _needs_compensation(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Determine if compensation is needed for committed operations."""
        # Check if any blockchain operations were committed
        blockchain_ops = context.get("blockchain_operations", [])
        return any(op.get("committed", False) for op in blockchain_ops)
    
    def _create_transaction_retry_strategy(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Create retry strategy for failed transaction."""
        return {
            "max_attempts": 3,
            "base_delay": 2.0,
            "exponential_backoff": True,
            "jitter": True,
            "conditions": [
                "network_available",
                "services_healthy",
                "resources_available"
            ]
        }
    
    def _create_rollback_plan(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create rollback plan for transaction."""
        return {
            "database_rollback": {
                "operations_to_reverse": len(context.get("database_operations", [])),
                "estimated_time_seconds": 30,
                "requires_backup": False
            },
            "blockchain_compensation": {
                "operations_to_compensate": len([
                    op for op in context.get("blockchain_operations", [])
                    if op.get("committed", False)
                ]),
                "estimated_time_seconds": 120,
                "requires_manual_review": True
            }
        }
    
    def _create_compensation_plan(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Create compensation plan for committed operations."""
        return {
            "compensation_transactions": [],
            "estimated_cost": 0.0,
            "estimated_time_seconds": 300,
            "requires_approval": True,
            "manual_steps": [
                "Review committed blockchain operations",
                "Create compensating transactions",
                "Verify compensation effectiveness"
            ]
        }
    
    def _create_manual_recovery_steps(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> List[str]:
        """Create manual recovery steps for complex failures."""
        steps = [
            "Review transaction logs and error details",
            "Assess data consistency across all systems",
            "Identify committed operations that need reversal",
            "Create manual compensation plan if needed",
            "Test recovery procedures in staging environment",
            "Execute recovery with proper monitoring",
            "Verify system state after recovery"
        ]
        
        # Add specific steps based on error type
        error_message = str(error).lower()
        
        if "blockchain" in error_message:
            steps.extend([
                "Check blockchain transaction status",
                "Verify smart contract state",
                "Consider gas price adjustments for retries"
            ])
        
        if "database" in error_message:
            steps.extend([
                "Check database connection health",
                "Verify data integrity constraints",
                "Consider database maintenance if needed"
            ])
        
        return steps
    
    def _can_auto_recover_transaction(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Determine if transaction can be automatically recovered."""
        # Simple heuristics for auto-recovery
        error_message = str(error).lower()
        
        # Cannot auto-recover from critical data consistency issues
        if any(keyword in error_message for keyword in [
            "constraint", "corruption", "deadlock"
        ]):
            return False
        
        # Cannot auto-recover if manual intervention is explicitly required
        if context.get("requires_manual_intervention", False):
            return False
        
        # Can auto-recover from temporary issues
        return any(keyword in error_message for keyword in [
            "timeout", "network", "temporary", "connection"
        ])
    
    def _requires_rollback(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Check if transaction requires rollback."""
        return self._should_rollback_transaction(error, context)
    
    def _requires_compensation(self, error: Exception, context: Dict[str, Any]) -> bool:
        """Check if transaction requires compensation."""
        return self._needs_compensation(error, context)

    async def handle_ai_service_error(
        self,
        error: Exception,
        service_context: Dict[str, Any],
        fallback_enabled: bool = True
    ) -> Dict[str, Any]:
        """
        Handle AI service failures with fallback mechanisms.
        
        Args:
            error: The AI service exception
            service_context: Context about the AI service call
            fallback_enabled: Whether to enable fallback mechanisms
            
        Returns:
            Dict with error handling result and fallback options
        """
        try:
            error_id = self._generate_error_id()
            
            # Classify AI service error
            severity = self._classify_ai_service_error_severity(error, service_context)
            category = ErrorCategory.AI_SERVICE_FAILURE
            
            error_record = ErrorRecord(
                error_id=error_id,
                category=category,
                severity=severity,
                message=str(error),
                details={
                    "error_type": type(error).__name__,
                    "service_name": service_context.get("service_name"),
                    "model_name": service_context.get("model_name"),
                    "api_endpoint": service_context.get("api_endpoint"),
                    "request_size": service_context.get("request_size")
                },
                context=service_context,
                timestamp=datetime.utcnow(),
                stack_trace=traceback.format_exc(),
                issue_id=service_context.get("issue_id")
            )
            
            await self._log_error(error_record)
            
            # Determine fallback strategy
            fallback_result = None
            if fallback_enabled:
                fallback_result = await self._execute_ai_fallback(service_context)
            
            # Monitor service health
            service_health = await self._check_ai_service_health(service_context.get("service_name"))
            
            return {
                "error_id": error_id,
                "handled": True,
                "severity": severity.value,
                "category": category.value,
                "fallback_executed": fallback_result is not None,
                "fallback_result": fallback_result,
                "service_health": service_health,
                "recovery_actions": self._get_ai_service_recovery_actions(error, service_context),
                "timestamp": error_record.timestamp.isoformat()
            }
            
        except Exception as handling_error:
            logger.error(f"AI service error handling failed: {handling_error}")
            return {
                "error_id": "ai_fallback",
                "handled": False,
                "error": "AI service error handling failure",
                "original_error": str(error)
            }
    
    async def create_admin_notification(
        self,
        error_record: ErrorRecord,
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Create and send admin notification for critical errors.
        
        Args:
            error_record: The error record to notify about
            additional_context: Additional context for the notification
            
        Returns:
            Dict with notification result
        """
        try:
            # Check notification cooldown
            cooldown_key = f"{error_record.category.value}_{error_record.severity.value}"
            if self._is_notification_in_cooldown(cooldown_key):
                return {
                    "notification_sent": False,
                    "reason": "notification_cooldown_active",
                    "cooldown_expires_at": self.last_notification_times[cooldown_key] + timedelta(
                        minutes=self.notification_config.notification_cooldown_minutes
                    )
                }
            
            # Prepare notification content
            notification_content = self._prepare_notification_content(error_record, additional_context)
            
            # Send notifications through configured channels
            notification_results = {}
            
            if self.notification_config.email_enabled:
                notification_results["email"] = await self._send_email_notification(notification_content)
            
            if self.notification_config.sms_enabled:
                notification_results["sms"] = await self._send_sms_notification(notification_content)
            
            if self.notification_config.webhook_enabled:
                notification_results["webhook"] = await self._send_webhook_notification(notification_content)
            
            # Update cooldown
            self.last_notification_times[cooldown_key] = datetime.utcnow()
            
            return {
                "notification_sent": True,
                "channels": notification_results,
                "content": notification_content,
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Admin notification failed: {e}")
            return {
                "notification_sent": False,
                "error": str(e)
            }
    
    # Private helper methods
    
    def _generate_error_id(self) -> str:
        """Generate unique error ID."""
        import uuid
        return f"ERR-{datetime.utcnow().strftime('%Y%m%d')}-{str(uuid.uuid4())[:8].upper()}"
    
    def _classify_error_severity(self, error: Exception, context: Dict[str, Any]) -> ErrorSeverity:
        """Classify error severity based on error type and context."""
        error_type = type(error).__name__
        
        # Critical errors
        if error_type in ["DatabaseError", "ConnectionError", "TimeoutError"]:
            return ErrorSeverity.CRITICAL
        
        # High severity errors
        if error_type in ["ValidationError", "AuthenticationError", "PermissionError"]:
            return ErrorSeverity.HIGH
        
        # Check context for severity indicators
        amount = context.get("amount", 0)
        if amount > 50000:  # High value disbursements
            return ErrorSeverity.HIGH
        
        return ErrorSeverity.MEDIUM
    
    def _classify_smart_contract_error_severity(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> ErrorSeverity:
        """Classify smart contract error severity."""
        error_message = str(error).lower()
        
        # Critical blockchain issues
        if any(keyword in error_message for keyword in ["network", "connection", "timeout"]):
            return ErrorSeverity.CRITICAL
        
        # High severity contract issues
        if any(keyword in error_message for keyword in ["revert", "out of gas", "insufficient funds"]):
            return ErrorSeverity.HIGH
        
        return ErrorSeverity.MEDIUM
    
    def _classify_ai_service_error_severity(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> ErrorSeverity:
        """Classify AI service error severity."""
        error_message = str(error).lower()
        
        # Critical AI service issues
        if any(keyword in error_message for keyword in ["quota", "rate limit", "service unavailable"]):
            return ErrorSeverity.HIGH
        
        # Medium severity for other AI issues
        return ErrorSeverity.MEDIUM
    
    async def _log_error(self, error_record: ErrorRecord) -> None:
        """Log error record to storage and monitoring systems."""
        try:
            # Add to in-memory log
            self.error_log.append(error_record)
            
            # Log to file/database in production
            logger.error(f"Error {error_record.error_id}: {error_record.message}")
            
            # In production, this would also:
            # - Store in database
            # - Send to monitoring systems (DataDog, New Relic, etc.)
            # - Update metrics and dashboards
            
        except Exception as e:
            logger.error(f"Error logging failed: {e}")
    
    async def _handle_retry_logic(
        self, 
        error: Exception, 
        context: Dict[str, Any], 
        retry_config: RetryConfig
    ) -> Dict[str, Any]:
        """Handle retry logic with exponential backoff."""
        try:
            retry_count = context.get("retry_count", 0)
            
            # Check if retry is appropriate
            if retry_count >= retry_config.max_attempts:
                return {"should_retry": False, "reason": "max_attempts_exceeded"}
            
            # Check if error type is retryable
            if not self._is_retryable_error(error):
                return {"should_retry": False, "reason": "non_retryable_error"}
            
            # Calculate delay with exponential backoff
            delay = min(
                retry_config.base_delay * (retry_config.exponential_base ** retry_count),
                retry_config.max_delay
            )
            
            # Add jitter if enabled
            if retry_config.jitter:
                import random
                delay *= (0.5 + random.random() * 0.5)
            
            return {
                "should_retry": True,
                "delay_seconds": delay,
                "attempt": retry_count + 1,
                "max_attempts": retry_config.max_attempts
            }
            
        except Exception as e:
            logger.error(f"Retry logic failed: {e}")
            return {"should_retry": False, "reason": "retry_logic_error"}
    
    async def _handle_smart_contract_retry(
        self, 
        error: Exception, 
        context: Dict[str, Any], 
        retry_config: RetryConfig
    ) -> Dict[str, Any]:
        """Handle smart contract specific retry logic."""
        try:
            # Check blockchain network status
            network_status = await self._check_blockchain_status()
            
            if not network_status["healthy"]:
                return {
                    "should_retry": True,
                    "delay_seconds": 30.0,  # Wait longer for network issues
                    "reason": "network_unhealthy"
                }
            
            # Standard retry logic for other errors
            return await self._handle_retry_logic(error, context, retry_config)
            
        except Exception as e:
            logger.error(f"Smart contract retry logic failed: {e}")
            return {"should_retry": False, "reason": "retry_logic_error"}
    
    def _is_retryable_error(self, error: Exception) -> bool:
        """Determine if an error is retryable."""
        retryable_errors = [
            "ConnectionError",
            "TimeoutError",
            "HTTPError",
            "NetworkError",
            "TemporaryFailure"
        ]
        
        return type(error).__name__ in retryable_errors
    
    async def _check_blockchain_status(self) -> Dict[str, Any]:
        """Check blockchain network status."""
        try:
            # In production, this would check actual blockchain status
            # For now, return mock status
            return {
                "healthy": True,
                "network": "sepolia",
                "block_height": 12345678,
                "gas_price": "20 gwei",
                "last_check": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    async def _check_ai_service_health(self, service_name: str) -> Dict[str, Any]:
        """Check AI service health status."""
        try:
            # In production, this would check actual service health
            return {
                "healthy": True,
                "service": service_name,
                "response_time_ms": 250,
                "quota_remaining": 85,
                "last_check": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            return {
                "healthy": False,
                "service": service_name,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    async def _execute_ai_fallback(self, context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Execute AI service fallback mechanisms."""
        try:
            service_name = context.get("service_name", "")
            
            if "gemini" in service_name.lower():
                # Fallback to OpenAI or rule-based analysis
                return {"fallback_provider": "openai", "confidence": 0.6}
            elif "llama" in service_name.lower():
                # Fallback to rule-based calculation
                return {"fallback_provider": "rule_based", "confidence": 0.5}
            
            return None
            
        except Exception as e:
            logger.error(f"AI fallback execution failed: {e}")
            return None
    
    def _get_recovery_actions(self, category: ErrorCategory, severity: ErrorSeverity) -> List[str]:
        """Get recommended recovery actions for error category and severity."""
        actions = []
        
        if category == ErrorCategory.DISBURSEMENT_FAILURE:
            actions.extend([
                "Review disbursement calculation parameters",
                "Verify fund availability in budget pool",
                "Check contractor address validity",
                "Validate issue completion status"
            ])
        
        if category == ErrorCategory.SMART_CONTRACT_FAILURE:
            actions.extend([
                "Check blockchain network status",
                "Verify gas price and limits",
                "Validate contract address and ABI",
                "Review transaction parameters"
            ])
        
        if severity == ErrorSeverity.CRITICAL:
            actions.extend([
                "Escalate to system administrator",
                "Consider manual intervention",
                "Review system health metrics",
                "Implement emergency procedures"
            ])
        
        return actions
    
    def _get_smart_contract_recovery_actions(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> List[str]:
        """Get smart contract specific recovery actions."""
        actions = []
        error_message = str(error).lower()
        
        if "out of gas" in error_message:
            actions.extend([
                "Increase gas limit for transaction",
                "Check current network gas prices",
                "Optimize contract call parameters"
            ])
        
        if "insufficient funds" in error_message:
            actions.extend([
                "Verify contract balance",
                "Check fund allocation in escrow",
                "Review budget availability"
            ])
        
        if "revert" in error_message:
            actions.extend([
                "Review contract state requirements",
                "Validate input parameters",
                "Check contract permissions"
            ])
        
        return actions
    
    def _get_ai_service_recovery_actions(
        self, 
        error: Exception, 
        context: Dict[str, Any]
    ) -> List[str]:
        """Get AI service specific recovery actions."""
        actions = []
        error_message = str(error).lower()
        
        if "quota" in error_message or "rate limit" in error_message:
            actions.extend([
                "Switch to alternative AI provider",
                "Implement request queuing",
                "Review API usage patterns",
                "Consider upgrading service plan"
            ])
        
        if "timeout" in error_message:
            actions.extend([
                "Reduce request complexity",
                "Implement request chunking",
                "Increase timeout limits"
            ])
        
        return actions
    
    async def _queue_for_manual_intervention(self, error_record: ErrorRecord) -> None:
        """Queue error for manual intervention."""
        try:
            # In production, this would create a ticket in admin system
            logger.critical(f"Manual intervention required for error {error_record.error_id}")
            
        except Exception as e:
            logger.error(f"Failed to queue for manual intervention: {e}")
    
    def _is_notification_in_cooldown(self, cooldown_key: str) -> bool:
        """Check if notification is in cooldown period."""
        if cooldown_key not in self.last_notification_times:
            return False
        
        last_notification = self.last_notification_times[cooldown_key]
        cooldown_period = timedelta(minutes=self.notification_config.notification_cooldown_minutes)
        
        return datetime.utcnow() - last_notification < cooldown_period
    
    def _prepare_notification_content(
        self, 
        error_record: ErrorRecord, 
        additional_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Prepare notification content for admin alerts."""
        return {
            "error_id": error_record.error_id,
            "severity": error_record.severity.value,
            "category": error_record.category.value,
            "message": error_record.message,
            "timestamp": error_record.timestamp.isoformat(),
            "issue_id": error_record.issue_id,
            "user_id": error_record.user_id,
            "context": error_record.context,
            "additional_context": additional_context or {},
            "recovery_actions": self._get_recovery_actions(error_record.category, error_record.severity)
        }
    
    async def _send_email_notification(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Send email notification to administrators."""
        try:
            # In production, this would use actual email service
            logger.info(f"Email notification sent for error {content['error_id']}")
            return {"sent": True, "channel": "email"}
            
        except Exception as e:
            return {"sent": False, "channel": "email", "error": str(e)}
    
    async def _send_sms_notification(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Send SMS notification to administrators."""
        try:
            # In production, this would use actual SMS service
            logger.info(f"SMS notification sent for error {content['error_id']}")
            return {"sent": True, "channel": "sms"}
            
        except Exception as e:
            return {"sent": False, "channel": "sms", "error": str(e)}
    
    async def _send_webhook_notification(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Send webhook notification to external systems."""
        try:
            # In production, this would call actual webhook endpoints
            logger.info(f"Webhook notification sent for error {content['error_id']}")
            return {"sent": True, "channel": "webhook"}
            
        except Exception as e:
            return {"sent": False, "channel": "webhook", "error": str(e)}


# Global error handling service instance
error_handler = ErrorHandlingService()