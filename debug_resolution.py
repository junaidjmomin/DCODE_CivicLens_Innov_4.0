#!/usr/bin/env python3
"""
Debug Resolution AI Comparison
"""

import asyncio
import os
import sys
import base64
from pathlib import Path
sys.path.append('backend')
from dotenv import load_dotenv
load_dotenv('backend/.env')

async def debug_ai_comparison():
    from backend.app.services.ai_vision import compare_before_after
    
    # Test with same image (should show resolved=True for same location)
    image_path = 'backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg'
    if os.path.exists(image_path):
        with open(image_path, 'rb') as f:
            image_data = f.read()
        
        image_base64 = base64.b64encode(image_data).decode('utf-8')
        
        print('🔍 Testing AI comparison with identical images...')
        result = await compare_before_after(image_base64, image_base64)
        
        print(f'Resolved: {result.get("resolved", False)}')
        print(f'Confidence: {result.get("resolution_confidence", "N/A")}')
        print(f'Visual Consistency: {result.get("visual_consistency", False)}')
        print(f'Quality Score: {result.get("quality_score", "N/A")}')
        assessment = result.get("technical_assessment", "N/A")
        print(f'Assessment: {assessment[:200] if len(str(assessment)) > 200 else assessment}')
        
        # Check if we have checklist results
        checklist = result.get("checklist_results", {})
        if checklist:
            print(f'Checklist Results:')
            print(f'  Same Location: {checklist.get("same_location", "N/A")}')
            print(f'  Issue Gone: {checklist.get("issue_gone", "N/A")}')
            print(f'  Good Quality: {checklist.get("good_quality", "N/A")}')
            print(f'  Safe: {checklist.get("safe", "N/A")}')
    else:
        print('❌ Test image not found')

if __name__ == "__main__":
    asyncio.run(debug_ai_comparison())