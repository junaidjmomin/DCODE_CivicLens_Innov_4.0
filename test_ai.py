
import os
import base64
import httpx
import asyncio

async def test_groq():
    key = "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"
    url = "https://api.groq.com/openai/v1/chat/completions"
    try:
        async with httpx.AsyncClient() as client:
            res = await client.post(
                url,
                headers={"Authorization": f"Bearer {key}"},
                json={
                    "model": "llama-3.1-8b-instant",
                    "messages": [{"role": "user", "content": "hi"}]
                }
            )
            print(f"Groq Test: {res.status_code}")
            print(res.text)
    except Exception as e:
        print(f"Groq Test Failed: {e}")

asyncio.run(test_groq())
