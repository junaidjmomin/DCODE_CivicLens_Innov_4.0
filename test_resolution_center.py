#!/usr/bin/env python3
"""
Test Resolution Center Functionality

This script tests the before/after image comparison and resolution workflow.
"""

import asyncio
import httpx
import os
from pathlib import Path

async def test_resolution_center():
    """Test the resolution center functionality."""
    print("🧪 Testing Resolution Center")
    print("=" * 40)
    
    base_url = "http://localhost:8000"
    
    # Login first
    login_data = {
        "email": "test@example.com",
        "password": "testpass123"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        # Login
        login_response = await client.post(
            f"{base_url}/api/v1/auth/login",
            json=login_data,
            headers={"Content-Type": "application/json"}
        )
        
        if login_response.status_code == 200:
            token = login_response.json().get("access_token")
            headers = {"Authorization": f"Bearer {token}"}
            print("✅ Login successful")
            
            # Create test issue with before image
            print("\n📝 Creating test issue...")
            data = {
                "title": "Test garbage issue for resolution",
                "latitude": "19.0760",
                "longitude": "72.8777",
                "description": "Garbage overflow that needs resolution testing",
                "issue_type": "garbage_overflow"
            }
            
            # Load before image
            before_image_path = "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
            files = {}
            if os.path.exists(before_image_path):
                with open(before_image_path, "rb") as f:
                    files["images"] = ("before_image.jpg", f.read(), "image/jpeg")
                print("📸 Before image loaded")
            else:
                print("❌ Before image not found")
                return
            
            # Create issue
            create_response = await client.post(
                f"{base_url}/api/v1/issues/",
                data=data,
                files=files,
                headers=headers
            )
            
            if create_response.status_code == 201:
                issue = create_response.json()
                tracking_id = issue["tracking_id"]
                print(f"✅ Created issue: {tracking_id}")
                
                # Test resolution with after image
                print("\n🔧 Testing resolution...")
                
                # Load after image (clean area)
                after_image_path = "backend/uploads/CL-2026-AMU3VL/Gemini_Generated_Image_g2y8csg2y8csg2y8.png"
                if os.path.exists(after_image_path):
                    with open(after_image_path, "rb") as f:
                        after_files = {"after_image": ("after_image.png", f.read(), "image/png")}
                    print("📸 After image loaded")
                    
                    resolve_data = {
                        "notes": "Area cleaned and garbage removed by sanitation team"
                    }
                    
                    resolve_response = await client.post(
                        f"{base_url}/api/v1/issues/{tracking_id}/resolve",
                        data=resolve_data,
                        files=after_files,
                        headers=headers
                    )
                    
                    print(f"📊 Resolution response: {resolve_response.status_code}")
                    
                    if resolve_response.status_code == 200:
                        result = resolve_response.json()
                        status = result.get("status")
                        message = result.get("message")
                        comparison = result.get("comparison", {})
                        
                        print(f"✅ Status: {status}")
                        print(f"📝 Message: {message}")
                        
                        if comparison:
                            resolved = comparison.get("resolved", False)
                            confidence = comparison.get("resolution_confidence", "N/A")
                            assessment = comparison.get("technical_assessment", "N/A")
                            quality_score = comparison.get("quality_score", "N/A")
                            
                            print(f"🎯 Resolved: {resolved}")
                            print(f"📊 Confidence: {confidence}")
                            print(f"🏆 Quality Score: {quality_score}")
                            print(f"📋 Assessment: {assessment[:100]}..." if len(str(assessment)) > 100 else f"📋 Assessment: {assessment}")
                        
                        # Verify issue status was updated
                        print("\n🔍 Verifying issue status...")
                        get_response = await client.get(
                            f"{base_url}/api/v1/issues/{tracking_id}",
                            headers=headers
                        )
                        
                        if get_response.status_code == 200:
                            updated_issue = get_response.json()
                            print(f"📊 Issue Status: {updated_issue.get('status')}")
                            print(f"📅 Resolved At: {updated_issue.get('resolved_at', 'Not set')}")
                            
                            # Check if resolution verification is stored
                            ai_analysis = updated_issue.get("ai_analysis", {})
                            if "resolution_verification" in ai_analysis:
                                print("✅ Resolution verification stored in AI analysis")
                            else:
                                print("⚠️ Resolution verification not found in AI analysis")
                        
                    else:
                        print(f"❌ Resolution failed: {resolve_response.text}")
                        
                else:
                    print("❌ After image not found")
                    
            else:
                print(f"❌ Failed to create issue: {create_response.status_code} - {create_response.text}")
                
        else:
            print(f"❌ Login failed: {login_response.status_code}")

async def test_ai_comparison_directly():
    """Test the AI comparison function directly."""
    print("\n🤖 Testing AI Comparison Directly")
    print("=" * 40)
    
    try:
        import sys
        from pathlib import Path
        sys.path.append(str(Path(__file__).parent / "backend"))
        
        from backend.app.services.ai_vision import compare_before_after
        import base64
        
        # Load test images
        before_path = "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
        after_path = "backend/uploads/CL-2026-AMU3VL/Gemini_Generated_Image_g2y8csg2y8csg2y8.png"
        
        if os.path.exists(before_path) and os.path.exists(after_path):
            with open(before_path, "rb") as f:
                before_base64 = base64.b64encode(f.read()).decode("utf-8")
            
            with open(after_path, "rb") as f:
                after_base64 = base64.b64encode(f.read()).decode("utf-8")
            
            print("📸 Images loaded, testing AI comparison...")
            result = await compare_before_after(before_base64, after_base64)
            
            print(f"🎯 Resolved: {result.get('resolved', False)}")
            print(f"📊 Confidence: {result.get('resolution_confidence', 'N/A')}")
            print(f"🏆 Quality Score: {result.get('quality_score', 'N/A')}")
            print(f"👁️ Visual Consistency: {result.get('visual_consistency', 'N/A')}")
            print(f"📋 Assessment: {result.get('technical_assessment', 'N/A')[:100]}...")
            
        else:
            print("❌ Test images not found")
            
    except Exception as e:
        print(f"❌ Direct AI test failed: {e}")

async def main():
    """Run all resolution tests."""
    await test_resolution_center()
    await test_ai_comparison_directly()

if __name__ == "__main__":
    asyncio.run(main())