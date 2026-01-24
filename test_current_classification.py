#!/usr/bin/env python3
"""
Test Current Classification Issue
"""

import asyncio
import httpx

async def test_issue_submission_with_type():
    base_url = 'http://localhost:8000'
    
    # Login
    login_data = {'email': 'test@example.com', 'password': 'testpass123'}
    
    async with httpx.AsyncClient(timeout=30.0) as client:
        login_response = await client.post(f'{base_url}/api/v1/auth/login', json=login_data, headers={'Content-Type': 'application/json'})
        
        if login_response.status_code == 200:
            token = login_response.json().get('access_token')
            headers = {'Authorization': f'Bearer {token}'}
            
            # Test with explicit garbage_overflow type
            data = {
                'title': 'Garbage overflow issue',
                'latitude': '19.0760',
                'longitude': '72.8777',
                'description': 'Large amount of garbage scattered around',
                'issue_type': 'garbage_overflow'  # Explicitly set
            }
            
            response = await client.post(f'{base_url}/api/v1/issues/', data=data, headers=headers)
            
            if response.status_code == 201:
                result = response.json()
                tracking_id = result['tracking_id']
                issue_type = result['issue_type']
                ai_provider = result['ai_analysis'].get('ai_provider', 'unknown')
                ai_detected = result['ai_analysis'].get('detected_type', 'unknown')
                
                print(f'SUCCESS: {tracking_id}')
                print(f'Final Type: {issue_type}')
                print(f'AI Provider: {ai_provider}')
                print(f'AI Detected: {ai_detected}')
                
                # Test without explicit type (should use AI)
                print('\n--- Testing without explicit type ---')
                data2 = {
                    'title': 'Garbage overflow issue',
                    'latitude': '19.0760',
                    'longitude': '72.8777',
                    'description': 'Large amount of garbage scattered around'
                    # No issue_type specified
                }
                
                response2 = await client.post(f'{base_url}/api/v1/issues/', data=data2, headers=headers)
                
                if response2.status_code == 201:
                    result2 = response2.json()
                    tracking_id2 = result2['tracking_id']
                    issue_type2 = result2['issue_type']
                    ai_provider2 = result2['ai_analysis'].get('ai_provider', 'unknown')
                    ai_detected2 = result2['ai_analysis'].get('detected_type', 'unknown')
                    
                    print(f'SUCCESS: {tracking_id2}')
                    print(f'Final Type: {issue_type2}')
                    print(f'AI Provider: {ai_provider2}')
                    print(f'AI Detected: {ai_detected2}')
                else:
                    print(f'FAILED: {response2.status_code} - {response2.text}')
                    
            else:
                print(f'FAILED: {response.status_code} - {response.text}')
        else:
            print('Login failed')

if __name__ == "__main__":
    asyncio.run(test_issue_submission_with_type())