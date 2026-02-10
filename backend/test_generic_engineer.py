import requests
base = 'http://localhost:8000/api/v1'

# Login as generic engineer
r = requests.post(f'{base}/auth/login/engineer', json={'email': 'engineer@civiclens.com', 'password': 'engineer123'})
print(f'Login: {r.status_code}')
data = r.json()
token = data.get('access_token')
user = data.get('user', {})
print(f'Role: {user.get("role")}')
print(f'Ward: {user.get("ward")}')

# Try ward endpoint
ward_id = '5939841a-fdc4-4c6d-a5e4-efb8409060b0'
r2 = requests.get(f'{base}/issues/ward/{ward_id}', headers={'Authorization': f'Bearer {token}'})
print(f'\nWard issues: {r2.status_code}')
if r2.status_code == 200:
    print(f'Count: {len(r2.json())}')
else:
    print(f'Error: {r2.text}')

# Try my/tasks
r3 = requests.get(f'{base}/issues/my/tasks', headers={'Authorization': f'Bearer {token}'})
print(f'\nMy tasks: {r3.status_code}')
if r3.status_code == 200:
    print(f'Count: {len(r3.json())}')
else:
    print(f'Error: {r3.text}')
