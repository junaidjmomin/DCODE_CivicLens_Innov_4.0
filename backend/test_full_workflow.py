"""
Complete test workflow: Submit issue and verify it appears in all dashboards
"""
import asyncio
import httpx
from datetime import datetime

BASE_URL = "http://localhost:8000/api/v1"

async def test_complete_workflow():
    async with httpx.AsyncClient(timeout=30.0) as client:
        print("=" * 80)
        print("🧪 FULL WORKFLOW TEST")
        print("=" * 80)
        print()
        
        # Step 1: Login as surveyor
        print("📱 STEP 1: Login as Surveyor")
        print("-" * 80)
        surveyor_login = await client.post(
            f"{BASE_URL}/auth/login/surveyor",
            json={"email": "surveyor@civiclens.com", "password": "demo123"}
        )
        
        if surveyor_login.status_code != 200:
            print(f"❌ Surveyor login failed: {surveyor_login.status_code}")
            print(surveyor_login.text)
            return
        
        surveyor_data = surveyor_login.json()
        surveyor_token = surveyor_data["access_token"]
        surveyor_id = surveyor_data["user"]["id"]
        surveyor_name = surveyor_data["user"]["name"]
        
        print(f"✅ Logged in as: {surveyor_name}")
        print(f"   User ID: {surveyor_id}")
        print()
        
        # Step 2: Submit a new issue
        print("📝 STEP 2: Submit New Issue")
        print("-" * 80)
        
        timestamp = datetime.now().strftime("%H:%M:%S")
        issue_data = {
            "latitude": "19.0298",
            "longitude": "73.0164",
            "issue_type": "road_damage",
            "title": f"Test Issue submitted at {timestamp}",
            "description": f"This is a test issue to verify full workflow. Created at {timestamp}",
            "address": "Test Location, Navi Mumbai"
        }
        
        headers = {"Authorization": f"Bearer {surveyor_token}"}
        submit_response = await client.post(
            f"{BASE_URL}/issues/",
            data=issue_data,  # Use data instead of json for form data
            headers=headers
        )
        
        if submit_response.status_code != 201:
            print(f"❌ Issue submission failed: {submit_response.status_code}")
            print(submit_response.text)
            return
        
        issue = submit_response.json()
        tracking_id = issue["tracking_id"]
        issue_ward_id = issue.get("ward_id")
        
        print(f"✅ Issue created successfully!")
        print(f"   Tracking ID: {tracking_id}")
        print(f"   Title: {issue['title']}")
        print(f"   Ward ID: {issue_ward_id}")
        print(f"   Status: {issue['status']}")
        print()
        
        # Step 3: Check surveyor dashboard
        print("👷 STEP 3: Check Surveyor Dashboard (/issues/my/reports)")
        print("-" * 80)
        
        reports_response = await client.get(
            f"{BASE_URL}/issues/my/reports",
            headers=headers
        )
        
        if reports_response.status_code == 200:
            reports_data = reports_response.json()
            reports = reports_data.get("items", [])
            found_in_surveyor = any(r["tracking_id"] == tracking_id for r in reports)
            
            if found_in_surveyor:
                print(f"✅ Issue FOUND in surveyor's reports!")
                print(f"   Total reports: {reports_data.get('total', 0)}")
            else:
                print(f"❌ Issue NOT FOUND in surveyor's reports")
                print(f"   Total reports: {reports_data.get('total', 0)}")
                if reports:
                    print(f"   Latest report: {reports[0]['tracking_id']}")
        else:
            print(f"❌ Failed to fetch surveyor reports: {reports_response.status_code}")
        
        print()
        
        # Step 4: Find the engineer for this ward and check their dashboard
        print("🔧 STEP 4: Check Engineer Dashboard (/issues/my/tasks)")
        print("-" * 80)
        
        found_in_engineer = False
        
        if issue_ward_id:
            # We know the engineer for Ward 98 - use that directly
            engineer_email = "engineer.nm098_97@civiclens.com"
            
            print(f"   Issue Ward ID: {issue_ward_id}")
            print(f"   Testing with Engineer: {engineer_email}")
            print()
            
            # Login as engineer
            engineer_login = await client.post(
                f"{BASE_URL}/auth/login/engineer",
                json={"email": engineer_email, "password": "demo123"}
            )
            
            if engineer_login.status_code == 200:
                engineer_data = engineer_login.json()
                engineer_token = engineer_data["access_token"]
                engineer_name = engineer_data["user"]["name"]
                engineer_ward_id = engineer_data["user"].get("assigned_ward_id")
                
                print(f"✅ Logged in as: {engineer_name}")
                print(f"   Engineer's Ward ID: {engineer_ward_id}")
                print()
                
                # Check engineer's tasks
                tasks_headers = {"Authorization": f"Bearer {engineer_token}"}
                tasks_response = await client.get(
                    f"{BASE_URL}/issues/my/tasks",
                    headers=tasks_headers
                )
                
                if tasks_response.status_code == 200:
                    tasks = tasks_response.json()
                    found_in_engineer = any(t["tracking_id"] == tracking_id for t in tasks)
                    
                    if found_in_engineer:
                        print(f"✅ Issue FOUND in engineer's tasks!")
                        print(f"   Total tasks: {len(tasks)}")
                    else:
                        print(f"❌ Issue NOT FOUND in engineer's tasks")
                        print(f"   Total tasks: {len(tasks)}")
                        if tasks:
                            print(f"   Latest task: {tasks[0]['tracking_id']} (Ward: {tasks[0].get('ward_id')})")
                        
                        # Debug info
                        print(f"\n   🔍 Debug Info:")
                        print(f"   Issue Ward ID: {issue_ward_id}")
                        print(f"   Engineer Ward ID: {engineer_ward_id}")
                        print(f"   Match: {issue_ward_id == engineer_ward_id}")
                else:
                    print(f"❌ Failed to fetch engineer tasks: {tasks_response.status_code}")
                    print(tasks_response.text)
            else:
                print(f"❌ Engineer login failed: {engineer_login.status_code}")
        else:
            print("⚠️ Issue has no ward_id assigned!")
        
        print()
        
        # Step 5: Check main dashboard
        print("📊 STEP 5: Check Main Dashboard (/issues/)")
        print("-" * 80)
        
        dashboard_response = await client.get(f"{BASE_URL}/issues/?per_page=50")
        
        if dashboard_response.status_code == 200:
            dashboard_data = dashboard_response.json()
            dashboard_items = dashboard_data.get("items", [])
            found_in_dashboard = any(i["tracking_id"] == tracking_id for i in dashboard_items)
            
            if found_in_dashboard:
                print(f"✅ Issue FOUND in main dashboard!")
                print(f"   Total issues: {dashboard_data.get('total', 0)}")
            else:
                print(f"❌ Issue NOT FOUND in main dashboard")
                print(f"   Total issues: {dashboard_data.get('total', 0)}")
                if dashboard_items:
                    print(f"   Latest issue: {dashboard_items[0]['tracking_id']}")
        else:
            print(f"❌ Failed to fetch dashboard: {dashboard_response.status_code}")
        
        print()
        print("=" * 80)
        print("📋 SUMMARY")
        print("=" * 80)
        print(f"Issue Tracking ID: {tracking_id}")
        print(f"Surveyor Dashboard: {'✅ VISIBLE' if found_in_surveyor else '❌ NOT VISIBLE'}")
        print(f"Engineer Dashboard: {'✅ VISIBLE' if found_in_engineer else '❌ NOT VISIBLE'}")
        print(f"Main Dashboard: {'✅ VISIBLE' if found_in_dashboard else '❌ NOT VISIBLE'}")
        print("=" * 80)

asyncio.run(test_complete_workflow())
