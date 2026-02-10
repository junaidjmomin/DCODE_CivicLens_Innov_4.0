"""Quick check of ward issue statuses."""
import json, sys

data = json.load(sys.stdin)
for i in data:
    print(f"{i['tracking_id']}: status={i['status']}, type={i['issue_type']}")
