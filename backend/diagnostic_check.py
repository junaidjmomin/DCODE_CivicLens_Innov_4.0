"""
Comprehensive diagnostic script to check issue visibility across all platforms
"""
import asyncio
import httpx
from datetime import datetime, timedelta
from sqlalchemy import text
from app.core.database import engine
from app.core.config import settings

# Colors
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
BLUE = "\033[94m"
RESET = "\033[0m"

BASE_URL = "http://localhost:8000/api/v1"

async def check_database_direct():
    """Check database directly for recent issues"""
    print("=" * 70)
    print(f"{BLUE}📊 DIRECT DATABASE CHECK{RESET}")
    print("=" * 70)
    print()
    
    try:
        async with engine.begin() as conn:
            # Get recent issues (last 24 hours)
            query = text("""
                SELECT 
                    tracking_id,
                    reporter_id,
                    title,
                    issue_type,
                    status,
                    created_at
                FROM issues 
                ORDER BY created_at DESC 
                LIMIT 10
            """)
            
            result = await conn.execute(query)
            issues = result.fetchall()
            
            print(f"Found {len(issues)} most recent issues in database:")
            print()
            
            for i, issue in enumerate(issues, 1):
                time_ago = datetime.utcnow() - issue[5]
                minutes_ago = int(time_ago.total_seconds() / 60)
                
                if minutes_ago < 60:
                    time_str = f"{minutes_ago}m ago"
                else:
                    hours_ago = int(minutes_ago / 60)
                    time_str = f"{hours_ago}h ago"
                
                print(f"{i}. {GREEN}{issue[0]}{RESET}")
                print(f"   Reporter: {issue[1]}")
                print(f"   Type: {issue[3]}, Status: {issue[4]}")
                print(f"   Created: {time_str}")
                print()
            
            # Get reporter IDs and their roles
            print(f"{BLUE}👥 User Information:{RESET}")
            print()
            
            user_query = text("""
                SELECT id, email, role, name
                FROM users
                WHERE role IN ('surveyor', 'engineer', 'SURVEYOR', 'ENGINEER')
                ORDER BY role, email
            """)
            
            user_result = await conn.execute(user_query)
            users = user_result.fetchall()
            
            for user in users:
                print(f"  {user[2].upper()}: {user[3]} ({user[1]})")
                print(f"    ID: {user[0]}")
                
                # Count issues for this user
                count_query = text("""
                    SELECT COUNT(*) 
                    FROM issues 
                    WHERE reporter_id = :user_id
                """)
                count_result = await conn.execute(count_query, {"user_id": user[0]})
                count = count_result.scalar()
                print(f"    Total Reports: {count}")
                print()
            
            return True
            
    except Exception as e:
        print(f"{RED}✗ Database query failed: {e}{RESET}")
        return False


async def test_api_endpoints():
    """Test API endpoints with actual authentication"""
    print("=" * 70)
    print(f"{BLUE}🔌 API ENDPOINT TESTING{RESET}")
    print("=" * 70)
    print()
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        # Test Surveyor endpoints
        print(f"{YELLOW}📝 Testing Surveyor Access...{RESET}")
        try:
            login_response = await client.post(
                f"{BASE_URL}/auth/login/surveyor",
                json={"email": "surveyor@civiclens.com", "password": "demo123"}
            )
            
            if login_response.status_code == 200:
                token = login_response.json().get("access_token")
                user_id = login_response.json().get("user", {}).get("id")
                user_name = login_response.json().get("user", {}).get("name")
                
                print(f"{GREEN}✓{RESET} Logged in as: {user_name}")
                print(f"  User ID: {user_id}")
                
                # Test /issues/my/reports
                headers = {"Authorization": f"Bearer {token}"}
                reports_response = await client.get(f"{BASE_URL}/issues/my/reports", headers=headers)
                
                if reports_response.status_code == 200:
                    data = reports_response.json()
                    items = data.get("items", [])
                    total = data.get("total", 0)
                    
                    print(f"{GREEN}✓{RESET} /issues/my/reports → {len(items)}/{total} issues")
                    
                    if items:
                        print(f"\n  Latest 3 reports:")
                        for issue in items[:3]:
                            print(f"    • {issue['tracking_id']} - {issue['title'][:50]}")
                            print(f"      Status: {issue['status']}, Created: {issue['created_at'][:19]}")
                    else:
                        print(f"{YELLOW}  ⚠ No reports found for this surveyor{RESET}")
                else:
                    print(f"{RED}✗{RESET} /issues/my/reports → {reports_response.status_code}")
                    print(f"  Error: {reports_response.text[:200]}")
            else:
                print(f"{RED}✗ Surveyor login failed{RESET}")
        except Exception as e:
            print(f"{RED}✗ Surveyor test error: {e}{RESET}")
        
        print()
        
        # Test Engineer endpoints
        print(f"{YELLOW}🔧 Testing Engineer Access...{RESET}")
        try:
            # Get a ward first
            wards_response = await client.get(f"{BASE_URL}/wards/")
            if wards_response.status_code == 200:
                wards = wards_response.json()
                if wards:
                    ward = wards[0]
                    ward_code = ward['code']
                    
                    login_response = await client.post(
                        f"{BASE_URL}/auth/login/engineer",
                        json={"email": f"engineer.{ward_code.lower()}@civiclens.com", "password": "demo123"}
                    )
                    
                    if login_response.status_code == 200:
                        token = login_response.json().get("access_token")
                        user_id = login_response.json().get("user", {}).get("id")
                        user_name = login_response.json().get("user", {}).get("name")
                        ward_id = login_response.json().get("user", {}).get("ward_id")
                        
                        print(f"{GREEN}✓{RESET} Logged in as: {user_name}")
                        print(f"  User ID: {user_id}")
                        print(f"  Ward ID: {ward_id}")
                        
                        # Test /issues/my/tasks
                        headers = {"Authorization": f"Bearer {token}"}
                        tasks_response = await client.get(f"{BASE_URL}/issues/my/tasks", headers=headers)
                        
                        if tasks_response.status_code == 200:
                            tasks = tasks_response.json()
                            print(f"{GREEN}✓{RESET} /issues/my/tasks → {len(tasks)} tasks")
                            
                            if tasks:
                                print(f"\n  Latest 3 tasks:")
                                for issue in tasks[:3]:
                                    print(f"    • {issue['tracking_id']} - {issue['title'][:50]}")
                                    print(f"      Status: {issue['status']}")
                            else:
                                print(f"{YELLOW}  ⚠ No tasks found for this engineer{RESET}")
                        else:
                            print(f"{RED}✗{RESET} /issues/my/tasks → {tasks_response.status_code}")
                    else:
                        print(f"{RED}✗ Engineer login failed{RESET}")
        except Exception as e:
            print(f"{RED}✗ Engineer test error: {e}{RESET}")
        
        print()
        
        # Test Dashboard endpoints
        print(f"{YELLOW}📊 Testing Dashboard Access...{RESET}")
        try:
            # Test /issues/ (public listing)
            issues_response = await client.get(f"{BASE_URL}/issues/?per_page=5")
            
            if issues_response.status_code == 200:
                data = issues_response.json()
                items = data.get("items", [])
                total = data.get("total", 0)
                
                print(f"{GREEN}✓{RESET} /issues/ → {len(items)}/{total} issues")
                
                if items:
                    print(f"\n  Latest 3 issues:")
                    for issue in items[:3]:
                        print(f"    • {issue['tracking_id']} - {issue['title'][:50]}")
                        print(f"      Status: {issue['status']}, Priority: {issue['priority']}")
            else:
                print(f"{RED}✗{RESET} /issues/ → {issues_response.status_code}")
            
            # Test dashboard stats
            stats_response = await client.get(f"{BASE_URL}/analytics/dashboard")
            
            if stats_response.status_code == 200:
                stats = stats_response.json()
                print(f"\n{GREEN}✓{RESET} /analytics/dashboard")
                print(f"  Total Issues: {stats.get('total_issues', 0)}")
                print(f"  Pending: {stats.get('pending_issues', 0)}")
                print(f"  Critical: {stats.get('critical_issues', 0)}")
            else:
                print(f"{RED}✗{RESET} /analytics/dashboard → {stats_response.status_code}")
                
        except Exception as e:
            print(f"{RED}✗ Dashboard test error: {e}{RESET}")


async def main():
    print()
    print(f"🕐 Diagnostic started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    await check_database_direct()
    print()
    await test_api_endpoints()
    
    print()
    print("=" * 70)
    print(f"{BLUE}💡 RECOMMENDATIONS:{RESET}")
    print("=" * 70)
    print()
    print("1. Check if the issue was actually created (look at tracking_id above)")
    print("2. Verify the reporter_id matches the surveyor's user ID")
    print("3. Make sure Flutter app is connected to the same backend (port 8000)")
    print("4. Try submitting a NEW issue from Flutter to test")
    print("5. Check Flutter app logs for API errors")
    print()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print(f"\n{YELLOW}⚠️ Interrupted{RESET}")
    except Exception as e:
        print(f"\n{RED}✗ Error: {e}{RESET}")
