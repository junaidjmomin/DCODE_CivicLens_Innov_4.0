#!/usr/bin/env python3
"""
Demo: Gemini 2.5 Flash Civic Issue Analysis

This script demonstrates the working Gemini 2.5 Flash integration for CivicLens.
"""

import asyncio
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv("backend/.env")

# Add backend to path
sys.path.append(str(Path(__file__).parent / "backend"))

from backend.app.services.ai_vision import analyze_civic_issue

async def demo_analysis():
    """Demonstrate Gemini 2.5 Flash analysis with a real test image."""
    print("🎯 CivicLens Gemini 2.5 Flash Demo")
    print("=" * 40)
    
    # Try to load a real test image
    test_image_paths = [
        "backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg",
        "backend/uploads/CL-2026-Y1NP07/500px-Vuilnis_bij_Essent_Milieu.jpg"
    ]
    
    test_image = None
    for path in test_image_paths:
        try:
            with open(path, "rb") as f:
                test_image = f.read()
                print(f"📸 Loaded test image: {path}")
                break
        except FileNotFoundError:
            continue
    
    if not test_image:
        print("❌ No test images found. Please upload an image to test with.")
        return None
    
    print("📸 Analyzing civic issue with Gemini 2.5 Flash...")
    
    # Analyze the issue
    result = await analyze_civic_issue(
        image_data=test_image,
        description="Overflowing garbage bin near residential area causing health hazard",
        location=(19.0760, 72.8777)  # Mumbai coordinates
    )
    
    print("\n🔍 Analysis Results:")
    print(f"   🤖 AI Provider: {result.get('ai_provider', 'N/A')}")
    print(f"   🏷️  Issue Type: {result.get('detected_type', 'N/A')}")
    print(f"   📊 Confidence: {result.get('confidence', 'N/A')}")
    print(f"   ⚠️  Severity: {result.get('severity_assessment', 'N/A')}")
    print(f"   🚨 Safety Risk: {result.get('safety_risk', 'N/A')}")
    print(f"   📅 Repair Days: {result.get('estimated_repair_days', 'N/A')}")
    print(f"   🏢 Department: {result.get('recommended_department', 'N/A')}")
    print(f"   🎯 Authenticity: {result.get('authenticity_score', 'N/A')}")
    
    if result.get('analyzed_location'):
        loc = result['analyzed_location']
        print(f"   📍 Location: {loc.get('lat', 'N/A')}, {loc.get('lng', 'N/A')}")
    
    print(f"\n📝 Description: {result.get('description', 'N/A')}")
    
    # Success indicator
    if result.get('ai_provider') == 'gemini':
        print("\n🎉 SUCCESS: Gemini 2.5 Flash successfully analyzed the civic issue!")
        print("✅ The AI vision service is working correctly with Google's latest model.")
    elif result.get('ai_provider') in ['groq', 'openai']:
        print(f"\n⚠️ FALLBACK: Used {result.get('ai_provider')} (Gemini may have failed)")
        print("🔧 Check Gemini API key and model availability.")
    else:
        print("\n❌ FAILED: All AI providers failed, using default response")
        print("🔧 Check API keys and network connectivity.")
    
    return result

if __name__ == "__main__":
    asyncio.run(demo_analysis())