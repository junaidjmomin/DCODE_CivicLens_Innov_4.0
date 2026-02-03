"""
Budget Analysis Service with AI Integration

This service provides AI-powered budget analysis, disbursement calculation,
and cost estimation capabilities for the Smart Budget Management System.
"""

import os
import json
import httpx
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from dotenv import load_dotenv

from app.services.ai_vision import analyze_with_gemini, analyze_with_openai
from app.services.error_handling import error_handler, ErrorCategory, RetryConfig

# Load environment variables
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Municipal guidelines for cost calculation weighting
MUNICIPAL_GUIDELINES = {
    "issue_type_weights": {
        "pothole": {"base_cost": 5000, "complexity_multiplier": 1.2, "urgency_weight": 0.8},
        "open_manhole": {"base_cost": 15000, "complexity_multiplier": 1.5, "urgency_weight": 1.2},
        "water_leakage": {"base_cost": 8000, "complexity_multiplier": 1.3, "urgency_weight": 1.0},
        "broken_streetlight": {"base_cost": 3000, "complexity_multiplier": 1.1, "urgency_weight": 0.7},
        "garbage_overflow": {"base_cost": 2000, "complexity_multiplier": 1.0, "urgency_weight": 0.6},
        "road_damage": {"base_cost": 12000, "complexity_multiplier": 1.4, "urgency_weight": 1.1},
        "drainage_block": {"base_cost": 6000, "complexity_multiplier": 1.2, "urgency_weight": 0.9},
        "illegal_construction": {"base_cost": 25000, "complexity_multiplier": 2.0, "urgency_weight": 1.5},
        "encroachment": {"base_cost": 10000, "complexity_multiplier": 1.3, "urgency_weight": 1.0},
        "other": {"base_cost": 5000, "complexity_multiplier": 1.0, "urgency_weight": 0.8}
    },
    "quality_score_weights": {
        "excellent": 1.2,
        "good": 1.0,
        "fair": 0.8,
        "poor": 0.6
    },
    "department_efficiency_factors": {
        "PWD": 1.0,
        "Sanitation": 0.9,
        "Water": 1.1,
        "Electrical": 0.95,
        "General": 1.0
    },
    "location_complexity_factors": {
        "high_traffic": 1.3,
        "residential": 1.0,
        "commercial": 1.1,
        "industrial": 1.2,
        "rural": 0.8
    }
}

@dataclass
class DisbursementCalculation:
    """Result of disbursement calculation with detailed breakdown."""
    amount: float
    confidence_score: float
    cost_breakdown: Dict[str, float]
    quality_assessment: Dict[str, Any]
    governance_compliance: bool
    justification: str
    ai_provider: str = "llama"
    calculated_at: datetime = None
    
    def __post_init__(self):
        if self.calculated_at is None:
            self.calculated_at = datetime.utcnow()

@dataclass
class SpendingAnalysis:
    """Analysis of spending patterns and efficiency metrics."""
    total_spent: float
    efficiency_metrics: Dict[str, float]
    trend_analysis: Dict[str, Any]
    optimization_opportunities: List[str]
    comparative_analysis: Dict[str, Any]
    analysis_period: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()

@dataclass
class GovernanceReport:
    """AI-powered governance insights and compliance analysis."""
    governance_score: float
    compliance_violations: List[Dict[str, Any]]
    spending_anomalies: List[Dict[str, Any]]
    efficiency_recommendations: List[str]
    transparency_metrics: Dict[str, float]
    citizen_impact_score: float
    fiscal_year: str
    generated_at: datetime = None
    
    def __post_init__(self):
        if self.generated_at is None:
            self.generated_at = datetime.utcnow()


class BudgetAnalysisService:
    """
    Core service for AI-powered budget analysis and fund calculation.
    
    This service integrates with LLaMA AI services to provide intelligent
    budget analysis, cost estimation, and governance insights.
    """
    
    def __init__(self):
        self.municipal_guidelines = MUNICIPAL_GUIDELINES
        
    async def calculate_disbursement_amount(
        self, 
        ticket_data: Dict[str, Any],
        before_image: str = None,
        after_image: str = None
    ) -> DisbursementCalculation:
        """
        Calculate appropriate disbursement amount using AI analysis with error handling.
        
        Args:
            ticket_data: Dictionary containing ticket information
            before_image: Base64 encoded before image (optional)
            after_image: Base64 encoded after image (optional)
            
        Returns:
            DisbursementCalculation with detailed cost breakdown
        """
        try:
            # Extract basic ticket information
            issue_type = ticket_data.get("issue_type", "other")
            severity = ticket_data.get("severity", "medium")
            location_type = ticket_data.get("location_type", "residential")
            department = ticket_data.get("department", "General")
            
            # Get base cost from municipal guidelines
            base_cost = self._get_base_cost(issue_type)
            
            # Perform AI-powered quality assessment if images are provided
            quality_assessment = {}
            quality_multiplier = 1.0
            
            if before_image and after_image:
                try:
                    quality_assessment = await self._analyze_work_quality(
                        before_image, after_image, issue_type
                    )
                    quality_multiplier = self._calculate_quality_multiplier(quality_assessment)
                except Exception as e:
                    # Handle AI service error
                    error_context = {
                        "service_name": "gemini_vision",
                        "issue_id": ticket_data.get("issue_id"),
                        "issue_type": issue_type
                    }
                    
                    await error_handler.handle_ai_service_error(e, error_context, fallback_enabled=True)
                    
                    # Use fallback quality assessment
                    quality_assessment = {
                        "quality_score": 5,
                        "resolution_confidence": 0.5,
                        "ai_provider": "fallback",
                        "error": str(e)
                    }
                    quality_multiplier = 1.0
            
            # Calculate cost components
            cost_breakdown = self._calculate_cost_breakdown(
                base_cost, issue_type, severity, location_type, 
                department, quality_multiplier
            )
            
            # Get AI-powered cost validation and justification
            ai_analysis = await self._get_ai_cost_validation_with_error_handling(
                ticket_data, cost_breakdown, quality_assessment
            )
            
            # Calculate final amount
            final_amount = sum(cost_breakdown.values())
            
            # Apply AI confidence adjustment
            confidence_score = ai_analysis.get("confidence", 0.8)
            if confidence_score < 0.7:
                # Reduce amount for low confidence
                final_amount *= 0.9
                
            # Check governance compliance
            governance_compliance = await self._check_governance_compliance(
                final_amount, issue_type, department
            )
            
            return DisbursementCalculation(
                amount=round(final_amount, 2),
                confidence_score=confidence_score,
                cost_breakdown=cost_breakdown,
                quality_assessment=quality_assessment,
                governance_compliance=governance_compliance,
                justification=ai_analysis.get("justification", "Standard cost calculation applied"),
                ai_provider=ai_analysis.get("provider", "llama")
            )
            
        except Exception as e:
            # Handle calculation error with comprehensive error handling
            error_context = {
                "issue_id": ticket_data.get("issue_id"),
                "issue_type": ticket_data.get("issue_type"),
                "department": ticket_data.get("department"),
                "calculation_stage": "disbursement_calculation"
            }
            
            await error_handler.handle_disbursement_error(e, error_context)
            
            # Fallback to rule-based calculation
            return self._fallback_calculation(ticket_data, str(e))
    
    async def analyze_spending_patterns(
        self, 
        department: str, 
        time_period: str
    ) -> SpendingAnalysis:
        """
        Analyze spending patterns using AI to identify trends and efficiency metrics.
        
        Args:
            department: Department to analyze (e.g., "PWD", "Sanitation")
            time_period: Time period for analysis (e.g., "monthly", "quarterly")
            
        Returns:
            SpendingAnalysis with trends and recommendations
        """
        try:
            # This would typically fetch data from database
            # For now, we'll simulate with sample data structure
            sample_spending_data = {
                "total_spent": 150000.0,
                "issue_count": 45,
                "average_cost_per_issue": 3333.33,
                "department": department,
                "period": time_period
            }
            
            # Get AI analysis of spending patterns
            ai_analysis = await self._analyze_spending_with_ai(sample_spending_data)
            
            efficiency_metrics = {
                "cost_per_issue": sample_spending_data["average_cost_per_issue"],
                "resolution_rate": ai_analysis.get("resolution_rate", 0.85),
                "budget_utilization": ai_analysis.get("budget_utilization", 0.75),
                "citizen_satisfaction": ai_analysis.get("citizen_satisfaction", 0.80)
            }
            
            trend_analysis = {
                "spending_trend": ai_analysis.get("spending_trend", "stable"),
                "seasonal_patterns": ai_analysis.get("seasonal_patterns", {}),
                "cost_efficiency_trend": ai_analysis.get("cost_efficiency_trend", "improving")
            }
            
            optimization_opportunities = ai_analysis.get("optimization_opportunities", [
                "Implement preventive maintenance programs",
                "Optimize contractor selection process",
                "Improve issue prioritization algorithms"
            ])
            
            comparative_analysis = {
                "vs_previous_period": ai_analysis.get("vs_previous_period", {}),
                "vs_other_departments": ai_analysis.get("vs_other_departments", {}),
                "vs_city_average": ai_analysis.get("vs_city_average", {})
            }
            
            return SpendingAnalysis(
                total_spent=sample_spending_data["total_spent"],
                efficiency_metrics=efficiency_metrics,
                trend_analysis=trend_analysis,
                optimization_opportunities=optimization_opportunities,
                comparative_analysis=comparative_analysis,
                analysis_period=time_period
            )
            
        except Exception as e:
            # Return basic analysis on error
            return self._fallback_spending_analysis(department, time_period, str(e))
    
    async def generate_governance_insights(
        self, 
        fiscal_year: str
    ) -> GovernanceReport:
        """
        Generate AI-powered governance insights and compliance analysis.
        
        Args:
            fiscal_year: Fiscal year for analysis (e.g., "2024-25")
            
        Returns:
            GovernanceReport with compliance and recommendations
        """
        try:
            # This would typically fetch comprehensive data from database
            # For now, we'll simulate with sample governance data
            governance_data = {
                "total_disbursements": 2500000.0,
                "total_issues_resolved": 750,
                "average_resolution_time": 5.2,
                "fiscal_year": fiscal_year
            }
            
            # Get AI governance analysis
            ai_governance = await self._analyze_governance_with_ai(governance_data)
            
            governance_score = ai_governance.get("governance_score", 7.5)
            
            compliance_violations = ai_governance.get("compliance_violations", [])
            
            spending_anomalies = ai_governance.get("spending_anomalies", [])
            
            efficiency_recommendations = ai_governance.get("efficiency_recommendations", [
                "Implement automated disbursement workflows",
                "Enhance contractor performance monitoring",
                "Improve budget allocation algorithms"
            ])
            
            transparency_metrics = {
                "public_disclosure_score": ai_governance.get("transparency_score", 0.85),
                "audit_trail_completeness": ai_governance.get("audit_completeness", 0.92),
                "citizen_access_score": ai_governance.get("citizen_access", 0.78)
            }
            
            citizen_impact_score = ai_governance.get("citizen_impact_score", 8.2)
            
            return GovernanceReport(
                governance_score=governance_score,
                compliance_violations=compliance_violations,
                spending_anomalies=spending_anomalies,
                efficiency_recommendations=efficiency_recommendations,
                transparency_metrics=transparency_metrics,
                citizen_impact_score=citizen_impact_score,
                fiscal_year=fiscal_year
            )
            
        except Exception as e:
            # Return basic governance report on error
            return self._fallback_governance_report(fiscal_year, str(e))
    
    # Private helper methods
    
    def _get_base_cost(self, issue_type: str) -> float:
        """Get base cost for issue type from municipal guidelines."""
        return self.municipal_guidelines["issue_type_weights"].get(
            issue_type, self.municipal_guidelines["issue_type_weights"]["other"]
        )["base_cost"]
    
    async def _analyze_work_quality(
        self, 
        before_image: str, 
        after_image: str, 
        issue_type: str
    ) -> Dict[str, Any]:
        """Analyze work quality using Gemini vision AI."""
        try:
            # Use existing Gemini integration for image comparison
            from app.services.ai_vision import compare_before_after
            
            comparison_result = await compare_before_after(before_image, after_image)
            
            return {
                "quality_score": comparison_result.get("quality_score", 5),
                "resolution_confidence": comparison_result.get("resolution_confidence", 0.5),
                "visual_consistency": comparison_result.get("visual_consistency", False),
                "technical_assessment": comparison_result.get("technical_assessment", ""),
                "ai_provider": "gemini"
            }
            
        except Exception as e:
            return {
                "quality_score": 5,
                "resolution_confidence": 0.5,
                "visual_consistency": False,
                "technical_assessment": f"Quality analysis failed: {str(e)}",
                "ai_provider": "fallback"
            }
    
    def _calculate_quality_multiplier(self, quality_assessment: Dict[str, Any]) -> float:
        """Calculate quality multiplier based on AI assessment."""
        quality_score = quality_assessment.get("quality_score", 5)
        
        if quality_score >= 9:
            return self.municipal_guidelines["quality_score_weights"]["excellent"]
        elif quality_score >= 7:
            return self.municipal_guidelines["quality_score_weights"]["good"]
        elif quality_score >= 5:
            return self.municipal_guidelines["quality_score_weights"]["fair"]
        else:
            return self.municipal_guidelines["quality_score_weights"]["poor"]
    
    def _calculate_cost_breakdown(
        self, 
        base_cost: float, 
        issue_type: str, 
        severity: str, 
        location_type: str,
        department: str, 
        quality_multiplier: float
    ) -> Dict[str, float]:
        """Calculate detailed cost breakdown with municipal guidelines weighting."""
        
        # Get weighting factors
        issue_weights = self.municipal_guidelines["issue_type_weights"][issue_type]
        dept_factor = self.municipal_guidelines["department_efficiency_factors"].get(department, 1.0)
        location_factor = self.municipal_guidelines["location_complexity_factors"].get(location_type, 1.0)
        
        # Severity multiplier
        severity_multipliers = {"critical": 1.5, "high": 1.2, "medium": 1.0, "low": 0.8}
        severity_multiplier = severity_multipliers.get(severity, 1.0)
        
        # Calculate components
        material_cost = base_cost * 0.6 * issue_weights["complexity_multiplier"]
        labor_cost = base_cost * 0.3 * dept_factor
        equipment_cost = base_cost * 0.1 * location_factor
        
        # Apply multipliers
        total_before_quality = (material_cost + labor_cost + equipment_cost) * severity_multiplier
        quality_adjustment = total_before_quality * (quality_multiplier - 1.0)
        
        return {
            "material_cost": round(material_cost, 2),
            "labor_cost": round(labor_cost, 2),
            "equipment_cost": round(equipment_cost, 2),
            "severity_adjustment": round(total_before_quality - base_cost, 2),
            "quality_adjustment": round(quality_adjustment, 2),
            "base_amount": round(total_before_quality, 2)
        }
    
    async def _get_ai_cost_validation_with_error_handling(
        self, 
        ticket_data: Dict[str, Any], 
        cost_breakdown: Dict[str, float],
        quality_assessment: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Get AI validation and justification for cost calculation with error handling."""
        
        # Prepare prompt for LLaMA analysis
        analysis_prompt = f"""
        You are a municipal budget analyst. Validate this cost calculation for a civic issue repair:
        
        Issue Details:
        - Type: {ticket_data.get('issue_type', 'unknown')}
        - Severity: {ticket_data.get('severity', 'medium')}
        - Location: {ticket_data.get('location_type', 'residential')}
        - Department: {ticket_data.get('department', 'General')}
        
        Cost Breakdown:
        {json.dumps(cost_breakdown, indent=2)}
        
        Quality Assessment:
        {json.dumps(quality_assessment, indent=2)}
        
        Provide a JSON response with:
        1. "confidence": Float 0.0-1.0 indicating confidence in the cost estimate
        2. "justification": String explaining the cost calculation rationale
        3. "recommendations": List of any cost optimization suggestions
        4. "risk_factors": List of potential cost overrun risks
        
        Respond ONLY with valid JSON.
        """
        
        try:
            # Try LLaMA via Groq first
            ai_result = await self._query_llama_with_retry(analysis_prompt)
            if ai_result:
                ai_result["provider"] = "llama"
                return ai_result
            
            # Fallback to Gemini (more reliable, generous free tier)
            ai_result = await self._query_gemini_text_with_retry(analysis_prompt)
            if ai_result:
                ai_result["provider"] = "gemini"
                return ai_result
                
            # Fallback to OpenAI
            ai_result = await self._query_openai_text_with_retry(analysis_prompt)
            if ai_result:
                ai_result["provider"] = "openai"
                return ai_result
                
        except Exception as e:
            # Handle AI service error
            error_context = {
                "service_name": "llama_cost_validation",
                "issue_id": ticket_data.get("issue_id"),
                "prompt_length": len(analysis_prompt)
            }
            
            await error_handler.handle_ai_service_error(e, error_context, fallback_enabled=True)
        
        # Fallback response
        total_cost = sum(cost_breakdown.values())
        return {
            "confidence": 0.7,
            "justification": f"Standard municipal cost calculation applied for {ticket_data.get('issue_type', 'civic issue')}. Total estimated cost: ₹{total_cost:,.2f}",
            "recommendations": ["Consider bulk procurement for cost savings"],
            "risk_factors": ["Weather delays may increase costs"],
            "provider": "fallback"
        }
    
    async def _query_llama_with_retry(self, prompt: str, max_retries: int = 2) -> Optional[Dict[str, Any]]:
        """Query LLaMA model via Groq API with retry logic."""
        if not GROQ_API_KEY:
            return None
        
        # Try multiple model names in case one is deprecated
        models_to_try = ["llama-3.3-70b-versatile", "llama3-70b-8192", "llama-3.1-8b-instant"]
        
        for model in models_to_try:
            for attempt in range(max_retries + 1):
                try:
                    async with httpx.AsyncClient() as client:
                        response = await client.post(
                            "https://api.groq.com/openai/v1/chat/completions",
                            headers={
                                "Authorization": f"Bearer {GROQ_API_KEY}",
                                "Content-Type": "application/json"
                            },
                            json={
                                "model": model,
                                "messages": [
                                    {"role": "system", "content": "You are a municipal budget analysis AI. Respond only with valid JSON."},
                                    {"role": "user", "content": prompt}
                                ],
                                "temperature": 0.3,
                                "max_tokens": 1000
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
                        elif response.status_code == 400:
                            # Model not found or bad request, try next model
                            print(f"Groq model {model} returned 400, trying next model...")
                            break
                        elif response.status_code == 429:
                            # Rate limited, wait and retry
                            if attempt < max_retries:
                                await asyncio.sleep(2 ** (attempt + 1))
                                continue
                            break
                            
                except Exception as e:
                    if attempt < max_retries:
                        await asyncio.sleep(2 ** attempt)  # Exponential backoff
                        continue
                    else:
                        print(f"LLaMA query with {model} failed: {e}")
                        break
        
        print(f"All Groq models failed after retries")
        return None
    
    async def _query_openai_text_with_retry(self, prompt: str, max_retries: int = 2) -> Optional[Dict[str, Any]]:
        """Query OpenAI for text analysis as fallback with retry logic."""
        if not OPENAI_API_KEY:
            return None
        
        for attempt in range(max_retries + 1):
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        "https://api.openai.com/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {OPENAI_API_KEY}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": "gpt-4o-mini",  # Use cheaper model to reduce rate limits
                            "messages": [
                                {"role": "system", "content": "You are a municipal budget analysis AI. Respond only with valid JSON."},
                                {"role": "user", "content": prompt}
                            ],
                            "temperature": 0.3,
                            "max_tokens": 1000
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
                    elif response.status_code == 429:
                        # Rate limited - wait longer before retry
                        if attempt < max_retries:
                            wait_time = 5 * (attempt + 1)  # 5, 10, 15 seconds
                            print(f"OpenAI rate limited, waiting {wait_time}s before retry...")
                            await asyncio.sleep(wait_time)
                            continue
                        print("OpenAI rate limit exceeded, falling back...")
                        return None
                        
            except Exception as e:
                if attempt < max_retries:
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                    continue
                else:
                    print(f"OpenAI query failed after {max_retries + 1} attempts: {e}")
                    return None
        
        return None
    
    async def _query_gemini_text_with_retry(self, prompt: str, max_retries: int = 2) -> Optional[Dict[str, Any]]:
        """Query Gemini for text analysis as fallback with retry logic."""
        if not GEMINI_API_KEY:
            return None
        
        for attempt in range(max_retries + 1):
            try:
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
                
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        url,
                        headers={"Content-Type": "application/json"},
                        json={
                            "contents": [{
                                "parts": [{"text": f"You are a municipal budget analysis AI. Respond only with valid JSON.\n\n{prompt}"}]
                            }],
                            "generationConfig": {
                                "temperature": 0.3,
                                "maxOutputTokens": 1000
                            }
                        },
                        timeout=30.0
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        content = result["candidates"][0]["content"]["parts"][0]["text"]
                        
                        # Clean and parse JSON
                        if content.startswith("```"):
                            content = content.split("```")[1]
                            if content.startswith("json"):
                                content = content[4:]
                        
                        return json.loads(content.strip())
                    elif response.status_code == 429:
                        if attempt < max_retries:
                            await asyncio.sleep(2 ** (attempt + 1))
                            continue
                        return None
                        
            except Exception as e:
                if attempt < max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue
                else:
                    print(f"Gemini query failed after {max_retries + 1} attempts: {e}")
                    return None
        
        return None
    
    async def _check_governance_compliance(
        self, 
        amount: float, 
        issue_type: str, 
        department: str
    ) -> bool:
        """Check if disbursement complies with governance rules."""
        
        # Basic compliance checks
        max_amounts = {
            "pothole": 25000,
            "open_manhole": 50000,
            "water_leakage": 35000,
            "broken_streetlight": 15000,
            "garbage_overflow": 10000,
            "road_damage": 75000,
            "drainage_block": 30000,
            "illegal_construction": 100000,
            "encroachment": 40000,
            "other": 25000
        }
        
        max_allowed = max_amounts.get(issue_type, 25000)
        
        # Check if amount exceeds limits
        if amount > max_allowed:
            return False
            
        # Additional department-specific checks could be added here
        
        return True
    
    async def _analyze_spending_with_ai(self, spending_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze spending patterns using LLaMA AI."""
        
        analysis_prompt = f"""
        Analyze this municipal spending data and provide insights:
        
        Spending Data:
        {json.dumps(spending_data, indent=2)}
        
        Provide a JSON response with:
        1. "resolution_rate": Float 0.0-1.0 indicating issue resolution efficiency
        2. "budget_utilization": Float 0.0-1.0 indicating budget usage efficiency
        3. "citizen_satisfaction": Float 0.0-1.0 estimated citizen satisfaction
        4. "spending_trend": String ("increasing", "decreasing", "stable")
        5. "cost_efficiency_trend": String ("improving", "declining", "stable")
        6. "optimization_opportunities": List of cost optimization suggestions
        7. "seasonal_patterns": Object with seasonal spending insights
        8. "vs_previous_period": Object with comparison to previous period
        
        Respond ONLY with valid JSON.
        """
        
        try:
            result = await self._query_llama(analysis_prompt)
            if result:
                return result
            
            result = await self._query_gemini_text(analysis_prompt)
            if result:
                return result
                
            result = await self._query_openai_text(analysis_prompt)
            if result:
                return result
                
        except Exception:
            pass
        
        # Fallback analysis
        return {
            "resolution_rate": 0.85,
            "budget_utilization": 0.75,
            "citizen_satisfaction": 0.80,
            "spending_trend": "stable",
            "cost_efficiency_trend": "improving",
            "optimization_opportunities": [
                "Implement preventive maintenance",
                "Optimize contractor selection"
            ],
            "seasonal_patterns": {"monsoon": "higher_costs"},
            "vs_previous_period": {"change": "5% increase"}
        }
    
    async def _analyze_governance_with_ai(self, governance_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze governance metrics using LLaMA AI."""
        
        governance_prompt = f"""
        Analyze this municipal governance data and provide insights:
        
        Governance Data:
        {json.dumps(governance_data, indent=2)}
        
        Provide a JSON response with:
        1. "governance_score": Float 1.0-10.0 overall governance rating
        2. "transparency_score": Float 0.0-1.0 transparency rating
        3. "audit_completeness": Float 0.0-1.0 audit trail completeness
        4. "citizen_access": Float 0.0-1.0 citizen access to information
        5. "citizen_impact_score": Float 1.0-10.0 citizen impact rating
        6. "compliance_violations": List of compliance issues found
        7. "spending_anomalies": List of spending anomalies detected
        8. "efficiency_recommendations": List of efficiency improvement suggestions
        
        Respond ONLY with valid JSON.
        """
        
        try:
            result = await self._query_llama(governance_prompt)
            if result:
                return result
            
            result = await self._query_gemini_text(governance_prompt)
            if result:
                return result
                
            result = await self._query_openai_text(governance_prompt)
            if result:
                return result
                
        except Exception:
            pass
        
        # Fallback governance analysis
        return {
            "governance_score": 7.5,
            "transparency_score": 0.85,
            "audit_completeness": 0.92,
            "citizen_access": 0.78,
            "citizen_impact_score": 8.2,
            "compliance_violations": [],
            "spending_anomalies": [],
            "efficiency_recommendations": [
                "Implement automated workflows",
                "Enhance performance monitoring"
            ]
        }
    
    async def _query_llama(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Query LLaMA model via Groq API."""
        if not GROQ_API_KEY:
            return None
        
        # Try multiple model names in case one is deprecated
        models_to_try = ["llama-3.3-70b-versatile", "llama3-70b-8192", "llama-3.1-8b-instant"]
        
        for model in models_to_try:
            try:
                async with httpx.AsyncClient() as client:
                    response = await client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        headers={
                            "Authorization": f"Bearer {GROQ_API_KEY}",
                            "Content-Type": "application/json"
                        },
                        json={
                            "model": model,
                            "messages": [
                                {"role": "system", "content": "You are a municipal budget analysis AI. Respond only with valid JSON."},
                                {"role": "user", "content": prompt}
                            ],
                            "temperature": 0.3,
                            "max_tokens": 1000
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
                    elif response.status_code == 400:
                        # Model not found, try next
                        continue
                        
            except Exception as e:
                print(f"LLaMA query error with {model}: {e}")
                continue
        
        return None
    
    async def _query_openai_text(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Query OpenAI for text analysis as fallback."""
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
                        "model": "gpt-4o-mini",  # Use cheaper model to reduce rate limits
                        "messages": [
                            {"role": "system", "content": "You are a municipal budget analysis AI. Respond only with valid JSON."},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 1000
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
                elif response.status_code == 429:
                    print("OpenAI rate limited in _query_openai_text")
                    return None
                    
        except Exception as e:
            print(f"OpenAI query error: {e}")
            return None
    
    async def _query_gemini_text(self, prompt: str) -> Optional[Dict[str, Any]]:
        """Query Gemini for text analysis as fallback."""
        if not GEMINI_API_KEY:
            return None
            
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={GEMINI_API_KEY}"
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    url,
                    headers={"Content-Type": "application/json"},
                    json={
                        "contents": [{
                            "parts": [{"text": f"You are a municipal budget analysis AI. Respond only with valid JSON.\n\n{prompt}"}]
                        }],
                        "generationConfig": {
                            "temperature": 0.3,
                            "maxOutputTokens": 1000
                        }
                    },
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    result = response.json()
                    content = result["candidates"][0]["content"]["parts"][0]["text"]
                    
                    # Clean and parse JSON
                    if content.startswith("```"):
                        content = content.split("```")[1]
                        if content.startswith("json"):
                            content = content[4:]
                    
                    return json.loads(content.strip())
                    
        except Exception as e:
            print(f"Gemini query error: {e}")
            return None
    
    def _fallback_calculation(self, ticket_data: Dict[str, Any], error: str) -> DisbursementCalculation:
        """Fallback calculation when AI services fail."""
        issue_type = ticket_data.get("issue_type", "other")
        base_cost = self._get_base_cost(issue_type)
        
        # Simple rule-based calculation
        severity_multipliers = {"critical": 1.5, "high": 1.2, "medium": 1.0, "low": 0.8}
        severity = ticket_data.get("severity", "medium")
        final_amount = base_cost * severity_multipliers.get(severity, 1.0)
        
        return DisbursementCalculation(
            amount=round(final_amount, 2),
            confidence_score=0.6,
            cost_breakdown={"base_amount": final_amount},
            quality_assessment={"error": error},
            governance_compliance=True,
            justification=f"Fallback rule-based calculation for {issue_type}. AI services unavailable.",
            ai_provider="fallback"
        )
    
    def _fallback_spending_analysis(self, department: str, time_period: str, error: str) -> SpendingAnalysis:
        """Fallback spending analysis when AI services fail."""
        return SpendingAnalysis(
            total_spent=100000.0,
            efficiency_metrics={"cost_per_issue": 2500.0, "resolution_rate": 0.8},
            trend_analysis={"spending_trend": "stable"},
            optimization_opportunities=["Review contractor performance"],
            comparative_analysis={"vs_previous_period": {"change": "unknown"}},
            analysis_period=time_period
        )
    
    def _fallback_governance_report(self, fiscal_year: str, error: str) -> GovernanceReport:
        """Fallback governance report when AI services fail."""
        return GovernanceReport(
            governance_score=7.0,
            compliance_violations=[],
            spending_anomalies=[],
            efficiency_recommendations=["Implement automated monitoring"],
            transparency_metrics={"public_disclosure_score": 0.8},
            citizen_impact_score=7.5,
            fiscal_year=fiscal_year
        )