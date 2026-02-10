import requests
base = 'http://localhost:8000/api/v1'

# Try different passwords for the generic engineer account
for pw in ['demo123', 'engineer123', 'password', 'password123', 'test123']:
    r = requests.post(f'{base}/auth/login/engineer', json={'email': 'engineer@civiclens.com', 'password': pw})
    print(f'  {pw}: {r.status_code}')
    if r.status_code == 200:
        print(f'  Found it!')
        break

# Also check what role this user has in the DB by trying surveyor login
r2 = requests.post(f'{base}/auth/login/surveyor', json={'email': 'engineer@civiclens.com', 'password': 'demo123'})
print(f'\nSurveyor login with engineer email: {r2.status_code}')

r3 = requests.post(f'{base}/auth/login/surveyor', json={'email': 'engineer@civiclens.com', 'password': 'engineer123'})
print(f'Surveyor login with engineer123: {r3.status_code}')
