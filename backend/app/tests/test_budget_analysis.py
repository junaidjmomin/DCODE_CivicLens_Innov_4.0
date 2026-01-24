"""
Unit tests for Budget Analysis Service

Tests the core functionality of the Budget Analysis Service
including AI integration, cost calculations, and error handling.
"""

import pytest
import asyncio
from unittest.mock import patch, AsyncMock
from datetime import datetime

from app.services.budget_analysis import (
    BudgetAnalysisService, 
    DisbursementCalculation,
    SpendingAnalysis,
    GovernanceReport
)

class TestBudgetAnalysisService:
    """Test cases for Budget Analysis Service."""
    
    @pytest.fixture
    def service(self):
        """Create a Budget Analysis Service instance."""
        return BudgetAnalysisService()
    
    @pytest.fixture
    def sample_ticket(self):
        """Sample ticket data for testing."""
        return {
            "issue_type": "pothole",
            "severity": "high",
            "location_type": "high_traffic",
            "department": "PWD",
            "description": "Large pothole on main road"
        }
    
    def test_service_initialization(self, service):
        """Test service initializes correctly."""
        assert service is not None
        assert service.municipal_guidelines is not None
        assert "issue_type_weights" in service.municipal_guidelines
    
    def test_get_base_cost(self, service):
        """Test base cost calculation for different issue types."""
        # Test known issue type
        pothole_cost = service._get_base_cost("pothole")
        assert pothole_cost == 5000
        
        # Test unknown issue type defaults to "other"
        unknown_cost = service._get_base_cost("unknown_type")
        assert unknown_cost == 5000  # "other" base cost
    
    def test_calculate_quality_multiplier(self, service):
        """Test quality multiplier calculation."""
        # Test excellent quality
        excellent_assessment = {"quality_score": 9}
        multiplier = service._calculate_quality_multiplier(excellent_assessment)
        assert multiplier == 1.2
        
        # Test poor quality
        poor_assessment = {"quality_score": 3}
        multiplier = service._calculate_quality_multiplier(poor_assessment)
        assert multiplier == 0.6
    
    def test_calculate_cost_breakdown(self, service):
        """Test cost breakdown calculation."""
        breakdown = service._calculate_cost_breakdown(
            base_cost=5000,
            issue_type="pothole",
            severity="high",
            location_type="high_traffic",
            department="PWD",
            quality_multiplier=1.0
        )
        
        assert "material_cost" in breakdown
        assert "labor_cost" in breakdown
        assert "equipment_cost" in breakdown
        assert all(isinstance(cost, float) for cost in breakdown.values())
        assert all(cost >= 0 for cost in breakdown.values())
    
    @pytest.mark.asyncio
    async def test_calculate_disbursement_amount_basic(self, service, sample_ticket):
        """Test basic disbursement calculation without images."""
        result = await service.calculate_disbursement_amount(sample_ticket)
        
        assert isinstance(result, DisbursementCalculation)
        assert result.amount > 0
        assert 0 <= result.confidence_score <= 1
        assert result.governance_compliance is not None
        assert result.justification is not None
        assert result.cost_breakdown is not None
    
    @pytest.mark.asyncio
    async def test_calculate_disbursement_amount_with_images(self, service, sample_ticket):
        """Test disbursement calculation with before/after images."""
        # Mock image data (base64 encoded)
        before_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        after_image = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="
        
        with patch('app.services.budget_analysis.compare_before_after') as mock_compare:
            mock_compare.return_value = {
                "quality_score": 8,
                "resolution_confidence": 0.9,
                "visual_consistency": True,
                "technical_assessment": "Good quality repair"
            }
            
            result = await service.calculate_disbursement_amount(
                sample_ticket, before_image, after_image
            )
            
            assert isinstance(result, DisbursementCalculation)
            assert result.amount > 0
            assert result.quality_assessment is not None
    
    @pytest.mark.asyncio
    async def test_analyze_spending_patterns(self, service):
        """Test spending pattern analysis."""
        result = await service.analyze_spending_patterns("PWD", "monthly")
        
        assert isinstance(result, SpendingAnalysis)
        assert result.total_spent >= 0
        assert result.analysis_period == "monthly"
        assert result.efficiency_metrics is not None
        assert result.optimization_opportunities is not None
    
    @pytest.mark.asyncio
    async def test_generate_governance_insights(self, service):
        """Test governance insights generation."""
        result = await service.generate_governance_insights("2024-25")
        
        assert isinstance(result, GovernanceReport)
        assert result.fiscal_year == "2024-25"
        assert 0 <= result.governance_score <= 10
        assert 0 <= result.citizen_impact_score <= 10
        assert result.transparency_metrics is not None
    
    @pytest.mark.asyncio
    async def test_check_governance_compliance(self, service):
        """Test governance compliance checking."""
        # Test compliant amount
        compliant = await service._check_governance_compliance(10000, "pothole", "PWD")
        assert compliant is True
        
        # Test non-compliant amount (exceeds limit)
        non_compliant = await service._check_governance_compliance(100000, "pothole", "PWD")
        assert non_compliant is False
    
    def test_fallback_calculation(self, service, sample_ticket):
        """Test fallback calculation when AI services fail."""
        result = service._fallback_calculation(sample_ticket, "Test error")
        
        assert isinstance(result, DisbursementCalculation)
        assert result.amount > 0
        assert result.ai_provider == "fallback"
        assert result.confidence_score == 0.6
        assert "Fallback" in result.justification
    
    @pytest.mark.asyncio
    async def test_ai_service_integration(self, service):
        """Test AI service integration with mocked responses."""
        with patch.object(service, '_query_llama') as mock_llama:
            mock_llama.return_value = {
                "confidence": 0.85,
                "justification": "AI-powered cost analysis",
                "recommendations": ["Optimize materials"],
                "risk_factors": ["Weather delays"]
            }
            
            ticket_data = {"issue_type": "pothole", "severity": "medium"}
            cost_breakdown = {"base_amount": 5000}
            quality_assessment = {"quality_score": 7}
            
            result = await service._get_ai_cost_validation(
                ticket_data, cost_breakdown, quality_assessment
            )
            
            assert result["confidence"] == 0.85
            assert result["provider"] == "llama"
            assert "AI-powered" in result["justification"]
    
    def test_municipal_guidelines_structure(self, service):
        """Test municipal guidelines data structure."""
        guidelines = service.municipal_guidelines
        
        # Check required sections exist
        assert "issue_type_weights" in guidelines
        assert "quality_score_weights" in guidelines
        assert "department_efficiency_factors" in guidelines
        assert "location_complexity_factors" in guidelines
        
        # Check issue type weights structure
        for issue_type, weights in guidelines["issue_type_weights"].items():
            assert "base_cost" in weights
            assert "complexity_multiplier" in weights
            assert "urgency_weight" in weights
            assert isinstance(weights["base_cost"], (int, float))
    
    @pytest.mark.asyncio
    async def test_error_handling(self, service):
        """Test error handling in various scenarios."""
        # Test with None ticket data
        try:
            result = await service.calculate_disbursement_amount(None)
            # Should not raise exception, should return fallback
            assert isinstance(result, DisbursementCalculation)
        except Exception:
            pytest.fail("Service should handle None input gracefully")
        
        # Test with empty ticket data
        result = await service.calculate_disbursement_amount({})
        assert isinstance(result, DisbursementCalculation)
        assert result.ai_provider == "fallback"

# Integration test with actual AI services (optional, requires API keys)
class TestBudgetAnalysisServiceIntegration:
    """Integration tests that require actual AI service connections."""
    
    @pytest.fixture
    def service(self):
        return BudgetAnalysisService()
    
    @pytest.mark.asyncio
    @pytest.mark.integration
    async def test_real_ai_integration(self, service):
        """Test with real AI services (requires API keys)."""
        import os
        
        # Skip if no API keys available
        if not any([
            os.getenv("GROQ_API_KEY"),
            os.getenv("OPENAI_API_KEY"),
            os.getenv("GEMINI_API_KEY")
        ]):
            pytest.skip("No AI API keys available for integration test")
        
        sample_ticket = {
            "issue_type": "pothole",
            "severity": "high",
            "location_type": "high_traffic",
            "department": "PWD"
        }
        
        result = await service.calculate_disbursement_amount(sample_ticket)
        
        # Should get a valid result regardless of which AI service responds
        assert isinstance(result, DisbursementCalculation)
        assert result.amount > 0
        assert result.ai_provider in ["llama", "openai", "gemini", "fallback"]

if __name__ == "__main__":
    # Run tests
    pytest.main([__file__, "-v"])