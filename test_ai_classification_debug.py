#!/usr/bin/env python3
"""
Debug AI Classification Issues

This script tests the AI classification system to see why issues are being classified as "OTHER".
"""

import asyncio
import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.app.services.ai_vision import analyze_civic_issue

async def test_ai_classification():
    """Test AI classification with different scenarios."""
    print("🔍 Testing AI Classification System")
    print("=" * 40)
    
    # Test scenarios
    test_cases = [
        {
            "description": "Overflowing garbage bin with waste scattered around",
            "expected": "garbage_overflow",
            "image_path": "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg"
        },
        {
            "description": "Large pothole in the road causing traffic issues",
            "expected": "pothole",
            "image_path": None
        },
        {
            "description": "Broken street light not working at night",
            "expected": "broken_streetlight", 
            "image_path": None
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n🧪 Test Case {i}: {test_case['description']}")
        print(f"   Expected: {test_case['expected']}")
        
        # Load image if available
        image_data = None
        if test_case['image_path'] and os.path.exists(test_case['image_path']):
            with open(test_case['image_path'], 'rb') as f:
                image_data = f.read()
            print(f"   Image: Loaded ({len(image_data)} bytes)")
        else:
            print(f"   Image: None (text-only test)")
        
        try:
            # Test AI analysis
            result = await analyze_civic_issue(
                image_data=image_data,
                description=test_case['description'],
                location=(19.0760, 72.8777)  # Mumbai coordinates
            )
            
            detected_type = result.get('detected_type', 'unknown')
            confidence = result.get('confidence', 0)
            ai_provider = result.get('ai_provider', 'unknown')
            ai_description = result.get('description', 'No description')
            
            print(f"   Result: {detected_type} (confidence: {confidence})")
            print(f"   Provider: {ai_provider}")
            print(f"   AI Description: {ai_description[:100]}...")
            
            # Check if classification is correct
            if detected_type == test_case['expected']:
                print(f"   ✅ CORRECT classification!")
            elif detected_type == 'other':
                print(f"   ❌ FAILED - classified as 'other' (AI likely failed)")
            else:
                print(f"   ⚠️ INCORRECT - expected {test_case['expected']}, got {detected_type}")
                
        except Exception as e:
            print(f"   💥 ERROR: {e}")
    
    # Test environment variables
    print(f"\n🔧 Environment Check:")
    print(f"   GEMINI_API_KEY: {'✅ Set' if os.getenv('GEMINI_API_KEY') else '❌ Missing'}")
    print(f"   OPENAI_API_KEY: {'✅ Set' if os.getenv('OPENAI_API_KEY') else '❌ Missing'}")
    print(f"   GROQ_API_KEY: {'✅ Set' if os.getenv('GROQ_API_KEY') else '❌ Missing'}")

async def test_fuzzy_mapping():
    """Test the fuzzy mapping logic specifically."""
    print(f"\n🎯 Testing Fuzzy Mapping Logic")
    print("=" * 30)
    
    # Simulate AI responses that should trigger fuzzy mapping
    test_mappings = [
        {"ai_type": "other", "description": "garbage overflow near residential area", "expected": "garbage_overflow"},
        {"ai_type": "other", "description": "large pothole causing vehicle damage", "expected": "pothole"},
        {"ai_type": "other", "description": "street light not working properly", "expected": "broken_streetlight"},
        {"ai_type": "other", "description": "water leaking from pipe", "expected": "water_leakage"},
        {"ai_type": "other", "description": "road surface damaged with cracks", "expected": "road_damage"},
    ]
    
    for test in test_mappings:
        ai_detected = test["ai_type"]
        description = test["description"]
        
        # Apply the same fuzzy mapping logic from issues.py
        search_text = (ai_detected + " " + description).lower()
        
        detected_type = ai_detected
        if any(k in search_text for k in ["garbage", "trash", "waste", "debris", "refuse", "dump"]):
            detected_type = "garbage_overflow"
        elif any(k in search_text for k in ["pothole", "crater", "hole in road"]):
            detected_type = "pothole"
        elif any(k in search_text for k in ["manhole", "drain cover"]):
            detected_type = "open_manhole"
        elif any(k in search_text for k in ["light", "lamp", "street illumination"]):
            detected_type = "broken_streetlight"
        elif any(k in search_text for k in ["water", "leak", "pipe", "burst"]):
            detected_type = "water_leakage"
        elif any(k in search_text for k in ["road", "pavement", "asphalt", "cracks"]):
            detected_type = "road_damage"
        elif any(k in search_text for k in ["drain", "sewage", "clog"]):
            detected_type = "drainage_block"
        
        status = "✅ PASS" if detected_type == test["expected"] else "❌ FAIL"
        print(f"   {status} '{description}' → {detected_type}")

async def main():
    """Run all AI classification tests."""
    await test_ai_classification()
    await test_fuzzy_mapping()
    
    print(f"\n💡 Recommendations:")
    print(f"   1. Check if Gemini API key is working")
    print(f"   2. Verify network connectivity to AI providers")
    print(f"   3. Test with actual images from mobile app")
    print(f"   4. Check backend logs during issue submission")

if __name__ == "__main__":
    asyncio.run(main())