import requests
r = requests.get('http://localhost:8000/api/v1/issues/?limit=5')
data = r.json()
for i in data['items'][:5]:
    print(f"{i['tracking_id']}: image_urls={i['image_urls']}")
    # Check if file exists
    for url in i['image_urls']:
        if url.startswith('/uploads'):
            import os
            path = os.path.join('uploads', url.replace('/uploads/', ''))
            exists = os.path.exists(path)
            size = os.path.getsize(path) if exists else 0
            print(f"  -> {path}: exists={exists}, size={size} bytes")
        # Try fetching the image URL
        try:
            img_r = requests.get(f'http://localhost:8000{url}', timeout=5)
            print(f"  -> HTTP {img_r.status_code}, content-type={img_r.headers.get('content-type')}, size={len(img_r.content)} bytes")
        except Exception as e:
            print(f"  -> fetch error: {e}")
