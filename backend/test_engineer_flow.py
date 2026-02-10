import requests
import json

base = 'http://localhost:8000/api/v1'

# Login as engineer
r = requests.post(f'{base}/auth/login/engineer', json={'email': 'engineer@civiclens.com', 'password': 'demo123'})
print(f'Login status: {r.status_code}')
if r.status_code == 200:
    data = r.json()
    token = data.get('access_token')
    user = data.get('user', {})
    print(f'Token: {token[:30]}...' if token else 'No token')
    print(f'User role: {user.get("role")}')
    print(f'User ward: {user.get("ward")}')
    print(f'Assigned ward ID: {user.get("assigned_ward_id")}')
    
    # Try ward endpoint
    ward_id = '5939841a-fdc4-4c6d-a5e4-efb8409060b0'
    r2 = requests.get(f'{base}/issues/ward/{ward_id}', headers={'Authorization': f'Bearer {token}'})
    print(f'\nWard issues status: {r2.status_code}')
    if r2.status_code == 200:
        issues = r2.json()
        print(f'Ward issues count: {len(issues)}')
        for i in issues[:3]:
            print(f'  - {i.get("tracking_id")}: {i.get("status")} / {i.get("issue_type")}')
    else:
        print(f'Ward issues error: {r2.text}')
        
    # Also try my/tasks
    r3 = requests.get(f'{base}/issues/my/tasks', headers={'Authorization': f'Bearer {token}'})
    print(f'\nMy tasks status: {r3.status_code}')
    if r3.status_code == 200:
        tasks = r3.json()
        print(f'My tasks count: {len(tasks)}')
    else:
        print(f'My tasks error: {r3.text}')
else:
    print(f'Login failed: {r.text}')

# Also try ward-specific engineer
print('\n--- Ward-specific engineer ---')
r4 = requests.post(f'{base}/auth/login/engineer', json={'email': 'engineer.nm098_97@civiclens.com', 'password': 'demo123'})
print(f'Login status: {r4.status_code}')
if r4.status_code == 200:
    data4 = r4.json()
    token4 = data4.get('access_token')
    user4 = data4.get('user', {})
    print(f'User role: {user4.get("role")}')
    print(f'User ward: {user4.get("ward")}')
    
    wid = '5939841a-fdc4-4c6d-a5e4-efb8409060b0'
    r5 = requests.get(f'{base}/issues/ward/{wid}', headers={'Authorization': f'Bearer {token4}'})
    print(f'Ward issues status: {r5.status_code}')
    if r5.status_code == 200:
        print(f'Ward issues count: {len(r5.json())}')
    else:
        print(f'Ward issues error: {r5.text}')
else:
    print(f'Login failed: {r4.text}')
