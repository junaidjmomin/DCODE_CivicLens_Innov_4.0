#!/usr/bin/env python3
"""
Test Classification with Image
"""

import asyncio
import httpx
import os

async def test_with_image():
    base_url = 'http://localhost:8000'
    
    # Login
    login_data = {'email': 'test@example.com', 'password': 'testpass123'}
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        login_response = await client.post(f'{base_url}/api/v1/auth/login', json=login_data, headers={'Content-Type': 'application/json'})
        
        if login_response.status_code == 200:
            token = login_response.json().get('access_token')
            headers = {'Authorization': f'Bearer {token}'}
            
            # Test with image and explicit type
            data = {
                'title': 'Garbage overflow with image',
                'latitude': '19.0760',
                'longitude': '72.8777',
                'description': 'Large amount of garbage scattered around',
                'issue_type': 'garbage_overflow'
            }
            
            # Load test image
            image_path = 'backend/uploads/CL-2026-AD2NTS/500px-Vuilnis_bij_Essent_Milieu.jpg'
            files = {}
            if os.path.exists(image_path):
                with open(image_path, 'rb') as f:
                    files['images'] = ('test_image.jpg', f.read(), 'image/jpeg')
                print('Image loaded')
            
            response = await client.post(f'{base_url}/api/v1/issues/', data=data, files=files, headers=headers)
            
            if response.status_code == 201:
                result = response.json()
                tracking_id = result['tracking_id']
                issue_type = result['issue_type']
                ai_analysis = result['ai_analysis']
                ai_provider = ai_analysis.get('ai_provider', 'unknown')
                ai_detected = ai_analysis.get('detected_type', 'unknown')
                confidence = ai_analysis.get('confidence', 'unknown')
                
                print(f'SUCCESS: {tracking_id}')
                print(f'Final Type: {issue_type}')
                print(f'AI Provider: {ai_provider}')
                print(f'AI Detected: {ai_detected}')
                print(f'AI Confidence: {confidence}')
                
                # Test without explicit type but with image (should use AI)
                print('\n--- Testing with image but no explicit type ---')
                data2 = {
                    'title': 'Garbage overflow issue',
                    'latitude': '19.0760',
                    'longitude': '72.8777',
                    'description': 'Large amount of garbage scattered around'
                    # No issue_type specified
                }
                
                # Reload image
                files2 = {}
                if os.path.exists(image_path):
                    with open(image_path, 'rb') as f:
                        files2['images'] = ('test_image2.jpg', f.read(), 'image/jpeg')
                
                response2 = await client.post(f'{base_url}/api/v1/issues/', data=data2, files=files2, headers=headers)
                
                if response2.status_code == 201:
                    result2 = response2.json()
                    tracking_id2 = result2['tracking_id']
                    issue_type2 = result2['issue_type']
                    ai_analysis2 = result2['ai_analysis']
                    ai_provider2 = ai_analysis2.get('ai_provider', 'unknown')
                    ai_detected2 = ai_analysis2.get('detected_type', 'unknown')
                    confidence2 = ai_analysis2.get('confidence', 'unknown')
                    
                    print(f'SUCCESS: {tracking_id2}')
                    print(f'Final Type: {issue_type2}')
                    print(f'AI Provider: {ai_provider2}')
                    print(f'AI Detected: {ai_detected2}')
                    print(f'AI Confidence: {confidence2}')
                else:
                    print(f'FAILED: {response2.status_code} - {response2.text}')
                    
            else:
                print(f'FAILED: {response.status_code} - {response.text}')
        else:
            print('Login failed')

if __name__ == "__main__":
    asyncio.run(test_with_image())