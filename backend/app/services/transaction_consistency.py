"""
Transaction Consistency and Error Recovery Service

This service provides comprehensive transaction consistency management and error recovery
mechanisms for the Smart Budget Management System, ensuring data integrity across
database operations and smart contract interactions.
"""

import asyncio
import uuid
import json
import hashlib
from typing import Dict, Any, List, Optional, Callable, Union
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy import text

from app.core.database import get_db
from app.services.error_handling import error_handler, ErrorCategory, RetryConfig
from app.services.blockchain_service import (
    create_audit_record, 
    verify_transaction,
    get_sepolia_explorer_url
)


class TransactionState(str, Enum):
    """Transaction state enumeration."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMMITTED = "committed"
    ROLLED_BACK = "rolled_back"
    FAILED = "failed"
    RECOVERING = "recovering"


class RecoveryAction(str, Enum):
    """Recovery action types."""
    RETRY = "retry"
    ROLLBACK = "rollback"
    COMPENSATE = "compensate"
    MANUAL_INTERVENTION = "manual_intervention"
    IGNORE = "ignore"


@dataclass
class TransactionContext:
    """Context for tracking distributed transactions."""
    transaction_id: str
    operation_type: str
    state: TransactionState
    database_operations: List[Dict[str, Any]]
    blockchain_operations: List[Dict[str, Any]]
    compensation_actions: List[Dict[str, Any]]
    created_at: datetime
    updated_at: datetime
    retry_count: int = 0
    max_retries: int = 3
    timeout_seconds: int = 300
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}


@dataclass
class RecoveryPlan:
    """Recovery plan for failed transactions."""
    transaction_id: str
    failure_point: str
    recovery_actions: List[RecoveryAction]
    estimated_recovery_time: int
    requires_manual_intervention: bool
    compensation_required: bool
    rollback_steps: List[Dict[str, Any]]
    retry_strategy: Dict[str, Any]
    created_at: datetime


class TransactionConsistencyService:
    """
    Service for managing transaction consistency and error recovery.
    
    This service implements the Saga pattern for distributed transactions,
    ensuring consistency between database operations and blockchain interactions
    with comprehensive error recovery mechanisms.
    """
    
    def __init__(self):
        self.active_transactions: Dict[str, TransactionContext] = {}
        self.recovery_plans: Dict[str, RecoveryPlan] = {}
        self.compensation_handlers: Dict[str, Callable] = {}
        self._register_compensation_handlers()
    
    def _register_compensation_handlers(self):
        """Register compensation handlers for different operation types."""
        self.compensation_handlers = {
            "fund_disbursement": self._compensate_fund_disbursement,
            "escrow_creation": self._compensate_escrow_creation,
            "fund_release": self._compensate_fund_release,
            "budget_update": self._compensate_budget_update,
            "issue_status_update": self._compensate_issue_status_update
        }
    
    @asynccontextmanager
    async def distributed_transaction(
        self, 
        operation_type: str,
        metadata: Dict[str, Any] = None,
        timeout_seconds: int = 300,
        max_retries: int = 3
    ):
        """
        Context manager for distributed transactions with automatic consistency management.
        
        Usage:
            async with consistency_service.distributed_transaction("fund_disbursement") as tx:
                await tx.add_database_operation(...)
                await tx.add_blockchain_operation(...)
                # Operations are automatically committed or rolled back
        
        Args:
            operation_type: Type of operation being performed
            metadata: Additional metadata for the transaction
            timeout_seconds: Transaction timeout
            max_retries: Maximum retry attempts
            
        Yields:
            TransactionManager instance for adding operations
        """
        transaction_id = str(uuid.uuid4())
        
        # Create transaction context
        context = TransactionContext(
            transaction_id=transaction_id,
            operation_type=operation_type,
            state=TransactionState.PENDING,
            database_operations=[],
            blockchain_operations=[],
            compensation_actions=[],
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow(),
            max_retries=max_retries,
            timeout_seconds=timeout_seconds,
            metadata=metadata or {}
        )
        
        self.active_transactions[transaction_id] = context
        
        try:
            # Create transaction manager
            tx_manager = TransactionManager(transaction_id, self)
            
            # Update state to in progress
            await self._update_transaction_state(transaction_id, TransactionState.IN_PROGRESS)
            
            yield tx_manager
            
            # Commit all operations
            await self._commit_transaction(transaction_id)
            
        except Exception as e:
            # Handle transaction failure
            await self._handle_transaction_failure(transaction_id, e)
            raise
        
        finally:
            # Clean up completed transactions after delay
            asyncio.create_task(self._cleanup_transaction(transaction_id, delay_seconds=3600))
    
    async def _commit_transaction(self, transaction_id: str) -> None:
        """
        Commit all operations in a distributed transaction.
        
        Args:
            transaction_id: Transaction ID to commit
        """
        try:
            context = self.active_transactions[transaction_id]
            
            # Phase 1: Prepare all operations
            prepare_success = await self._prepare_all_operations(transaction_id)
            
            if not prepare_success:
                await self._rollback_transaction(transaction_id)
                raise Exception("Transaction preparation failed")
            
            # Phase 2: Commit all operations
            commit_success = await self._commit_all_operations(transaction_id)
            
            if not commit_success:
                await self._rollback_transaction(transaction_id)
                raise Exception("Transaction commit failed")
            
            # Update state to committed
            await self._update_transaction_state(transaction_id, TransactionState.COMMITTED)
            
            # Create audit record for successful transaction
            await self._create_transaction_audit_record(transaction_id, "committed")
            
        except Exception as e:
            await self._update_transaction_state(transaction_id, TransactionState.FAILED)
            raise Exception(f"Transaction commit failed: {str(e)}")
    
    async def _prepare_all_operations(self, transaction_id: str) -> bool:
        """
        Prepare all operations in the transaction (2PC Phase 1).
        
        Args:
            transaction_id: Transaction ID to prepare
            
        Returns:
            True if all operations prepared successfully
        """
        try:
            context = self.active_transactions[transaction_id]
            
            # Prepare database operations
            for db_op in context.database_operations:
                prepared = await self._prepare_database_operation(db_op)
                if not prepared:
                    return False
            
            # Prepare blockchain operations
            for bc_op in context.blockchain_operations:
                prepared = await self._prepare_blockchain_operation(bc_op)
                if not prepared:
                    return False
            
            return True
            
        except Exception as e:
            print(f"Operation preparation failed: {e}")
            return False
    
    async def _commit_all_operations(self, transaction_id: str) -> bool:
        """
        Commit all prepared operations (2PC Phase 2).
        
        Args:
            transaction_id: Transaction ID to commit
            
        Returns:
            True if all operations committed successfully
        """
        try:
            context = self.active_transactions[transaction_id]
            
            # Commit database operations first
            for db_op in context.database_operations:
                committed = await self._commit_database_operation(db_op)
                if not committed:
                    return False
            
            # Commit blockchain operations
            for bc_op in context.blockchain_operations:
                committed = await self._commit_blockchain_operation(bc_op)
                if not committed:
                    return False
            
            return True
            
        except Exception as e:
            print(f"Operation commit failed: {e}")
            return False
    
    async def _prepare_database_operation(self, operation: Dict[str, Any]) -> bool:
        """
        Prepare a database operation for commit.
        
        Args:
            operation: Database operation to prepare
            
        Returns:
            True if preparation successful
        """
        try:
            # In a real implementation, this would:
            # 1. Validate the operation
            # 2. Check constraints and foreign keys
            # 3. Lock necessary resources
            # 4. Prepare the SQL statements
            
            operation["prepared"] = True
            operation["prepared_at"] = datetime.utcnow()
            return True
            
        except Exception as e:
            operation["prepare_error"] = str(e)
            return False
    
    async def _commit_database_operation(self, operation: Dict[str, Any]) -> bool:
        """
        Commit a prepared database operation.
        
        Args:
            operation: Database operation to commit
            
        Returns:
            True if commit successful
        """
        try:
            if not operation.get("prepared"):
                return False
            
            # Execute the database operation
            async with get_db() as db:
                if operation["type"] == "insert":
                    await self._execute_insert(db, operation)
                elif operation["type"] == "update":
                    await self._execute_update(db, operation)
                elif operation["type"] == "delete":
                    await self._execute_delete(db, operation)
                
                await db.commit()
            
            operation["committed"] = True
            operation["committed_at"] = datetime.utcnow()
            return True
            
        except Exception as e:
            operation["commit_error"] = str(e)
            return False
    
    async def _prepare_blockchain_operation(self, operation: Dict[str, Any]) -> bool:
        """
        Prepare a blockchain operation for commit.
        
        Args:
            operation: Blockchain operation to prepare
            
        Returns:
            True if preparation successful
        """
        try:
            # Validate blockchain operation parameters
            required_fields = ["type", "data"]
            if not all(field in operation for field in required_fields):
                return False
            
            # Check gas estimation and account balance
            if operation["type"] in ["escrow_creation", "fund_release"]:
                gas_check = await self._check_gas_availability(operation)
                if not gas_check:
                    return False
            
            operation["prepared"] = True
            operation["prepared_at"] = datetime.utcnow()
            return True
            
        except Exception as e:
            operation["prepare_error"] = str(e)
            return False
    
    async def _commit_blockchain_operation(self, operation: Dict[str, Any]) -> bool:
        """
        Commit a prepared blockchain operation.
        
        Args:
            operation: Blockchain operation to commit
            
        Returns:
            True if commit successful
        """
        try:
            if not operation.get("prepared"):
                return False
            
            # Execute blockchain operation with retry logic
            tx_hash = await self._execute_blockchain_operation_with_retry(operation)
            
            if not tx_hash:
                return False
            
            operation["transaction_hash"] = tx_hash
            operation["committed"] = True
            operation["committed_at"] = datetime.utcnow()
            return True
            
        except Exception as e:
            operation["commit_error"] = str(e)
            return False
    
    async def _execute_blockchain_operation_with_retry(
        self, 
        operation: Dict[str, Any],
        max_retries: int = 3
    ) -> Optional[str]:
        """
        Execute blockchain operation with retry logic.
        
        Args:
            operation: Blockchain operation to execute
            max_retries: Maximum retry attempts
            
        Returns:
            Transaction hash if successful, None otherwise
        """
        for attempt in range(max_retries):
            try:
                if operation["type"] == "audit_record":
                    tx_hash = await create_audit_record(
                        record_type=operation["data"]["record_type"],
                        data=operation["data"]["data"],
                        metadata=operation["data"].get("metadata", "")
                    )
                elif operation["type"] == "escrow_creation":
                    # Import here to avoid circular imports
                    from app.services.blockchain_service import create_fund_escrow
                    tx_hash = await create_fund_escrow(
                        tracking_id=operation["data"]["tracking_id"],
                        contractor_address=operation["data"]["contractor_address"],
                        amount_wei=operation["data"]["amount_wei"]
                    )
                elif operation["type"] == "fund_release":
                    # Import here to avoid circular imports
                    from app.services.blockchain_service import verify_and_release_funds
                    tx_hash = await verify_and_release_funds(
                        tracking_id=operation["data"]["tracking_id"],
                        verification_hash=operation["data"]["verification_hash"],
                        latitude=operation["data"]["latitude"],
                        longitude=operation["data"]["longitude"]
                    )
                else:
                    raise ValueError(f"Unknown blockchain operation type: {operation['type']}")
                
                if tx_hash:
                    return tx_hash
                
            except Exception as e:
                print(f"Blockchain operation attempt {attempt + 1} failed: {e}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
        
        return None
    
    async def _rollback_transaction(self, transaction_id: str) -> None:
        """
        Rollback a failed transaction with compensation actions.
        
        Args:
            transaction_id: Transaction ID to rollback
        """
        try:
            context = self.active_transactions[transaction_id]
            
            # Update state to rolling back
            await self._update_transaction_state(transaction_id, TransactionState.ROLLING_BACK)
            
            # Execute compensation actions in reverse order
            for compensation in reversed(context.compensation_actions):
                await self._execute_compensation_action(compensation)
            
            # Rollback committed database operations
            await self._rollback_database_operations(context.database_operations)
            
            # Note: Blockchain operations cannot be rolled back, only compensated
            await self._compensate_blockchain_operations(context.blockchain_operations)
            
            # Update state to rolled back
            await self._update_transaction_state(transaction_id, TransactionState.ROLLED_BACK)
            
            # Create audit record for rollback
            await self._create_transaction_audit_record(transaction_id, "rolled_back")
            
        except Exception as e:
            await self._update_transaction_state(transaction_id, TransactionState.FAILED)
            print(f"Transaction rollback failed: {e}")
    
    async def _handle_transaction_failure(
        self, 
        transaction_id: str, 
        error: Exception
    ) -> None:
        """
        Handle transaction failure with recovery planning.
        
        Args:
            transaction_id: Failed transaction ID
            error: Exception that caused the failure
        """
        try:
            context = self.active_transactions[transaction_id]
            
            # Create recovery plan
            recovery_plan = await self._create_recovery_plan(transaction_id, error)
            self.recovery_plans[transaction_id] = recovery_plan
            
            # Attempt automatic recovery if possible
            if not recovery_plan.requires_manual_intervention:
                recovery_success = await self._attempt_automatic_recovery(transaction_id)
                
                if recovery_success:
                    return
            
            # Log error for manual intervention
            await error_handler.handle_transaction_error(
                error, 
                {
                    "transaction_id": transaction_id,
                    "operation_type": context.operation_type,
                    "recovery_plan": asdict(recovery_plan)
                },
                RetryConfig(max_attempts=0)  # No automatic retry for transaction failures
            )
            
            # Rollback the transaction
            await self._rollback_transaction(transaction_id)
            
        except Exception as e:
            print(f"Transaction failure handling failed: {e}")
    
    async def _create_recovery_plan(
        self, 
        transaction_id: str, 
        error: Exception
    ) -> RecoveryPlan:
        """
        Create a recovery plan for a failed transaction.
        
        Args:
            transaction_id: Failed transaction ID
            error: Exception that caused the failure
            
        Returns:
            RecoveryPlan for the failed transaction
        """
        context = self.active_transactions[transaction_id]
        
        # Determine failure point
        failure_point = self._determine_failure_point(context, error)
        
        # Determine recovery actions
        recovery_actions = self._determine_recovery_actions(context, failure_point, error)
        
        # Estimate recovery time
        estimated_time = self._estimate_recovery_time(recovery_actions)
        
        # Check if manual intervention is required
        requires_manual = self._requires_manual_intervention(error, recovery_actions)
        
        # Check if compensation is required
        compensation_required = self._requires_compensation(context, failure_point)
        
        # Create rollback steps
        rollback_steps = self._create_rollback_steps(context)
        
        # Create retry strategy
        retry_strategy = self._create_retry_strategy(context, error)
        
        return RecoveryPlan(
            transaction_id=transaction_id,
            failure_point=failure_point,
            recovery_actions=recovery_actions,
            estimated_recovery_time=estimated_time,
            requires_manual_intervention=requires_manual,
            compensation_required=compensation_required,
            rollback_steps=rollback_steps,
            retry_strategy=retry_strategy,
            created_at=datetime.utcnow()
        )
    
    async def _attempt_automatic_recovery(self, transaction_id: str) -> bool:
        """
        Attempt automatic recovery for a failed transaction.
        
        Args:
            transaction_id: Transaction ID to recover
            
        Returns:
            True if recovery successful
        """
        try:
            recovery_plan = self.recovery_plans[transaction_id]
            context = self.active_transactions[transaction_id]
            
            # Update state to recovering
            await self._update_transaction_state(transaction_id, TransactionState.RECOVERING)
            
            # Execute recovery actions
            for action in recovery_plan.recovery_actions:
                if action == RecoveryAction.RETRY:
                    success = await self._retry_failed_operations(transaction_id)
                    if not success:
                        return False
                elif action == RecoveryAction.COMPENSATE:
                    await self._execute_compensation_actions(transaction_id)
                elif action == RecoveryAction.ROLLBACK:
                    await self._rollback_transaction(transaction_id)
                    return True  # Rollback is considered successful recovery
                else:
                    return False  # Manual intervention required
            
            # If all recovery actions succeeded, try to commit again
            await self._commit_transaction(transaction_id)
            return True
            
        except Exception as e:
            print(f"Automatic recovery failed: {e}")
            return False
    
    async def _retry_failed_operations(self, transaction_id: str) -> bool:
        """
        Retry failed operations in a transaction.
        
        Args:
            transaction_id: Transaction ID to retry
            
        Returns:
            True if retry successful
        """
        try:
            context = self.active_transactions[transaction_id]
            
            # Increment retry count
            context.retry_count += 1
            
            if context.retry_count > context.max_retries:
                return False
            
            # Retry failed database operations
            for db_op in context.database_operations:
                if not db_op.get("committed", False):
                    success = await self._commit_database_operation(db_op)
                    if not success:
                        return False
            
            # Retry failed blockchain operations
            for bc_op in context.blockchain_operations:
                if not bc_op.get("committed", False):
                    success = await self._commit_blockchain_operation(bc_op)
                    if not success:
                        return False
            
            return True
            
        except Exception as e:
            print(f"Operation retry failed: {e}")
            return False
    
    # Helper methods for database operations
    
    async def _execute_insert(self, db: AsyncSession, operation: Dict[str, Any]) -> None:
        """Execute database insert operation."""
        table = operation["table"]
        data = operation["data"]
        
        # Convert to SQL insert
        columns = ", ".join(data.keys())
        placeholders = ", ".join([f":{key}" for key in data.keys()])
        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
        
        await db.execute(text(sql), data)
    
    async def _execute_update(self, db: AsyncSession, operation: Dict[str, Any]) -> None:
        """Execute database update operation."""
        table = operation["table"]
        data = operation["data"]
        where_clause = operation["where"]
        
        # Convert to SQL update
        set_clause = ", ".join([f"{key} = :{key}" for key in data.keys()])
        sql = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"
        
        await db.execute(text(sql), data)
    
    async def _execute_delete(self, db: AsyncSession, operation: Dict[str, Any]) -> None:
        """Execute database delete operation."""
        table = operation["table"]
        where_clause = operation["where"]
        params = operation.get("params", {})
        
        sql = f"DELETE FROM {table} WHERE {where_clause}"
        await db.execute(text(sql), params)
    
    # Compensation handlers
    
    async def _compensate_fund_disbursement(self, operation: Dict[str, Any]) -> None:
        """Compensate a fund disbursement operation."""
        # In a real implementation, this would:
        # 1. Reverse the fund allocation
        # 2. Update budget records
        # 3. Notify relevant parties
        print(f"Compensating fund disbursement: {operation.get('transaction_hash')}")
    
    async def _compensate_escrow_creation(self, operation: Dict[str, Any]) -> None:
        """Compensate an escrow creation operation."""
        # In a real implementation, this would:
        # 1. Release escrowed funds
        # 2. Update escrow status
        # 3. Refund to source account
        print(f"Compensating escrow creation: {operation.get('transaction_hash')}")
    
    async def _compensate_fund_release(self, operation: Dict[str, Any]) -> None:
        """Compensate a fund release operation."""
        # Note: Fund releases cannot be reversed on blockchain
        # This would create a compensating transaction
        print(f"Creating compensating transaction for fund release: {operation.get('transaction_hash')}")
    
    async def _compensate_budget_update(self, operation: Dict[str, Any]) -> None:
        """Compensate a budget update operation."""
        # Reverse budget changes
        print(f"Compensating budget update: {operation.get('operation_id')}")
    
    async def _compensate_issue_status_update(self, operation: Dict[str, Any]) -> None:
        """Compensate an issue status update operation."""
        # Revert issue status
        print(f"Compensating issue status update: {operation.get('issue_id')}")
    
    # Utility methods
    
    async def _update_transaction_state(
        self, 
        transaction_id: str, 
        state: TransactionState
    ) -> None:
        """Update transaction state."""
        if transaction_id in self.active_transactions:
            self.active_transactions[transaction_id].state = state
            self.active_transactions[transaction_id].updated_at = datetime.utcnow()
    
    async def _create_transaction_audit_record(
        self, 
        transaction_id: str, 
        event: str
    ) -> None:
        """Create audit record for transaction event."""
        try:
            context = self.active_transactions[transaction_id]
            
            audit_data = {
                "transaction_id": transaction_id,
                "operation_type": context.operation_type,
                "event": event,
                "state": context.state.value,
                "retry_count": context.retry_count,
                "database_operations_count": len(context.database_operations),
                "blockchain_operations_count": len(context.blockchain_operations),
                "metadata": context.metadata
            }
            
            await create_audit_record(
                record_type=f"transaction_{event}",
                data=audit_data,
                metadata=f"Transaction {event}: {transaction_id}"
            )
            
        except Exception as e:
            print(f"Failed to create transaction audit record: {e}")
    
    async def _cleanup_transaction(
        self, 
        transaction_id: str, 
        delay_seconds: int = 3600
    ) -> None:
        """Clean up completed transaction after delay."""
        await asyncio.sleep(delay_seconds)
        
        if transaction_id in self.active_transactions:
            context = self.active_transactions[transaction_id]
            if context.state in [TransactionState.COMMITTED, TransactionState.ROLLED_BACK]:
                del self.active_transactions[transaction_id]
        
        if transaction_id in self.recovery_plans:
            del self.recovery_plans[transaction_id]
    
    def _determine_failure_point(
        self, 
        context: TransactionContext, 
        error: Exception
    ) -> str:
        """Determine where the transaction failed."""
        # Analyze the error and context to determine failure point
        if "database" in str(error).lower():
            return "database_operation"
        elif "blockchain" in str(error).lower() or "gas" in str(error).lower():
            return "blockchain_operation"
        elif "timeout" in str(error).lower():
            return "timeout"
        else:
            return "unknown"
    
    def _determine_recovery_actions(
        self, 
        context: TransactionContext, 
        failure_point: str,
        error: Exception
    ) -> List[RecoveryAction]:
        """Determine appropriate recovery actions."""
        actions = []
        
        if failure_point == "database_operation":
            if "constraint" in str(error).lower():
                actions.append(RecoveryAction.ROLLBACK)
            else:
                actions.append(RecoveryAction.RETRY)
        elif failure_point == "blockchain_operation":
            if "gas" in str(error).lower():
                actions.append(RecoveryAction.RETRY)
            else:
                actions.append(RecoveryAction.COMPENSATE)
        elif failure_point == "timeout":
            actions.append(RecoveryAction.RETRY)
        else:
            actions.append(RecoveryAction.MANUAL_INTERVENTION)
        
        return actions
    
    def _estimate_recovery_time(self, recovery_actions: List[RecoveryAction]) -> int:
        """Estimate recovery time in seconds."""
        time_estimates = {
            RecoveryAction.RETRY: 30,
            RecoveryAction.ROLLBACK: 60,
            RecoveryAction.COMPENSATE: 120,
            RecoveryAction.MANUAL_INTERVENTION: 3600,
            RecoveryAction.IGNORE: 0
        }
        
        return sum(time_estimates.get(action, 60) for action in recovery_actions)
    
    def _requires_manual_intervention(
        self, 
        error: Exception, 
        recovery_actions: List[RecoveryAction]
    ) -> bool:
        """Check if manual intervention is required."""
        return RecoveryAction.MANUAL_INTERVENTION in recovery_actions
    
    def _requires_compensation(
        self, 
        context: TransactionContext, 
        failure_point: str
    ) -> bool:
        """Check if compensation is required."""
        # Compensation is required if any blockchain operations were committed
        return any(
            op.get("committed", False) 
            for op in context.blockchain_operations
        )
    
    def _create_rollback_steps(
        self, 
        context: TransactionContext
    ) -> List[Dict[str, Any]]:
        """Create rollback steps for the transaction."""
        steps = []
        
        # Add database rollback steps
        for db_op in reversed(context.database_operations):
            if db_op.get("committed", False):
                steps.append({
                    "type": "database_rollback",
                    "operation": db_op,
                    "action": "reverse_operation"
                })
        
        # Add blockchain compensation steps
        for bc_op in context.blockchain_operations:
            if bc_op.get("committed", False):
                steps.append({
                    "type": "blockchain_compensation",
                    "operation": bc_op,
                    "action": "create_compensating_transaction"
                })
        
        return steps
    
    def _create_retry_strategy(
        self, 
        context: TransactionContext, 
        error: Exception
    ) -> Dict[str, Any]:
        """Create retry strategy for the transaction."""
        return {
            "max_retries": context.max_retries,
            "current_retry": context.retry_count,
            "backoff_strategy": "exponential",
            "base_delay": 2.0,
            "max_delay": 60.0,
            "retry_conditions": [
                "network_error",
                "timeout_error",
                "temporary_failure"
            ]
        }
    
    async def _check_gas_availability(self, operation: Dict[str, Any]) -> bool:
        """Check if sufficient gas is available for blockchain operation."""
        # In a real implementation, this would check:
        # 1. Current gas prices
        # 2. Account balance
        # 3. Estimated gas usage
        return True
    
    async def _rollback_database_operations(
        self, 
        operations: List[Dict[str, Any]]
    ) -> None:
        """Rollback committed database operations."""
        for operation in reversed(operations):
            if operation.get("committed", False):
                await self._rollback_single_database_operation(operation)
    
    async def _rollback_single_database_operation(
        self, 
        operation: Dict[str, Any]
    ) -> None:
        """Rollback a single database operation."""
        try:
            async with get_db() as db:
                if operation["type"] == "insert":
                    # Delete the inserted record
                    table = operation["table"]
                    primary_key = operation.get("primary_key", "id")
                    record_id = operation["data"].get(primary_key)
                    if record_id:
                        await db.execute(
                            text(f"DELETE FROM {table} WHERE {primary_key} = :id"),
                            {"id": record_id}
                        )
                elif operation["type"] == "update":
                    # Restore original values
                    if "original_data" in operation:
                        table = operation["table"]
                        where_clause = operation["where"]
                        original_data = operation["original_data"]
                        
                        set_clause = ", ".join([f"{key} = :{key}" for key in original_data.keys()])
                        sql = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"
                        await db.execute(text(sql), original_data)
                elif operation["type"] == "delete":
                    # Restore deleted record
                    if "deleted_data" in operation:
                        table = operation["table"]
                        data = operation["deleted_data"]
                        
                        columns = ", ".join(data.keys())
                        placeholders = ", ".join([f":{key}" for key in data.keys()])
                        sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
                        await db.execute(text(sql), data)
                
                await db.commit()
                
        except Exception as e:
            print(f"Database operation rollback failed: {e}")
    
    async def _compensate_blockchain_operations(
        self, 
        operations: List[Dict[str, Any]]
    ) -> None:
        """Compensate committed blockchain operations."""
        for operation in operations:
            if operation.get("committed", False):
                operation_type = operation.get("type")
                if operation_type in self.compensation_handlers:
                    await self.compensation_handlers[operation_type](operation)
    
    async def _execute_compensation_action(
        self, 
        compensation: Dict[str, Any]
    ) -> None:
        """Execute a compensation action."""
        try:
            action_type = compensation.get("type")
            if action_type in self.compensation_handlers:
                await self.compensation_handlers[action_type](compensation)
            
        except Exception as e:
            print(f"Compensation action failed: {e}")
    
    async def _execute_compensation_actions(self, transaction_id: str) -> None:
        """Execute all compensation actions for a transaction."""
        context = self.active_transactions[transaction_id]
        
        for compensation in context.compensation_actions:
            await self._execute_compensation_action(compensation)


class TransactionManager:
    """
    Transaction manager for adding operations to a distributed transaction.
    """
    
    def __init__(self, transaction_id: str, consistency_service: TransactionConsistencyService):
        self.transaction_id = transaction_id
        self.consistency_service = consistency_service
    
    async def add_database_operation(
        self, 
        operation_type: str,
        table: str,
        data: Dict[str, Any],
        where_clause: str = None,
        compensation_data: Dict[str, Any] = None
    ) -> None:
        """
        Add a database operation to the transaction.
        
        Args:
            operation_type: Type of operation (insert, update, delete)
            table: Database table name
            data: Operation data
            where_clause: WHERE clause for update/delete operations
            compensation_data: Data needed for compensation
        """
        operation = {
            "type": operation_type,
            "table": table,
            "data": data,
            "where": where_clause,
            "compensation_data": compensation_data,
            "operation_id": str(uuid.uuid4()),
            "created_at": datetime.utcnow()
        }
        
        context = self.consistency_service.active_transactions[self.transaction_id]
        context.database_operations.append(operation)
    
    async def add_blockchain_operation(
        self, 
        operation_type: str,
        data: Dict[str, Any],
        compensation_type: str = None
    ) -> None:
        """
        Add a blockchain operation to the transaction.
        
        Args:
            operation_type: Type of blockchain operation
            data: Operation data
            compensation_type: Type of compensation if needed
        """
        operation = {
            "type": operation_type,
            "data": data,
            "compensation_type": compensation_type,
            "operation_id": str(uuid.uuid4()),
            "created_at": datetime.utcnow()
        }
        
        context = self.consistency_service.active_transactions[self.transaction_id]
        context.blockchain_operations.append(operation)
    
    async def add_compensation_action(
        self, 
        action_type: str,
        action_data: Dict[str, Any]
    ) -> None:
        """
        Add a compensation action to the transaction.
        
        Args:
            action_type: Type of compensation action
            action_data: Action data
        """
        compensation = {
            "type": action_type,
            "data": action_data,
            "action_id": str(uuid.uuid4()),
            "created_at": datetime.utcnow()
        }
        
        context = self.consistency_service.active_transactions[self.transaction_id]
        context.compensation_actions.append(compensation)


# Global service instance
transaction_consistency_service = TransactionConsistencyService()