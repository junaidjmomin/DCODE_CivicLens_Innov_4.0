"""
AI Service Fallback Mechanisms

This service provides comprehensive fallback mechanisms when AI services are unavailable,
including rule-based cost calculation, cached governance models, and automatic switching.
"""

import os
import json
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta
from enum import Enum
import logging

from app.services.error_handling import error_handler, ErrorCategory, RetryConfig

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ServiceStatus(Enum):
    """AI service status enumeration."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

@dataclass
class ServiceHealthMetrics:
    """Health metrics for AI services."""
    service_name: str
    status: ServiceStatus
    response_time_ms: float
    success_rate: float
    last_success: Optional[datetime]
    last_failure: Optional[datetime]
    consecutive_failures: int
    quota_remaining: Optional[float]
    error_details: Optional[str]
    
@dataclass
class FallbackResult:
    """Result from fallback mechanism."""
    success: bool
    result: Any
    fallback_method: str
    confidence_score: float
    execution_time_ms: float
    error_details: Optional[str] = None

class AIFallbackService:
    """
    Comprehensive AI service fallback mechanisms.
    
    This service provides:
    - Rule-based cost calculation as AI fallback
    - Cached governance models for LLaMA service downtime
    - Service health monitoring and automatic switching
    - Performance tracking and optimization
    """
    
    def __init__(self):
        self.service_metrics: Dict[str, ServiceHealthMetrics] = {}
        self.governance_cache: Dict[str, Any] = {}
        self.cost_calculation_cache: Dict[str, Any] = {}
        self.fallback_rules = self._initialize_fallback_rules()
        self.monitoring_enabled = True
        self.cache_ttl = timedelta(hours=1)
        
    async def get_cost_calculation_fallback(
        self, 
        issue_data: Dict[str, Any],
        quality_assessment: Optional[Dict[str, Any]] = None
    ) -> FallbackResult:
        """
        Provide rule-based cost calculation when AI services are unavailable.
        
        Args:
            issue_data: Issue information for cost calculation
            quality_assessment: Optional quality assessment data
            
        Returns:
            FallbackResult with cost calculation
        """
        start_time = datetime.utcnow()
        
        try:
            # Extract issue parameters
            issue_type = issue_data.get("issue_type", "other")
            severity = issue_data.get("severity", "medium")
            location_type = issue_data.get("location_type", "residential")
            department = issue_data.get("department", "General")
            
            # Get base cost from rules
            base_cost = self._get_rule_based_cost(issue_type)
            
            # Apply multipliers based on factors
            cost_multipliers = self._calculate_cost_multipliers(
                severity, location_type, department, quality_assessment
            )
            
            # Calculate final cost
            final_cost = base_cost * cost_multipliers["total_multiplier"]
            
            # Create detailed cost breakdown
            cost_breakdown = {
                "base_cost": base_cost,
                "material_cost": final_cost * 0.6,
                "labor_cost": final_cost * 0.3,
                "equipment_cost": final_cost * 0.1,
                "severity_adjustment": base_cost * (cost_multipliers["severity"] - 1.0),
                "location_adjustment": base_cost * (cost_multipliers["location"] - 1.0),
                "quality_adjustment": base_cost * (cost_multipliers["quality"] - 1.0) if quality_assessment else 0
            }
            
            # Generate justification
            justification = self._generate_cost_justification(
                issue_type, severity, location_type, cost_multipliers, final_cost
            )
            
            result = {
                "estimated_amount": round(final_cost, 2),
                "confidence_score": 0.75,  # Rule-based has good confidence
                "cost_breakdown": cost_breakdown,
                "justification": justification,
                "risk_factors": self._get_risk_factors(issue_type, severity),
                "optimization_suggestions": self._get_optimization_suggestions(issue_type),
                "calculation_method": "rule_based_fallback",
                "factors_applied": cost_multipliers
            }
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return FallbackResult(
                success=True,
                result=result,
                fallback_method="rule_based_cost_calculation",
                confidence_score=0.75,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            logger.error(f"Rule-based cost calculation failed: {e}")
            
            return FallbackResult(
                success=False,
                result=None,
                fallback_method="rule_based_cost_calculation",
                confidence_score=0.0,
                execution_time_ms=execution_time,
                error_details=str(e)
            )
    
    async def get_governance_analysis_fallback(
        self, 
        spending_data: List[Dict[str, Any]],
        use_cache: bool = True
    ) -> FallbackResult:
        """
        Provide cached governance analysis when LLaMA service is down.
        
        Args:
            spending_data: Spending records for analysis
            use_cache: Whether to use cached models
            
        Returns:
            FallbackResult with governance analysis
        """
        start_time = datetime.utcnow()
        
        try:
            # Check cache first if enabled
            if use_cache:
                cache_key = self._generate_governance_cache_key(spending_data)
                cached_result = self._get_cached_governance_analysis(cache_key)
                
                if cached_result:
                    execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
                    
                    return FallbackResult(
                        success=True,
                        result=cached_result,
                        fallback_method="cached_governance_model",
                        confidence_score=0.65,
                        execution_time_ms=execution_time
                    )
            
            # Perform rule-based governance analysis
            governance_result = await self._perform_rule_based_governance_analysis(spending_data)
            
            # Cache the result
            if use_cache:
                self._cache_governance_analysis(cache_key, governance_result)
            
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            return FallbackResult(
                success=True,
                result=governance_result,
                fallback_method="rule_based_governance_analysis",
                confidence_score=0.70,
                execution_time_ms=execution_time
            )
            
        except Exception as e:
            execution_time = (datetime.utcnow() - start_time).total_seconds() * 1000
            
            logger.error(f"Governance analysis fallback failed: {e}")
            
            return FallbackResult(
                success=False,
                result=None,
                fallback_method="governance_analysis_fallback",
                confidence_score=0.0,
                execution_time_ms=execution_time,
                error_details=str(e)
            )
    
    async def monitor_service_health(self) -> Dict[str, Any]:
        """
        Monitor health of all AI services and provide switching recommendations.
        
        Returns:
            Dict with service health status and recommendations
        """
        try:
            if not self.monitoring_enabled:
                return {"monitoring": "disabled"}
            
            # Update service metrics
            await self._update_service_metrics()
            
            # Analyze service health
            health_analysis = self._analyze_service_health()
            
            # Generate switching recommendations
            switching_recommendations = self._generate_switching_recommendations()
            
            return {
                "overall_status": health_analysis["overall_status"],
                "service_metrics": {name: asdict(metrics) for name, metrics in self.service_metrics.items()},
                "health_analysis": health_analysis,
                "switching_recommendations": switching_recommendations,
                "monitoring_enabled": self.monitoring_enabled,
                "last_updated": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Service health monitoring failed: {e}")
            return {
                "error": str(e),
                "monitoring_enabled": self.monitoring_enabled,
                "last_updated": datetime.utcnow().isoformat()
            }
    
    async def auto_switch_services(
        self, 
        primary_service: str, 
        operation_type: str
    ) -> Dict[str, Any]:
        """
        Automatically switch to best available service based on health metrics.
        
        Args:
            primary_service: Preferred primary service
            operation_type: Type of operation (cost_analysis, governance, etc.)
            
        Returns:
            Dict with service selection and reasoning
        """
        try:
            # Get current service health
            await self._update_service_metrics()
            
            # Determine best service for operation
            best_service = self._select_best_service(primary_service, operation_type)
            
            # Log service selection
            if best_service != primary_service:
                logger.info(f"Auto-switched from {primary_service} to {best_service} for {operation_type}")
            
            return {
                "selected_service": best_service,
                "primary_service": primary_service,
                "operation_type": operation_type,
                "switch_reason": self._get_switch_reason(primary_service, best_service),
                "service_health": {
                    name: {
                        "status": metrics.status.value,
                        "success_rate": metrics.success_rate,
                        "response_time_ms": metrics.response_time_ms
                    }
                    for name, metrics in self.service_metrics.items()
                },
                "timestamp": datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Auto service switching failed: {e}")
            return {
                "selected_service": "fallback",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    # Private helper methods
    
    def _initialize_fallback_rules(self) -> Dict[str, Any]:
        """Initialize fallback rules and configurations."""
        return {
            "cost_calculation": {
                "base_costs": {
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
                },
                "severity_multipliers": {
                    "critical": 1.5,
                    "high": 1.2,
                    "medium": 1.0,
                    "low": 0.8
                },
                "location_multipliers": {
                    "high_traffic": 1.3,
                    "commercial": 1.1,
                    "residential": 1.0,
                    "industrial": 1.2,
                    "rural": 0.8
                },
                "department_efficiency": {
                    "PWD": 1.0,
                    "Sanitation": 0.9,
                    "Water": 1.1,
                    "Electrical": 0.95,
                    "General": 1.0
                },
                "quality_multipliers": {
                    "excellent": 1.2,
                    "good": 1.0,
                    "fair": 0.8,
                    "poor": 0.6
                }
            },
            "governance": {
                "compliance_thresholds": {
                    "spending_limit_violation": 50000,
                    "approval_required_threshold": 25000,
                    "audit_flag_threshold": 100000
                },
                "efficiency_benchmarks": {
                    "cost_per_issue": 5000,
                    "resolution_time_days": 7,
                    "citizen_satisfaction": 0.8
                }
            }
        }
    
    def _get_rule_based_cost(self, issue_type: str) -> float:
        """Get base cost for issue type from rules."""
        return self.fallback_rules["cost_calculation"]["base_costs"].get(issue_type, 5000)
    
    def _calculate_cost_multipliers(
        self, 
        severity: str, 
        location_type: str, 
        department: str,
        quality_assessment: Optional[Dict[str, Any]] = None
    ) -> Dict[str, float]:
        """Calculate all cost multipliers."""
        
        severity_mult = self.fallback_rules["cost_calculation"]["severity_multipliers"].get(severity, 1.0)
        location_mult = self.fallback_rules["cost_calculation"]["location_multipliers"].get(location_type, 1.0)
        dept_mult = self.fallback_rules["cost_calculation"]["department_efficiency"].get(department, 1.0)
        
        quality_mult = 1.0
        if quality_assessment:
            quality_score = quality_assessment.get("quality_score", 5)
            if quality_score >= 9:
                quality_mult = self.fallback_rules["cost_calculation"]["quality_multipliers"]["excellent"]
            elif quality_score >= 7:
                quality_mult = self.fallback_rules["cost_calculation"]["quality_multipliers"]["good"]
            elif quality_score >= 5:
                quality_mult = self.fallback_rules["cost_calculation"]["quality_multipliers"]["fair"]
            else:
                quality_mult = self.fallback_rules["cost_calculation"]["quality_multipliers"]["poor"]
        
        total_mult = severity_mult * location_mult * dept_mult * quality_mult
        
        return {
            "severity": severity_mult,
            "location": location_mult,
            "department": dept_mult,
            "quality": quality_mult,
            "total_multiplier": total_mult
        }
    
    def _generate_cost_justification(
        self, 
        issue_type: str, 
        severity: str, 
        location_type: str,
        multipliers: Dict[str, float], 
        final_cost: float
    ) -> str:
        """Generate cost calculation justification."""
        
        justification_parts = [
            f"Rule-based cost calculation for {issue_type} issue",
            f"Severity level: {severity} (multiplier: {multipliers['severity']:.2f})",
            f"Location type: {location_type} (multiplier: {multipliers['location']:.2f})",
            f"Department efficiency factor: {multipliers['department']:.2f}"
        ]
        
        if multipliers.get("quality", 1.0) != 1.0:
            justification_parts.append(f"Quality adjustment: {multipliers['quality']:.2f}")
        
        justification_parts.append(f"Final estimated cost: ₹{final_cost:,.2f}")
        
        return ". ".join(justification_parts)
    
    def _get_risk_factors(self, issue_type: str, severity: str) -> List[str]:
        """Get risk factors for cost overruns."""
        
        risk_factors = []
        
        # Issue-specific risks
        issue_risks = {
            "pothole": ["Weather delays", "Traffic management costs"],
            "water_leakage": ["Emergency repairs", "Water damage costs"],
            "road_damage": ["Heavy machinery requirements", "Traffic diversions"],
            "illegal_construction": ["Legal proceedings", "Demolition complexity"]
        }
        
        risk_factors.extend(issue_risks.get(issue_type, ["Standard execution risks"]))
        
        # Severity-based risks
        if severity in ["critical", "high"]:
            risk_factors.extend(["Urgent timeline pressure", "Premium contractor rates"])
        
        return risk_factors
    
    def _get_optimization_suggestions(self, issue_type: str) -> List[str]:
        """Get cost optimization suggestions."""
        
        optimization_suggestions = [
            "Consider bulk procurement for materials",
            "Evaluate contractor performance history",
            "Implement preventive maintenance programs"
        ]
        
        # Issue-specific optimizations
        issue_optimizations = {
            "pothole": ["Use cold-mix asphalt for temporary repairs", "Schedule during dry season"],
            "garbage_overflow": ["Implement waste segregation", "Optimize collection routes"],
            "streetlight": ["Consider LED upgrades", "Bulk replacement programs"]
        }
        
        optimization_suggestions.extend(issue_optimizations.get(issue_type, []))
        
        return optimization_suggestions
    
    async def _perform_rule_based_governance_analysis(
        self, 
        spending_data: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Perform rule-based governance analysis."""
        
        if not spending_data:
            return self._get_default_governance_analysis()
        
        # Calculate basic metrics
        total_amount = sum(record.get("amount", 0) for record in spending_data)
        avg_amount = total_amount / len(spending_data) if spending_data else 0
        
        # Detect violations
        violations = []
        anomalies = []
        
        # Check spending limits
        limit_threshold = self.fallback_rules["governance"]["compliance_thresholds"]["spending_limit_violation"]
        high_spending_records = [r for r in spending_data if r.get("amount", 0) > limit_threshold]
        
        if high_spending_records:
            violations.append({
                "type": "spending_limit_violation",
                "count": len(high_spending_records),
                "description": f"{len(high_spending_records)} records exceed ₹{limit_threshold:,} limit"
            })
        
        # Check for spending anomalies
        if avg_amount > 0:
            for record in spending_data:
                amount = record.get("amount", 0)
                if amount > avg_amount * 3:  # 3x average is anomalous
                    anomalies.append({
                        "record_id": record.get("id", "unknown"),
                        "amount": amount,
                        "average": avg_amount,
                        "ratio": amount / avg_amount,
                        "description": f"Amount {amount/avg_amount:.1f}x higher than average"
                    })
        
        # Calculate compliance score
        compliance_score = self._calculate_compliance_score(violations, anomalies, len(spending_data))
        
        # Generate recommendations
        recommendations = self._generate_governance_recommendations(violations, anomalies)
        
        return {
            "compliance_score": compliance_score,
            "violations_detected": violations,
            "spending_anomalies": anomalies,
            "recommendations": recommendations,
            "transparency_metrics": {
                "public_disclosure_score": 0.8,
                "audit_completeness": 0.9,
                "citizen_access": 0.75
            },
            "analysis_method": "rule_based_fallback",
            "total_records_analyzed": len(spending_data),
            "total_amount_analyzed": total_amount
        }
    
    def _calculate_compliance_score(
        self, 
        violations: List[Dict[str, Any]], 
        anomalies: List[Dict[str, Any]], 
        total_records: int
    ) -> float:
        """Calculate governance compliance score."""
        
        base_score = 8.0  # Start with good score
        
        # Deduct for violations
        violation_penalty = len(violations) * 0.5
        anomaly_penalty = len(anomalies) * 0.2
        
        # Calculate final score
        final_score = max(1.0, base_score - violation_penalty - anomaly_penalty)
        
        return round(final_score, 1)
    
    def _generate_governance_recommendations(
        self, 
        violations: List[Dict[str, Any]], 
        anomalies: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate governance improvement recommendations."""
        
        recommendations = [
            "Implement automated spending monitoring",
            "Enhance audit trail documentation",
            "Regular compliance training for staff"
        ]
        
        if violations:
            recommendations.extend([
                "Review spending approval workflows",
                "Implement stricter spending limits",
                "Enhance supervisor oversight"
            ])
        
        if anomalies:
            recommendations.extend([
                "Investigate high-value transactions",
                "Implement anomaly detection alerts",
                "Review contractor pricing"
            ])
        
        return recommendations
    
    def _get_default_governance_analysis(self) -> Dict[str, Any]:
        """Get default governance analysis when no data is available."""
        return {
            "compliance_score": 7.0,
            "violations_detected": [],
            "spending_anomalies": [],
            "recommendations": [
                "Implement comprehensive spending tracking",
                "Establish governance monitoring systems",
                "Regular compliance audits"
            ],
            "transparency_metrics": {
                "public_disclosure_score": 0.7,
                "audit_completeness": 0.8,
                "citizen_access": 0.7
            },
            "analysis_method": "default_fallback"
        }
    
    def _generate_governance_cache_key(self, spending_data: List[Dict[str, Any]]) -> str:
        """Generate cache key for governance analysis."""
        import hashlib
        
        # Create hash based on spending data characteristics
        data_summary = {
            "count": len(spending_data),
            "total": sum(r.get("amount", 0) for r in spending_data),
            "types": sorted(list(set(r.get("issue_type", "unknown") for r in spending_data)))
        }
        
        cache_string = json.dumps(data_summary, sort_keys=True)
        return hashlib.md5(cache_string.encode()).hexdigest()
    
    def _get_cached_governance_analysis(self, cache_key: str) -> Optional[Dict[str, Any]]:
        """Get cached governance analysis if available and valid."""
        
        if cache_key not in self.governance_cache:
            return None
        
        cached_entry = self.governance_cache[cache_key]
        
        # Check if cache is still valid
        if datetime.utcnow() - cached_entry["timestamp"] > self.cache_ttl:
            del self.governance_cache[cache_key]
            return None
        
        return cached_entry["data"]
    
    def _cache_governance_analysis(self, cache_key: str, analysis_result: Dict[str, Any]) -> None:
        """Cache governance analysis result."""
        
        self.governance_cache[cache_key] = {
            "data": analysis_result,
            "timestamp": datetime.utcnow()
        }
        
        # Clean old cache entries
        self._clean_expired_cache()
    
    def _clean_expired_cache(self) -> None:
        """Clean expired cache entries."""
        
        current_time = datetime.utcnow()
        expired_keys = []
        
        for key, entry in self.governance_cache.items():
            if current_time - entry["timestamp"] > self.cache_ttl:
                expired_keys.append(key)
        
        for key in expired_keys:
            del self.governance_cache[key]
    
    async def _update_service_metrics(self) -> None:
        """Update health metrics for all AI services."""
        
        services = ["gemini", "openai", "llama", "huggingface"]
        
        for service in services:
            try:
                # Simulate health check (in production, this would be actual health checks)
                health_data = await self._perform_health_check(service)
                
                # Update or create metrics
                if service not in self.service_metrics:
                    self.service_metrics[service] = ServiceHealthMetrics(
                        service_name=service,
                        status=ServiceStatus.UNKNOWN,
                        response_time_ms=0.0,
                        success_rate=0.0,
                        last_success=None,
                        last_failure=None,
                        consecutive_failures=0,
                        quota_remaining=None,
                        error_details=None
                    )
                
                metrics = self.service_metrics[service]
                
                # Update metrics based on health check
                if health_data["healthy"]:
                    metrics.status = ServiceStatus.HEALTHY
                    metrics.last_success = datetime.utcnow()
                    metrics.consecutive_failures = 0
                    metrics.response_time_ms = health_data.get("response_time_ms", 100)
                    metrics.success_rate = min(1.0, metrics.success_rate + 0.1)
                else:
                    metrics.status = ServiceStatus.UNHEALTHY
                    metrics.last_failure = datetime.utcnow()
                    metrics.consecutive_failures += 1
                    metrics.success_rate = max(0.0, metrics.success_rate - 0.2)
                    metrics.error_details = health_data.get("error")
                
            except Exception as e:
                logger.error(f"Failed to update metrics for {service}: {e}")
    
    async def _perform_health_check(self, service: str) -> Dict[str, Any]:
        """Perform health check for a specific service."""
        
        # Simulate health check results (in production, this would be actual API calls)
        import random
        
        # Simulate different health states
        health_probability = {
            "gemini": 0.9,
            "openai": 0.85,
            "llama": 0.8,
            "huggingface": 0.75
        }
        
        is_healthy = random.random() < health_probability.get(service, 0.8)
        
        if is_healthy:
            return {
                "healthy": True,
                "response_time_ms": random.uniform(50, 300),
                "quota_remaining": random.uniform(70, 100)
            }
        else:
            return {
                "healthy": False,
                "error": f"{service} service temporarily unavailable",
                "response_time_ms": 0
            }
    
    def _analyze_service_health(self) -> Dict[str, Any]:
        """Analyze overall service health."""
        
        if not self.service_metrics:
            return {"overall_status": "unknown", "details": "No metrics available"}
        
        healthy_services = sum(1 for m in self.service_metrics.values() if m.status == ServiceStatus.HEALTHY)
        total_services = len(self.service_metrics)
        
        if healthy_services == total_services:
            overall_status = "healthy"
        elif healthy_services >= total_services * 0.5:
            overall_status = "degraded"
        else:
            overall_status = "unhealthy"
        
        return {
            "overall_status": overall_status,
            "healthy_services": healthy_services,
            "total_services": total_services,
            "health_percentage": (healthy_services / total_services) * 100 if total_services > 0 else 0,
            "degraded_services": [name for name, m in self.service_metrics.items() if m.status != ServiceStatus.HEALTHY]
        }
    
    def _generate_switching_recommendations(self) -> List[Dict[str, Any]]:
        """Generate service switching recommendations."""
        
        recommendations = []
        
        for service_name, metrics in self.service_metrics.items():
            if metrics.status == ServiceStatus.UNHEALTHY:
                recommendations.append({
                    "service": service_name,
                    "recommendation": "switch_to_fallback",
                    "reason": f"Service unhealthy with {metrics.consecutive_failures} consecutive failures",
                    "suggested_fallback": self._get_fallback_service(service_name)
                })
            elif metrics.status == ServiceStatus.DEGRADED:
                recommendations.append({
                    "service": service_name,
                    "recommendation": "monitor_closely",
                    "reason": f"Service degraded with {metrics.success_rate:.1%} success rate",
                    "suggested_action": "Consider switching if performance doesn't improve"
                })
        
        return recommendations
    
    def _select_best_service(self, primary_service: str, operation_type: str) -> str:
        """Select the best available service for an operation."""
        
        # Check if primary service is healthy
        if primary_service in self.service_metrics:
            primary_metrics = self.service_metrics[primary_service]
            if primary_metrics.status == ServiceStatus.HEALTHY:
                return primary_service
        
        # Find best alternative
        healthy_services = [
            (name, metrics) for name, metrics in self.service_metrics.items()
            if metrics.status == ServiceStatus.HEALTHY
        ]
        
        if not healthy_services:
            return "fallback"
        
        # Sort by success rate and response time
        healthy_services.sort(key=lambda x: (x[1].success_rate, -x[1].response_time_ms), reverse=True)
        
        return healthy_services[0][0]
    
    def _get_switch_reason(self, primary_service: str, selected_service: str) -> str:
        """Get reason for service switching."""
        
        if selected_service == "fallback":
            return "All AI services unavailable, using rule-based fallback"
        
        if primary_service == selected_service:
            return "Primary service healthy, no switch needed"
        
        if primary_service in self.service_metrics:
            primary_metrics = self.service_metrics[primary_service]
            return f"Primary service {primary_service} is {primary_metrics.status.value}, switched to {selected_service}"
        
        return f"Primary service {primary_service} status unknown, switched to {selected_service}"
    
    def _get_fallback_service(self, service_name: str) -> str:
        """Get recommended fallback service."""
        
        fallback_mapping = {
            "gemini": "openai",
            "openai": "gemini",
            "llama": "rule_based",
            "huggingface": "local_embeddings"
        }
        
        return fallback_mapping.get(service_name, "rule_based")


# Global AI fallback service instance
ai_fallback_service = AIFallbackService()