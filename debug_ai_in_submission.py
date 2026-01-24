#!/usr/bin/env python3
"""
Debug AI Analysis in Issue Submission
"""

import asyncio
import os
import sys
import base64
from pathlib import Path
sys.path.append('backend')
from dotenv import load_dotenv
load_dotenv('backend/.env')

async def debug_ai_analysis():
    from backend.app.services.ai_vision import analyze_civic_issue
    
    # Test the exact same way as in issue submission
    image_path = 'backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg'
    
    if os.path.exists(image_path):
        # Read image the same way as in the endpoint
        with open(image_path, 'rb') as f:
            content = f.read()
        
        # Process image the same way as in the endpoint
        from PIL import Image
        import io
        
        try:
            img = Image.open(io.BytesIO(content))
            print(f'Image size: {img.width}x{img.height}')
            
            if img.width > 2048 or img.height > 2048:
                img.thumbnail((2048, 2048))
                buf = io.BytesIO()
                img.save(buf, format=img.format or 'JPEG', quality=85)
                image_data = buf.getvalue()
                print('Image resized')
            else:
                image_data = content
                print('Image used as-is')
            
            print(f'Image data size: {len(image_data)} bytes')
            
            # Call AI analysis exactly as in the endpoint
            print('Calling analyze_civic_issue...')
            result = await analyze_civic_issue(
                image_data=image_data,
                description='Large amount of garbage scattered around',
                location=(19.0760, 72.8777)
            )
            
            print('AI Analysis Result:')
            print(f'  Detected Type: {result.get("detected_type", "N/A")}')
            print(f'  Confidence: {result.get("confidence", "N/A")}')
            print(f'  Provider: {result.get("ai_provider", "N/A")}')
            print(f'  Description: {result.get("description", "N/A")[:100]}...')
            
        except Exception as e:
            print(f'Image processing error: {e}')
            
    else:
        print('Test image not found')

if __name__ == "__main__":
    asyncio.run(debug_ai_analysis())