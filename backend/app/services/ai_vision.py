"""
CivicLens AI Vision Service

Multi-provider AI image analysis using Gemini (primary) and OpenAI (fallback).
Analyzes civic issue images for classification, severity, and authenticity.
Note: Groq is used for text generation in narrative service, not for vision.
"""

import os
import base64
import httpx
from typing import Optional, Dict, Any, Tuple

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Issue types for classification
ISSUE_TYPES = [
    "pothole", "open_manhole", "water_leakage", "broken_streetlight",
    "garbage_overflow", "road_damage", "drainage_block", 
    "illegal_construction", "encroachment", "other"
]

SEVERITY_LEVELS = ["critical", "high", "medium", "low"]

# System prompt for civic issue analysis
ANALYSIS_PROMPT = """You are a civic infrastructure AI analyst for CivicLens platform. 
Analyze the provided image of a civic issue and return a JSON response with:

1. "detected_type": One of: pothole, open_manhole, water_leakage, broken_streetlight, garbage_overflow, road_damage, drainage_block, illegal_construction, encroachment, other

2. "severity_assessment": One of: critical, high, medium, low
   - critical: Immediate danger to public safety (open manholes, large sinkholes, exposed wires)
   - high: Significant hazard or major infrastructure damage
   - medium: Moderate issue requiring timely attention
   - low: Minor cosmetic or non-urgent issues

3. "confidence": Float 0.0-1.0 indicating classification confidence

4. "description": Brief technical description of the issue

5. "estimated_repair_days": Integer estimate for repair time

6. "safety_risk": Boolean - true if poses immediate public safety risk

7. "authenticity_score": Float 0.0-1.0 - likelihood this is a genuine civic issue photo (not spam/fake)

8. "recommended_department": Suggested municipal department (PWD, Sanitation, Electrical, Water, etc.)

Respond ONLY with valid JSON, no markdown or explanation."""


async def analyze_with_groq(image_base64: str, description: str = "") -> Optional[Dict[str, Any]]:
    """
    Analyze image using Groq's vision model.
    """
    if not GROQ_API_KEY:
        return None
    
    try:
        user_content = [
            {"type": "text", "text": f"Analyze this civic issue image. Additional context: {description}" if description else "Analyze this civic issue image."}
        ]
        
        # Groq uses llama-3.2-90b-vision-preview for vision tasks
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {GROQ_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "llama-3.2-90b-vision-preview",
                    "messages": [
                        {"role": "system", "content": ANALYSIS_PROMPT},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"Analyze this civic issue. Context: {description}" if description else "Analyze this civic issue image."},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{image_base64}"
                                    }
                                }
                            ]
                        }
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                # Parse JSON from response
                import json
                # Clean potential markdown formatting
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content.strip())
            else:
                print(f"Groq API error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        print(f"Groq analysis error: {e}")
        return None


async def analyze_with_gemini(image_base64: str, description: str = "") -> Optional[Dict[str, Any]]:
    """
    Analyze image using Google Gemini Vision API.
    """
    if not GEMINI_API_KEY:
        return None
    
    try:
        async with httpx.AsyncClient() as client:
            # Gemini API endpoint
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
            
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": f"{ANALYSIS_PROMPT}\n\nAdditional context: {description}" if description else ANALYSIS_PROMPT
                            },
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
                result = response.json()
                content = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                
                # Parse JSON from response
                import json
                # Clean potential markdown formatting
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content.strip())
            else:
                print(f"Gemini API error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        print(f"Gemini analysis error: {e}")
        return None


async def analyze_with_openai(image_base64: str, description: str = "") -> Optional[Dict[str, Any]]:
    """
    Analyze image using OpenAI's GPT-4 Vision model.
    """
    if not OPENAI_API_KEY:
        return None
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {OPENAI_API_KEY}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o",
                    "messages": [
                        {"role": "system", "content": ANALYSIS_PROMPT},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": f"Analyze this civic issue. Context: {description}" if description else "Analyze this civic issue image."},
                                {
                                    "type": "image_url",
                                    "image_url": {
                                        "url": f"data:image/jpeg;base64,{image_base64}"
                                    }
                                }
                            ]
                        }
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000
                },
                timeout=60.0
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                import json
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content.strip())
            else:
                print(f"OpenAI API error: {response.status_code}")
                return None
                
    except Exception as e:
        print(f"OpenAI analysis error: {e}")
        return None


async def analyze_civic_issue(
    image_data: bytes = None,
    description: str = "",
    location: Tuple[float, float] = None
) -> Dict[str, Any]:
    """
    Main function to analyze a civic issue image.
    Uses Groq as primary, OpenAI as fallback.
    
    Args:
        image_data: Raw image bytes
        description: Text description of issue
        location: (latitude, longitude) tuple
    
    Returns:
        Analysis result dictionary
    """
    # Default response if no image or AI fails
    default_response = {
        "detected_type": "other",
        "severity_assessment": "medium",
        "confidence": 0.5,
        "description": description or "Issue reported without image analysis",
        "estimated_repair_days": 7,
        "safety_risk": False,
        "authenticity_score": 0.7,
        "recommended_department": "General",
        "ai_provider": "default"
    }
    
    if not image_data:
        return default_response
    
    # Convert image to base64
    image_base64 = base64.b64encode(image_data).decode("utf-8")
    
    # Try Gemini first (best for vision tasks)
    print("🔍 Analyzing with Gemini...")
    result = await analyze_with_gemini(image_base64, description)
    if result:
        print(f"✅ Gemini Result: {result.get('detected_type')} (Confidence: {result.get('confidence')})")
        result["ai_provider"] = "gemini"
        if location:
            result["analyzed_location"] = {"lat": location[0], "lng": location[1]}
        return result
    
    # Fallback to OpenAI
    print("🔍 Falling back to OpenAI...")
    result = await analyze_with_openai(image_base64, description)
    if result:
        print(f"✅ OpenAI Result: {result.get('detected_type')} (Confidence: {result.get('confidence')})")
        result["ai_provider"] = "openai"
        if location:
            result["analyzed_location"] = {"lat": location[0], "lng": location[1]}
        return result
    
    # Return default if all providers fail
    print("⚠️ All AI providers failed, using defaults")
    return default_response


async def validate_image_authenticity(image_data: bytes) -> Dict[str, Any]:
    """
    Quick check for image spam/authenticity without full analysis.
    """
    if not image_data:
        return {"authentic": False, "reason": "No image provided"}
    
    # Basic checks
    if len(image_data) < 1000:
        return {"authentic": False, "reason": "Image too small"}
    
    if len(image_data) > 20 * 1024 * 1024:
        return {"authentic": False, "reason": "Image too large"}
    
    # Check for valid image header (JPEG/PNG)
    if not (image_data[:2] == b'\xff\xd8' or  # JPEG
            image_data[:8] == b'\x89PNG\r\n\x1a\n'):  # PNG
        return {"authentic": False, "reason": "Invalid image format"}
    
    return {"authentic": True, "reason": "Basic validation passed"}


COMPARISON_PROMPT = """You are a civic infrastructure quality auditor. 
You are given two images: a 'BEFORE' image showing a civic issue and an 'AFTER' image showing the alleged repair/resolution.
Analyze both images and return a JSON response with:

1. "resolved": Boolean - true if the issue in the BEFORE image is clearly resolved in the AFTER image.
2. "resolution_confidence": Float 0.0-1.0.
3. "technical_assessment": Brief technical explanation of why it is or isn't resolved.
4. "quality_score": Integer 1-10 (10 being perfect repair).
5. "visual_consistency": Boolean - true if the location in both images appears to be the same based on surroundings.

Respond ONLY with valid JSON."""

async def compare_before_after(before_image_base64: str, after_image_base64: str) -> Dict[str, Any]:
    """
    Compare before and after images to verify issue resolution.
    Uses Gemini as primary, OpenAI as fallback.
    """
    default_response = {
        "resolved": False,
        "resolution_confidence": 0.0,
        "technical_assessment": "Comparison failed",
        "quality_score": 0,
        "visual_consistency": False
    }

    if not before_image_base64 or not after_image_base64:
        return default_response

    try:
        # Try Gemini first for multi-image comparison
        if GEMINI_API_KEY:
            async with httpx.AsyncClient() as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
                
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {"text": COMPARISON_PROMPT},
                                {"text": "Compare these BEFORE and AFTER images of a civic issue."},
                                {
                                    "inline_data": {
                                        "mime_type": "image/jpeg",
                                        "data": before_image_base64
                                    }
                                },
                                {
                                    "inline_data": {
                                        "mime_type": "image/jpeg",
                                        "data": after_image_base64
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
                    result = response.json()
                    content = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                    
                    import json
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    return json.loads(content.strip())

        # Fallback to OpenAI or Groq
        provider = "openai" if OPENAI_API_KEY else "groq"
        url = "https://api.openai.com/v1/chat/completions" if provider == "openai" else "https://api.groq.com/openai/v1/chat/completions"
        model = "gpt-4o" if provider == "openai" else "llama-3.2-90b-vision-preview"
        key = OPENAI_API_KEY if provider == "openai" else GROQ_API_KEY

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": COMPARISON_PROMPT},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "Compare these BEFORE and AFTER images of a civic issue."},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/jpeg;base64,{before_image_base64}"}
                                },
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/jpeg;base64,{after_image_base64}"}
                                }
                            ]
                        }
                    ],
                    "temperature": 0.2
                },
                timeout=60.0
            )

            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                import json
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content.strip())
            
            return default_response

    except Exception as e:
        print(f"Comparison error: {e}")
        return default_response


BILL_ANALYSIS_PROMPT = """You are a municipal audit AI. 
Analyze the provided image of a contractor bill or quotation for civic repair work.
Extract the following details into a JSON format:

1. "contractor_name": Name of the company/contractor.
2. "gst_number": GSTIN of the contractor.
3. "total_amount": Total amount including taxes (float).
4. "tax_amount": Total tax/GST amount (float).
5. "date": Date of the bill (YYYY-MM-DD).
6. "items": List of objects with {description, quantity, rate, amount}.
7. "is_valid": Boolean - True if it looks like a legitimate invoice/quotation.

Respond ONLY with valid JSON."""

async def analyze_bill(image_data: bytes) -> Dict[str, Any]:
    """
    Analyze contractor bill/quotation using AI.
    Uses Gemini as primary, OpenAI/Groq as fallback.
    """
    import base64
    import json
    import httpx
    
    default_response = {
        "contractor_name": "Unknown",
        "gst_number": "N/A",
        "total_amount": 0.0,
        "tax_amount": 0.0,
        "date": None,
        "items": [],
        "is_valid": False
    }

    if not image_data:
        return default_response

    try:
        image_base64 = base64.b64encode(image_data).decode("utf-8")
        
        # Try Gemini first
        if GEMINI_API_KEY:
            async with httpx.AsyncClient() as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent?key={GEMINI_API_KEY}"
                
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {"text": BILL_ANALYSIS_PROMPT},
                                {"text": "Extract monetary details from this bill."},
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
                    result = response.json()
                    content = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                    
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    return json.loads(content.strip())

        # Fallback to OpenAI or Groq
        provider = "openai" if OPENAI_API_KEY else "groq"
        url = "https://api.openai.com/v1/chat/completions" if provider == "openai" else "https://api.groq.com/openai/v1/chat/completions"
        model = "gpt-4o" if provider == "openai" else "llama-3.2-90b-vision-preview"
        key = OPENAI_API_KEY if provider == "openai" else GROQ_API_KEY

        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": BILL_ANALYSIS_PROMPT},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "Extract monetary details from this bill."},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                            ]
                        }
                    ],
                    "temperature": 0.1
                },
                timeout=60.0
            )

            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                if content.startswith("```"):
                    content = content.split("```")[1]
                    if content.startswith("json"):
                        content = content[4:]
                return json.loads(content.strip())
            
            return default_response
    except Exception as e:
        print(f"Bill analysis error: {e}")
        return default_response
