"""
CivicLens Narrative Generation Service

AI-powered report and summary generation.
"""

from typing import Dict, Any, List, Optional
from openai import AsyncOpenAI
import json

from app.core.config import settings


async def generate_ai_summary(
    total_issues: int,
    critical_issues: int,
    resolved_issues: int = 0,
    top_issue_types: Optional[List[Dict]] = None,
    ward_data: Optional[Dict] = None
) -> Dict[str, Any]:
    """
    Generate AI-powered analytics summary for dashboard.
    
    Args:
        total_issues: Total number of issues
        critical_issues: Number of critical issues
        resolved_issues: Number of resolved issues
        top_issue_types: Most common issue types
        ward_data: High-risk ward information
    
    Returns:
        AI-generated summary with insights and recommendations
    """
    
    if not settings.openai_api_key:
        return _generate_fallback_summary(
            total_issues, critical_issues, resolved_issues
        )
    
    try:
        client = AsyncOpenAI(api_key=settings.openai_api_key)
        
        # Build context for AI
        context = f"""
Current civic issue metrics:
- Total active issues: {total_issues}
- Critical priority issues: {critical_issues}
- Resolved issues: {resolved_issues}
- Resolution rate: {round((resolved_issues / max(total_issues, 1)) * 100, 1)}%
"""
        
        if top_issue_types:
            context += "\nTop issue types:\n"
            for item in top_issue_types[:5]:
                context += f"- {item.get('type', 'Unknown')}: {item.get('count', 0)} issues\n"
        
        if ward_data:
            context += f"\nHighest risk ward: {ward_data.get('name', 'Unknown')} (Risk Score: {ward_data.get('risk_score', 0)})\n"
        
        response = await client.chat.completions.create(
            model="gpt-4o-mini",  # Use faster model for summaries
            messages=[
                {
                    "role": "system",
                    "content": """You are a municipal analytics assistant. Generate a concise summary for civic officials.
Provide a JSON response with:
{
    "summary": "2-3 sentence executive summary of current situation",
    "top_risks": ["list of 3-5 key risks to address"],
    "recommendations": ["list of 3-5 actionable recommendations"],
    "predicted_issues": estimated number of issues expected next week based on trends
}

Be specific, actionable, and concise. Use professional municipal language."""
                },
                {
                    "role": "user",
                    "content": f"Generate analytics summary for this data:\n{context}"
                }
            ],
            max_tokens=500,
            temperature=0.5
        )
        
        result_text = response.choices[0].message.content
        
        # Parse JSON response
        if "```json" in result_text:
            json_start = result_text.index("```json") + 7
            json_end = result_text.index("```", json_start)
            result_text = result_text[json_start:json_end]
        elif "```" in result_text:
            json_start = result_text.index("```") + 3
            json_end = result_text.index("```", json_start)
            result_text = result_text[json_start:json_end]
        
        return json.loads(result_text.strip())
        
    except Exception as e:
        print(f"Narrative generation error: {str(e)}")
        return _generate_fallback_summary(total_issues, critical_issues, resolved_issues)


def _generate_fallback_summary(
    total_issues: int,
    critical_issues: int,
    resolved_issues: int
) -> Dict[str, Any]:
    """Generate fallback summary when AI is unavailable."""
    
    resolution_rate = round((resolved_issues / max(total_issues, 1)) * 100, 1)
    
    summary = f"Currently tracking {total_issues} active civic issues with {critical_issues} marked as critical priority. "
    
    if resolution_rate > 75:
        summary += f"Resolution rate of {resolution_rate}% indicates strong performance."
    elif resolution_rate > 50:
        summary += f"Resolution rate of {resolution_rate}% shows moderate progress with room for improvement."
    else:
        summary += f"Resolution rate of {resolution_rate}% requires immediate attention and resource allocation."
    
    top_risks = []
    recommendations = []
    
    if critical_issues > 5:
        top_risks.append(f"{critical_issues} critical issues requiring immediate attention")
        recommendations.append("Deploy emergency response teams to critical locations")
    
    if resolution_rate < 50:
        top_risks.append("Low resolution rate impacting citizen satisfaction")
        recommendations.append("Review and optimize issue resolution workflows")
    
    if total_issues > 100:
        top_risks.append("High volume of pending issues may overwhelm resources")
        recommendations.append("Consider additional contractor engagement for backlog clearance")
    
    # Default entries if lists are empty
    if not top_risks:
        top_risks = ["Monitor for emerging patterns", "Continue regular maintenance schedules"]
    
    if not recommendations:
        recommendations = [
            "Maintain current resolution momentum",
            "Focus on preventive maintenance in high-risk areas",
            "Review seasonal preparedness plans"
        ]
    
    # Predict issues (simple heuristic)
    predicted = int(total_issues * 0.15)  # Assume 15% growth
    
    return {
        "summary": summary,
        "top_risks": top_risks[:5],
        "recommendations": recommendations[:5],
        "predicted_issues": predicted
    }


async def generate_issue_report(
    issue_data: Dict[str, Any],
    include_blockchain: bool = True
) -> str:
    """
    Generate detailed report for a single issue.
    
    Useful for RTI responses and audit documentation.
    """
    
    report = f"""
# Civic Issue Report

## Issue Details
- **Tracking ID**: {issue_data.get('tracking_id', 'N/A')}
- **Type**: {issue_data.get('issue_type', 'Unknown')}
- **Status**: {issue_data.get('status', 'Unknown')}
- **Priority**: {issue_data.get('priority', 'Unknown')}
- **Risk Score**: {issue_data.get('risk_score', 0)}/100

## Location
- **Address**: {issue_data.get('address', 'Not specified')}
- **Ward**: {issue_data.get('ward_name', 'Unknown')}

## AI Analysis
"""
    
    ai_analysis = issue_data.get('ai_analysis', {})
    if ai_analysis:
        report += f"""
- **Detected Type**: {ai_analysis.get('detected_type', 'N/A')}
- **Confidence**: {ai_analysis.get('confidence', 0) * 100:.1f}%
- **Severity**: {ai_analysis.get('severity_assessment', 'Unknown')}
- **Size Estimate**: {ai_analysis.get('size_estimate', 'Unknown')}
"""
    
    report += f"""
## Timeline
- **Reported**: {issue_data.get('created_at', 'Unknown')}
- **Last Updated**: {issue_data.get('updated_at', 'Unknown')}
"""
    
    if issue_data.get('resolved_at'):
        report += f"- **Resolved**: {issue_data.get('resolved_at')}\n"
    
    if include_blockchain:
        report += """
## Blockchain Verification
"""
        if issue_data.get('blockchain_tx_create'):
            report += f"- **Creation TX**: {issue_data.get('blockchain_tx_create')}\n"
        if issue_data.get('blockchain_tx_resolve'):
            report += f"- **Resolution TX**: {issue_data.get('blockchain_tx_resolve')}\n"
        if issue_data.get('ipfs_hash'):
            report += f"- **IPFS Evidence**: {issue_data.get('ipfs_hash')}\n"
    
    report += """
---
*This report is auto-generated by CivicLens and is RTI-compliant.*
"""
    
    return report


async def generate_ward_report(
    ward_data: Dict[str, Any],
    predictions: Dict[str, Any]
) -> str:
    """Generate comprehensive ward analytics report."""
    
    report = f"""
# Ward Analytics Report

## Ward Information
- **Name**: {ward_data.get('name', 'Unknown')}
- **Code**: {ward_data.get('code', 'N/A')}
- **Zone**: {ward_data.get('zone', 'N/A')}
- **Population**: {ward_data.get('population', 'N/A'):,}
- **Area**: {ward_data.get('area_sq_km', 0):.2f} sq km

## Current Status
- **Risk Score**: {ward_data.get('current_risk_score', 0):.1f}/100
- **Total Issues**: {ward_data.get('total_issues', 0)}
- **Pending Issues**: {ward_data.get('pending_issues', 0)}
- **Critical Issues**: {ward_data.get('critical_issues', 0)}
- **Resolution Rate**: {ward_data.get('resolution_rate', 0):.1f}%

## Predictions
- **Monsoon Risk**: {predictions.get('monsoon_risk', 0) * 100:.0f}%
- **Infrastructure Degradation**: {predictions.get('infrastructure_degradation', 0) * 100:.0f}%
- **Predicted Issues (Next Month)**: {predictions.get('predicted_issues_next_month', 0)}
- **Trend**: {predictions.get('trend_direction', 'stable').title()}

## Priority Maintenance Areas
"""
    
    for area in predictions.get('priority_maintenance', []):
        report += f"- {area.replace('_', ' ').title()}\n"
    
    report += """
---
*Generated by CivicLens Predictive Analytics Engine*
"""
    
    return report
