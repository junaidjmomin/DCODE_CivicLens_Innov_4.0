"""Test engineer ward issues and image upload"""
import asyncio
import httpx

BASE = "http://localhost:8000/api/v1"

async def test():
    async with httpx.AsyncClient(timeout=15) as client:
        # Login as engineer
        resp = await client.post(f"{BASE}/auth/login", json={
            "email": "engineer.nm098_97@civiclens.com",
            "password": "demo123"
        })
        data = resp.json()
        print(f"Login status: {resp.status_code}, keys: {list(data.keys())}")
        if resp.status_code != 200:
            print(f"Login failed: {resp.text}")
            return
        
        token = data.get("token") or data.get("access_token")
        ward = data.get("ward", {})
        user = data.get("user", {})
        print(f"Engineer: {user.get('email')} | ward_id={user.get('assigned_ward_id')}")
        print(f"Engineer ward: {ward.get('name', 'N/A')} (id: {ward.get('id', 'N/A')})")
        
        headers = {"Authorization": f"Bearer {token}"}
        
        # Test /my/tasks
        resp2 = await client.get(f"{BASE}/issues/my/tasks", headers=headers)
        print(f"\n/my/tasks status: {resp2.status_code}")
        if resp2.status_code == 200:
            tasks = resp2.json()
            print(f"Tasks count: {len(tasks)}")
            for t in tasks[:3]:
                print(f"  {t['tracking_id']} | {t['status']} | ward={t.get('ward_id')}")
        else:
            print(f"Error: {resp2.text}")
        
        # Test /ward/{ward_id}
        ward_id = ward.get("id")
        if ward_id:
            resp3 = await client.get(f"{BASE}/issues/ward/{ward_id}", headers=headers)
            print(f"\n/ward/{ward_id} status: {resp3.status_code}")
            if resp3.status_code == 200:
                issues = resp3.json()
                print(f"Ward issues count: {len(issues)}")
                for i in issues[:3]:
                    print(f"  {i['tracking_id']} | {i['status']} | images={i.get('image_urls')}")
            else:
                print(f"Error: {resp3.text}")
        
        # Login as surveyor and test submit with image
        resp4 = await client.post(f"{BASE}/auth/login", json={
            "email": "surveyor@civiclens.com",
            "password": "demo123"
        })
        if resp4.status_code == 200:
            s_token = resp4.json().get("token") or resp4.json().get("access_token")
            s_headers = {"Authorization": f"Bearer {s_token}"}
            
            # Create a simple test image (1x1 red pixel PNG)
            import struct, zlib
            def make_png():
                raw = b'\x00\xff\x00\x00'  # filter byte + RGB
                compressed = zlib.compress(raw)
                
                def chunk(ctype, data):
                    c = ctype + data
                    return struct.pack('>I', len(data)) + c + struct.pack('>I', zlib.crc32(c) & 0xffffffff)
                
                return (b'\x89PNG\r\n\x1a\n' +
                        chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 2, 0, 0, 0)) +
                        chunk(b'IDAT', compressed) +
                        chunk(b'IEND', b''))
            
            png_data = make_png()
            
            # Submit issue with image
            files = {"images": ("test_upload.png", png_data, "image/png")}
            form_data = {
                "title": "Test upload with image",
                "latitude": "19.0297",
                "longitude": "73.0164",
            }
            resp5 = await client.post(f"{BASE}/issues/", headers=s_headers, data=form_data, files=files)
            print(f"\nSubmit with image status: {resp5.status_code}")
            if resp5.status_code in (200, 201):
                issue = resp5.json()
                print(f"Created: {issue.get('tracking_id')} | images={issue.get('image_urls')}")
            else:
                print(f"Error: {resp5.text[:500]}")

asyncio.run(test())
