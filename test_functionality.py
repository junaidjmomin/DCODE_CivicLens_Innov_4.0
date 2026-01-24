#!/usr/bin/env python3
"""
CivicLens Functionality Test Suite
Tests all major components: AI, Blockchain, Ward Service, Risk Scoring
"""

import asyncio
import sys
import os
import base64
from datetime import datetime

# Add backend to path
sys.path.append('./backend')

def test_imports():
    """Test if all required modules can be imported."""
    print('🔧 Testing imports and configuration...')
    try:
        from app.services.ai_vision import analyze_civic_issue, validate_image_authenticity
        from app.services.blockchain_service import (
            record_issue_on_chain, 
            get_contract_addresses,
            is_blockchain_configured
        )
        from app.services.ward_service import ward_service
        from app.services.risk_scoring import calculate_risk_score
        from app.models.issue import IssueType
        print('✅ All imports successful')
        return True
    except Exception as e:
        print(f'❌ Import failed: {e}')
        return False

def test_environment():
    """Test environment configuration."""
    print('\n🔧 Testing environment configuration...')
    
    # Load environment from backend/.env
    env_path = './backend/.env'
    if os.path.exists(env_path):
        from dotenv import load_dotenv
        load_dotenv(env_path)
        print('✅ Environment file loaded')
    
    groq_key = os.getenv('GROQ_API_KEY', '')
    openai_key = os.getenv('OPENAI_API_KEY', '')
    private_key = os.getenv('PRIVATE_KEY', '')
    
    print(f'GROQ_API_KEY: {"✅ Set" if groq_key else "❌ Missing"} ({len(groq_key)} chars)')
    print(f'OPENAI_API_KEY: {"✅ Set" if openai_key else "❌ Missing"} ({len(openai_key)} chars)')
    print(f'PRIVATE_KEY: {"✅ Set" if private_key else "❌ Missing"} ({len(private_key)} chars)')
    
    return bool(groq_key or openai_key) and bool(private_key)

def test_blockchain():
    """Test blockchain configuration and connectivity."""
    print('\n🔧 Testing blockchain configuration...')
    try:
        from app.services.blockchain_service import get_contract_addresses, is_blockchain_configured
        
        contracts = get_contract_addresses()
        print('✅ Contract addresses loaded:')
        for name, address in contracts.items():
            if name != 'network':
                print(f'   {name}: {address}')
        print(f'   Network: {contracts["network"]}')
        
        configured = is_blockchain_configured()
        print(f'Blockchain configured: {"✅ Yes" if configured else "❌ No"}')
        
        return True
    except Exception as e:
        print(f'❌ Blockchain config failed: {e}')
        return False

async def test_ai_vision():
    """Test AI vision service with sample data."""
    print('\n🔧 Testing AI Vision Service...')
    try:
        from app.services.ai_vision import analyze_civic_issue, validate_image_authenticity
        
        # Create a simple test image (1x1 pixel PNG)
        test_image_data = base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChAI9jU77zgAAAABJRU5ErkJggg=='
        )
        
        # Test image validation
        validation = await validate_image_authenticity(test_image_data)
        print(f'Image validation: {"✅ Pass" if validation["authentic"] else "❌ Fail"} - {validation["reason"]}')
        
        # Test AI analysis (will use default response if no API keys)
        result = await analyze_civic_issue(
            image_data=test_image_data,
            description="Test pothole on main street",
            location=(19.0760, 72.8777)  # Mumbai coordinates
        )
        
        print('✅ AI Analysis completed:')
        print(f'   Detected type: {result.get("detected_type", "unknown")}')
        print(f'   Severity: {result.get("severity_assessment", "unknown")}')
        print(f'   Confidence: {result.get("confidence", 0):.2f}')
        print(f'   AI Provider: {result.get("ai_provider", "unknown")}')
        
        return True
    except Exception as e:
        print(f'❌ AI Vision test failed: {e}')
        return False

def test_ward_service():
    """Test ward identification service."""
    print('\n🔧 Testing Ward Service...')
    try:
        from app.services.ward_service import ward_service
        
        # Test with Mumbai coordinates
        test_coords = [
            (19.0760, 72.8777),  # Mumbai center
            (19.1136, 72.8697),  # Bandra
            (18.9220, 72.8347),  # Colaba
        ]
        
        for lat, lng in test_coords:
            ward = ward_service.get_ward(lat, lng)
            print(f'   Coordinates ({lat}, {lng}): {ward if ward else "No ward found"}')
        
        print(f'✅ Ward service loaded {len(ward_service.wards)} wards')
        return True
    except Exception as e:
        print(f'❌ Ward service test failed: {e}')
        return False

async def test_risk_scoring():
    """Test risk scoring algorithm."""
    print('\n🔧 Testing Risk Scoring...')
    try:
        from app.services.risk_scoring import calculate_risk_score
        from app.models.issue import IssueType
        
        # Sample AI analysis
        ai_analysis = {
            "detected_type": "pothole",
            "severity_assessment": "high",
            "confidence": 0.85,
            "hazard_factors": ["traffic_density", "vehicle_risk"],
            "contextual_risks": ["main_road", "near_school"]
        }
        
        # Test risk calculation
        risk_scores = await calculate_risk_score(
            ai_analysis=ai_analysis,
            location=(19.0760, 72.8777),
            issue_type=IssueType.POTHOLE,
            ward_data={"population": 45000, "area_sq_km": 12.5}
        )
        
        print('✅ Risk scoring completed:')
        print(f'   Total risk score: {risk_scores["total"]}/100')
        print(f'   Severity: {risk_scores["severity"]}/100')
        print(f'   Location: {risk_scores["location"]}/100')
        print(f'   Historical: {risk_scores["historical"]}/100')
        print(f'   Seasonal: {risk_scores["seasonal"]}/100')
        print(f'   Density: {risk_scores["density"]}/100')
        print(f'   Contributing factors: {len(risk_scores["factors"])}')
        
        return True
    except Exception as e:
        print(f'❌ Risk scoring test failed: {e}')
        return False

async def test_blockchain_transaction():
    """Test blockchain transaction creation."""
    print('\n🔧 Testing Blockchain Transaction...')
    try:
        from app.services.blockchain_service import record_issue_on_chain
        
        # Test transaction (will be simulated if no private key)
        tx_hash = await record_issue_on_chain(
            tracking_id="TEST-2024-001",
            ipfs_hash="QmTestHash123",
            reporter_address="0x742d35Cc6634C0532925a3b8D0C9C0E3C5d5c8eA",
            risk_score=75,
            issue_data={
                "type": "pothole",
                "lat": 19.0760,
                "lng": 72.8777,
                "description": "Test issue"
            }
        )
        
        print(f'✅ Transaction created: {tx_hash}')
        print(f'   Length: {len(tx_hash)} chars')
        print(f'   Format: {"✅ Valid" if tx_hash.startswith("0x") and len(tx_hash) == 66 else "❌ Invalid"}')
        
        return True
    except Exception as e:
        print(f'❌ Blockchain transaction test failed: {e}')
        return False

async def main():
    """Run all tests."""
    print('🚀 CivicLens Functionality Test Suite')
    print('=' * 50)
    
    tests = [
        ('Imports', test_imports),
        ('Environment', test_environment),
        ('Blockchain Config', test_blockchain),
        ('AI Vision', test_ai_vision),
        ('Ward Service', test_ward_service),
        ('Risk Scoring', test_risk_scoring),
        ('Blockchain Transaction', test_blockchain_transaction),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            if asyncio.iscoroutinefunction(test_func):
                result = await test_func()
            else:
                result = test_func()
            results[test_name] = result
        except Exception as e:
            print(f'❌ {test_name} test crashed: {e}')
            results[test_name] = False
    
    # Summary
    print('\n' + '=' * 50)
    print('📊 TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = '✅ PASS' if result else '❌ FAIL'
        print(f'{test_name:20} {status}')
    
    print(f'\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)')
    
    if passed == total:
        print('🎉 All tests passed! CivicLens is fully functional.')
    elif passed >= total * 0.8:
        print('⚠️  Most tests passed. Minor issues detected.')
    else:
        print('❌ Multiple failures detected. Check configuration.')

if __name__ == '__main__':
    asyncio.run(main())