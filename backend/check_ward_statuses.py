"""Check what statuses the ward issues endpoint returns."""
import requests

# Login as engineer
r = requests.post("http://localhost:8000/api/v1/auth/login/engineer", json={
    "email": "engineer.nm098_97@civiclens.com",
    "password": "demo123"
})
token = r.json()["access_token"]

# Get ward issues
r = requests.get(
    "http://localhost:8000/api/v1/issues/ward/5939841a-fdc4-4c6d-a5e4-efb8409060b0",
    headers={"Authorization": f"Bearer {token}"}
)
issues = r.json()
print(f"Total issues: {len(issues)}")
print("\nStatuses:")
from collections import Counter
statuses = Counter(i["status"] for i in issues)
for s, c in statuses.most_common():
    print(f"  {s}: {c}")
print("\nAll issues:")
for i in issues:
    print(f"  {i['tracking_id']}: status={i['status']}, type={i['issue_type']}")
