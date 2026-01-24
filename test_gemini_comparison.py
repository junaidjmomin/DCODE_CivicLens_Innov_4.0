#!/usr/bin/env python3
"""
Test Gemini Multi-Image Comparison Directly
"""

import asyncio
import os
import sys
import base64
import httpx
from pathlib import Path
sys.path.append('backend')
from dotenv import load_dotenv
load_dotenv('backend/.env')

async def test_gemini_comparison():
    api_key = os.getenv('GEMINI_API_KEY')
    
    if not api_key:
        print("❌ No Gemini API key found")
        return
    
    # Load test image
    image_path = 'backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg'
    if not os.path.exists(image_path):
        print("❌ Test image not found")
        return
    
    with open(image_path, 'rb') as f:
        image_data = f.read()
    
    image_base64 = base64.b64encode(image_data).decode('utf-8')
    
    # Simple comparison prompt
    comparison_prompt = """Compare these two images and respond with JSON:
{
  "resolved": boolean,
  "resolution_confidence": float (0.0-1.0),
  "technical_assessment": "detailed explanation",
  "quality_score": integer (1-10),
  "visual_consistency": boolean
}"""
    
    try:
        async with httpx.AsyncClient() as client:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {"text": comparison_prompt},
                            {"text": "Compare these two images (they are identical for testing):"},
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": image_base64
                                }
                            },
                            {
                                "inline_data": {
                                    "mime_type": "image/jpeg",
                                    "data": image_base64
                                }
                            }
                        ]
                    }
                ]
            }
            
            print("🔍 Testing Gemini multi-image comparison...")
            response = await client.post(
                url,
                json=payload,
                headers={"Content-Type": "application/json"},
                timeout=30.0
            )
            
            print(f"📊 Response Status: {response.status_code}")
            
            if response.status_code == 200:
                result = response.json()
                content = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                
                print(f"📝 Raw Response: {content}")
                
                # Try to parse JSON
                import json
                try:
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    
                    parsed = json.loads(content.strip())
                    print(f"✅ Parsed JSON:")
                    print(f"   Resolved: {parsed.get('resolved', 'N/A')}")
                    print(f"   Confidence: {parsed.get('resolution_confidence', 'N/A')}")
                    print(f"   Visual Consistency: {parsed.get('visual_consistency', 'N/A')}")
                    print(f"   Assessment: {parsed.get('technical_assessment', 'N/A')[:100]}...")
                    
                except json.JSONDecodeError as e:
                    print(f"❌ JSON Parse Error: {e}")
                    print(f"Content: {content}")
                    
            else:
                print(f"❌ API Error: {response.status_code}")
                print(f"Response: {response.text}")
                
    except Exception as e:
        print(f"❌ Exception: {e}")

if __name__ == "__main__":
    asyncio.run(test_gemini_comparison())