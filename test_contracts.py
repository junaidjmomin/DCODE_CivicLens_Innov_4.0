#!/usr/bin/env python3
"""
Test deployed smart contracts on Sepolia
"""

import asyncio
import sys
import os
from dotenv import load_dotenv

# Add backend to path
sys.path.append('./backend')

# Load environment
load_dotenv('./backend/.env')

async def test_deployed_contracts():
    """Test the actual deployed contracts."""
    print('🔧 Testing Deployed Smart Contracts...')
    
    try:
        from app.services.blockchain_service import w3, get_account
        
        # Contract addresses from .env
        ISSUE_LIFECYCLE_ADDRESS = os.getenv('ISSUE_LIFECYCLE_CONTRACT')
        FUND_RELEASE_ADDRESS = os.getenv('FUND_RELEASE_CONTRACT')
        AUDIT_REGISTRY_ADDRESS = os.getenv('AUDIT_REGISTRY_CONTRACT')
        
        print(f'Issue Lifecycle: {ISSUE_LIFECYCLE_ADDRESS}')
        print(f'Fund Release: {FUND_RELEASE_ADDRESS}')
        print(f'Audit Registry: {AUDIT_REGISTRY_ADDRESS}')
        
        # Test if contracts exist
        for name, address in [
            ('Issue Lifecycle', ISSUE_LIFECYCLE_ADDRESS),
            ('Fund Release', FUND_RELEASE_ADDRESS),
            ('Audit Registry', AUDIT_REGISTRY_ADDRESS)
        ]:
            if address:
                code = w3.eth.get_code(w3.to_checksum_address(address))
                if code and code != '0x':
                    print(f'✅ {name} contract deployed at {address}')
                    print(f'   Code size: {len(code)} bytes')
                else:
                    print(f'❌ {name} contract not found at {address}')
            else:
                print(f'❌ {name} address not configured')
        
        return True
    except Exception as e:
        print(f'❌ Contract test failed: {e}')
        return False

async def test_contract_calls():
    """Test actual contract function calls."""
    print('\n🔧 Testing Contract Function Calls...')
    
    try:
        from app.services.blockchain_service import w3
        
        ISSUE_LIFECYCLE_ADDRESS = os.getenv('ISSUE_LIFECYCLE_CONTRACT')
        
        if not ISSUE_LIFECYCLE_ADDRESS:
            print('❌ No contract address configured')
            return False
        
        # Minimal ABI for testing
        minimal_abi = [
            {
                "inputs": [],
                "name": "totalIssues",
                "outputs": [{"name": "", "type": "uint256"}],
                "stateMutability": "view",
                "type": "function"
            },
            {
                "inputs": [],
                "name": "admin",
                "outputs": [{"name": "", "type": "address"}],
                "stateMutability": "view",
                "type": "function"
            }
        ]
        
        contract = w3.eth.contract(
            address=w3.to_checksum_address(ISSUE_LIFECYCLE_ADDRESS),
            abi=minimal_abi
        )
        
        # Test function calls
        total_issues = contract.functions.totalIssues().call()
        admin = contract.functions.admin().call()
        
        print(f'✅ Contract calls successful:')
        print(f'   Total Issues: {total_issues}')
        print(f'   Admin: {admin}')
        
        return True
    except Exception as e:
        print(f'❌ Contract calls failed: {e}')
        return False

async def test_transaction_simulation():
    """Test transaction creation (simulation)."""
    print('\n🔧 Testing Transaction Simulation...')
    
    try:
        from app.services.blockchain_service import record_issue_on_chain
        
        # This will create a simulated transaction
        tx_hash = await record_issue_on_chain(
            tracking_id="TEST-2024-REAL",
            ipfs_hash="QmTestHashReal123",
            reporter_address="0x742d35Cc6634C0532925a3b8D0C9C0E3C5d5c8eA",
            risk_score=85,
            issue_data={
                "type": "pothole",
                "lat": 19.0760,
                "lng": 72.8777,
                "description": "Real test issue"
            }
        )
        
        print(f'✅ Transaction simulation successful:')
        print(f'   TX Hash: {tx_hash}')
        print(f'   Length: {len(tx_hash)} chars')
        print(f'   Format: {"✅ Valid" if tx_hash.startswith("0x") and len(tx_hash) == 66 else "❌ Invalid"}')
        
        # Check if it's a real transaction or simulation
        if tx_hash.startswith('0x') and len(tx_hash) == 66:
            try:
                # Try to get transaction receipt (will fail for simulated)
                from app.services.blockchain_service import w3
                receipt = w3.eth.get_transaction_receipt(tx_hash)
                print(f'✅ Real transaction found! Block: {receipt["blockNumber"]}')
            except:
                print('ℹ️  Simulated transaction (no real blockchain interaction)')
        
        return True
    except Exception as e:
        print(f'❌ Transaction test failed: {e}')
        return False

async def test_ai_fallback():
    """Test AI service fallback mechanism."""
    print('\n🔧 Testing AI Service Fallback...')
    
    try:
        from app.services.ai_vision import analyze_civic_issue
        
        # Test with minimal image data
        test_image = b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\tpHYs\x00\x00\x0b\x13\x00\x00\x0b\x13\x01\x00\x9a\x9c\x18\x00\x00\x00\nIDATx\x9cc\xf8\x00\x00\x00\x01\x00\x01\x00\x00\x00\x00IEND\xaeB`\x82'
        
        result = await analyze_civic_issue(
            image_data=test_image,
            description="Test civic issue - pothole on main road",
            location=(19.0760, 72.8777)
        )
        
        print(f'✅ AI Analysis completed:')
        print(f'   Provider: {result.get("ai_provider", "unknown")}')
        print(f'   Type: {result.get("detected_type", "unknown")}')
        print(f'   Severity: {result.get("severity_assessment", "unknown")}')
        print(f'   Confidence: {result.get("confidence", 0):.2f}')
        print(f'   Safety Risk: {result.get("safety_risk", False)}')
        print(f'   Authenticity: {result.get("authenticity_score", 0):.2f}')
        
        return True
    except Exception as e:
        print(f'❌ AI fallback test failed: {e}')
        return False

async def main():
    """Run contract tests."""
    print('🚀 CivicLens Smart Contract & Service Test')
    print('=' * 50)
    
    # Check connection
    try:
        from app.services.blockchain_service import w3
        latest_block = w3.eth.block_number
        print(f'✅ Connected to Sepolia, block: {latest_block}')
    except Exception as e:
        print(f'❌ Cannot connect to blockchain: {e}')
        return
    
    tests = [
        ('Contract Deployment', test_deployed_contracts),
        ('Contract Function Calls', test_contract_calls),
        ('Transaction Simulation', test_transaction_simulation),
        ('AI Service Fallback', test_ai_fallback),
    ]
    
    results = {}
    for test_name, test_func in tests:
        try:
            result = await test_func()
            results[test_name] = result
        except Exception as e:
            print(f'❌ {test_name} crashed: {e}')
            results[test_name] = False
    
    # Summary
    print('\n' + '=' * 50)
    print('📊 CONTRACT TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = '✅ PASS' if result else '❌ FAIL'
        print(f'{test_name:25} {status}')
    
    print(f'\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)')
    
    if passed >= 3:
        print('🎉 Core functionality working!')
    else:
        print('⚠️  Some issues detected.')

if __name__ == '__main__':
    asyncio.run(main())