#!/usr/bin/env python3
"""
Detailed AI Testing with Real API Calls
"""

import asyncio
import sys
import os
import base64
from dotenv import load_dotenv

# Add backend to path
sys.path.append('./backend')

# Load environment
load_dotenv('./backend/.env')

async def test_groq_api():
    """Test Groq API with a real image."""
    print('🔧 Testing Groq API...')
    try:
        from app.services.ai_vision import analyze_with_groq
        
        # Create a simple test image (red square)
        test_image_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mNk+M9QjzGYrxGkGYYBAAWnAQGVxvBfAAAAAElFTkSuQmCC"
        
        result = await analyze_with_groq(test_image_b64, "Test pothole image")
        
        if result:
            print('✅ Groq API working:')
            print(f'   Detected: {result.get("detected_type", "unknown")}')
            print(f'   Confidence: {result.get("confidence", 0):.2f}')
            print(f'   Severity: {result.get("severity_assessment", "unknown")}')
            return True
        else:
            print('❌ Groq API failed or no API key')
            return False
    except Exception as e:
        print(f'❌ Groq test failed: {e}')
        return False

async def test_openai_api():
    """Test OpenAI API with a real image."""
    print('\n🔧 Testing OpenAI API...')
    try:
        from app.services.ai_vision import analyze_with_openai
        
        # Create a simple test image
        test_image_b64 = "iVBORw0KGgoAAAANSUhEUgAAAAoAAAAKCAYAAACNMs+9AAAAFUlEQVR42mNk+M9QjzGYrxGkGYYBAAWnAQGVxvBfAAAAAElFTkSuQmCC"
        
        result = await analyze_with_openai(test_image_b64, "Test pothole image")
        
        if result:
            print('✅ OpenAI API working:')
            print(f'   Detected: {result.get("detected_type", "unknown")}')
            print(f'   Confidence: {result.get("confidence", 0):.2f}')
            print(f'   Severity: {result.get("severity_assessment", "unknown")}')
            return True
        else:
            print('❌ OpenAI API failed or no API key')
            return False
    except Exception as e:
        print(f'❌ OpenAI test failed: {e}')
        return False

async def test_blockchain_real():
    """Test real blockchain connectivity."""
    print('\n🔧 Testing Real Blockchain Connectivity...')
    try:
        from app.services.blockchain_service import w3, get_account
        
        # Test Web3 connection
        try:
            latest_block = w3.eth.block_number
            print(f'✅ Connected to Sepolia, latest block: {latest_block}')
        except Exception as e:
            print(f'❌ Web3 connection failed: {e}')
            return False
        
        # Test account
        account = get_account()
        if account:
            balance = w3.eth.get_balance(account.address)
            balance_eth = w3.from_wei(balance, 'ether')
            print(f'✅ Account loaded: {account.address}')
            print(f'   Balance: {balance_eth:.6f} ETH')
            
            if balance_eth < 0.001:
                print('⚠️  Low balance - may not be able to send transactions')
        else:
            print('❌ No account configured')
            return False
        
        return True
    except Exception as e:
        print(f'❌ Blockchain connectivity test failed: {e}')
        return False

async def test_contract_interaction():
    """Test smart contract interaction."""
    print('\n🔧 Testing Smart Contract Interaction...')
    try:
        from app.services.blockchain_service import w3, ISSUE_LIFECYCLE_ADDRESS, ISSUE_LIFECYCLE_ABI
        
        # Create contract instance
        contract = w3.eth.contract(
            address=w3.to_checksum_address(ISSUE_LIFECYCLE_ADDRESS),
            abi=ISSUE_LIFECYCLE_ABI
        )
        
        # Test read-only function
        total_issues = contract.functions.totalIssues().call()
        admin = contract.functions.admin().call()
        
        print(f'✅ Contract interaction successful:')
        print(f'   Contract address: {ISSUE_LIFECYCLE_ADDRESS}')
        print(f'   Total issues: {total_issues}')
        print(f'   Admin: {admin}')
        
        return True
    except Exception as e:
        print(f'❌ Contract interaction failed: {e}')
        return False

async def main():
    """Run detailed tests."""
    print('🚀 CivicLens Detailed AI & Blockchain Test')
    print('=' * 50)
    
    # Check API keys
    groq_key = os.getenv('GROQ_API_KEY', '')
    openai_key = os.getenv('OPENAI_API_KEY', '')
    private_key = os.getenv('PRIVATE_KEY', '')
    
    print(f'GROQ_API_KEY: {"✅" if groq_key else "❌"} ({len(groq_key)} chars)')
    print(f'OPENAI_API_KEY: {"✅" if openai_key else "❌"} ({len(openai_key)} chars)')
    print(f'PRIVATE_KEY: {"✅" if private_key else "❌"} ({len(private_key)} chars)')
    
    tests = []
    
    # Only test APIs if keys are available
    if groq_key:
        tests.append(('Groq API', test_groq_api))
    if openai_key:
        tests.append(('OpenAI API', test_openai_api))
    if private_key:
        tests.append(('Blockchain Connectivity', test_blockchain_real))
        tests.append(('Contract Interaction', test_contract_interaction))
    
    if not tests:
        print('❌ No API keys configured - cannot run detailed tests')
        return
    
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
    print('📊 DETAILED TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = '✅ PASS' if result else '❌ FAIL'
        print(f'{test_name:25} {status}')
    
    print(f'\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)')

if __name__ == '__main__':
    asyncio.run(main())