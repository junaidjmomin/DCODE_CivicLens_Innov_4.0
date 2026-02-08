
import asyncio
from app.services.duplicate_detection import PerceptualHasher
from datetime import datetime

async def test_duplicate_system():
    print("🧪 Testing Duplicate Detection System...")
    hasher = PerceptualHasher()
    
    # Simulate an image (just bytes since we don't have imagehash working perfectly in this env yet)
    # The hasher will fallback to MD5
    image_a = b"dummy_image_data_1"
    image_b = b"dummy_image_data_1" # Exact duplicate
    image_c = b"different_image_data" # Not a duplicate
    
    loc_a = (19.0760, 72.8777)
    loc_b = (19.0761, 72.8778) # Very close to loc_a (~15 meters)
    loc_c = (19.1000, 72.9000) # Far from loc_a
    
    # 1. Register an issue
    print("\n1. Registering initial issue...")
    hasher.register_issue(
        image_bytes=image_a,
        issue_id="issue_1",
        tracking_id="CL-TEST-001",
        issue_type="pothole",
        status="reported",
        location=loc_a
    )
    print("   Registered CL-TEST-001 at", loc_a)
    
    # 2. Check for exact duplicate at same location
    print("\n2. Checking for exact duplicate at nearby location...")
    result = await hasher.find_duplicates(
        image_bytes=image_b,
        location=loc_b,
        similarity_threshold=90.0,
        distance_threshold=100.0
    )
    
    if result["is_duplicate"]:
        print(f"   ✅ SUCCESS: Duplicate detected!")
        print(f"   Match: {result['existing_issue']['tracking_id']}")
        print(f"   Similarity: {result['similarity']}%")
        print(f"   Distance: {result['existing_issue']['distance_meters']}m")
    else:
        print("   ❌ FAILURE: Duplicate not detected")
        
    # 3. Check for different image at same location
    print("\n3. Checking for different image at same location...")
    result = await hasher.find_duplicates(
        image_bytes=image_c,
        location=loc_b
    )
    if not result["is_duplicate"]:
        print("   ✅ SUCCESS: Correctly ignored different image even if nearby")
    else:
        print("   ❌ FAILURE: Incorrectly flagged different image as duplicate")

    # 4. Check for same image at far location
    print("\n4. Checking for same image at far location...")
    result = await hasher.find_duplicates(
        image_bytes=image_b,
        location=loc_c
    )
    if not result["is_duplicate"]:
        print("   ✅ SUCCESS: Correctly ignored same image if too far away")
    else:
       print("   ❌ FAILURE: Incorrectly flagged distant duplicate")

if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.getcwd())
    asyncio.run(test_duplicate_system())
