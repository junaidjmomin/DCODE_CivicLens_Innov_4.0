"""
Test engineer login and tasks
"""
import asyncio
import httpx

BASE_URL = "http://localhost:8000/api/v1"

async def test_engineer():
    async with httpx.AsyncClient(timeout=10.0) as client:
        # Try logging in as the engineer for Ward No.98 (which has recent issues)
        print("Attempting engineer login for Ward 98...")
        login_response = await client.post(
            f"{BASE_URL}/auth/login/engineer",
            json={"email": "engineer.nm098_97@civiclens.com", "password": "demo123"}
        )
        
        print(f"Login Status: {login_response.status_code}")
        
        if login_response.status_code == 200:
            login_data = login_response.json()
            token = login_data.get("access_token")
            user = login_data.get("user", {})
            
            print(f"\n✓ Logged in as: {user.get('name')}")
            print(f"  Email: {user.get('email')}")
            print(f"  User ID: {user.get('id')}")
            print(f"  assigned_ward_id: {user.get('assigned_ward_id')}")
            print(f"  ward_id: {user.get('ward_id')}")
            print(f"\n  Full user object: {user}")
            print()
            
            # Test /issues/my/tasks
            headers = {"Authorization": f"Bearer {token}"}
            tasks_response = await client.get(f"{BASE_URL}/issues/my/tasks", headers=headers)
            
            print(f"Tasks endpoint status: {tasks_response.status_code}")
            
            if tasks_response.status_code == 200:
                tasks = tasks_response.json()
                print(f"✓ /issues/my/tasks → {len(tasks)} tasks")
                
                if tasks:
                    print(f"\nTasks found:")
                    for issue in tasks[:5]:
                        print(f"  • {issue['tracking_id']} - {issue['title']}")
                        print(f"    Status: {issue['status']}, Ward: {issue.get('ward_id', 'N/A')}")
                else:
                    print("\n⚠ No tasks found for this engineer")
                    print("Expected to see issues in ward: 5939841a-fdc4-4c6d-a5e4-efb8409060b0")
            else:
                print(f"✗ Error: {tasks_response.text}")
        else:
            print(f"✗ Login failed: {login_response.text}")

asyncio.run(test_engineer())
