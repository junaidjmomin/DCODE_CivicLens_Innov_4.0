"""
AI Integration Service for Enhanced Analysis

This service coordinates AI analysis using Gemini and LLaMA, provides GST bill analysis
using HuggingFace embeddings, work quality assessment, and governance monitoring.
"""

import os
import json
import base64
import httpx
import asyncio
import hashlib
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from dotenv import load_dotenv

from app.services.ai_vision import analyze_with_gemini, analyze_with_openai, compare_before_after
from app.services.error_handling import error_handler, ErrorCategory, RetryConfig
from app.services.ai_fallback import ai_fallback_service

# Load environment variables
load_dotenv()

HUGGINGFACE_API_KEY = os.getenv("HUGGINGFACE_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# GST bill analysis configuration
GST_ANALYSIS_CONFIG = {
    "required_fields": ["gst_number", "contractor_name", "total_amount", "tax_amount", "date"],
    "validation_patterns": {
        "gst_number": r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$",
        "amount_range": {"min": 100, "max": 500000}
    },
    "confidence_threshold": 0.7
}

@dataclass
class QualityAssessment:
    """Work quality assessment result."""
    quality_score: float
    resolution_confidence: float
    visual_consistency: bool
    technical_assessment: str
    ai_provider: str
    analyzed_at: datetime = None
    
    def __post_init__(self):
        if self.analyzed_at is None:
            self.analyzed_at = datetime.utcnow()

@dataclass
class CostEstimate:
    """AI-powered cost estimate with breakdown."""
    estimated_amount: float
    confidence_score: float
    cost_breakdown: Dict[str, float]
    justification: str
    risk_factors: List[str]
    ai_provider: str
    calculated_at: datetime = None
    
    def __post_init__(self):
        if self.calculated_at is None:
            self.calculated_at = datetime.utcnow()

@dataclass
class GovernanceAnalysis:
    """AI-powered governance and compliance analysis."""
    compliance_score: float
    violations_detected: List[Dict[str, Any]]
    spending_anomalies: List[Dict[str, Any]]
    recommendations: List[str]
    transparency_metrics: Dict[str, float]
    analyzed_at: datetime = None
    
    def __post_init__(self):
        if self.analyzed_at is None:
            self.analyzed_at = datetime.utcnow()

@dataclass
class GSTBillAnalysis:
    """GST bill analysis result with embeddings."""
    contractor_name: str
    gst_number: str
    total_amount: float
    tax_amount: float
    date: Optional[str]
    items: List[Dict[str, Any]]
    is_valid: bool
    confidence_score: float
    embeddings: Optional[List[float]]
    ai_provider: str
    analyzed_at: datetime = None
    
    def __post_init__(self):
        if self.analyzed_at is None:
            self.analyzed_at = datetime.utcnow()

class AIIntegrationService:
    """
    Core service for coordinating AI analysis using Gemini, LLaMA, and HuggingFace.
    
    This service provides:
    - GST bill analysis with HuggingFace embeddings
    - Work quality assessment using before/after image comparison
    - Governance analysis and compliance monitoring
    - Service health monitoring and automatic fallback
    """
    
    def __init__(self):
        self.service_health_cache = {}
        self.last_health_check = {}
        self.health_check_interval = timedelta(minutes=5)
        
    async def analyze_gst_bill(
        self, 
        image_data: bytes,
        issue_id: str = None
    ) -> GSTBillAnalysis:
        """
        Analyze GST bill using AI with HuggingFace embeddings for cost validation.
        
        Args:
            image_data: Raw image bytes of the GST bill
            issue_id: Optional issue ID for context
            
        Returns:
            GSTBillAnalysis with detailed bill information and embeddings
        """
        try:
            if not image_data:
                return self._fallback_gst_analysis("No image data provided")
            
            # Convert image to base64
            image_base64 = base64.b64encode(image_data).decode("utf-8")
            
            # Primary analysis using Gemini
            gemini_result = await self._analyze_gst_with_gemini(image_base64)
            
            if gemini_result and gemini_result.get("is_valid", False):
                # Generate embeddings for cost validation
                embeddings = await self._generate_cost_embeddings(gemini_result)
                
                return GSTBillAnalysis(
                    contractor_name=gemini_result.get("contractor_name", "Unknown"),
                    gst_number=gemini_result.get("gst_number", "N/A"),
                    total_amount=float(gemini_result.get("total_amount", 0)),
                    tax_amount=float(gemini_result.get("tax_amount", 0)),
                    date=gemini_result.get("date"),
                    items=gemini_result.get("items", []),
                    is_valid=True,
                    confidence_score=gemini_result.get("confidence", 0.8),
                    embeddings=embeddings,
                    ai_provider="gemini"
                )
            
            # Fallback to OpenAI
            openai_result = await self._analyze_gst_with_openai(image_base64)
            
            if openai_result and openai_result.get("is_valid", False):
                embeddings = await self._generate_cost_embeddings(openai_result)
                
                return GSTBillAnalysis(
                    contractor_name=openai_result.get("contractor_name", "Unknown"),
                    gst_number=openai_result.get("gst_number", "N/A"),
                    total_amount=float(openai_result.get("total_amount", 0)),
                    tax_amount=float(openai_result.get("tax_amount", 0)),
                    date=openai_result.get("date"),
                    items=openai_result.get("items", []),
                    is_valid=True,
                    confidence_score=openai_result.get("confidence", 0.7),
                    embeddings=embeddings,
                    ai_provider="openai"
                )
            
            # Fallback analysis
            return self._fallback_gst_analysis("AI analysis failed")
            
        except Exception as e:
            # Handle error with comprehensive error handling
            error_context = {
                "service_name": "gst_bill_analysis",
                "issue_id": issue_id,
                "image_size": len(image_data) if image_data else 0
            }
            
            await error_handler.handle_ai_service_error(e, error_context, fallback_enabled=True)
            
            return self._fallback_gst_analysis(f"Analysis error: {str(e)}")
    
    async def analyze_work_quality(
        self, 
        before_image: str, 
        after_image: str, 
        issue_type: str
    ) -> QualityAssessment:
        """
        Analyze work quality using before/after image comparison.
        
        Args:
            before_image: Base64 encoded before image
            after_image: Base64 encoded after image
            issue_type: Type of civic issue
            
        Returns:
            QualityAssessment with detailed quality metrics
        """
        try:
            if not before_image or not after_image:
                return self._fallback_quality_assessment("Missing images")
            
            # Use existing comparison functionality from ai_vision
            comparison_result = await compare_before_after(before_image, after_image)
            
            # Enhanced quality assessment using LLaMA
            enhanced_assessment = await self._enhance_quality_assessment(
                comparison_result, issue_type, before_image, after_image
            )
            
            return QualityAssessment(
                quality_score=enhanced_assessment.get("quality_score", comparison_result.get("quality_score", 5)),
                resolution_confidence=enhanced_assessment.get("resolution_confidence", comparison_result.get("resolution_confidence", 0.5)),
                visual_consistency=comparison_result.get("visual_consistency", False),
                technical_assessment=enhanced_assessment.get("technical_assessment", comparison_result.get("technical_assessment", "")),
                ai_provider=enhanced_assessment.get("ai_provider", "gemini")
            )
            
        except Exception as e:
            error_context = {
                "service_name": "work_quality_assessment",
                "issue_type": issue_type,
                "has_before_image": bool(before_image),
                "has_after_image": bool(after_image)
            }
            
            await error_handler.handle_ai_service_error(e, error_context, fallback_enabled=True)
            
            return self._fallback_quality_assessment(f"Quality assessment error: {str(e)}")
    
    async def calculate_cost_estimate(
        self, 
        quality_assessment: QualityAssessment, 
        issue_complexity: Dict[str, Any]
    ) -> CostEstimate:
        """
        Calculate AI-powered cost estimate based on quality assessment and complexity.
        
        Args:
            quality_assessment: Work quality assessment result
            issue_complexity: Dictionary with issue complexity factors
            
        Returns:
            CostEstimate with detailed cost breakdown
        """
        try:
            # Prepare analysis context
            analysis_context = {
                "quality_score": quality_assessment.quality_score,
                "resolution_confidence": quality_assessment.resolution_confidence,
                "issue_type": issue_complexity.get("issue_type", "other"),
                "severity": issue_complexity.get("severity", "medium"),
                "location_type": issue_complexity.get("location_type", "residential"),
                "department": issue_complexity.get("department", "General")
            }
            
            # Get AI-powered cost estimate using LLaMA
            llama_estimate = await self._get_llama_cost_estimate(analysis_context)
            
            if llama_estimate:
                return CostEstimate(
                    estimated_amount=llama_estimate.get("estimated_amount", 5000.0),
                    confidence_score=llama_estimate.get("confidence_score", 0.7),
                    cost_breakdown=llama_estimate.get("cost_breakdown", {}),
                    justification=llama_estimate.get("justification", "AI-powered cost estimation"),
                    risk_factors=llama_estimate.get("risk_factors", []),
                    ai_provider="llama"
                )
            
            # Fallback to rule-based estimation
            return self._fallback_cost_estimate(analysis_context)
            
        except Exception as e:
            error_context = {
                "service_name": "cost_estimation",
                "issue_type": issue_complexity.get("issue_type"),
                "quality_score": quality_assessment.quality_score
            }
            
            await error_handler.handle_ai_service_error(e, error_context, fallback_enabled=True)
            
            return self._fallback_cost_estimate(issue_complexity)
    
    async def analyze_budget_governance(
        self, 
        spending_data: List[Dict[str, Any]]
    ) -> GovernanceAnalysis:
        """
        Analyze budget governance and compliance using AI.
        
        Args:
            spending_data: List of spending records for analysis
            
        Returns:
            GovernanceAnalysis with compliance insights
        """
        try:
            if not spending_data:
                return self._fallback_governance_analysis("No spending data provided")
            
            # Prepare governance analysis prompt
            governance_prompt = self._prepare_governance_prompt(spending_data)
            
            # Get LLaMA governance analysis
            llama_analysis = await self._get_llama_governance_analysis(governance_prompt)
            
            if llama_analysis:
                return GovernanceAnalysis(
                    compliance_score=llama_analysis.get("compliance_score", 7.5),
                    violations_detected=llama_analysis.get("violations_detected", []),
                    spending_anomalies=llama_analysis.get("spending_anomalies", []),
                    recommendations=llama_analysis.get("recommendations", []),
                    transparency_metrics=llama_analysis.get("transparency_metrics", {})
                )
            
            # Fallback governance analysis
            return self._fallback_governance_analysis("AI analysis unavailable")
            
        except Exception as e:
            error_context = {
                "service_name": "governance_analysis",
                "spending_records_count": len(spending_data) if spending_data else 0
            }
            
            await error_handler.handle_ai_service_error(e, error_context, fallback_enabled=True)
            
            return self._fallback_governance_analysis(f"Governance analysis error: {str(e)}")
    
    async def check_service_health(self) -> Dict[str, Any]:
        """
        Check health status of all AI services with fallback integration.
        
        Returns:
            Dict with health status of all services
        """
        try:
            current_time = datetime.utcnow()
            
            # Check if we need to refresh health status
            if self._should_refresh_health_check(current_time):
                await self._refresh_service_health()
                self.last_health_check["timestamp"] = current_time
            
            # Get fallback service health monitoring
            fallback_health = await ai_fallback_service.monitor_service_health()
            
            return {
                "overall_health": self._calculate_overall_health(),
                "services": self.service_health_cache,
                "fallback_status": fallback_health,
                "last_updated": self.last_health_check.get("timestamp", current_time).isoformat(),
                "next_check_in": (current_time + self.health_check_interval).isoformat()
            }
            
        except Exception as e:
            return {
                "overall_health": "unhealthy",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def get_service_with_fallback(
        self, 
        primary_service: str, 
        operation_type: str
    ) -> Dict[str, Any]:
        """
        Get best available service with automatic fallback.
        
        Args:
            primary_service: Preferred primary service
            operation_type: Type of operation
            
        Returns:
            Dict with selected service and fallback information
        """
        try:
            # Use fallback service for intelligent switching
            switch_result = await ai_fallback_service.auto_switch_services(primary_service, operation_type)
            
            return {
                "selected_service": switch_result["selected_service"],
                "fallback_used": switch_result["selected_service"] != primary_service,
                "switch_reason": switch_result.get("switch_reason", "No switch needed"),
                "service_health": switch_result.get("service_health", {}),
                "timestamp": switch_result.get("timestamp")
            }
            
        except Exception as e:
            return {
                "selected_service": "fallback",
                "fallback_used": True,
                "switch_reason": f"Service selection failed: {str(e)}",
                "error": str(e)
            }
    
    # Private helper methods
    
    async def _analyze_gst_with_gemini(self, image_base64: str) -> Optional[Dict[str, Any]]:
        """Analyze GST bill using Gemini Vision API."""
        if not GEMINI_API_KEY:
            return None
        
        gst_prompt = """
        You are a municipal audit AI. Analyze this GST bill/invoice image and extract:
        
        1. "contractor_name": Company/contractor name
        2. "gst_number": GSTIN (15-character alphanumeric)
        3. "total_amount": Total amount including taxes (float)
        4. "tax_amount": GST/tax amount (float)
        5. "date": Bill date (YYYY-MM-DD format)
        6. "items": Array of {description, quantity, rate, amount}
        7. "is_valid": Boolean - true if legitimate invoice
        8. "confidence": Float 0.0-1.0 confidence in extraction
        
        Respond ONLY with valid JSON.
        """
        
        try:
            async with httpx.AsyncClient() as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
                
                payload = {
                    "contents": [
                        {
                            "parts": [
                                {"text": gst_prompt},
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
                    
                    # Clean and parse JSON
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    
                    return json.loads(content.strip())
                    
        except Exception as e:
            print(f"Gemini GST analysis error: {e}")
            return None
    
    async def _analyze_gst_with_openai(self, image_base64: str) -> Optional[Dict[str, Any]]:
        """Analyze GST bill using OpenAI as fallback."""
        if not OPENAI_API_KEY:
            return None
        
        gst_prompt = """
        Extract GST bill details from this image. Return JSON with:
        contractor_name, gst_number, total_amount, tax_amount, date, items, is_valid, confidence
        """
        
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
                            {"role": "system", "content": gst_prompt},
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": "Extract GST bill details from this image."},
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
                    
        except Exception as e:
            print(f"OpenAI GST analysis error: {e}")
            return None
    
    async def _generate_cost_embeddings(self, gst_data: Dict[str, Any]) -> Optional[List[float]]:
        """Generate HuggingFace embeddings for cost validation."""
        if not HUGGINGFACE_API_KEY:
            return None
        
        try:
            # Prepare text for embedding
            embedding_text = f"""
            Contractor: {gst_data.get('contractor_name', 'Unknown')}
            GST Number: {gst_data.get('gst_number', 'N/A')}
            Total Amount: {gst_data.get('total_amount', 0)}
            Tax Amount: {gst_data.get('tax_amount', 0)}
            Items: {json.dumps(gst_data.get('items', []))}
            """
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2",
                    headers={"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"},
                    json={"inputs": embedding_text.strip()},
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    return response.json()
                    
        except Exception as e:
            print(f"HuggingFace embeddings error: {e}")
            return None
    
    async def _enhance_quality_assessment(
        self, 
        comparison_result: Dict[str, Any], 
        issue_type: str,
        before_image: str,
        after_image: str
    ) -> Dict[str, Any]:
        """Enhance quality assessment using LLaMA analysis."""
        
        enhancement_prompt = f"""
        Analyze this civic issue resolution quality based on before/after comparison:
        
        Issue Type: {issue_type}
        Initial Comparison: {json.dumps(comparison_result, indent=2)}
        
        Provide enhanced assessment with:
        1. "quality_score": Float 1-10 (10 = perfect resolution)
        2. "resolution_confidence": Float 0.0-1.0
        3. "technical_assessment": Detailed technical evaluation
        4. "improvement_suggestions": List of quality improvements
        5. "compliance_rating": Float 0.0-1.0 municipal standards compliance
        
        Respond ONLY with valid JSON.
        """
        
        try:
            llama_result = await self._query_llama(enhancement_prompt)
            if llama_result:
                llama_result["ai_provider"] = "llama"
                return llama_result
                
            # Fallback to basic enhancement
            return {
                "quality_score": comparison_result.get("quality_score", 5),
                "resolution_confidence": comparison_result.get("resolution_confidence", 0.5),
                "technical_assessment": comparison_result.get("technical_assessment", "Basic comparison completed"),
                "improvement_suggestions": ["Manual verification recommended"],
                "compliance_rating": 0.7,
                "ai_provider": "fallback"
            }
            
        except Exception as e:
            return {
                "quality_score": comparison_result.get("quality_score", 5),
                "resolution_confidence": comparison_result.get("resolution_confidence", 0.5),
                "technical_assessment": f"Enhancement failed: {str(e)}",
                "improvement_suggestions": [],
                "compliance_rating": 0.5,
                "ai_provider": "error"
            }
    
    async def _get_llama_cost_estimate(self, analysis_context: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Get cost estimate using LLaMA analysis."""
        
        cost_prompt = f"""
        Calculate municipal repair cost estimate based on this analysis:
        
        Context: {json.dumps(analysis_context, indent=2)}
        
        Provide cost estimate with:
        1. "estimated_amount": Float total estimated cost in INR
        2. "confidence_score": Float 0.0-1.0 confidence in estimate
        3. "cost_breakdown": Object with material, labor, equipment costs
        4. "justification": String explaining cost calculation
        5. "risk_factors": Array of potential cost overrun risks
        6. "optimization_suggestions": Array of cost optimization ideas
        
        Consider municipal guidelines and local market rates.
        Respond ONLY with valid JSON.
        """
        
        try:
            return await self._query_llama(cost_prompt)
        except Exception as e:
            print(f"LLaMA cost estimate error: {e}")
            return None
    
    async def _prepare_governance_prompt(self, spending_data: List[Dict[str, Any]]) -> str:
        """Prepare governance analysis prompt."""
        
        # Summarize spending data for analysis
        total_amount = sum(record.get("amount", 0) for record in spending_data)
        issue_types = list(set(record.get("issue_type", "unknown") for record in spending_data))
        departments = list(set(record.get("department", "unknown") for record in spending_data))
        
        return f"""
        Analyze municipal spending governance and compliance:
        
        Spending Summary:
        - Total Records: {len(spending_data)}
        - Total Amount: ₹{total_amount:,.2f}
        - Issue Types: {issue_types}
        - Departments: {departments}
        
        Sample Records: {json.dumps(spending_data[:5], indent=2)}
        
        Provide governance analysis with:
        1. "compliance_score": Float 1.0-10.0 overall compliance rating
        2. "violations_detected": Array of compliance violations found
        3. "spending_anomalies": Array of unusual spending patterns
        4. "recommendations": Array of governance improvement suggestions
        5. "transparency_metrics": Object with transparency scores
        6. "efficiency_rating": Float 0.0-1.0 spending efficiency
        
        Focus on municipal governance best practices and transparency.
        Respond ONLY with valid JSON.
        """
    
    async def _get_llama_governance_analysis(self, governance_prompt: str) -> Optional[Dict[str, Any]]:
        """Get governance analysis using LLaMA."""
        try:
            return await self._query_llama(governance_prompt)
        except Exception as e:
            print(f"LLaMA governance analysis error: {e}")
            return None
    
    async def _query_llama(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Query LLaMA model via Groq API."""
        if not GROQ_API_KEY:
            return None
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api.groq.com/openai/v1/chat/completions",
                    headers={
                        "Authorization": f"Bearer {GROQ_API_KEY}",
                        "Content-Type": "application/json"
                    },
                    json={
                        "model": "llama-3.1-70b-versatile",
                        "messages": [
                            {"role": "system", "content": "You are a municipal AI analyst. Respond only with valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1500
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    content = result["choices"][0]["message"]["content"]
                    
                    # Clean and parse JSON
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    
                    return json.loads(content.strip())
                    
        except Exception as e:
            print(f"LLaMA query error: {e}")
            return None
    
    def _should_refresh_health_check(self, current_time: datetime) -> bool:
        """Check if health status needs refresh."""
        last_check = self.last_health_check.get("timestamp")
        if not last_check:
            return True
        
        return current_time - last_check > self.health_check_interval
    
    async def _refresh_service_health(self) -> None:
        """Refresh health status of all AI services."""
        try:
            # Check Gemini health
            self.service_health_cache["gemini"] = await self._check_gemini_health()
            
            # Check OpenAI health
            self.service_health_cache["openai"] = await self._check_openai_health()
            
            # Check LLaMA/Groq health
            self.service_health_cache["llama"] = await self._check_llama_health()
            
            # Check HuggingFace health
            self.service_health_cache["huggingface"] = await self._check_huggingface_health()
            
        except Exception as e:
            print(f"Health check refresh error: {e}")
    
    async def _check_gemini_health(self) -> Dict[str, Any]:
        """Check Gemini API health."""
        if not GEMINI_API_KEY:
            return {"healthy": False, "reason": "no_api_key"}
        
        try:
            # Simple health check with minimal request
            async with httpx.AsyncClient() as client:
                url = f"https://generativelanguage.googleapis.com/v1beta/models?key={GEMINI_API_KEY}"
                response = await client.get(url, timeout=10.0)
                
                return {
                    "healthy": response.status_code == 200,
                    "status_code": response.status_code,
                    "response_time_ms": 100,  # Approximate
                    "last_check": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    async def _check_openai_health(self) -> Dict[str, Any]:
        """Check OpenAI API health."""
        if not OPENAI_API_KEY:
            return {"healthy": False, "reason": "no_api_key"}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.openai.com/v1/models",
                    headers={"Authorization": f"Bearer {OPENAI_API_KEY}"},
                    timeout=10.0
                )
                
                return {
                    "healthy": response.status_code == 200,
                    "status_code": response.status_code,
                    "response_time_ms": 150,  # Approximate
                    "last_check": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    async def _check_llama_health(self) -> Dict[str, Any]:
        """Check LLaMA/Groq API health."""
        if not GROQ_API_KEY:
            return {"healthy": False, "reason": "no_api_key"}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(
                    "https://api.groq.com/openai/v1/models",
                    headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                    timeout=10.0
                )
                
                return {
                    "healthy": response.status_code == 200,
                    "status_code": response.status_code,
                    "response_time_ms": 80,  # Approximate
                    "last_check": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    async def _check_huggingface_health(self) -> Dict[str, Any]:
        """Check HuggingFace API health."""
        if not HUGGINGFACE_API_KEY:
            return {"healthy": False, "reason": "no_api_key"}
        
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    "https://api-inference.huggingface.co/models/sentence-transformers/all-MiniLM-L6-v2",
                    headers={"Authorization": f"Bearer {HUGGINGFACE_API_KEY}"},
                    json={"inputs": "health check"},
                    timeout=10.0
                )
                
                return {
                    "healthy": response.status_code == 200,
                    "status_code": response.status_code,
                    "response_time_ms": 200,  # Approximate
                    "last_check": datetime.utcnow().isoformat()
                }
                
        except Exception as e:
            return {
                "healthy": False,
                "error": str(e),
                "last_check": datetime.utcnow().isoformat()
            }
    
    def _calculate_overall_health(self) -> str:
        """Calculate overall health status."""
        if not self.service_health_cache:
            return "unknown"
        
        healthy_services = sum(1 for service in self.service_health_cache.values() if service.get("healthy", False))
        total_services = len(self.service_health_cache)
        
        if healthy_services == total_services:
            return "healthy"
        elif healthy_services >= total_services * 0.5:
            return "degraded"
        else:
            return "unhealthy"
    
    # Fallback methods
    
    def _fallback_gst_analysis(self, error_reason: str) -> GSTBillAnalysis:
        """Fallback GST analysis when AI services fail."""
        return GSTBillAnalysis(
            contractor_name="Unknown",
            gst_number="N/A",
            total_amount=0.0,
            tax_amount=0.0,
            date=None,
            items=[],
            is_valid=False,
            confidence_score=0.0,
            embeddings=None,
            ai_provider="fallback"
        )
    
    def _fallback_quality_assessment(self, error_reason: str) -> QualityAssessment:
        """Fallback quality assessment when AI services fail."""
        return QualityAssessment(
            quality_score=5.0,
            resolution_confidence=0.5,
            visual_consistency=False,
            technical_assessment=f"Quality assessment unavailable: {error_reason}",
            ai_provider="fallback"
        )
    
    def _fallback_cost_estimate(self, context: Dict[str, Any]) -> CostEstimate:
        """Fallback cost estimate using rule-based calculation with fallback service."""
        
        try:
            # Use AI fallback service for comprehensive rule-based calculation
            import asyncio
            loop = asyncio.get_event_loop()
            fallback_result = loop.run_until_complete(
                ai_fallback_service.get_cost_calculation_fallback(context)
            )
            
            if fallback_result.success:
                result_data = fallback_result.result
                return CostEstimate(
                    estimated_amount=result_data["estimated_amount"],
                    confidence_score=result_data["confidence_score"],
                    cost_breakdown=result_data["cost_breakdown"],
                    justification=result_data["justification"],
                    risk_factors=result_data["risk_factors"],
                    ai_provider="fallback_service"
                )
        except Exception as e:
            print(f"Fallback service error: {e}")
        
        # Basic fallback if fallback service fails
        base_costs = {
            "pothole": 5000,
            "open_manhole": 15000,
            "water_leakage": 8000,
            "broken_streetlight": 3000,
            "garbage_overflow": 2000,
            "road_damage": 12000,
            "drainage_block": 6000,
            "illegal_construction": 25000,
            "encroachment": 10000,
            "other": 5000
        }
        
        issue_type = context.get("issue_type", "other")
        base_cost = base_costs.get(issue_type, 5000)
        
        # Apply severity multiplier
        severity_multipliers = {"critical": 1.5, "high": 1.2, "medium": 1.0, "low": 0.8}
        severity = context.get("severity", "medium")
        final_amount = base_cost * severity_multipliers.get(severity, 1.0)
        
        return CostEstimate(
            estimated_amount=final_amount,
            confidence_score=0.6,
            cost_breakdown={
                "material_cost": final_amount * 0.6,
                "labor_cost": final_amount * 0.3,
                "equipment_cost": final_amount * 0.1
            },
            justification=f"Basic rule-based cost calculation for {issue_type}. AI services unavailable.",
            risk_factors=["Weather delays may increase costs"],
            ai_provider="basic_fallback"
        )
    
    def _fallback_governance_analysis(self, error_reason: str) -> GovernanceAnalysis:
        """Fallback governance analysis using fallback service."""
        
        try:
            # Use AI fallback service for comprehensive governance analysis
            import asyncio
            loop = asyncio.get_event_loop()
            fallback_result = loop.run_until_complete(
                ai_fallback_service.get_governance_analysis_fallback([])
            )
            
            if fallback_result.success:
                result_data = fallback_result.result
                return GovernanceAnalysis(
                    compliance_score=result_data["compliance_score"],
                    violations_detected=result_data["violations_detected"],
                    spending_anomalies=result_data["spending_anomalies"],
                    recommendations=result_data["recommendations"],
                    transparency_metrics=result_data["transparency_metrics"]
                )
        except Exception as e:
            print(f"Fallback governance service error: {e}")
        
        # Basic fallback if fallback service fails
        return GovernanceAnalysis(
            compliance_score=7.0,
            violations_detected=[],
            spending_anomalies=[],
            recommendations=["Implement automated monitoring", "Review spending patterns manually"],
            transparency_metrics={"public_disclosure_score": 0.8, "audit_completeness": 0.9}
        )


# Global AI integration service instance
ai_integration_service = AIIntegrationService()