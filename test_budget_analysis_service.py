"""
Test script for Budget Analysis Service

This script tests the core functionality of the Budget Analysis Service
to ensure it integrates properly with AI services and provides accurate
cost calculations.
"""

import asyncio
import json
from datetime import datetime
import sys
import os

# Add backend to path
sys.path.append('backend')

from app.services.budget_analysis import BudgetAnalysisService, DisbursementCalculation

async def test_budget_analysis_service():
    """Test the Budget Analysis Service functionality."""
    
    print("🧪 Testing Budget Analysis Service")
    print("=" * 50)
    
    # Initialize service
    service = BudgetAnalysisService()
    
    # Test 1: Basic disbursement calculation
    print("\n1️⃣ Testing basic disbursement calculation...")
    
    sample_ticket = {
        "issue_type": "pothole",
        "severity": "high",
        "location_type": "high_traffic",
        "department": "PWD",
        "description": "Large pothole on main road causing traffic issues"
    }
    
    try:
        result = await service.calculate_disbursement_amount(sample_ticket)
        
        print(f"✅ Disbursement calculated successfully")
        print(f"   Amount: ₹{result.amount:,.2f}")
        print(f"   Confidence: {result.confidence_score:.2f}")
        print(f"   AI Provider: {result.ai_provider}")
        print(f"   Governance Compliant: {result.governance_compliance}")
        print(f"   Justification: {result.justification[:100]}...")
        
        # Verify cost breakdown
        if result.cost_breakdown:
            print(f"   Cost Breakdown:")
            for component, cost in result.cost_breakdown.items():
                print(f"     - {component}: ₹{cost:,.2f}")
        
    except Exception as e:
        print(f"❌ Disbursement calculation failed: {e}")
    
    # Test 2: Spending pattern analysis
    print("\n2️⃣ Testing spending pattern analysis...")
    
    try:
        spending_analysis = await service.analyze_spending_patterns("PWD", "monthly")
        
        print(f"✅ Spending analysis completed")
        print(f"   Total Spent: ₹{spending_analysis.total_spent:,.2f}")
        print(f"   Analysis Period: {spending_analysis.analysis_period}")
        
        if spending_analysis.efficiency_metrics:
            print(f"   Efficiency Metrics:")
            for metric, value in spending_analysis.efficiency_metrics.items():
                if isinstance(value, float):
                    print(f"     - {metric}: {value:.2f}")
                else:
                    print(f"     - {metric}: {value}")
        
        if spending_analysis.optimization_opportunities:
            print(f"   Optimization Opportunities:")
            for i, opportunity in enumerate(spending_analysis.optimization_opportunities[:3], 1):
                print(f"     {i}. {opportunity}")
        
    except Exception as e:
        print(f"❌ Spending analysis failed: {e}")
    
    # Test 3: Governance insights
    print("\n3️⃣ Testing governance insights generation...")
    
    try:
        governance_report = await service.generate_governance_insights("2024-25")
        
        print(f"✅ Governance report generated")
        print(f"   Governance Score: {governance_report.governance_score}/10")
        print(f"   Citizen Impact Score: {governance_report.citizen_impact_score}/10")
        print(f"   Fiscal Year: {governance_report.fiscal_year}")
        
        if governance_report.transparency_metrics:
            print(f"   Transparency Metrics:")
            for metric, value in governance_report.transparency_metrics.items():
                print(f"     - {metric}: {value:.2f}")
        
        if governance_report.efficiency_recommendations:
            print(f"   Efficiency Recommendations:")
            for i, rec in enumerate(governance_report.efficiency_recommendations[:3], 1):
                print(f"     {i}. {rec}")
        
    except Exception as e:
        print(f"❌ Governance insights failed: {e}")
    
    # Test 4: Municipal guidelines integration
    print("\n4️⃣ Testing municipal guidelines integration...")
    
    try:
        # Test different issue types
        issue_types = ["pothole", "water_leakage", "broken_streetlight", "garbage_overflow"]
        
        print("   Cost estimates by issue type:")
        for issue_type in issue_types:
            test_ticket = {
                "issue_type": issue_type,
                "severity": "medium",
                "location_type": "residential",
                "department": "General"
            }
            
            result = await service.calculate_disbursement_amount(test_ticket)
            print(f"     - {issue_type}: ₹{result.amount:,.2f} (confidence: {result.confidence_score:.2f})")
        
    except Exception as e:
        print(f"❌ Municipal guidelines test failed: {e}")
    
    # Test 5: Error handling and fallback
    print("\n5️⃣ Testing error handling and fallback mechanisms...")
    
    try:
        # Test with invalid/missing data
        invalid_ticket = {
            "issue_type": "unknown_type",
            "severity": "invalid_severity"
        }
        
        result = await service.calculate_disbursement_amount(invalid_ticket)
        
        print(f"✅ Fallback mechanism working")
        print(f"   Fallback Amount: ₹{result.amount:,.2f}")
        print(f"   AI Provider: {result.ai_provider}")
        print(f"   Confidence: {result.confidence_score:.2f}")
        
    except Exception as e:
        print(f"❌ Error handling test failed: {e}")
    
    print("\n" + "=" * 50)
    print("🎉 Budget Analysis Service testing completed!")

async def test_ai_integration():
    """Test AI integration capabilities."""
    
    print("\n🤖 Testing AI Integration")
    print("=" * 30)
    
    # Check environment variables
    groq_key = os.getenv('GROQ_API_KEY', '')
    openai_key = os.getenv('OPENAI_API_KEY', '')
    gemini_key = os.getenv('GEMINI_API_KEY', '')
    
    print(f"GROQ_API_KEY: {'✅ Set' if groq_key else '❌ Missing'} ({len(groq_key)} chars)")
    print(f"OPENAI_API_KEY: {'✅ Set' if openai_key else '❌ Missing'} ({len(openai_key)} chars)")
    print(f"GEMINI_API_KEY: {'✅ Set' if gemini_key else '❌ Missing'} ({len(gemini_key)} chars)")
    
    if not any([groq_key, openai_key, gemini_key]):
        print("⚠️ No AI API keys found - service will use fallback calculations")
    else:
        print("✅ AI integration available")

def test_data_structures():
    """Test data structure creation and serialization."""
    
    print("\n📊 Testing Data Structures")
    print("=" * 30)
    
    try:
        # Test DisbursementCalculation
        calc = DisbursementCalculation(
            amount=15000.0,
            confidence_score=0.85,
            cost_breakdown={"material": 9000, "labor": 4500, "equipment": 1500},
            quality_assessment={"score": 8, "confidence": 0.9},
            governance_compliance=True,
            justification="Standard calculation for pothole repair"
        )
        
        print("✅ DisbursementCalculation created successfully")
        print(f"   Amount: ₹{calc.amount:,.2f}")
        print(f"   Calculated at: {calc.calculated_at}")
        
        # Test serialization
        calc_dict = calc.__dict__.copy()
        calc_dict['calculated_at'] = calc_dict['calculated_at'].isoformat()
        json_str = json.dumps(calc_dict, indent=2)
        print("✅ Serialization successful")
        
    except Exception as e:
        print(f"❌ Data structure test failed: {e}")

async def main():
    """Run all tests."""
    
    print("🚀 Starting Budget Analysis Service Tests")
    print("=" * 60)
    
    # Test data structures first
    test_data_structures()
    
    # Test AI integration status
    await test_ai_integration()
    
    # Test main service functionality
    await test_budget_analysis_service()
    
    print("\n✨ All tests completed!")

if __name__ == "__main__":
    asyncio.run(main())