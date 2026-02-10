"""
Comprehensive test for critical user-reported issues:
1. Engineer dashboard empty when selecting ward
2. Blockchain transaction hash not returned
3. Metadata appears hardcoded
4. Map not showing issues
"""
import asyncio
import httpx
import json
from pathlib import Path

BASE_URL = "http://localhost:8000/api/v1"

# Test images
test_image_path = Path("test_image.jpg")
if not test_image_path.exists():
    # Create a minimal test image
    import io
    from PIL import Image
    img = Image.new('RGB', (100, 100), color='red')
    img.save(test_image_path)

async def test_full_workflow():
    async with httpx.AsyncClient(timeout=60.0) as client:
        print("\n" + "="*80)
        print("COMPREHENSIVE CRITICAL ISSUES TEST")
        print("="*80)
        
        # ===== TEST 1: SURVEYOR LOGIN =====
        print("\n[1] SURVEYOR LOGIN")
        print("-" * 80)
        surveyor_login = await client.post(
            f"{BASE_URL}/auth/login/surveyor",
            json={"email": "surveyor@civiclens.com", "password": "demo123"}
        )
        if surveyor_login.status_code != 200:
            print(f"[FAIL] {surveyor_login.status_code}")
            print(surveyor_login.text)
            return
        
        surveyor_data = surveyor_login.json()
        surveyor_token = surveyor_data.get("access_token")
        surveyor_id = surveyor_data.get("user", {}).get("id")
        print(f"[OK] Surveyor logged in: {surveyor_id}")
        print(f"   Token: {surveyor_token[:20]}...")
        
        # ===== TEST 2: IDENTIFY WARD =====
        print("\n2️⃣  IDENTIFY WARD FROM GPS")
        print("-" * 80)
        ward_response = await client.get(
            f"{BASE_URL}/wards/identify?lat=19.0297&lng=73.0164"
        )
        if ward_response.status_code != 200:
            print(f"❌ Failed: {ward_response.status_code}")
            print(ward_response.text)
            return
        
        ward_data = ward_response.json()
        ward_id = ward_data.get("ward_id") or ward_data.get("id")
        print(f"✅ Ward identified: {ward_id}")
        print(f"   Ward data: {json.dumps(ward_data, indent=2)[:200]}...")
        
        # ===== TEST 3: SUBMIT ISSUE WITH WARD =====
        print("\n3️⃣  SUBMIT ISSUE WITH WARD")
        print("-" * 80)
        
        with open(test_image_path, "rb") as img:
            files = {
                "images": ("test.jpg", img, "image/jpeg"),
                "title": (None, "Garbage overflow at test location"),
                "description": (None, "Extensive piles of garbage blocking the road"),
                "latitude": (None, "19.0297"),
                "longitude": (None, "73.0164"),
                "ward_id": (None, str(ward_id) if ward_id else ""),
                "issue_type": (None, "garbage_overflow"),  # Be specific
            }
            
            issue_response = await client.post(
                f"{BASE_URL}/issues/",
                headers={"Authorization": f"Bearer {surveyor_token}"},
                files=files
            )
        
        if issue_response.status_code not in [200, 201]:
            print(f"❌ Failed: {issue_response.status_code}")
            print(issue_response.text)
            return
        
        issue_data = issue_response.json()
        issue_id = issue_data.get("id")
        tracking_id = issue_data.get("tracking_id")
        blockchain_tx = issue_data.get("blockchain_tx_create")
        issue_ward_id = issue_data.get("ward_id")
        
        print(f"✅ Issue submitted: {tracking_id} (ID: {issue_id})")
        print(f"\n📋 Response Data:")
        print(f"   Issue Type: {issue_data.get('issue_type')}")
        print(f"   Status: {issue_data.get('status')}")
        print(f"   Priority: {issue_data.get('priority')}")
        print(f"   Risk Score: {issue_data.get('risk_score')}")
        print(f"   Ward ID: {issue_ward_id}")
        print(f"   Blockchain TX: {blockchain_tx}")
        print(f"   IPFS Hash: {issue_data.get('ipfs_hash')}")
        print(f"\n📊 AI Analysis:")
        ai_analysis = issue_data.get("ai_analysis", {})
        print(f"   Detected Type: {ai_analysis.get('detected_type')}")
        print(f"   Confidence: {ai_analysis.get('confidence')}")
        print(f"   Severity: {ai_analysis.get('severity_assessment')}")
        print(f"   Description: {ai_analysis.get('description', '')[:100]}...")
        
        # Check critical fields
        print(f"\n⚠️  CRITICAL CHECKS:")
        print(f"   ❌ Blockchain TX is None: {blockchain_tx is None}")
        if blockchain_tx is None:
            print(f"      → ISSUE: Blockchain transaction not being recorded!")
        print(f"   ❌ Ward ID is None: {issue_ward_id is None}")
        if issue_ward_id is None:
            print(f"      → ISSUE: Ward not being stored with issue!")
        print(f"   ❌ IPFS Hash is None: {issue_data.get('ipfs_hash') is None}")
        
        # ===== TEST 4: ENGINEER LOGIN =====
        print("\n4️⃣  ENGINEER LOGIN (AUTO-ASSIGNED TO A WARD)")
        print("-" * 80)
        engineer_login = await client.post(
            f"{BASE_URL}/auth/login/engineer",
            json={"email": "engineer.nm098_97@civiclens.com", "password": "demo123"}
        )
        if engineer_login.status_code != 200:
            print(f"❌ Failed: {engineer_login.status_code}")
            print(engineer_login.text)
            return
        
        engineer_data = engineer_login.json()
        engineer_token = engineer_data.get("access_token")
        engineer_id = engineer_data.get("user", {}).get("id")
        engineer_ward = engineer_data.get("user", {}).get("ward")
        engineer_assigned_ward_id = engineer_data.get("user", {}).get("ward_id")
        
        print(f"✅ Engineer logged in: {engineer_id}")
        print(f"   Assigned Ward ID: {engineer_assigned_ward_id}")
        if engineer_ward:
            print(f"   Ward Name: {engineer_ward.get('name')}")
            print(f"   Ward Code: {engineer_ward.get('code')}")
        
        # ===== TEST 5: ENGINEER DASHBOARD (MY/TASKS) =====
        print("\n5️⃣  ENGINEER DASHBOARD (/my/tasks)")
        print("-" * 80)
        tasks_response = await client.get(
            f"{BASE_URL}/issues/my/tasks",
            headers={"Authorization": f"Bearer {engineer_token}"}
        )
        if tasks_response.status_code != 200:
            print(f"❌ Failed: {tasks_response.status_code}")
            print(tasks_response.text)
            return
        
        tasks = tasks_response.json()
        print(f"✅ Tasks retrieved: {len(tasks)} issues")
        if tasks:
            print(f"   First task: {tasks[0].get('tracking_id')}")
            print(f"   Ward: {tasks[0].get('ward_id')}")
        else:
            print(f"   ⚠️  DASHBOARD IS EMPTY!")
            print(f"\n   Debugging info:")
            print(f"   - Engineer's assigned ward: {engineer_assigned_ward_id}")
            print(f"   - Recently submitted issue ward: {issue_ward_id}")
            print(f"   - Ward ID from GPS: {ward_id}")
            print(f"   - Do they match? {engineer_assigned_ward_id == issue_ward_id}")
        
        # ===== TEST 6: GET ALL ISSUES (FOR MAP) =====
        print("\n6️⃣  ALL ISSUES (/issues/ for map)")
        print("-" * 80)
        all_issues = await client.get(f"{BASE_URL}/issues/?limit=5")
        if all_issues.status_code != 200:
            print(f"❌ Failed: {all_issues.status_code}")
            return
        
        issues_list = all_issues.json()
        print(f"✅ Issues retrieved: {issues_list.get('total')} total in DB")
        
        # Find our submitted issue
        found_issue = None
        for item in issues_list.get("items", []):
            if item.get("tracking_id") == tracking_id:
                found_issue = item
                break
        
        if found_issue:
            print(f"   ✅ Our issue found in list: {tracking_id}")
            print(f"      Coordinates: ({found_issue.get('latitude')}, {found_issue.get('longitude')})")
            print(f"      Ward: {found_issue.get('ward_id')}")
            print(f"      Type: {found_issue.get('issue_type')}")
            print(f"      Status: {found_issue.get('status')}")
        else:
            print(f"   ❌ Our issue NOT in list!")
        
        # ===== TEST 7: VERIFY ISSUE DETAILS =====
        print("\n7️⃣  GET SPECIFIC ISSUE")
        print("-" * 80)
        if issue_id:
            issue_detail = await client.get(
                f"{BASE_URL}/issues/{tracking_id}",
            )
            if issue_detail.status_code == 200:
                detail_data = issue_detail.json()
                print(f"✅ Issue details retrieved")
                print(f"   Blockchain TX: {detail_data.get('blockchain_tx_create')}")
                print(f"   Ward: {detail_data.get('ward_id')}")
                print(f"   Type: {detail_data.get('issue_type')}")
                print(f"   IPFS: {detail_data.get('ipfs_hash')}")
            else:
                print(f"❌ Failed: {issue_detail.status_code}")
        
        # ===== SUMMARY =====
        print("\n" + "="*80)
        print("SUMMARY OF CRITICAL ISSUES:")
        print("="*80)
        issues = []
        
        if blockchain_tx is None:
            issues.append("❌ Blockchain transaction hash not returned")
        else:
            issues.append(f"✅ Blockchain TX: {blockchain_tx[:20]}...")
        
        if issue_ward_id is None:
            issues.append("❌ Ward ID not stored with issue")
        else:
            issues.append(f"✅ Ward ID stored: {issue_ward_id}")
        
        if not tasks:
            issues.append("❌ Engineer dashboard empty (no tasks)")
        else:
            issues.append(f"✅ Engineer dashboard has {len(tasks)} tasks")
        
        if not found_issue:
            issues.append("❌ Issue not appearing in map (/issues/)")
        else:
            issues.append("✅ Issue appearing in map data")
        
        if issue_data.get("ai_analysis", {}).get("detected_type") == "other":
            issues.append("❌ AI not classifying correctly")
        else:
            issues.append(f"✅ AI classified as: {issue_data.get('ai_analysis', {}).get('detected_type')}")
        
        for issue in issues:
            print(f"   {issue}")

if __name__ == "__main__":
    asyncio.run(test_full_workflow())
