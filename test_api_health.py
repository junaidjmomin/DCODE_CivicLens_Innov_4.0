#!/usr/bin/env python3
"""
Test CivicLens API Health

Simple test to verify the backend API is accessible.
"""

import asyncio
import httpx
import time

async def test_api_health():
    """Test if the CivicLens API is accessible."""
    print("🔍 Testing CivicLens API Health")
    print("=" * 30)
    
    base_urls = [
        "http://localhost:8001",
        "http://127.0.0.1:8001",
        "http://localhost:8000",
        "http://127.0.0.1:8000"
    ]
    
    for base_url in base_urls:
        try:
            print(f"🔗 Testing: {base_url}")
            
            async with httpx.AsyncClient(timeout=5.0) as client:
                # Test health endpoint
                response = await client.get(f"{base_url}/health")
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"✅ SUCCESS: {base_url}")
                    print(f"   Status: {data.get('status', 'unknown')}")
                    print(f"   Database: {data.get('database', 'unknown')}")
                    
                    # Test API endpoint
                    api_response = await client.get(f"{base_url}/api/v1/issues/")
                    if api_response.status_code == 200:
                        issues_data = api_response.json()
                        total_issues = len(issues_data.get('items', issues_data if isinstance(issues_data, list) else []))
                        print(f"   API: ✅ Working ({total_issues} issues)")
                    else:
                        print(f"   API: ❌ Failed ({api_response.status_code})")
                    
                    return base_url
                else:
                    print(f"❌ Failed: {response.status_code}")
                    
        except Exception as e:
            print(f"❌ Connection failed: {e}")
    
    print("\n💥 No working API endpoints found!")
    return None

async def main():
    """Main test function."""
    working_url = await test_api_health()
    
    if working_url:
        print(f"\n🎉 CivicLens API is accessible at: {working_url}")
        print(f"📊 Dashboard URL: {working_url}/dashboard")
        print(f"📱 Mobile Web URL: {working_url}/")
        print(f"📚 API Docs: {working_url}/docs")
        return True
    else:
        print("\n🔧 Troubleshooting:")
        print("   1. Check if backend server is running")
        print("   2. Verify port is not blocked by firewall")
        print("   3. Try restarting the backend server")
        return False

if __name__ == "__main__":
    success = asyncio.run(main())
    exit(0 if success else 1)