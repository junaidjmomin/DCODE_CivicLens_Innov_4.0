"""
CivicLens Notification Service

Email and SMS notifications for issue updates.
"""

from typing import Dict, List, Optional
from datetime import datetime
from enum import Enum
import asyncio
import re


class NotificationType(str, Enum):
    """Types of notifications."""
    ISSUE_CREATED = "issue_created"
    STATUS_UPDATE = "status_update"
    PRIORITY_ALERT = "priority_alert"
    ASSIGNMENT = "assignment"
    RESOLUTION = "resolution"
    FEEDBACK_REQUEST = "feedback_request"
    WEEKLY_DIGEST = "weekly_digest"


class NotificationChannel(str, Enum):
    """Notification delivery channels."""
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class NotificationTemplate:
    """Notification message templates."""
    
    TEMPLATES = {
        NotificationType.ISSUE_CREATED: {
            "subject": "Issue Reported: {tracking_id}",
            "email": """
Dear {user_name},

Your civic issue has been successfully reported and registered in our system.

📋 Issue Details:
- Tracking ID: {tracking_id}
- Title: {title}
- Type: {issue_type}
- Location: {address}
- Priority: {priority}

🔍 What happens next:
1. Our AI system has analyzed your report
2. The issue has been assigned to Ward {ward_name}
3. You'll receive updates as the status changes

Track your issue at: {tracking_url}

Thank you for helping improve your community!

Best regards,
CivicLens Team
            """,
            "sms": "CivicLens: Issue #{tracking_id} reported. Type: {issue_type}, Priority: {priority}. Track at: {tracking_url}"
        },
        
        NotificationType.STATUS_UPDATE: {
            "subject": "Status Update: {tracking_id} - {new_status}",
            "email": """
Dear {user_name},

The status of your reported issue has been updated.

📋 Issue: {tracking_id} - {title}

📊 Status Change:
  {old_status} → {new_status}

{notes}

Track your issue at: {tracking_url}

Best regards,
CivicLens Team
            """,
            "sms": "CivicLens: Issue #{tracking_id} status changed to {new_status}. {notes}"
        },
        
        NotificationType.PRIORITY_ALERT: {
            "subject": "⚠️ High Priority Alert: {tracking_id}",
            "email": """
⚠️ HIGH PRIORITY ALERT

A high-priority civic issue requires immediate attention.

📋 Issue Details:
- Tracking ID: {tracking_id}
- Title: {title}
- Type: {issue_type}
- Location: {address}
- Risk Score: {risk_score}

🔴 Priority Level: {priority}

Immediate action is required. Please review the issue at:
{dashboard_url}

CivicLens Automated Alert System
            """,
            "sms": "🚨 CivicLens ALERT: High priority issue #{tracking_id} at {address}. Risk: {risk_score}. Action needed!"
        },
        
        NotificationType.RESOLUTION: {
            "subject": "✅ Issue Resolved: {tracking_id}",
            "email": """
Dear {user_name},

Great news! Your reported issue has been resolved.

📋 Issue: {tracking_id} - {title}

✅ Resolution Details:
{resolution_notes}

📅 Timeline:
- Reported: {created_date}
- Resolved: {resolved_date}
- Days to resolve: {days_to_resolve}

We'd appreciate your feedback! Please rate the resolution at:
{feedback_url}

Thank you for your patience and for helping improve our community.

Best regards,
CivicLens Team
            """,
            "sms": "CivicLens: Issue #{tracking_id} RESOLVED! Please rate our service: {feedback_url}"
        },
        
        NotificationType.FEEDBACK_REQUEST: {
            "subject": "How did we do? Rate Issue #{tracking_id}",
            "email": """
Dear {user_name},

Your issue #{tracking_id} was resolved {days_ago} days ago.

We'd love to hear your feedback!

⭐ Rate the resolution: {feedback_url}

Your feedback helps us improve civic services for everyone.

Thank you,
CivicLens Team
            """,
            "sms": "CivicLens: How did we do on issue #{tracking_id}? Rate us: {feedback_url}"
        }
    }
    
    @classmethod
    def render(cls, notification_type: NotificationType, channel: NotificationChannel, **kwargs) -> str:
        """Render a notification template with given parameters."""
        template = cls.TEMPLATES.get(notification_type, {})
        
        if channel == NotificationChannel.EMAIL:
            text = template.get("email", "")
        elif channel == NotificationChannel.SMS:
            text = template.get("sms", "")
        else:
            text = template.get("email", "")  # Default to email format
        
        # Replace placeholders
        for key, value in kwargs.items():
            text = text.replace(f"{{{key}}}", str(value))
        
        return text.strip()
    
    @classmethod
    def get_subject(cls, notification_type: NotificationType, **kwargs) -> str:
        """Get email subject with parameters."""
        template = cls.TEMPLATES.get(notification_type, {})
        subject = template.get("subject", "CivicLens Notification")
        
        for key, value in kwargs.items():
            subject = subject.replace(f"{{{key}}}", str(value))
        
        return subject


class NotificationService:
    """Handles sending notifications through various channels."""
    
    def __init__(self):
        # In production, these would be actual service clients
        self.email_client = None  # e.g., SendGrid, AWS SES
        self.sms_client = None    # e.g., Twilio, AWS SNS
        self.push_client = None   # e.g., Firebase Cloud Messaging
        
        # Notification queue (in production, use Redis/RabbitMQ)
        self.notification_queue: List[Dict] = []
        
        # User preferences (in production, from database)
        self.user_preferences: Dict[str, Dict] = {}
    
    def _validate_email(self, email: str) -> bool:
        """Validate email format."""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def _validate_phone(self, phone: str) -> bool:
        """Validate phone number format."""
        # Basic validation - digits only, 10-15 characters
        digits = re.sub(r'\D', '', phone)
        return 10 <= len(digits) <= 15
    
    async def send_email(
        self,
        to_email: str,
        subject: str,
        body: str,
        html_body: Optional[str] = None
    ) -> Dict:
        """
        Send an email notification.
        In production, integrate with SendGrid, AWS SES, etc.
        """
        if not self._validate_email(to_email):
            return {"success": False, "error": "Invalid email address"}
        
        # Simulate email sending (replace with actual implementation)
        print(f"📧 EMAIL to {to_email}")
        print(f"   Subject: {subject}")
        print(f"   Body preview: {body[:100]}...")
        
        # Log for demo purposes
        notification_record = {
            "type": "email",
            "to": to_email,
            "subject": subject,
            "sent_at": datetime.utcnow().isoformat(),
            "status": "sent"
        }
        
        return {"success": True, "record": notification_record}
    
    async def send_sms(
        self,
        to_phone: str,
        message: str
    ) -> Dict:
        """
        Send an SMS notification.
        In production, integrate with Twilio, AWS SNS, etc.
        """
        if not self._validate_phone(to_phone):
            return {"success": False, "error": "Invalid phone number"}
        
        # Truncate if too long (SMS limit ~160 chars)
        if len(message) > 160:
            message = message[:157] + "..."
        
        # Simulate SMS sending (replace with actual implementation)
        print(f"📱 SMS to {to_phone}")
        print(f"   Message: {message}")
        
        notification_record = {
            "type": "sms",
            "to": to_phone,
            "message": message,
            "sent_at": datetime.utcnow().isoformat(),
            "status": "sent"
        }
        
        return {"success": True, "record": notification_record}
    
    async def send_push_notification(
        self,
        user_id: str,
        title: str,
        body: str,
        data: Optional[Dict] = None
    ) -> Dict:
        """
        Send a push notification.
        In production, integrate with Firebase Cloud Messaging.
        """
        print(f"🔔 PUSH to user {user_id}")
        print(f"   Title: {title}")
        print(f"   Body: {body}")
        
        notification_record = {
            "type": "push",
            "user_id": user_id,
            "title": title,
            "body": body,
            "sent_at": datetime.utcnow().isoformat(),
            "status": "sent"
        }
        
        return {"success": True, "record": notification_record}
    
    async def notify_issue_created(
        self,
        user_email: str,
        user_phone: Optional[str],
        user_name: str,
        issue_data: Dict
    ) -> List[Dict]:
        """Send notifications when a new issue is created."""
        results = []
        
        template_data = {
            "user_name": user_name,
            "tracking_id": issue_data.get("tracking_id"),
            "title": issue_data.get("title"),
            "issue_type": issue_data.get("issue_type"),
            "address": issue_data.get("address", "Location recorded"),
            "priority": issue_data.get("priority"),
            "ward_name": issue_data.get("ward_name", "Assigned Ward"),
            "tracking_url": f"https://civiclens.app/track/{issue_data.get('tracking_id')}"
        }
        
        # Send email
        email_body = NotificationTemplate.render(
            NotificationType.ISSUE_CREATED,
            NotificationChannel.EMAIL,
            **template_data
        )
        email_subject = NotificationTemplate.get_subject(
            NotificationType.ISSUE_CREATED,
            **template_data
        )
        
        email_result = await self.send_email(user_email, email_subject, email_body)
        results.append(email_result)
        
        # Send SMS if phone provided
        if user_phone:
            sms_body = NotificationTemplate.render(
                NotificationType.ISSUE_CREATED,
                NotificationChannel.SMS,
                **template_data
            )
            sms_result = await self.send_sms(user_phone, sms_body)
            results.append(sms_result)
        
        return results
    
    async def notify_status_update(
        self,
        user_email: str,
        user_phone: Optional[str],
        user_name: str,
        issue_data: Dict,
        old_status: str,
        new_status: str,
        notes: Optional[str] = None
    ) -> List[Dict]:
        """Send notifications when issue status changes."""
        results = []
        
        template_data = {
            "user_name": user_name,
            "tracking_id": issue_data.get("tracking_id"),
            "title": issue_data.get("title"),
            "old_status": old_status.replace("_", " ").title(),
            "new_status": new_status.replace("_", " ").title(),
            "notes": notes or "No additional notes.",
            "tracking_url": f"https://civiclens.app/track/{issue_data.get('tracking_id')}"
        }
        
        # Send email
        email_body = NotificationTemplate.render(
            NotificationType.STATUS_UPDATE,
            NotificationChannel.EMAIL,
            **template_data
        )
        email_subject = NotificationTemplate.get_subject(
            NotificationType.STATUS_UPDATE,
            **template_data
        )
        
        email_result = await self.send_email(user_email, email_subject, email_body)
        results.append(email_result)
        
        # Send SMS for important status changes
        important_statuses = ["in_progress", "resolved", "closed", "rejected"]
        if new_status.lower() in important_statuses and user_phone:
            sms_body = NotificationTemplate.render(
                NotificationType.STATUS_UPDATE,
                NotificationChannel.SMS,
                **template_data
            )
            sms_result = await self.send_sms(user_phone, sms_body)
            results.append(sms_result)
        
        return results
    
    async def notify_priority_alert(
        self,
        official_emails: List[str],
        issue_data: Dict
    ) -> List[Dict]:
        """Send high-priority alerts to officials."""
        results = []
        
        template_data = {
            "tracking_id": issue_data.get("tracking_id"),
            "title": issue_data.get("title"),
            "issue_type": issue_data.get("issue_type"),
            "address": issue_data.get("address", "Location recorded"),
            "risk_score": f"{issue_data.get('risk_score', 0):.1f}",
            "priority": issue_data.get("priority"),
            "dashboard_url": f"https://civiclens.app/dashboard/issues/{issue_data.get('id')}"
        }
        
        email_body = NotificationTemplate.render(
            NotificationType.PRIORITY_ALERT,
            NotificationChannel.EMAIL,
            **template_data
        )
        email_subject = NotificationTemplate.get_subject(
            NotificationType.PRIORITY_ALERT,
            **template_data
        )
        
        for email in official_emails:
            result = await self.send_email(email, email_subject, email_body)
            results.append(result)
        
        return results


# Global instance
notification_service = NotificationService()
