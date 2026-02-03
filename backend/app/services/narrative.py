"""
CivicLens Narrative Generation Service

AI-powered report and summary generation.
Uses Groq (fast LLM) as primary, OpenAI as fallback for text generation.
"""

import os
import httpx
from typing import Dict, Any, List, Optional
import json

from app.core.config import settings

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")


async def generate_with_groq(system_prompt: str, user_prompt: str) -> Optional[str]:
    """Generate text using Groq's fast LLM (llama-3.1-70b)."""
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
                    "model": "llama-3.3-70b-versatile",  # Updated model as per Groq deprecation notice
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.5,
                    "max_tokens": 1000
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                print(f"Groq API error: {response.status_code} - {response.text}")
                return None
                
    except Exception as e:
        print(f"Groq generation error: {e}")
        return None


async def generate_with_openai(system_prompt: str, user_prompt: str) -> Optional[str]:
    """Fallback to OpenAI for text generation."""
    if not settings.openai_api_key:
        return None
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {settings.openai_api_key}",
                    "Content-Type": "application/json"
                },
                json={
                    "model": "gpt-4o-mini",
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt}
                    ],
                    "temperature": 0.5,
                    "max_tokens": 500
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                result = response.json()
                return result["choices"][0]["message"]["content"]
            else:
                print(f"OpenAI API error: {response.status_code}")
                return None
                
    except Exception as e:
        print(f"OpenAI generation error: {e}")
        return None


async def generate_ai_summary(
    total_issues: int,
    critical_issues: int,
    resolved_issues: int = 0,
    top_issue_types: Optional[List[Dict]] = None,
    ward_data: Optional[Dict] = None,
    issue_details: Optional[List[Dict]] = None
) -> Dict[str, Any]:
    """
    Generate AI-powered analytics summary for dashboard.
    Uses Groq (Llama) as primary, OpenAI as fallback.
    Analyzes actual issue descriptions for intelligent insights.
    """
    
    # Build detailed context for AI
    context = f"""
Current civic issue metrics:
- Total active issues: {total_issues}
- Critical priority issues: {critical_issues}
- Resolved issues: {resolved_issues}
- Resolution rate: {round((resolved_issues / max(total_issues, 1)) * 100, 1)}%
"""
    
    if top_issue_types:
        context += "\nIssue type distribution:\n"
        for item in top_issue_types[:10]:
            context += f"- {item.get('type', 'Unknown')}: {item.get('count', 0)} issues\n"
    
    if ward_data:
        context += f"\nHighest risk ward: {ward_data.get('name', 'Unknown')} (Risk Score: {ward_data.get('risk_score', 0)}, Pending: {ward_data.get('pending_issues', 0)})\n"
    
    # Add detailed issue information for better AI analysis
    if issue_details:
        context += "\nRecent issues for analysis:\n"
        for i, issue in enumerate(issue_details[:15], 1):
            context += f"""
Issue {i}:
- Type: {issue.get('type', 'unknown')}
- Title: {issue.get('title', 'No title')}
- Description: {issue.get('description', 'No description')[:150]}
- Priority: {issue.get('priority', 'unknown')}
- Location: {issue.get('address', 'Unknown location')}
- Risk Score: {issue.get('risk_score', 0)}
"""

    system_prompt = """You are an expert municipal analytics AI assistant. Analyze the civic issue data provided and generate actionable insights for city officials.

Your analysis should:
1. Identify patterns in the issues (geographic clusters, recurring types, escalating problems)
2. Assess risks based on issue types, priorities, and descriptions
3. Provide specific, actionable recommendations based on the actual issues
4. Predict potential issues based on current trends and seasonal factors

Consider factors like:
- Infrastructure degradation patterns
- Public safety implications
- Resource allocation needs
- Seasonal considerations (monsoon, summer heat, etc.)
- Geographic concentration of problems

Provide a JSON response with:
{
    "summary": "3-4 sentence executive summary highlighting the most critical findings from the issue analysis",
    "top_risks": ["list of 3-5 specific risks identified from the actual issue data"],
    "recommendations": ["list of 3-5 actionable recommendations tailored to the specific issues found"],
    "predicted_issues": estimated number of new issues expected next week based on trends
}

Be specific about the actual issues mentioned. Reference specific issue types and locations when relevant.
Respond ONLY with valid JSON."""

    user_prompt = f"Analyze this civic infrastructure data and provide predictive analytics:\n{context}"
    
    # Try Groq first (Llama - faster)
    print("📝 Generating AI summary with Llama via Groq...")
    result_text = await generate_with_groq(system_prompt, user_prompt)
    
    if not result_text:
        print("📝 Falling back to OpenAI...")
        result_text = await generate_with_openai(system_prompt, user_prompt)
    
    if result_text:
        try:
            # Parse JSON response
            if "```json" in result_text:
                json_start = result_text.index("```json") + 7
                json_end = result_text.index("```", json_start)
                result_text = result_text[json_start:json_end]
            elif "```" in result_text:
                json_start = result_text.index("```") + 3
                json_end = result_text.index("```", json_start)
                result_text = result_text[json_start:json_end]
            
            parsed = json.loads(result_text.strip())
            print("✅ AI summary generated successfully")
            return parsed
        except Exception as e:
            print(f"JSON parse error: {e}, response: {result_text[:200]}")
    
    # Fallback to static summary
    print("⚠️ Using fallback summary")
    return _generate_fallback_summary(total_issues, critical_issues, resolved_issues, top_issue_types)


def _generate_fallback_summary(
    total_issues: int,
    critical_issues: int,
    resolved_issues: int,
    top_issue_types: Optional[List[Dict]] = None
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
    
    # Add risks based on issue types
    if top_issue_types:
        for item in top_issue_types[:3]:
            issue_type = item.get('type', 'unknown')
            count = item.get('count', 0)
            if count > 3:
                if 'pothole' in issue_type or 'road' in issue_type:
                    top_risks.append(f"Road infrastructure degradation: {count} active issues")
                    recommendations.append("Schedule road maintenance crew deployment")
                elif 'drainage' in issue_type:
                    top_risks.append(f"Drainage system issues: {count} active - monsoon risk")
                    recommendations.append("Prioritize drainage clearance before monsoon season")
                elif 'garbage' in issue_type:
                    top_risks.append(f"Sanitation concerns: {count} garbage overflow reports")
                    recommendations.append("Increase waste collection frequency in affected areas")
    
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
