#!/usr/bin/env python3
"""
Check Gemini API Quota Status
"""

import asyncio
import httpx
import os
from dotenv import load_dotenv
load_dotenv('backend/.env')

async def check_gemini_quota():
    api_key = os.getenv('GEMINI_API_KEY')
    
    if not api_key:
        print('No API key found')
        return
    
    try:
        async with httpx.AsyncClient() as client:
            url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}'
            payload = {
                'contents': [{
                    'parts': [{'text': 'Hello'}]
                }]
            }
            
            response = await client.post(url, json=payload, timeout=10.0)
            print(f'Gemini API Status: {response.status_code}')
            
            if response.status_code == 429:
                print('❌ Quota exceeded - API is rate limited')
                result = response.json()
                error = result.get('error', {})
                message = error.get('message', 'Unknown error')
                print(f'Message: {message}')
            elif response.status_code == 200:
                print('✅ API is working normally')
            else:
                print(f'❌ API error: {response.text}')
                
    except Exception as e:
        print(f'❌ Exception: {e}')

if __name__ == "__main__":
    asyncio.run(check_gemini_quota())