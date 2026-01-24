#!/usr/bin/env python3
"""
Test CivicLens API Endpoints
"""

import asyncio
import aiohttp
import json
import sys
import time
from datetime import datetime

API_BASE = "http://localhost:8000"

async def test_health_endpoint():
    """Test basic health endpoints."""
    print('🔧 Testing Health Endpoints...')
    
    try:
        async with aiohttp.ClientSession() as session:
            # Test root endpoint
            async with session.get(f"{API_BASE}/") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ Root endpoint: {data.get("message", "OK")}')
                else:
                    print(f'❌ Root endpoint failed: {response.status}')
                    return False
            
            # Test health endpoint
            async with session.get(f"{API_BASE}/health") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ Health endpoint: {data.get("status", "unknown")}')
                    print(f'   Database: {data.get("database", "unknown")}')
                    print(f'   Blockchain: {data.get("blockchain", "unknown")}')
                    print(f'   AI Service: {data.get("ai_service", "unknown")}')
                else:
                    print(f'❌ Health endpoint failed: {response.status}')
                    return False
        
        return True
    except Exception as e:
        print(f'❌ Health test failed: {e}')
        return False

async def test_auth_endpoints():
    """Test authentication endpoints."""
    print('\n🔧 Testing Authentication Endpoints...')
    
    try:
        async with aiohttp.ClientSession() as session:
            # Test user registration
            user_data = {
                "email": f"test_{int(time.time())}@example.com",
                "password": "testpass123",
                "name": "Test User",
                "role": "citizen"
            }
            
            async with session.post(
                f"{API_BASE}/api/v1/auth/register",
                json=user_data,
                headers={"Content-Type": "application/json"}
            ) as response:
                if response.status == 201:
                    data = await response.json()
                    print(f'✅ User registration successful')
                    print(f'   User ID: {data.get("user", {}).get("id", "unknown")}')
                    print(f'   Token: {"✅ Present" if data.get("access_token") else "❌ Missing"}')
                    
                    # Store token for further tests
                    token = data.get("access_token")
                    return token
                else:
                    error_data = await response.text()
                    print(f'❌ Registration failed: {response.status} - {error_data}')
                    return None
    except Exception as e:
        print(f'❌ Auth test failed: {e}')
        return None

async def test_issues_endpoints(token):
    """Test issues endpoints."""
    print('\n🔧 Testing Issues Endpoints...')
    
    if not token:
        print('❌ No auth token available')
        return False
    
    try:
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }
        
        async with aiohttp.ClientSession() as session:
            # Test list issues
            async with session.get(f"{API_BASE}/api/v1/issues/", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ List issues: {data.get("total", 0)} issues found')
                    print(f'   Page: {data.get("page", 1)}/{data.get("total_pages", 1)}')
                else:
                    print(f'❌ List issues failed: {response.status}')
                    return False
            
            # Test create issue (without image for simplicity)
            issue_data = {
                "title": "Test Pothole Issue",
                "description": "Test pothole on main street",
                "latitude": 19.0760,
                "longitude": 72.8777,
                "address": "Test Street, Mumbai",
                "issue_type": "pothole"
            }
            
            # Create multipart form data
            form_data = aiohttp.FormData()
            for key, value in issue_data.items():
                form_data.add_field(key, str(value))
            
            async with session.post(
                f"{API_BASE}/api/v1/issues/",
                data=form_data,
                headers={"Authorization": f"Bearer {token}"}
            ) as response:
                if response.status == 201:
                    data = await response.json()
                    print(f'✅ Issue creation successful')
                    print(f'   Tracking ID: {data.get("tracking_id", "unknown")}')
                    print(f'   Risk Score: {data.get("risk_score", 0):.2f}')
                    print(f'   AI Analysis: {"✅ Present" if data.get("ai_analysis") else "❌ Missing"}')
                    return data.get("tracking_id")
                else:
                    error_data = await response.text()
                    print(f'❌ Issue creation failed: {response.status} - {error_data}')
                    return None
    except Exception as e:
        print(f'❌ Issues test failed: {e}')
        return None

async def test_analytics_endpoints(token):
    """Test analytics endpoints."""
    print('\n🔧 Testing Analytics Endpoints...')
    
    if not token:
        print('❌ No auth token available')
        return False
    
    try:
        headers = {"Authorization": f"Bearer {token}"}
        
        async with aiohttp.ClientSession() as session:
            # Test dashboard metrics
            async with session.get(f"{API_BASE}/api/v1/analytics/dashboard", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ Dashboard metrics:')
                    print(f'   Total Issues: {data.get("total_issues", 0)}')
                    print(f'   Pending: {data.get("pending_issues", 0)}')
                    print(f'   Resolved: {data.get("resolved_issues", 0)}')
                    print(f'   Resolution Rate: {data.get("resolution_rate", 0):.1f}%')
                else:
                    print(f'❌ Dashboard metrics failed: {response.status}')
                    return False
            
            # Test issue breakdown
            async with session.get(f"{API_BASE}/api/v1/analytics/issue-breakdown", headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ Issue breakdown: {len(data)} issue types')
                    for item in data[:3]:  # Show first 3
                        print(f'   {item.get("issue_type", "unknown")}: {item.get("count", 0)} ({item.get("percentage", 0):.1f}%)')
                else:
                    print(f'❌ Issue breakdown failed: {response.status}')
                    return False
        
        return True
    except Exception as e:
        print(f'❌ Analytics test failed: {e}')
        return False

async def test_wards_endpoints():
    """Test wards endpoints."""
    print('\n🔧 Testing Wards Endpoints...')
    
    try:
        async with aiohttp.ClientSession() as session:
            # Test ward identification
            async with session.get(
                f"{API_BASE}/api/v1/wards/identify?lat=19.0760&lng=72.8777"
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ Ward identification:')
                    print(f'   Ward: {data.get("ward", "Not found")}')
                    print(f'   Message: {data.get("message", "N/A")}')
                else:
                    print(f'❌ Ward identification failed: {response.status}')
                    return False
            
            # Test list wards
            async with session.get(f"{API_BASE}/api/v1/wards/") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ List wards: {data.get("total", 0)} wards found')
                else:
                    print(f'❌ List wards failed: {response.status}')
                    return False
        
        return True
    except Exception as e:
        print(f'❌ Wards test failed: {e}')
        return False

async def test_blockchain_endpoints():
    """Test blockchain endpoints."""
    print('\n🔧 Testing Blockchain Endpoints...')
    
    try:
        async with aiohttp.ClientSession() as session:
            # Test contract status
            async with session.get(f"{API_BASE}/api/v1/blockchain/contracts/status") as response:
                if response.status == 200:
                    data = await response.json()
                    print(f'✅ Contract status:')
                    print(f'   Network: {data.get("network", "unknown")}')
                    contracts = data.get("contracts", {})
                    for name, info in contracts.items():
                        status = info.get("status", "unknown")
                        address = info.get("address", "unknown")
                        print(f'   {name}: {status} ({address[:10]}...)')
                else:
                    print(f'❌ Contract status failed: {response.status}')
                    return False
        
        return True
    except Exception as e:
        print(f'❌ Blockchain test failed: {e}')
        return False

async def main():
    """Run API endpoint tests."""
    print('🚀 CivicLens API Endpoint Test')
    print('=' * 50)
    print('ℹ️  Make sure the backend server is running on localhost:8000')
    print('   Run: cd backend && python -m uvicorn main:app --reload')
    print('=' * 50)
    
    # Wait a moment for user to start server
    print('⏳ Waiting 3 seconds for server...')
    await asyncio.sleep(3)
    
    tests = [
        ('Health Endpoints', test_health_endpoint, []),
        ('Authentication', test_auth_endpoints, []),
        ('Issues Endpoints', test_issues_endpoints, ['token']),
        ('Analytics Endpoints', test_analytics_endpoints, ['token']),
        ('Wards Endpoints', test_wards_endpoints, []),
        ('Blockchain Endpoints', test_blockchain_endpoints, []),
    ]
    
    results = {}
    context = {}
    
    for test_name, test_func, deps in tests:
        try:
            # Prepare arguments based on dependencies
            args = []
            for dep in deps:
                if dep in context:
                    args.append(context[dep])
                else:
                    print(f'❌ {test_name}: Missing dependency {dep}')
                    results[test_name] = False
                    continue
            
            result = await test_func(*args)
            results[test_name] = bool(result)
            
            # Store result for dependencies
            if test_name == 'Authentication' and result:
                context['token'] = result
            elif test_name == 'Issues Endpoints' and result:
                context['tracking_id'] = result
                
        except Exception as e:
            print(f'❌ {test_name} crashed: {e}')
            results[test_name] = False
    
    # Summary
    print('\n' + '=' * 50)
    print('📊 API ENDPOINT TEST SUMMARY')
    print('=' * 50)
    
    passed = sum(results.values())
    total = len(results)
    
    for test_name, result in results.items():
        status = '✅ PASS' if result else '❌ FAIL'
        print(f'{test_name:20} {status}')
    
    print(f'\nOverall: {passed}/{total} tests passed ({passed/total*100:.1f}%)')
    
    if passed >= total * 0.8:
        print('🎉 API endpoints working well!')
    else:
        print('⚠️  Some API issues detected.')

if __name__ == '__main__':
    asyncio.run(main())