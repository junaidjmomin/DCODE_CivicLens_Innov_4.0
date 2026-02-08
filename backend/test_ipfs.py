
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv
from app.services.ipfs_service import upload_json_to_ipfs, is_ipfs_configured

async def test_ipfs_connection():
    print("📦 Testing IPFS (Pinata) Integration...")
    
    if is_ipfs_configured():
        print("✅ Pinata handles detected in .env")
        
        # Try a test upload
        test_data = {
            "test": "ipfs_connection",
            "app": "CivicLens",
            "message": "This is a test to verify IPFS integration"
        }
        
        print("📤 Attempting test JSON upload...")
        ipfs_hash = await upload_json_to_ipfs(test_data, name="ConnectionTest")
        
        if ipfs_hash:
            print(f"🚀 SUCCESS! IPFS Hash: {ipfs_hash}")
            print(f"🌍 View on IPFS: https://gateway.pinata.cloud/ipfs/{ipfs_hash}")
        else:
            print("❌ Upload failed. Please check your Pinata API keys.")
    else:
        print("⚠️ Pinata NOT configured.")
        print("ℹ️ To enable IPFS, please add PINATA_API_KEY and PINATA_SECRET_KEY to backend/.env")

if __name__ == "__main__":
    # Ensure current directory is in path
    import sys
    sys.path.append(os.getcwd())
    asyncio.run(test_ipfs_connection())
