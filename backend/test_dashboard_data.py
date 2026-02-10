"""
Test what the dashboard API endpoint returns
"""
import asyncio
import httpx

BASE_URL = "http://localhost:8000/api/v1"

async def test_dashboard_data():
    async with httpx.AsyncClient(timeout=10.0) as client:
        print("Testing Dashboard Data Endpoints")
        print("=" * 80)
        
        # Test /issues/ endpoint (what dashboard uses)
        print("\n1. Testing /issues/ endpoint (limit=10, what dashboard fetches):")
        print("-" * 80)
        response = await client.get(f"{BASE_URL}/issues/?limit=10")
        
        if response.status_code == 200:
            data = response.json()
            items = data.get("items", [])
            total = data.get("total", 0)
            
            print(f"✓ Status: 200")
            print(f"✓ Total issues in DB: {total}")
            print(f"✓ Returned items: {len(items)}")
            print(f"\nIssues returned (with image info):")
            for i, issue in enumerate(items, 1):
                has_images = len(issue.get('image_urls', [])) > 0
                img_indicator = "📷" if has_images else "  "
                print(f"  {img_indicator} {i}. {issue['tracking_id']} - {issue['title'][:50]}")
                print(f"       Created: {issue['created_at']}, Images: {len(issue.get('image_urls', []))}")
            
            # Check how many have images (for surveyor feed)
            with_images = [i for i in items if i.get('image_urls') and len(i['image_urls']) > 0]
            print(f"\n✓ Issues with images (for surveyor feed): {len(with_images)}")
            if with_images:
                print(f"  Top 4 issues with images (what dashboard shows):")
                for i, issue in enumerate(with_images[:4], 1):
                    print(f"    {i}. {issue['tracking_id']} - {issue['title'][:40]}")
        else:
            print(f"✗ Error: {response.status_code}")
            print(response.text)

asyncio.run(test_dashboard_data())
