import os
import base64
import httpx
from typing import Optional, Dict, Any, Tuple
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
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
  "confidence": "float (0.0 to 1.0)",
  "severity_assessment": "string (critical, high, medium, low)",
  "reasoning": "Detailed technical explanation of what you see (e.g., 'Visible 10cm deep pothole in asphalt', 'Overflowing bin with plastic waste')",
  "estimated_repair_days": "integer",
  "estimated_repair_cost": "string (Estimated INR range, e.g. 5000-15000)",
  "safety_risk": "boolean",
  "recommended_department": "string (PWD, Sanitation, Water, Electrical, etc.)",
  "authenticity_score": "float (0.0 to 1.0)"
}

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
            # Gemini API endpoint - using gemini-2.5-flash (latest and best)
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


async def analyze_civic_issue(
    image_data: bytes = None,
    description: str = "",
    location: Tuple[float, float] = None
) -> Dict[str, Any]:
    """
    Main function to analyze a civic issue image.
    Uses Gemini as primary, OpenAI as fallback.
    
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


COMPARISON_PROMPT = """You are a STRICT civic infrastructure quality auditor. You must be extremely rigorous.
You are given two images: a 'BEFORE' image showing a civic issue and an 'AFTER' image showing the current state.
Perform a strict checklist-based audit. You must REJECT partial or incomplete work.

CRITICAL RULES:
- "resolved" must be FALSE if the issue is only PARTIALLY fixed.
- A pothole that is still visible, even if smaller, is NOT resolved.
- Garbage that is partially cleared but still present is NOT resolved.
- Any visible remnant of the original issue means NOT resolved.
- If the after image shows work in progress but not fully complete, mark as NOT resolved.
- Only mark "resolved": true when the defect is 100% completely gone with professional quality.

CHECKLIST (ALL must pass for resolved=true):
1. COMPLETE RESOLUTION: Is the specific defect (pothole, garbage, leak) 100% completely gone? NOT partially - COMPLETELY.
2. VISUAL CONSISTENCY: Do the background landmarks (walls, trees, poles) match to confirm it's the exact same location?
3. REPAIR QUALITY: Is the repair workmanship professional (e.g., level asphalt patch, completely cleared area)? Score below 7 = not good enough.
4. SAFETY CHECK: Are there any leftover debris, hazards, or remnants of the original issue?

Return a JSON response with:
1. "resolved": Boolean - true ONLY if defect is 100% gone AND quality_score >= 7. Be strict.
2. "resolution_confidence": Float 0.0-1.0. Below 0.7 means uncertain, should not mark resolved.
3. "technical_assessment": Detailed explanation referencing each checklist point. Explain WHY it passes or fails.
4. "quality_score": Integer 1-10 (10 being perfect). Partial fix = max 4. Mostly done but not complete = max 6.
5. "visual_consistency": Boolean - true if location matches.
6. "checklist_results": Object with boolean status for "same_location", "issue_gone", "good_quality", "safe".
7. "completion_percentage": Integer 0-100 estimating how much of the issue has been resolved.

IMPORTANT: When in doubt, mark resolved as FALSE. It is better to require re-submission than to approve incomplete work.

Respond ONLY with valid JSON."""

async def compare_before_after(before_image_base64: str, after_image_base64: str) -> Dict[str, Any]:
    """
    Compare before and after images to verify issue resolution.
    Uses Gemini as primary, OpenAI as fallback, with enhanced fallback logic.
    """
    default_response = {
        "resolved": False,
        "resolution_confidence": 0.0,
        "technical_assessment": "Comparison failed - AI quota exceeded",
        "quality_score": 0,
        "visual_consistency": False,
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
        # Try Gemini first for multi-image comparison
        if GEMINI_API_KEY:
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
    Uses Gemini as primary, OpenAI/Groq as fallback.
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
                    # HF feature-extraction can return [vector] or [[token_vectors]]
                    if isinstance(data, list) and data:
                        if isinstance(data[0], list) and data and all(isinstance(x, (int, float)) for x in data[0]):
                            # token vectors -> mean pool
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

        contractor_line = best_line_for("contractor_name") or ""
        gst_line = best_line_for("gst_number") or ""
        total_line = best_line_for("total_amount") or ""
        tax_line = best_line_for("tax_amount") or ""
        date_line = best_line_for("date") or ""
        issue_line = best_line_for("issue_type") or ""

        gst_match = gst_regex.search(ocr_text) or gst_regex.search(gst_line)

        extracted = {
            "contractor_name": contractor_line or "Unknown",
            "gst_number": gst_match.group(0) if gst_match else "N/A",
            "total_amount": parse_amount(total_line) or 0.0,
            "tax_amount": parse_amount(tax_line) or 0.0,
            "date": parse_date(date_line),
            "issue_type": normalize_issue_type(issue_line or ocr_text),
            "items": [],
            "is_valid": True if gst_match or parse_amount(total_line) else False
        }

        return extracted

    try:
        image_base64 = base64.b64encode(image_data).decode("utf-8")
        
        # Try Hugging Face OCR + embeddings first
        if HUGGINGFACE_API_KEY:
            hf_result = await hf_extract_from_ocr(image_data)
            if hf_result:
                return hf_result

        # Try Gemini next
        if GEMINI_API_KEY:
            async with httpx.AsyncClient() as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
                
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

        # Fallback to OpenAI
        if OPENAI_API_KEY:
            url = "https://api.openai.com/v1/chat/completions"
            model = "gpt-4o"
            key = OPENAI_API_KEY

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
