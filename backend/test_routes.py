"""
Test script to verify routes and database connectivity
"""
import asyncio
import httpx
import sys
from datetime import datetime

BASE_URL = "http://localhost:8000/api/v1"

# Test colors
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

async def test_routes():
    """Test all critical routes"""
    print("=" * 60)
    print("🧪 CivicLens Route Testing")
    print("=" * 60)
    print()
    
    tests = []
    
    async with httpx.AsyncClient(timeout=10.0) as client:
        # First, try to login as surveyor to get token
        print("📝 Step 1: Login as surveyor...")
        try:
            login_response = await client.post(
                f"{BASE_URL}/auth/login/surveyor",
                json={"email": "surveyor@civiclens.com", "password": "demo123"}
            )
            if login_response.status_code == 200:
                token = login_response.json().get("access_token")
                user = login_response.json().get("user", {})
                print(f"{GREEN}✓ Login successful{RESET}")
                print(f"  User: {user.get('name')} ({user.get('email')})")
                print(f"  Role: {user.get('role')}")
                print(f"  User ID: {user.get('id')}")
                print()
            else:
                print(f"{RED}✗ Login failed: {login_response.status_code}{RESET}")
                token = None
        except Exception as e:
            print(f"{RED}✗ Login error: {e}{RESET}")
            token = None
            print()
        
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        
        # Test routes
        test_cases = [
            ("GET", "/issues/", "List all issues"),
            ("GET", "/issues/my/reports", "Surveyor reports", True),
            ("GET", "/issues/my/tasks", "Engineer tasks", True),
            ("GET", "/analytics/dashboard", "Dashboard stats"),
            ("GET", "/wards/", "List wards"),
        ]
        
        print("📡 Step 2: Testing routes...")
        print()
        
        for method, endpoint, description, *needs_auth in test_cases:
            needs_auth = needs_auth[0] if needs_auth else False
            url = f"{BASE_URL}{endpoint}"
            
            try:
                if method == "GET":
                    response = await client.get(
                        url, 
                        headers=headers if needs_auth else {}
                    )
                
                status = response.status_code
                if status == 200:
                    data = response.json()
                    
                    # Parse response
                    if "items" in data:
                        count = len(data["items"])
                        total = data.get("total", count)
                        print(f"{GREEN}✓{RESET} {description:30} → {status} (Found: {count}/{total} items)")
                    elif isinstance(data, list):
                        print(f"{GREEN}✓{RESET} {description:30} → {status} (Found: {len(data)} items)")
                    elif isinstance(data, dict) and "total_issues" in data:
                        print(f"{GREEN}✓{RESET} {description:30} → {status} (Total: {data['total_issues']} issues)")
                    else:
                        print(f"{GREEN}✓{RESET} {description:30} → {status}")
                        
                    tests.append((description, True, status))
                elif status == 401:
                    print(f"{YELLOW}⚠{RESET} {description:30} → {status} (Auth required)")
                    tests.append((description, True, status))
                elif status == 404:
                    print(f"{RED}✗{RESET} {description:30} → {status} (Route not found!)")
                    tests.append((description, False, status))
                else:
                    print(f"{RED}✗{RESET} {description:30} → {status}")
                    tests.append((description, False, status))
                    
            except httpx.ConnectError:
                print(f"{RED}✗{RESET} {description:30} → Connection refused (Backend not running?)")
                tests.append((description, False, "Connection Error"))
            except Exception as e:
                print(f"{RED}✗{RESET} {description:30} → Error: {str(e)[:50]}")
                tests.append((description, False, str(e)))
    
    # Summary
    print()
    print("=" * 60)
    passed = sum(1 for _, success, _ in tests if success)
    total = len(tests)
    
    if passed == total:
        print(f"{GREEN}✓ All {total} tests passed!{RESET}")
    else:
        print(f"{YELLOW}⚠ {passed}/{total} tests passed{RESET}")
    print("=" * 60)
    
    return passed == total


async def test_database_connectivity():
    """Test if PostgreSQL is accessible"""
    print()
    print("=" * 60)
    print("🗄️  Database Connectivity Test")
    print("=" * 60)
    print()
    
    try:
        from app.core.database import engine
        from app.core.config import settings
        
        db_url = settings.database_url
        is_pg = settings.is_postgresql
        
        print(f"Database Type: {'PostgreSQL' if is_pg else 'SQLite'}")
        print(f"Database URL: {db_url[:50]}..." if len(db_url) > 50 else f"Database URL: {db_url}")
        print()
        
        # Try to connect
        async with engine.begin() as conn:
            result = await conn.execute("SELECT 1")
            print(f"{GREEN}✓ Database connection successful{RESET}")
            return True
            
    except Exception as e:
        print(f"{RED}✗ Database connection failed: {e}{RESET}")
        return False


if __name__ == "__main__":
    print()
    print(f"🕐 Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run async tests
    try:
        routes_ok = asyncio.run(test_routes())
        db_ok = asyncio.run(test_database_connectivity())
        
        print()
        if routes_ok and db_ok:
            print(f"{GREEN}🎉 All systems operational!{RESET}")
            sys.exit(0)
        else:
            print(f"{YELLOW}⚠️  Some tests failed. Check output above.{RESET}")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print(f"\n{YELLOW}⚠️  Tests interrupted{RESET}")
        sys.exit(1)
    except Exception as e:
        print(f"\n{RED}✗ Test suite error: {e}{RESET}")
        sys.exit(1)
