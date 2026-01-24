#!/usr/bin/env python3
"""
Test Duplicate Detection

Submit the same image twice to test duplicate detection.
"""

import asyncio
import httpx
import os

async def test_duplicate_detection():
    """Test duplicate detection by submitting the same image twice."""
    print("🔄 Testing Duplicate Detection")
    print("=" * 30)
    
    base_url = "http://localhost:8001"
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        # Login first
        login_data = {
            "email": "test@example.com",
            "password": "testpass123"
        }
        
        login_response = await client.post(
            f"{base_url}/api/v1/auth/login",
            json=login_data,
            headers={"Content-Type": "application/json"}
        )
        
        if login_response.status_code != 200:
            print("❌ Login failed")
            return
            
        token = login_response.json().get('access_token')
        headers = {"Authorization": f"Bearer {token}"}
        
        # Submit the same image twice
        image_path = "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
        
        for i in range(2):
            print(f"\n📤 Submission {i+1}:")
            
            data = {
                'title': f'Duplicate test {i+1}',
                'latitude': '19.0760',
                'longitude': '72.8777',
                'description': f'Testing duplicate detection - submission {i+1}',
                'issue_type': 'garbage_overflow'
            }
            
            files = {}
            if os.path.exists(image_path):
                with open(image_path, 'rb') as f:
                    files['images'] = (f'test_image_{i+1}.jpg', f.read(), 'image/jpeg')
            
            response = await client.post(
                f"{base_url}/api/v1/issues/",
                data=data,
                files=files,
                headers=headers
            )
            
            if response.status_code == 201:
                result = response.json()
                print(f"   ✅ SUCCESS: {result['tracking_id']}")
                
                # Check duplicate detection
                duplicate_info = result['ai_analysis'].get('duplicate_detection')
                if duplicate_info:
                    if duplicate_info.get('is_duplicate'):
                        print(f"   🔄 DUPLICATE DETECTED!")
                        print(f"      Similarity: {duplicate_info.get('similarity', 0):.1f}%")
                        print(f"      Existing Issue: {duplicate_info.get('existing_issue_id', 'N/A')}")
                    else:
                        print(f"   🆕 UNIQUE: No duplicates found")
                else:
                    print(f"   ⚠️ No duplicate detection info")
            else:
                print(f"   ❌ FAILED: {response.status_code}")

if __name__ == "__main__":
    asyncio.run(test_duplicate_detection())