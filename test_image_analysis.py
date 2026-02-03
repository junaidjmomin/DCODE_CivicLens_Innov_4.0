#!/usr/bin/env python3
"""
Test script to diagnose image analysis and duplicate detection issues
"""

import sys
import asyncio
import os
from pathlib import Path
from dotenv import load_dotenv

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent / "backend"))

load_dotenv(Path(__file__).parent / "backend" / ".env")

print("=" * 80)
print("CIVICLEN IMAGE ANALYSIS & DUPLICATE DETECTION TEST")
print("=" * 80)

# ============================================================================
# TEST 1: Check Required Dependencies
# ============================================================================
print("\n[TEST 1] Checking required Python dependencies...")
print("-" * 80)

dependencies_required = {
    "pillow": "Image processing",
    "imagehash": "Perceptual hashing for duplicate detection",
    "transformers": "Hugging Face models for embeddings",
    "torch": "Deep learning framework for embeddings",
    "httpx": "Async HTTP client for AI APIs",
}

missing_deps = []
for dep, purpose in dependencies_required.items():
    try:
        __import__(dep)
        print(f"✅ {dep:20} - {purpose}")
    except ImportError as e:
        print(f"❌ {dep:20} - {purpose} [MISSING]")
        missing_deps.append(dep)

if missing_deps:
    print(f"\n⚠️  Missing dependencies: {', '.join(missing_deps)}")
    print(f"\nFix with: pip install {' '.join(missing_deps)}")
else:
    print("\n✅ All dependencies installed!")

# ============================================================================
# TEST 2: Check Environment Variables
# ============================================================================
print("\n[TEST 2] Checking API credentials...")
print("-" * 80)

api_keys = {
    "GEMINI_API_KEY": "Google Gemini Vision API",
    "OPENAI_API_KEY": "OpenAI GPT-4 Vision API",
    "HUGGINGFACE_API_KEY": "Hugging Face for embeddings",
}

missing_keys = []
for key, service in api_keys.items():
    value = os.getenv(key)
    if value:
        masked = value[:10] + "..." if len(value) > 10 else value
        print(f"✅ {key:25} - {service} [{masked}]")
    else:
        print(f"❌ {key:25} - {service} [NOT SET]")
        missing_keys.append(key)

if missing_keys:
    print(f"\n⚠️  Missing API keys: {', '.join(missing_keys)}")
else:
    print("\n✅ All API keys configured!")

# ============================================================================
# TEST 3: Test Duplicate Detection Service
# ============================================================================
print("\n[TEST 3] Testing Duplicate Detection Service...")
print("-" * 80)

try:
    from app.services.duplicate_detection import perceptual_hasher
    print("✅ Duplicate detection module imported successfully")
    
    # Test with fake image bytes
    fake_image = b'\xff\xd8\xff\xe0' + b'\x00' * 1000  # Minimal JPEG header + padding
    
    try:
        hash_result = perceptual_hasher._compute_phash(fake_image)
        print(f"✅ Perceptual hash computed: {hash_result[:16]}...")
        
        # Test find_duplicates
        async def test_find_duplicates():
            result = await perceptual_hasher.find_duplicates(
                image_bytes=fake_image,
                location=(19.0760, 72.8777)
            )
            print(f"✅ find_duplicates() works: {result}")
            return result
        
        loop = asyncio.get_event_loop()
        dup_result = loop.run_until_complete(test_find_duplicates())
        
    except Exception as e:
        print(f"❌ Duplicate detection error: {e}")
        import traceback
        traceback.print_exc()
        
except ImportError as e:
    print(f"❌ Failed to import duplicate detection: {e}")
    import traceback
    traceback.print_exc()

# ============================================================================
# TEST 4: Test Image Analysis Service
# ============================================================================
print("\n[TEST 4] Testing Image Analysis Service...")
print("-" * 80)

try:
    from app.services.ai_vision import analyze_civic_issue, analyze_with_gemini, analyze_with_openai
    print("✅ AI vision module imported successfully")
    
    # Test with fake image
    fake_image = b'\xff\xd8\xff\xe0' + b'\x00' * 1000
    
    async def test_analyze():
        try:
            result = await analyze_civic_issue(
                image_data=fake_image,
                description="Test issue",
                location=(19.0760, 72.8777)
            )
            print(f"✅ analyze_civic_issue() returned: {result}")
            return result
        except Exception as e:
            print(f"❌ analyze_civic_issue() error: {e}")
            import traceback
            traceback.print_exc()
            raise
    
    loop = asyncio.get_event_loop()
    analysis_result = loop.run_until_complete(test_analyze())
    
except ImportError as e:
    print(f"❌ Failed to import AI vision module: {e}")
    import traceback
    traceback.print_exc()

# ============================================================================
# TEST 5: Test Gemini API Directly
# ============================================================================
print("\n[TEST 5] Testing Gemini API...")
print("-" * 80)

gemini_key = os.getenv("GEMINI_API_KEY")
if not gemini_key:
    print("❌ GEMINI_API_KEY not set - skipping")
else:
    try:
        import httpx
        import base64
        
        fake_image = b'\xff\xd8\xff\xe0' + b'\x00' * 1000
        image_base64 = base64.b64encode(fake_image).decode("utf-8")
        
        async def test_gemini():
            try:
                async with httpx.AsyncClient() as client:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}"
                    
                    payload = {
                        "contents": [
                            {
                                "parts": [
                                    {"text": "Analyze this image."},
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
                    
                    response = await client.post(
                        url,
                        json=payload,
                        headers={"Content-Type": "application/json"},
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        print(f"✅ Gemini API response: {response.status_code}")
                        result = response.json()
                        print(f"✅ Response contains: {list(result.keys())}")
                    else:
                        print(f"❌ Gemini API error: {response.status_code}")
                        print(f"   Response: {response.text[:200]}")
                        
            except Exception as e:
                print(f"❌ Gemini test error: {e}")
                import traceback
                traceback.print_exc()
        
        loop = asyncio.get_event_loop()
        loop.run_until_complete(test_gemini())
        
    except ImportError as e:
        print(f"❌ Missing dependency for Gemini test: {e}")

# ============================================================================
# TEST 6: Test OpenAI API Directly
# ============================================================================
print("\n[TEST 6] Testing OpenAI API...")
print("-" * 80)

openai_key = os.getenv("OPENAI_API_KEY")
if not openai_key:
    print("❌ OPENAI_API_KEY not set - skipping")
else:
    try:
        import httpx
        import base64
        
        fake_image = b'\xff\xd8\xff\xe0' + b'\x00' * 1000
        image_base64 = base64.b64encode(fake_image).decode("utf-8")
        
        async def test_openai():
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {openai_key}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": "gpt-4o",
                            "messages": [
                                {
                                    "role": "user",
                                    "content": [
                                        {"type": "text", "text": "Describe this image."},
                                        {
                                            "type": "image_url",
                                            "image_url": {
                                                "url": f"data:image/jpeg;base64,{image_base64}"
                                            }
                                        }
                                    ]
                                }
                            ],
                            "max_tokens": 100
                        },
                        timeout=60.0
                    )
                    
                    if response.status_code == 200:
                        print(f"✅ OpenAI API response: {response.status_code}")
                        result = response.json()
                        print(f"✅ Response contains: {list(result.keys())}")
                    else:
                        print(f"❌ OpenAI API error: {response.status_code}")
                        print(f"   Response: {response.text[:200]}")
                        
            except Exception as e:
                print(f"❌ OpenAI test error: {e}")
                import traceback
                traceback.print_exc()
        
        loop = asyncio.get_event_loop()
        loop.run_until_complete(test_openai())
        
    except ImportError as e:
        print(f"❌ Missing dependency for OpenAI test: {e}")

# ============================================================================
# SUMMARY
# ============================================================================
print("\n" + "=" * 80)
print("TEST SUMMARY")
print("=" * 80)

print("""
Next steps based on test results:

1. If dependencies are missing:
   pip install imagehash transformers torch

2. If API keys are missing:
   - Get GEMINI_API_KEY from: https://makersuite.google.com/app/apikey
   - Get OPENAI_API_KEY from: https://platform.openai.com/api-keys
   - Set in backend/.env

3. If perceptual hash is failing:
   - Check that pillow and imagehash are installed
   - Ensure image bytes are valid

4. If AI analysis is failing:
   - Check API credentials are valid
   - Check network connectivity
   - Check API rate limits

5. To test the /issues/analyze endpoint:
   curl -X POST http://localhost:8000/api/v1/issues/analyze \\
     -H "Authorization: Bearer <token>" \\
     -F "file=@sample_image.jpg"
""")

print("=" * 80)
