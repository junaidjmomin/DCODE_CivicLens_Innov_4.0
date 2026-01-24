import os
import asyncio
import httpx
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")

async def test_gemini_model(model_name):
    print(f"Testing model: {model_name}...")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
    
    payload = {
        "contents": [{
            "parts": [{"text": "Hello, are you online?"}]
        }]
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers={"Content-Type": "application/json"})
        print(f"Status: {response.status_code}")
        print(f"Response: {response.text}")

async def main():
    await test_gemini_model("gemini-2.5-flash")
    await test_gemini_model("gemini-1.5-flash")

if __name__ == "__main__":
    asyncio.run(main())
