#!/usr/bin/env python3
"""
Test Enhanced Resolution Center with Detailed Analysis
"""

import asyncio
import httpx
import os
import json

async def test_enhanced_resolution_center():
    """Test the enhanced resolution center with detailed AI analysis."""
    print("🧪 Testing Enhanced Resolution Center")
    print("=" * 50)
    
    base_url = "http://localhost:8000"
    
    # Login
    login_data = {"email": "test@example.com", "password": "testpass123"}
    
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
            
            # Step 1: Create test issue with before image
            print("\n📝 Step 1: Creating test issue...")
            data = {
                "title": "Garbage overflow requiring resolution",
                "latitude": "19.0760",
                "longitude": "72.8777",
                "description": "Large amount of garbage scattered around requiring cleanup",
                "issue_type": "garbage_overflow"
            }
            
            # Load before image
            before_image_path = "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
            files = {}
            if os.path.exists(before_image_path):
                with open(before_image_path, "rb") as f:
                    files["images"] = ("before_image.jpg", f.read(), "image/jpeg")
                print("📸 Before image loaded")
            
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
                print(f"   Issue Type: {issue['issue_type']}")
                print(f"   Status: {issue['status']}")
                
                # Step 2: Test resolution with after image and detailed analysis
                print(f"\n🔧 Step 2: Testing resolution with detailed analysis...")
                
                # Load after image (clean area)
                after_image_path = "backend/uploads/CL-2026-AMU3VL/Gemini_Generated_Image_g2y8csg2y8csg2y8.png"
                if os.path.exists(after_image_path):
                    with open(after_image_path, "rb") as f:
                        after_files = {"after_image": ("after_image.png", f.read(), "image/png")}
                    print("📸 After image loaded")
                    
                    resolve_data = {
                        "notes": "Area cleaned by sanitation team. All garbage removed and area sanitized."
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
                        
                        print(f"\n🎉 RESOLUTION ANALYSIS RESULTS:")
                        print(f"   Status: {result.get('status')}")
                        print(f"   Message: {result.get('message')}")
                        print(f"   Issue Status: {result.get('issue_status')}")
                        print(f"   Can Close: {result.get('can_close')}")
                        
                        # Detailed comparison analysis
                        comparison = result.get("comparison", {})
                        if comparison:
                            print(f"\n📋 DETAILED COMPARISON:")
                            print(f"   Resolved: {comparison.get('resolved', False)}")
                            print(f"   Confidence: {comparison.get('resolution_confidence', 0):.2f}")
                            print(f"   Quality Score: {comparison.get('quality_score', 0)}/10")
                            print(f"   Visual Consistency: {comparison.get('visual_consistency', False)}")
                            
                            # Before image analysis
                            before_analysis = comparison.get("before_image_analysis", {})
                            if before_analysis:
                                print(f"\n📸 BEFORE IMAGE ANALYSIS:")
                                print(f"   Description: {before_analysis.get('description', 'N/A')}")
                                key_features = before_analysis.get("key_features", [])
                                for i, feature in enumerate(key_features[:3], 1):
                                    print(f"   {i}. {feature}")
                            
                            # After image analysis
                            after_analysis = comparison.get("after_image_analysis", {})
                            if after_analysis:
                                print(f"\n📸 AFTER IMAGE ANALYSIS:")
                                print(f"   Description: {after_analysis.get('description', 'N/A')}")
                                improvements = after_analysis.get("improvements_detected", [])
                                for i, improvement in enumerate(improvements[:3], 1):
                                    print(f"   {i}. {improvement}")
                            
                            # Detailed differences
                            differences = comparison.get("detailed_differences", {})
                            if differences:
                                print(f"\n🔍 DETAILED DIFFERENCES:")
                                print(f"   Quality Assessment: {differences.get('quality_assessment', 'N/A')}")
                                print(f"   Confidence Level: {differences.get('confidence_level', 0):.2f}")
                                
                                visual_changes = differences.get("visual_changes", [])
                                if visual_changes:
                                    print(f"   Visual Changes:")
                                    for i, change in enumerate(visual_changes[:3], 1):
                                        print(f"     {i}. {change}")
                            
                            # Resolution quality
                            quality = comparison.get("resolution_quality", {})
                            if quality:
                                print(f"\n🏆 RESOLUTION QUALITY:")
                                print(f"   Overall Rating: {quality.get('overall_rating', 'N/A')}")
                                print(f"   Grade: {quality.get('grade', 'N/A')}")
                                print(f"   Meets Standards: {quality.get('meets_standards', False)}")
                            
                            # Next steps
                            next_steps = comparison.get("next_steps", [])
                            if next_steps:
                                print(f"\n📋 RECOMMENDED NEXT STEPS:")
                                for i, step in enumerate(next_steps[:5], 1):
                                    print(f"   {i}. {step}")
                        
                        # Step 3: Test ticket closure if resolution was successful
                        if result.get("can_close", False):
                            print(f"\n🎫 Step 3: Testing ticket closure...")
                            
                            closure_data = {
                                "closure_notes": "Issue successfully resolved. Area cleaned and sanitized. Quality verified by AI analysis."
                            }
                            
                            close_response = await client.post(
                                f"{base_url}/api/v1/issues/{tracking_id}/close",
                                data=closure_data,
                                headers=headers
                            )
                            
                            if close_response.status_code == 200:
                                close_result = close_response.json()
                                print(f"✅ TICKET CLOSED SUCCESSFULLY!")
                                print(f"   Tracking ID: {close_result.get('tracking_id')}")
                                print(f"   Closed At: {close_result.get('closed_at')}")
                                print(f"   Closed By: {close_result.get('closed_by')}")
                                print(f"   Final Status: {close_result.get('final_status')}")
                            else:
                                print(f"❌ Ticket closure failed: {close_response.status_code}")
                                print(f"   Response: {close_response.text}")
                        
                        # Step 4: Verify issue appears in resolved issues list
                        print(f"\n📊 Step 4: Checking resolved issues dashboard...")
                        
                        resolved_response = await client.get(
                            f"{base_url}/api/v1/analytics/resolved-issues?page=1&per_page=5",
                            headers=headers
                        )
                        
                        if resolved_response.status_code == 200:
                            resolved_issues = resolved_response.json()
                            print(f"✅ Found {len(resolved_issues)} resolved issues")
                            
                            # Find our issue
                            our_issue = next((issue for issue in resolved_issues if issue["tracking_id"] == tracking_id), None)
                            if our_issue:
                                print(f"✅ Our issue found in resolved list:")
                                print(f"   Status: {our_issue['status']}")
                                print(f"   Resolution Verified: {our_issue['resolution_verified']}")
                                print(f"   Before Images: {len(our_issue['before_images'])}")
                                print(f"   After Images: {len(our_issue['after_images'])}")
                                
                                verification = our_issue.get("resolution_verification", {})
                                if verification:
                                    print(f"   Quality Score: {verification.get('quality_score', 0)}/10")
                                    print(f"   Resolution Confidence: {verification.get('resolution_confidence', 0):.2f}")
                            else:
                                print(f"⚠️ Our issue not found in resolved list")
                        
                        # Step 5: Check resolution analytics
                        print(f"\n📈 Step 5: Checking resolution analytics...")
                        
                        analytics_response = await client.get(
                            f"{base_url}/api/v1/analytics/resolution-analytics",
                            headers=headers
                        )
                        
                        if analytics_response.status_code == 200:
                            analytics = analytics_response.json()
                            print(f"✅ Resolution Analytics:")
                            print(f"   Total Resolved: {analytics.get('total_resolved', 0)}")
                            print(f"   Average Resolution Days: {analytics.get('average_resolution_days', 0)}")
                            
                            summary = analytics.get("summary", {})
                            if summary:
                                print(f"   Efficiency: {summary.get('resolution_efficiency', 'N/A')}")
                    
                    else:
                        print(f"❌ Resolution failed: {resolve_response.status_code}")
                        print(f"   Response: {resolve_response.text}")
                        
                else:
                    print("❌ After image not found")
                    
            else:
                print(f"❌ Failed to create issue: {create_response.status_code}")
                print(f"   Response: {create_response.text}")
                
        else:
            print(f"❌ Login failed: {login_response.status_code}")

if __name__ == "__main__":
    asyncio.run(test_enhanced_resolution_center())