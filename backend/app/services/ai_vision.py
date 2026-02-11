import os
import base64
import httpx
from typing import Optional, Dict, Any, Tuple
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "") or os.getenv("HF_API_KEY", "")

# Issue types for classification
ISSUE_TYPES = [
    "pothole", "open_manhole", "water_leakage", "broken_streetlight",
    "garbage_overflow", "road_damage", "drainage_block", 
    "illegal_construction", "encroachment", "other"
]

SEVERITY_LEVELS = ["critical", "high", "medium", "low"]

# System prompt for civic issue analysis
ANALYSIS_PROMPT = """You are a senior municipal infrastructure inspector. 
Your task is to analyze the provided image of a reported civic issue and produce a high-precision technical assessment.

STRICT CLASSIFICATION TAXONOMY:
- pothole: Depression in road surface.
- open_manhole: Missing or broken manhole cover.
- water_leakage: Flowing or stagnant water from pipes/mains.
- broken_streetlight: Non-functional or physically damaged street lighting.
- garbage_overflow: Excessive waste, dump piles, or overflowing bins.
- road_damage: Large cracks, subsidence, or erosion of road surface.
- drainage_block: Clogged gutters, sewage backup, or stagnant drainage water.
- illegal_construction: Building work without safety permits or on public land.
- encroachment: Private property or vendors blocking public footpaths/roads.
- other: Use ONLY if none of the above apply after careful visual inspection.

OUTPUT JSON SPECIFICATION:
{
  "detected_type": "string (from taxonomy)",
  "work_status": "string (new_report, work_in_progress, resolved_verified)",
  "confidence": "float (0.0 to 1.0)",
  "severity_assessment": "string (critical, high, medium, low)",
  "reasoning": "Detailed technical explanation focusing on work state (e.g., 'Freshly paved asphalt patch, fully sealed', 'Partial fill with deep void remaining')",
  "estimated_repair_days": "integer",
  "estimated_repair_cost": "string (Estimated INR range)",
  "safety_risk": "boolean",
  "recommended_department": "string",
  "authenticity_score": "float"
}

Observe the SURFACE integrity. If you see a smooth, level patch without holes, mark 'resolved_verified'. If you see active construction or an incomplete fill, mark 'work_in_progress'. If the original issue is untouched, mark 'new_report'.

Be extremely observant. Check for background context, size of the defect, and impact on traffic/pedestrians.
Respond ONLY with valid JSON."""


async def analyze_with_gemini(image_base64: str, description: str = "") -> Optional[Dict[str, Any]]:
    """
    Analyze image using Google Gemini Vision API.
    """
    if not GEMINI_API_KEY:
        return None
    
    try:
        async with httpx.AsyncClient() as client:
            # Gemini API endpoint - using gemini-2.5-flash (User requested version)
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
            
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


async def analyze_with_groq(image_base64: str, description: str = "") -> Optional[Dict[str, Any]]:
    """
    Analyze image using Groq Llama-3.2 Vision API (Free/Fast).
    """
    if not GROQ_API_KEY:
        return None
    
    try:
        async with httpx.AsyncClient() as client:
            url = "https://api.groq.com/openai/v1/chat/completions"
            
            payload = {
                "model": "llama-3.2-11b-vision-preview",
                "messages": [
                    {"role": "system", "content": ANALYSIS_PROMPT},
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": f"Context: {description}" if description else "Analyze this civic issue."},
                            {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                        ]
                    }
                ],
                "response_format": {"type": "json_object"},
                "temperature": 0.1
            }
            
            response = await client.post(
                url,
                json=payload,
                headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"},
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                content = result["choices"][0]["message"]["content"]
                import json
                return json.loads(content)
            else:
                print(f"Groq Vision error: {response.status_code} - {response.text}")
                return None
    except Exception as e:
        print(f"Groq analysis error: {e}")
        return None


async def analyze_civic_issue(
    image_data: bytes = None,
    description: str = "",
    location: Tuple[float, float] = None
) -> Dict[str, Any]:
    """
    Main function to analyze a civic issue image.
    Uses Gemini as primary, Groq as secondary (free), OpenAI as fallback.
    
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
        "estimated_repair_cost": "1000-5000",
        "safety_risk": False,
        "authenticity_score": 0.7,
        "recommended_department": "General",
        "ai_provider": "default"
    }
    
    if not image_data:
        return default_response
    
    # Convert image to base64
    image_base64 = base64.b64encode(image_data).decode("utf-8")
    
    # Try Groq Vision first (Free & Fast)
    print("🔍 Analyzing with Groq Vision...")
    result = await analyze_with_groq(image_base64, description)
    if result:
        print(f"✅ Groq Result: {result.get('detected_type')} (Confidence: {result.get('confidence')})")
        result["ai_provider"] = "groq"
        if location:
            result["analyzed_location"] = {"lat": location[0], "lng": location[1]}
        return result
    
    # Fallback to Gemini (best for vision tasks)
    print("� Falling back to Gemini...")
    result = await analyze_with_gemini(image_base64, description)
    if result:
        print(f"✅ Gemini Result: {result.get('detected_type')} (Confidence: {result.get('confidence')})")
        result["ai_provider"] = "gemini"
        if location:
            result["analyzed_location"] = {"lat": location[0], "lng": location[1]}
        return result
    
    # Fallback to OpenAI
    print("� Falling back to OpenAI...")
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


COMPARISON_PROMPT = """You are a civic infrastructure resolution auditor. Be fair and reasonable in your assessment.
You are given two images: a 'BEFORE' image showing a civic issue and an 'AFTER' image showing the current state.
Perform a practical, real-world assessment of whether the civic issue has been substantially resolved.

ASSESSMENT GUIDELINES:
- COMPLETED (true): The original issue is 100% gone. Surfaces are level, sealed, and functional. No visible voids or debris from the original report.
- PARTIAL (false): Some work has been done, but the core issue persists (e.g., a pothole partially filled but still has a hole/void, garbage partially cleared but a dump remains).
- UNRESOLVED (false): No work done or minimal superficial changes.

Return a JSON response with:
1. "resolved": Boolean - ONLY true if the issue is 100% resolved and the site is safe.
2. "resolution_state": String ("completed", "partial", "unresolved").
3. "resolution_confidence": Float 0.0-1.0.
4. "technical_assessment": Focus on visual evidence of completion (e.g., "Patch is not level with road, hole still present at edge").
5. "quality_score": Integer 1-10.
6. "visual_consistency": Boolean - do background landmarks match?
7. "checklist_results": Object with boolean status for "same_location", "issue_fully_gone", "good_quality", "safe".
8. "completion_percentage": Integer 0-100.

IMPORTANT: Do not grant 'resolved: true' for partial fixes. If you see a hole in the patch, it is PARTIAL.

Respond ONLY with valid JSON."""


async def compare_before_after(before_image_base64: str, after_image_base64: str) -> Dict[str, Any]:
    """
    Compare before and after images to verify issue resolution.
    Uses Gemini as primary, OpenAI as fallback, with enhanced fallback logic.
    """
    default_response = {
        "resolved": False,
        "resolution_confidence": 0.0,
        "technical_assessment": "AI verification unavailable - forwarding for manual review",
        "quality_score": 0,
        "visual_consistency": False,
        "completion_percentage": 0,
        "requires_manual_review": True,
        "checklist_results": {
            "same_location": False,
            "issue_gone": False,
            "good_quality": False,
            "safe": False
        }
    }

    if not before_image_base64 or not after_image_base64:
        return default_response

    try:
        # 1. Try Groq Vision first (Free & Fast)
        if GROQ_API_KEY:
            print("🔍 Comparing with Groq Vision...")
            async with httpx.AsyncClient() as client:
                url = "https://api.groq.com/openai/v1/chat/completions"
                payload = {
                    "model": "llama-3.2-11b-vision-preview",
                    "messages": [
                        {"role": "system", "content": COMPARISON_PROMPT},
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "Compare these BEFORE and AFTER images of a civic issue."},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{before_image_base64}"}},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{after_image_base64}"}}
                            ]
                        }
                    ],
                    "response_format": {"type": "json_object"},
                    "temperature": 0.1
                }
                response = await client.post(url, json=payload, headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}, timeout=30.0)
                if response.status_code == 200:
                    result = response.json()
                    content = result["choices"][0]["message"]["content"]
                    import json
                    return json.loads(content.strip())

        # 2. Try Gemini fallback
        if GEMINI_API_KEY:
            print("🔄 Falling back to Gemini for comparison...")
            async with httpx.AsyncClient() as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
                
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
                elif response.status_code == 429:
                    print("⚠️ Gemini API quota exceeded, using enhanced fallback")
                    return _enhanced_resolution_fallback(before_image_base64, after_image_base64)

        # Fallback to OpenAI
        if OPENAI_API_KEY:
            url = "https://api.openai.com/v1/chat/completions"
            model = "gpt-4o"
            key = OPENAI_API_KEY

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
        
        # Enhanced fallback when AI is unavailable
        return _enhanced_resolution_fallback(before_image_base64, after_image_base64)

    except Exception as e:
        print(f"Comparison error: {e}")
        return _enhanced_resolution_fallback(before_image_base64, after_image_base64)


def _enhanced_resolution_fallback(before_image_base64: str, after_image_base64: str) -> Dict[str, Any]:
    """
    Enhanced fallback resolution verification when AI is unavailable.
    Uses basic image analysis and provides reasonable defaults.
    """
    import hashlib
    
    # Calculate image hashes for basic comparison
    before_hash = hashlib.md5(before_image_base64.encode()).hexdigest()
    after_hash = hashlib.md5(after_image_base64.encode()).hexdigest()
    
    # Basic image size comparison
    before_size = len(before_image_base64)
    after_size = len(after_image_base64)
    size_diff_percent = abs(before_size - after_size) / max(before_size, after_size) * 100
    
    # If images are identical, assume same location but no resolution
    if before_hash == after_hash:
        return {
            "resolved": False,
            "resolution_confidence": 0.8,
            "technical_assessment": "Images are identical - no changes detected. This may indicate the issue has not been resolved or the same image was uploaded twice.",
            "quality_score": 5,
            "visual_consistency": True,
            "checklist_results": {
                "same_location": True,
                "issue_gone": False,
                "good_quality": False,
                "safe": True
            }
        }
    
    # If images are very different - cannot auto-approve, require AI or manual review
    elif size_diff_percent > 30:
        return {
            "resolved": False,
            "resolution_confidence": 0.3,
            "technical_assessment": f"AI verification unavailable. Images show significant differences ({size_diff_percent:.1f}% size variation) but cannot confirm complete resolution without AI analysis. Manual verification by supervisor required.",
            "quality_score": 0,
            "visual_consistency": False,
            "completion_percentage": 0,
            "checklist_results": {
                "same_location": False,
                "issue_gone": False,
                "good_quality": False,
                "safe": False
            },
            "requires_manual_review": True
        }
    
    # Default case - moderate changes, still cannot auto-approve
    else:
        return {
            "resolved": False,
            "resolution_confidence": 0.3,
            "technical_assessment": f"AI verification unavailable. Images show moderate differences ({size_diff_percent:.1f}% size variation). Cannot verify resolution quality without AI analysis. Manual verification by supervisor required.",
            "quality_score": 0,
            "visual_consistency": False,
            "completion_percentage": 0,
            "checklist_results": {
                "same_location": False,
                "issue_gone": False,
                "good_quality": False,
                "safe": False
            },
            "requires_manual_review": True
        }


BILL_ANALYSIS_PROMPT = """You are a municipal audit AI.
Analyze the provided image of a contractor bill or quotation for civic repair work.
Extract the following details into a JSON format:

1. "contractor_name": Name of the company/contractor.
2. "gst_number": GSTIN of the contractor.
3. "total_amount": Total amount including taxes (float).
4. "tax_amount": Total tax/GST amount (float).
5. "date": Date of the bill (YYYY-MM-DD).
6. "issue_type": Civic issue type mentioned or implied (e.g., pothole, drainage_block, water_leakage, road_damage, broken_streetlight, open_manhole, garbage_overflow). Use "other" if unknown.
7. "items": List of objects with {description, quantity, rate, amount}.
8. "is_valid": Boolean - True if it looks like a legitimate invoice/quotation.

Respond ONLY with valid JSON."""

async def analyze_bill(image_data: bytes) -> Dict[str, Any]:
    """
    Analyze contractor bill/quotation using AI.
    Prioritizes Hugging Face (OCR + Embeddings) to save Gemini/OpenAI quota.
    """
    import base64
    import json
    import httpx
    import math
    import re
    
    default_response = {
        "contractor_name": "Unknown",
        "gst_number": "N/A",
        "total_amount": 0.0,
        "tax_amount": 0.0,
        "date": None,
        "issue_type": "other",
        "items": [],
        "is_valid": False
    }

    if not image_data:
        return default_response

    async def hf_feature_extraction(text: str) -> Optional[list]:
        if not HUGGINGFACE_API_KEY:
            return None
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api-inference.huggingface.co/pipeline/feature-extraction/sentence-transformers/all-MiniLM-L6-v2",
                    headers={"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"},
                    json={"inputs": text},
                    timeout=30.0
                )
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list) and data:
                        if isinstance(data[0], list) and data and all(isinstance(x, (int, float)) for x in data[0]):
                            length = len(data)
                            size = len(data[0])
                            pooled = [0.0] * size
                            for token_vec in data:
                                for i, val in enumerate(token_vec):
                                    pooled[i] += float(val)
                            return [v / max(length, 1) for v in pooled]
                        if all(isinstance(x, (int, float)) for x in data):
                            return [float(x) for x in data]
        except Exception as e:
            print(f"HF embedding error: {e}")
        return None

    def cosine_similarity(vec_a: list, vec_b: list) -> float:
        if not vec_a or not vec_b:
            return 0.0
        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        norm_a = math.sqrt(sum(a * a for a in vec_a))
        norm_b = math.sqrt(sum(b * b for b in vec_b))
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    async def hf_ocr_text(image_bytes: bytes) -> Optional[str]:
        if not HUGGINGFACE_API_KEY:
            return None
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api-inference.huggingface.co/models/microsoft/trocr-base-printed",
                    headers={
                        "Authorization": f"Bearer {HUGGINGFACE_API_KEY}",
                        "Content-Type": "application/octet-stream"
                    },
                    content=image_bytes,
                    timeout=60.0
                )
                if response.status_code == 200:
                    data = response.json()
                    if isinstance(data, list) and data:
                        return data[0].get("generated_text")
        except Exception as e:
            print(f"HF OCR error: {e}")
        return None

    def parse_amount(text: str) -> Optional[float]:
        if not text:
            return None
        cleaned = re.sub(r"[^0-9.,]", "", text)
        if not cleaned:
            return None
        cleaned = cleaned.replace(",", "")
        try:
            return float(cleaned)
        except Exception:
            return None

    def parse_date(text: str) -> Optional[str]:
        if not text:
            return None
        patterns = [
            r"\b(\d{4}-\d{2}-\d{2})\b",
            r"\b(\d{2}/\d{2}/\d{4})\b",
            r"\b(\d{2}-\d{2}-\d{4})\b"
        ]
        for pat in patterns:
            match = re.search(pat, text)
            if match:
                value = match.group(1)
                if "/" in value:
                    dd, mm, yyyy = value.split("/")
                    return f"{yyyy}-{mm}-{dd}"
                if "-" in value and value.count("-") == 2 and len(value.split("-")[0]) == 2:
                    dd, mm, yyyy = value.split("-")
                    return f"{yyyy}-{mm}-{dd}"
                return value
        return None

    def normalize_issue_type(text: str) -> str:
        if not text:
            return "other"
        lowered = text.lower()
        if any(k in lowered for k in ["pothole", "crater"]):
            return "pothole"
        if any(k in lowered for k in ["manhole", "open drain"]):
            return "open_manhole"
        if any(k in lowered for k in ["water leak", "leakage", "pipe burst"]):
            return "water_leakage"
        if any(k in lowered for k in ["streetlight", "street light", "lamp"]):
            return "broken_streetlight"
        if any(k in lowered for k in ["garbage", "trash", "waste"]):
            return "garbage_overflow"
        if any(k in lowered for k in ["road damage", "road repair", "asphalt", "pavement"]):
            return "road_damage"
        if any(k in lowered for k in ["drainage", "sewage", "clog", "drain block"]):
            return "drainage_block"
        return "other"

    async def hf_extract_from_ocr(image_bytes: bytes) -> Optional[Dict[str, Any]]:
        ocr_text = await hf_ocr_text(image_bytes)
        if not ocr_text:
            return None

        lines = [line.strip() for line in ocr_text.split("\n") if line.strip()]
        if not lines:
            return None

        label_texts = {
            "contractor_name": "contractor name",
            "gst_number": "gst number gstin",
            "total_amount": "total amount grand total",
            "tax_amount": "tax amount gst amount",
            "date": "invoice date bill date",
            "issue_type": "issue type work description",
        }

        label_embeddings = {}
        for key, label in label_texts.items():
            emb = await hf_feature_extraction(label)
            if isinstance(emb, list) and emb:
                label_embeddings[key] = emb

        line_embeddings = {}
        for line in lines:
            emb = await hf_feature_extraction(line)
            if isinstance(emb, list) and emb:
                line_embeddings[line] = emb

        def best_line_for(label_key: str) -> Optional[str]:
            target = label_embeddings.get(label_key)
            if not target:
                return None
            best_score = -1.0
            best_line = None
            for line, emb in line_embeddings.items():
                score = cosine_similarity(target, emb)
                if score > best_score:
                    best_score = score
                    best_line = line
            return best_line

        gst_regex = re.compile(r"\b\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]\b")
        gst_match = gst_regex.search(ocr_text)

        extracted = {
            "contractor_name": best_line_for("contractor_name") or "Unknown",
            "gst_number": gst_match.group(0) if gst_match else "N/A",
            "total_amount": parse_amount(best_line_for("total_amount") or "") or 0.0,
            "tax_amount": parse_amount(best_line_for("tax_amount") or "") or 0.0,
            "date": parse_date(best_line_for("date") or ""),
            "issue_type": normalize_issue_type(best_line_for("issue_type") or ocr_text),
            "items": [],
            "is_valid": True if gst_match or parse_amount(best_line_for("total_amount") or "") else False
        }
        return extracted

    is_pdf = image_data.startswith(b"%PDF")
    mime_type = "application/pdf" if is_pdf else "image/jpeg"

    # Helpers for LLM results
    def normalize_extracted(data: Dict[str, Any]) -> Dict[str, Any]:
        """Normalize fields from LLM JSON to standard formats."""
        if not isinstance(data, dict): return default_response
        
        # Merge with defaults to ensure all keys exist
        result = default_response.copy()
        result.update(data)
        
        # Normalize date
        if result.get("date"):
            result["date"] = parse_date(str(result["date"]))
        
        # Normalize amounts
        if isinstance(result.get("total_amount"), str):
            result["total_amount"] = parse_amount(result["total_amount"])
        if isinstance(result.get("tax_amount"), str):
            result["tax_amount"] = parse_amount(result["tax_amount"])
            
        return result

    def is_complete_result(data: Dict[str, Any]) -> bool:
        """Check if the extracted data is high-quality (no unknowns in critical fields)."""
        return (
            data.get("contractor_name") != "Unknown" and 
            data.get("total_amount", 0) > 0 and 
            data.get("gst_number") != "N/A" and
            data.get("date") is not None
        )

    try:
        # 1. SPECIAL CASE: PDF (Only Gemini supports this well)
        if is_pdf:
            if GEMINI_API_KEY:
                print("🔍 Analyzing PDF bill with Gemini (Expert Mode)...")
                image_base64 = base64.b64encode(image_data).decode("utf-8")
                async with httpx.AsyncClient() as client:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
                    payload = {
                        "contents": [{
                            "parts": [
                                {"text": BILL_ANALYSIS_PROMPT},
                                {"text": "STRICT REQUIREMENT: Extract Name, GST, Date, Amount. If you see it, extract it. Don't return N/A if it is visible on the page."},
                                {"inline_data": {"mime_type": "application/pdf", "data": image_base64}}
                            ]
                        }]
                    }
                    response = await client.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=45.0)
                    if response.status_code == 200:
                        result = response.json()
                        content = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        if "```json" in content: content = content.split("```json")[1].split("```")[0]
                        elif "```" in content: content = content.split("```")[1].split("```")[0]
                        extracted = normalize_extracted(json.loads(content.strip()))
                        print(f"✅ Gemini PDF Final: {extracted.get('contractor_name')} - ₹{extracted.get('total_amount')}")
                        return extracted
            return default_response

        # 2. IMAGE PIPELINE (Free-First, Gemini Fallback)
        image_base64 = base64.b64encode(image_data).decode("utf-8")

        # Step A: Hugging Face (Free)
        if HUGGINGFACE_API_KEY:
            print("🔍 Step 1: Trying Hugging Face OCR...")
            hf_result = await hf_extract_from_ocr(image_data)
            if hf_result and is_complete_result(hf_result):
                print(f"✅ HF Bill Extraction (Complete): {hf_result.get('contractor_name')}")
                return hf_result
            print("⚠️ HF result incomplete, trying Groq...")

        # Step B: Groq (Fast Fallback)
        if GROQ_API_KEY:
            print("🔄 Step 2: Trying Groq for image bill analysis...")
            try:
                async with httpx.AsyncClient() as client:
                    url = "https://api.groq.com/openai/v1/chat/completions"
                    payload = {
                        "model": "llama-3.2-11b-vision-preview",
                        "messages": [
                            {"role": "system", "content": BILL_ANALYSIS_PROMPT},
                            {"role": "user", "content": [
                                {"type": "text", "text": "Extract all info. Be precise."},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                            ]}
                        ],
                        "response_format": {"type": "json_object"},
                        "temperature": 0.1
                    }
                    response = await client.post(url, json=payload, headers={"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}, timeout=30.0)
                    if response.status_code == 200:
                        content = response.json()["choices"][0]["message"]["content"]
                        extracted = normalize_extracted(json.loads(content.strip()))
                        if is_complete_result(extracted):
                            print(f"✅ Groq Bill Extraction (Complete): {extracted.get('contractor_name')}")
                            return extracted
                        print("⚠️ Groq result incomplete, falling back to Gemini...")
            except Exception as e:
                print(f"❌ Groq error: {e}")

        # Step C: Gemini (Expert Fallback - User wants this to be tertiary to save quota)
        if GEMINI_API_KEY:
            print("🔄 Step 3: Falling back to Gemini for expert field extraction...")
            try:
                async with httpx.AsyncClient() as client:
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
                    payload = {
                        "contents": [{
                            "parts": [
                                {"text": BILL_ANALYSIS_PROMPT},
                                {"text": "EXPERT EXTRACTION: The previous models failed to get all fields. Please scan carefully for Contractor Name, GSTIN, Date, and Amount."},
                                {"inline_data": {"mime_type": "image/jpeg", "data": image_base64}}
                            ]
                        }]
                    }
                    response = await client.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=30.0)
                    if response.status_code == 200:
                        result = response.json()
                        content = result.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
                        if "```json" in content: content = content.split("```json")[1].split("```")[0]
                        elif "```" in content: content = content.split("```")[1].split("```")[0]
                        extracted = normalize_extracted(json.loads(content.strip()))
                        print(f"✅ Gemini Expert Final: {extracted.get('contractor_name')}")
                        return extracted
            except Exception as e:
                print(f"❌ Gemini error: {e}")

        # Step D: OpenAI (Final Fallback)
        if OPENAI_API_KEY:
            print(" Step 4: Final fallback to OpenAI...")
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"},
                    json={
                        "model": "gpt-4o",
                        "messages": [
                            {"role": "system", "content": BILL_ANALYSIS_PROMPT},
                            {"role": "user", "content": [
                                {"type": "text", "text": "Extract details from this invoice."},
                                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_base64}"}}
                            ]}
                        ],
                        "temperature": 0.1
                    },
                    timeout=60.0
                )
                if response.status_code == 200:
                    result = response.json()
                    content = result["choices"][0]["message"]["content"]
                    if "```json" in content: content = content.split("```json")[1].split("```")[0]
                    extracted = normalize_extracted(json.loads(content.strip()))
                    return extracted
            
        return default_response
    except Exception as e:
        print(f"❌ Bill analysis error: {e}")
        return default_response


