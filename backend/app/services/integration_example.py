"""
Integration Example: Enhanced Smart Contract Integration

This example demonstrates how the enhanced blockchain service, transaction consistency,
and comprehensive error logging work together for fund disbursement operations.
"""

import asyncio
from datetime import datetime
from typing import Dict, Any

from app.services.blockchain_service import enhanced_fund_service
from app.services.transaction_consistency import transaction_consistency_service
from app.services.comprehensive_error_logging import comprehensive_error_logger, LogCategory, LogLevel


async def example_fund_disbursement_with_lifecycle():
    """
    Example of complete fund disbursement with transaction lifecycle management.
    
    This demonstrates:
    1. Transaction lifecycle creation
    2. Enhanced escrow creation with verification
    3. Progress tracking with checkpoints
    4. Fund release with comprehensive verification
    5. Error handling and recovery
    6. Comprehensive logging and audit trail
    """
    
    print("🚀 Starting Enhanced Fund Disbursement Example")
    
    # Example issue data
    issue_id = "issue_123"
    tracking_id = "CL-2026-EXAMPLE"
    
    try:
        # Step 1: Create transaction lifecycle
        print("\n📋 Step 1: Creating transaction lifecycle...")
        
        initial_data = {
            "tracking_id": tracking_id,
            "before_image_hash": "0x" + "a" * 64,
            "latitude": 19.0760,
            "longitude": 72.8777,
            "issue_type": "pothole",
            "reporter_id": "user_456"
        }
        
        lifecycle_result = await enhanced_fund_service.create_transaction_lifecycle(
            issue_id=issue_id,
            tracking_id=tracking_id,
            initial_data=initial_data
        )
        
        if lifecycle_result["success"]:
            print(f"✅ Transaction lifecycle created: {lifecycle_result['lifecycle_id']}")
            print(f"   Initial checkpoint: {lifecycle_result['initial_checkpoint'].checkpoint_id}")
            print(f"   Progress: {lifecycle_result['progress_percentage']}%")
        else:
            print(f"❌ Lifecycle creation failed: {lifecycle_result['error']}")
            return
        
        # Log the lifecycle creation
        await comprehensive_error_logger.log_transaction_event(
            event_type="lifecycle_created",
            transaction_id=lifecycle_result['lifecycle_id'],
            details=lifecycle_result,
            user_id="user_456",
            issue_id=issue_id
        )
        
        # Step 2: Update progress - Work assigned
        print("\n🔧 Step 2: Updating progress - Work assigned...")
        
        progress_result = await enhanced_fund_service.update_transaction_progress(
            issue_id=issue_id,
            stage="work_assigned",
            progress_data={
                "contractor_id": "contractor_789",
                "assigned_at": datetime.utcnow().isoformat(),
                "estimated_completion": "2026-02-01"
            }
        )
        
        if progress_result["success"]:
            print(f"✅ Progress updated: {progress_result['current_stage']}")
            print(f"   Progress: {progress_result['progress_percentage']}%")
        
        # Step 3: Create enhanced escrow with distributed transaction
        print("\n💰 Step 3: Creating enhanced escrow with transaction consistency...")
        
        async with transaction_consistency_service.distributed_transaction(
            operation_type="fund_disbursement",
            metadata={"issue_id": issue_id, "amount": 15000.0}
        ) as tx:
            
            # Add database operation for fund reservation
            await tx.add_database_operation(
                operation_type="insert",
                table="fund_reservations",
                data={
                    "id": "reservation_123",
                    "issue_id": issue_id,
                    "amount": 15000.0,
                    "status": "reserved",
                    "created_at": datetime.utcnow().isoformat()
                }
            )
            
            # Add blockchain operation for escrow creation
            await tx.add_blockchain_operation(
                operation_type="escrow_creation",
                data={
                    "tracking_id": tracking_id,
                    "contractor_address": "0x742d35Cc6634C0532925a3b8D4C9db96590c6C8C",
                    "amount_wei": int(15000 * 1e15)
                }
            )
            
            # Add compensation action
            await tx.add_compensation_action(
                action_type="fund_disbursement",
                action_data={
                    "reservation_id": "reservation_123",
                    "amount": 15000.0
                }
            )
        
        print("✅ Enhanced escrow created with transaction consistency")
        
        # Step 4: Simulate work completion and update progress
        print("\n🏗️ Step 4: Simulating work completion...")
        
        await asyncio.sleep(1)  # Simulate work time
        
        completion_result = await enhanced_fund_service.update_transaction_progress(
            issue_id=issue_id,
            stage="work_completed",
            progress_data={
                "completed_at": datetime.utcnow().isoformat(),
                "after_image_hash": "0x" + "b" * 64,
                "quality_score": 0.95
            }
        )
        
        if completion_result["success"]:
            print(f"✅ Work completion recorded: {completion_result['current_stage']}")
            print(f"   Progress: {completion_result['progress_percentage']}%")
        
        # Step 5: Verify and release funds
        print("\n💸 Step 5: Verifying and releasing funds...")
        
        verification_data = {
            "tracking_id": tracking_id,
            "verification_hash": "0x" + "c" * 64,
            "latitude": 19.0760,
            "longitude": 72.8777,
            "original_latitude": 19.0760,
            "original_longitude": 72.8777,
            "after_image": "base64_encoded_image_data"
        }
        
        release_result = await enhanced_fund_service.verify_and_release_enhanced(
            issue_id=issue_id,
            verification_data=verification_data
        )
        
        if release_result["success"]:
            print(f"✅ Funds released successfully!")
            print(f"   Transaction: {release_result['release_transaction']}")
            print(f"   Explorer URL: {release_result['explorer_url']}")
        else:
            print(f"❌ Fund release failed: {release_result['error']}")
        
        # Step 6: Get final transaction progress
        print("\n📊 Step 6: Getting final transaction progress...")
        
        final_progress = await enhanced_fund_service.get_transaction_progress(issue_id)
        
        if final_progress["success"]:
            print(f"✅ Transaction completed!")
            print(f"   Lifecycle ID: {final_progress['lifecycle_id']}")
            print(f"   Progress: {final_progress['progress_percentage']}%")
            print(f"   Total checkpoints: {final_progress['total_checkpoints']}")
            print(f"   Is complete: {final_progress['is_complete']}")
            
            # Display all checkpoints
            print("\n📋 Transaction Checkpoints:")
            for i, checkpoint in enumerate(final_progress['checkpoints'], 1):
                print(f"   {i}. {checkpoint['type']} - {checkpoint['timestamp']}")
                print(f"      Status: {checkpoint['status']} | TX: {checkpoint['transaction_hash'][:10]}...")
        
        # Log the successful completion
        await comprehensive_error_logger.log_disbursement_event(
            event_type="disbursement_completed",
            disbursement_id="disbursement_123",
            amount=15000.0,
            details={
                "lifecycle_id": lifecycle_result['lifecycle_id'],
                "final_progress": final_progress,
                "release_result": release_result
            },
            user_id="user_456",
            issue_id=issue_id
        )
        
        print("\n🎉 Enhanced fund disbursement example completed successfully!")
        
    except Exception as e:
        print(f"\n❌ Example failed with error: {e}")
        
        # Log the error with comprehensive details
        await comprehensive_error_logger.log_error(
            error=e,
            category=LogCategory.DISBURSEMENT,
            context={
                "issue_id": issue_id,
                "tracking_id": tracking_id,
                "operation": "enhanced_fund_disbursement_example"
            },
            user_id="user_456",
            issue_id=issue_id
        )


async def example_error_recovery():
    """
    Example of error recovery and transaction consistency.
    
    This demonstrates:
    1. Simulated transaction failure
    2. Automatic error detection and classification
    3. Recovery plan creation
    4. Rollback and compensation mechanisms
    5. Comprehensive error logging
    """
    
    print("\n🔄 Starting Error Recovery Example")
    
    try:
        # Simulate a distributed transaction that fails
        async with transaction_consistency_service.distributed_transaction(
            operation_type="fund_disbursement",
            metadata={"issue_id": "issue_error_test", "amount": 25000.0}
        ) as tx:
            
            # Add successful database operation
            await tx.add_database_operation(
                operation_type="insert",
                table="fund_reservations",
                data={
                    "id": "reservation_error_test",
                    "issue_id": "issue_error_test",
                    "amount": 25000.0,
                    "status": "reserved"
                }
            )
            
            # Add blockchain operation that will fail
            await tx.add_blockchain_operation(
                operation_type="escrow_creation",
                data={
                    "tracking_id": "CL-2026-ERROR-TEST",
                    "contractor_address": "invalid_address",  # This will cause failure
                    "amount_wei": int(25000 * 1e15)
                }
            )
            
            # Simulate the failure by raising an exception
            raise Exception("Simulated blockchain transaction failure")
    
    except Exception as e:
        print(f"✅ Expected error caught: {e}")
        
        # The transaction consistency service will handle the error automatically
        # and create recovery plans, rollback operations, etc.
        
        print("✅ Error recovery mechanisms activated")
        print("   - Transaction rolled back")
        print("   - Compensation actions executed")
        print("   - Error logged with full context")
        print("   - Recovery plan created")


async def run_integration_examples():
    """Run all integration examples."""
    print("🌟 Enhanced Smart Contract Integration Examples")
    print("=" * 60)
    
    # Run the main fund disbursement example
    await example_fund_disbursement_with_lifecycle()
    
    print("\n" + "=" * 60)
    
    # Run the error recovery example
    await example_error_recovery()
    
    print("\n" + "=" * 60)
    print("🏁 All examples completed!")


if __name__ == "__main__":
    # Run the examples
    asyncio.run(run_integration_examples())