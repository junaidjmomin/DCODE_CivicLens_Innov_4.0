#!/usr/bin/env python3
"""
Test Issue Submission with AI Classification and Duplicate Detection

This script simulates mobile app issue submissions to test the complete flow.
"""

import asyncio
import httpx
import os
from pathlib import Path

async def test_issue_submission():
    """Test issue submission with different scenarios."""
    print("🧪 Testing Issue Submission Flow")
    print("=" * 40)
    
    base_url = "http://localhost:8000"
    
    # Test cases
    test_cases = [
        {
            "title": "Overflowing garbage bin",
            "description": "Large amount of waste scattered around garbage bin",
            "issue_type": "garbage_overflow",
            "image_path": "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
        },
        {
            "title": "Road pothole issue", 
            "description": "Deep pothole causing vehicle damage",
            "issue_type": "pothole",
            "image_path": None
        },
        {
            "title": "Duplicate garbage test",
            "description": "Same garbage issue as before",
            "issue_type": "garbage_overflow", 
            "image_path": "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
        }
    ]
    
    # First, create a test user token (simplified for testing)
    async with httpx.AsyncClient(timeout=30.0) as client:
        
        for i, test_case in enumerate(test_cases, 1):
            print(f"\n🚀 Test Case {i}: {test_case['title']}")
            
            # Prepare form data
            files = {}
            data = {
                'title': test_case['title'],
                'latitude': '19.0760',
                'longitude': '72.8777',
                'description': test_case['description'],
                'issue_type': test_case['issue_type']
            }
            
            # Add image if available
            if test_case['image_path'] and os.path.exists(test_case['image_path']):
                with open(test_case['image_path'], 'rb') as f:
                    files['images'] = ('test_image.jpg', f.read(), 'image/jpeg')
                print(f"   📸 Image: Loaded")
            else:
                print(f"   📸 Image: None")
            
            try:
                # Submit issue (without authentication for testing)
                response = await client.post(
                    f"{base_url}/api/v1/issues/",
                    data=data,
                    files=files if files else None
                )
                
                if response.status_code == 201:
                    result = response.json()
                    print(f"   ✅ SUCCESS: {result['tracking_id']}")
                    print(f"   🏷️  Type: {result['issue_type']}")
                    print(f"   📊 Risk Score: {result['risk_score']}")
                    print(f"   🤖 AI Provider: {result['ai_analysis'].get('ai_provider', 'unknown')}")
                    
                    # Check for duplicate detection
                    duplicate_info = result['ai_analysis'].get('duplicate_detection')
                    if duplicate_info and duplicate_info.get('is_duplicate'):
                        print(f"   🔄 DUPLICATE: {duplicate_info['similarity']:.1f}% similar")
                    else:
                        print(f"   🆕 UNIQUE: No duplicates found")
                        
                elif response.status_code == 422:
                    # Validation error - likely missing authentication
                    print(f"   ⚠️ Validation Error: {response.json()}")
                else:
                    print(f"   ❌ FAILED: {response.status_code} - {response.text}")
                    
            except Exception as e:
                print(f"   💥 ERROR: {e}")

async def test_with_auth():
    """Test with proper authentication."""
    print(f"\n🔐 Testing with Authentication")
    print("=" * 30)
    
    base_url = "http://localhost:8000"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Try to register a test user
        try:
            register_data = {
                "email": "test@example.com",
                "password": "testpass123",
                "name": "Test User",
                "phone": "+1234567890"
            }
            
            register_response = await client.post(
                f"{base_url}/api/v1/auth/register",
                json=register_data
            )
            
            if register_response.status_code == 201:
                print("✅ Test user registered")
            else:
                print(f"⚠️ Registration: {register_response.status_code}")
            
            # Login
            login_data = {
                "email": "test@example.com",
                "password": "testpass123"
            }
            
            login_response = await client.post(
                f"{base_url}/api/v1/auth/login",
                json=login_data,  # Use JSON instead of form data
                headers={"Content-Type": "application/json"}
            )
            
            if login_response.status_code == 200:
                token_data = login_response.json()
                token = token_data.get('access_token')
                print("✅ Login successful")
                
                # Now test issue submission with auth
                headers = {"Authorization": f"Bearer {token}"}
                
                data = {
                    'title': 'Authenticated garbage test',
                    'latitude': '19.0760',
                    'longitude': '72.8777',
                    'description': 'Testing with proper authentication',
                    'issue_type': 'garbage_overflow'
                }
                
                # Load test image
                image_path = "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
                files = {}
                if os.path.exists(image_path):
                    with open(image_path, 'rb') as f:
                        files['images'] = ('test_image.jpg', f.read(), 'image/jpeg')
                
                issue_response = await client.post(
                    f"{base_url}/api/v1/issues/",
                    data=data,
                    files=files if files else None,
                    headers=headers
                )
                
                if issue_response.status_code == 201:
                    result = issue_response.json()
                    print(f"🎉 AUTHENTICATED SUBMISSION SUCCESS!")
                    print(f"   Tracking ID: {result['tracking_id']}")
                    print(f"   Issue Type: {result['issue_type']}")
                    print(f"   AI Provider: {result['ai_analysis'].get('ai_provider', 'unknown')}")
                else:
                    print(f"❌ Authenticated submission failed: {issue_response.status_code}")
                    print(f"   Response: {issue_response.text}")
            else:
                print(f"❌ Login failed: {login_response.status_code}")
                
        except Exception as e:
            print(f"💥 Auth test error: {e}")

async def main():
    """Run all tests."""
    await test_issue_submission()
    await test_with_auth()

if __name__ == "__main__":
    asyncio.run(main())