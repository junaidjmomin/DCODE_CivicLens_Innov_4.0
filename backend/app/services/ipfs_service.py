"""
CivicLens IPFS Service - Pinata Integration

Handles decentralized storage of issue images and metadata.
"""

import os
import json
import httpx
from typing import Optional, Dict, Any
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from backend/.env
BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
ENV_PATH = BACKEND_DIR / ".env"
load_dotenv(ENV_PATH)

PINATA_API_KEY = os.getenv("PINATA_API_KEY", "")
PINATA_SECRET_KEY = os.getenv("PINATA_SECRET_KEY", "")
IPFS_GATEWAY = os.getenv("IPFS_GATEWAY", "https://gateway.pinata.cloud/ipfs/")

PINATA_API_URL = "https://api.pinata.cloud"


def get_pinata_headers() -> Dict[str, str]:
    """Get Pinata authentication headers."""
    return {
        "pinata_api_key": PINATA_API_KEY,
        "pinata_secret_api_key": PINATA_SECRET_KEY
    }


async def upload_json_to_ipfs(data: Dict[str, Any], name: str = "civiclens_data") -> Optional[str]:
    """
    Upload JSON data to IPFS via Pinata.
    Returns the IPFS hash (CID).
    """
    if not PINATA_API_KEY or not PINATA_SECRET_KEY:
        print("⚠️ Pinata not configured - skipping IPFS upload")
        return None
    
    try:
        pinata_body = {
            "pinataContent": data,
            "pinataMetadata": {
                "name": name,
                "keyvalues": {
                    "app": "civiclens",
                    "timestamp": datetime.utcnow().isoformat()
                }
            }
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PINATA_API_URL}/pinning/pinJSONToIPFS",
                json=pinata_body,
                headers={
                    **get_pinata_headers(),
                    "Content-Type": "application/json"
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                ipfs_hash = result.get("IpfsHash")
                print(f"✅ Uploaded to IPFS: {ipfs_hash}")
                return ipfs_hash
            else:
                print(f"❌ Pinata error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ IPFS upload error: {e}")
        return None


async def upload_file_to_ipfs(file_bytes: bytes, filename: str) -> Optional[str]:
    """
    Upload a file (image) to IPFS via Pinata.
    Returns the IPFS hash (CID).
    """
    if not PINATA_API_KEY or not PINATA_SECRET_KEY:
        print("⚠️ Pinata not configured - skipping file upload")
        return None
    
    try:
        files = {
            "file": (filename, file_bytes)
        }
        
        pinata_metadata = json.dumps({
            "name": filename,
            "keyvalues": {
                "app": "civiclens",
                "type": "issue_image",
                "timestamp": datetime.utcnow().isoformat()
            }
        })
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{PINATA_API_URL}/pinning/pinFileToIPFS",
                files=files,
                data={"pinataMetadata": pinata_metadata},
                headers=get_pinata_headers(),
                timeout=60.0
            )
            
            if response.status_code == 200:
                result = response.json()
                ipfs_hash = result.get("IpfsHash")
                print(f"✅ File uploaded to IPFS: {ipfs_hash}")
                return ipfs_hash
            else:
                print(f"❌ Pinata file error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        print(f"❌ IPFS file upload error: {e}")
        return None


async def upload_issue_to_ipfs(
    tracking_id: str,
    issue_type: str,
    description: str,
    latitude: float,
    longitude: float,
    image_data: bytes = None,
    ai_analysis: Dict = None
) -> Optional[Dict[str, str]]:
    """
    Upload complete issue data and image to IPFS.
    Returns dict with metadata_hash and image_hash.
    """
    result = {}
    
    # Upload image first if provided
    if image_data:
        image_hash = await upload_file_to_ipfs(
            image_data, 
            f"{tracking_id}_image.jpg"
        )
        if image_hash:
            result["image_hash"] = image_hash
            result["image_url"] = f"{IPFS_GATEWAY}{image_hash}"
    
    # Create metadata
    metadata = {
        "tracking_id": tracking_id,
        "issue_type": issue_type,
        "description": description,
        "location": {
            "latitude": latitude,
            "longitude": longitude
        },
        "ai_analysis": ai_analysis or {},
        "image_ipfs": result.get("image_hash"),
        "timestamp": datetime.utcnow().isoformat(),
        "version": "1.0"
    }
    
    # Upload metadata
    metadata_hash = await upload_json_to_ipfs(
        metadata,
        f"civiclens_issue_{tracking_id}"
    )
    
    if metadata_hash:
        result["metadata_hash"] = metadata_hash
        result["metadata_url"] = f"{IPFS_GATEWAY}{metadata_hash}"
    
    return result if result else None


def get_ipfs_url(ipfs_hash: str) -> str:
    """Convert IPFS hash to gateway URL."""
    return f"{IPFS_GATEWAY}{ipfs_hash}"


def is_ipfs_configured() -> bool:
    """Check if IPFS/Pinata is configured."""
    return bool(PINATA_API_KEY and PINATA_SECRET_KEY)
