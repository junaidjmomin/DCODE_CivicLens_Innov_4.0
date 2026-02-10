import requests

base = 'http://localhost:8000/api/v1'

# Simulate what Flutter does:
# 1. Login with engineer@civiclens.com
r = requests.post(f'{base}/auth/login/engineer', json={'email': 'engineer@civiclens.com', 'password': 'demo123'})
print(f'Step 1 - Login: {r.status_code}')

if r.status_code != 200:
    # 2. Try register
    r2 = requests.post(f'{base}/auth/register', json={
        'name': 'Engineer Civiclens',
        'email': 'engineer@civiclens.com',
        'password': 'demo123',
        'role': 'engineer'
    })
    print(f'Step 2 - Register: {r2.status_code} - {r2.text[:200]}')
    
    # 3. Login again
    r3 = requests.post(f'{base}/auth/login/engineer', json={'email': 'engineer@civiclens.com', 'password': 'demo123'})
    print(f'Step 3 - Login retry: {r3.status_code}')
    if r3.status_code == 200:
        data = r3.json()
        token = data.get('access_token')
        user = data.get('user', {})
        print(f'User: {user}')
        
        # 4. Now try ward endpoint with this token
        ward_id = '5939841a-fdc4-4c6d-a5e4-efb8409060b0'
        r4 = requests.get(f'{base}/issues/ward/{ward_id}', headers={'Authorization': f'Bearer {token}'})
        print(f'Step 4 - Ward issues: {r4.status_code} - {r4.text[:200]}')
    else:
        print(f'Login still failed: {r3.text}')
else:
    data = r.json()
    token = data.get('access_token')
    user = data.get('user', {})
    print(f'User: {user}')
    
    ward_id = '5939841a-fdc4-4c6d-a5e4-efb8409060b0'
    r4 = requests.get(f'{base}/issues/ward/{ward_id}', headers={'Authorization': f'Bearer {token}'})
    print(f'Ward issues: {r4.status_code} - {r4.text[:200]}')
