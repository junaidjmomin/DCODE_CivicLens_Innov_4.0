"""
CivicLens WebSocket Service

Real-time updates for issues, status changes, and notifications.
"""

from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, List, Set, Optional
from datetime import datetime
import json
import asyncio


class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        # All active connections
        self.active_connections: List[WebSocket] = []
        # Connections by user ID
        self.user_connections: Dict[str, List[WebSocket]] = {}
        # Connections by ward ID (for ward-specific updates)
        self.ward_connections: Dict[str, List[WebSocket]] = {}
        # Dashboard connections (for admin/officials)
        self.dashboard_connections: List[WebSocket] = []
        # Connection metadata
        self.connection_metadata: Dict[WebSocket, dict] = {}
    
    async def connect(
        self, 
        websocket: WebSocket, 
        user_id: Optional[str] = None,
        ward_id: Optional[str] = None,
        is_dashboard: bool = False
    ):
        """Accept a new WebSocket connection."""
        await websocket.accept()
        self.active_connections.append(websocket)
        
        # Store metadata
        self.connection_metadata[websocket] = {
            "user_id": user_id,
            "ward_id": ward_id,
            "is_dashboard": is_dashboard,
            "connected_at": datetime.utcnow().isoformat()
        }
        
        # Add to user-specific connections
        if user_id:
            if user_id not in self.user_connections:
                self.user_connections[user_id] = []
            self.user_connections[user_id].append(websocket)
        
        # Add to ward-specific connections
        if ward_id:
            if ward_id not in self.ward_connections:
                self.ward_connections[ward_id] = []
            self.ward_connections[ward_id].append(websocket)
        
        # Add to dashboard connections
        if is_dashboard:
            self.dashboard_connections.append(websocket)
        
        print(f"📡 WebSocket connected: user={user_id}, ward={ward_id}, dashboard={is_dashboard}")
        print(f"📊 Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        
        # Get metadata before removing
        metadata = self.connection_metadata.get(websocket, {})
        user_id = metadata.get("user_id")
        ward_id = metadata.get("ward_id")
        is_dashboard = metadata.get("is_dashboard", False)
        
        # Remove from user connections
        if user_id and user_id in self.user_connections:
            if websocket in self.user_connections[user_id]:
                self.user_connections[user_id].remove(websocket)
        
        # Remove from ward connections
        if ward_id and ward_id in self.ward_connections:
            if websocket in self.ward_connections[ward_id]:
                self.ward_connections[ward_id].remove(websocket)
        
        # Remove from dashboard connections
        if is_dashboard and websocket in self.dashboard_connections:
            self.dashboard_connections.remove(websocket)
        
        # Remove metadata
        if websocket in self.connection_metadata:
            del self.connection_metadata[websocket]
        
        print(f"📴 WebSocket disconnected: user={user_id}")
        print(f"📊 Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: dict, websocket: WebSocket):
        """Send a message to a specific WebSocket."""
        try:
            await websocket.send_json(message)
        except Exception as e:
            print(f"Error sending message: {e}")
            self.disconnect(websocket)
    
    async def send_to_user(self, user_id: str, message: dict):
        """Send a message to all connections for a specific user."""
        if user_id in self.user_connections:
            for websocket in self.user_connections[user_id]:
                await self.send_personal_message(message, websocket)
    
    async def send_to_ward(self, ward_id: str, message: dict):
        """Send a message to all connections subscribed to a ward."""
        if ward_id in self.ward_connections:
            for websocket in self.ward_connections[ward_id]:
                await self.send_personal_message(message, websocket)
    
    async def broadcast_to_dashboards(self, message: dict):
        """Broadcast a message to all dashboard connections."""
        disconnected = []
        for websocket in self.dashboard_connections:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)
        
        # Clean up disconnected
        for ws in disconnected:
            self.disconnect(ws)
    
    async def broadcast(self, message: dict):
        """Broadcast a message to all connected clients."""
        disconnected = []
        for websocket in self.active_connections:
            try:
                await websocket.send_json(message)
            except Exception:
                disconnected.append(websocket)
        
        # Clean up disconnected
        for ws in disconnected:
            self.disconnect(ws)
    
    def get_connection_count(self) -> dict:
        """Get current connection statistics."""
        return {
            "total": len(self.active_connections),
            "users": len(self.user_connections),
            "wards": len(self.ward_connections),
            "dashboards": len(self.dashboard_connections)
        }


# Global connection manager instance
manager = ConnectionManager()


# ============ Event Broadcasting Functions ============

async def broadcast_new_issue(issue_data: dict):
    """Broadcast when a new issue is reported."""
    event = {
        "type": "NEW_ISSUE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": issue_data
    }
    
    # Send to dashboards
    await manager.broadcast_to_dashboards(event)
    
    # Send to ward subscribers
    ward_id = issue_data.get("ward_id")
    if ward_id:
        await manager.send_to_ward(ward_id, event)


async def broadcast_status_update(issue_id: str, old_status: str, new_status: str, issue_data: dict):
    """Broadcast when an issue status changes."""
    event = {
        "type": "STATUS_UPDATE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "issue_id": issue_id,
            "old_status": old_status,
            "new_status": new_status,
            "issue": issue_data
        }
    }
    
    # Send to dashboards
    await manager.broadcast_to_dashboards(event)
    
    # Send to the reporter
    reporter_id = issue_data.get("reporter_id")
    if reporter_id:
        await manager.send_to_user(reporter_id, event)
    
    # Send to ward subscribers
    ward_id = issue_data.get("ward_id")
    if ward_id:
        await manager.send_to_ward(ward_id, event)


async def broadcast_priority_alert(issue_data: dict):
    """Broadcast high-priority issue alerts."""
    event = {
        "type": "PRIORITY_ALERT",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "message": f"⚠️ High Priority Issue: {issue_data.get('title')}",
            "issue": issue_data
        }
    }
    
    # Broadcast to all dashboards immediately
    await manager.broadcast_to_dashboards(event)


async def broadcast_analytics_update(analytics_data: dict):
    """Broadcast analytics updates to dashboards."""
    event = {
        "type": "ANALYTICS_UPDATE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": analytics_data
    }
    
    await manager.broadcast_to_dashboards(event)


async def send_notification(user_id: str, notification: dict):
    """Send a notification to a specific user."""
    event = {
        "type": "NOTIFICATION",
        "timestamp": datetime.utcnow().isoformat(),
        "data": notification
    }
    
    await manager.send_to_user(user_id, event)


# ============ Budget-Specific Event Broadcasting Functions ============

async def broadcast_budget_change(budget_data: dict):
    """Broadcast when budget data changes."""
    event = {
        "type": "BUDGET_CHANGE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": budget_data
    }
    
    # Send to dashboards for real-time updates
    await manager.broadcast_to_dashboards(event)


async def broadcast_disbursement_update(disbursement_data: dict):
    """Broadcast when a disbursement is processed."""
    event = {
        "type": "DISBURSEMENT_UPDATE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": disbursement_data
    }
    
    # Send to dashboards
    await manager.broadcast_to_dashboards(event)
    
    # Send to relevant ward if available
    ward_id = disbursement_data.get("ward_id")
    if ward_id:
        await manager.send_to_ward(ward_id, event)


async def broadcast_threshold_warning(warning_data: dict):
    """Broadcast budget threshold warnings."""
    event = {
        "type": "THRESHOLD_WARNING",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "message": f"⚠️ Budget Alert: {warning_data.get('message')}",
            "budget_id": warning_data.get("budget_id"),
            "department": warning_data.get("department"),
            "threshold_type": warning_data.get("threshold_type"),  # warning, critical, depleted
            "current_utilization": warning_data.get("current_utilization"),
            "details": warning_data
        }
    }
    
    # Broadcast to all dashboards immediately
    await manager.broadcast_to_dashboards(event)


async def broadcast_fund_tracking_update(fund_data: dict):
    """Broadcast fund tracking updates."""
    event = {
        "type": "FUND_TRACKING_UPDATE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": fund_data
    }
    
    # Send to dashboards
    await manager.broadcast_to_dashboards(event)


async def broadcast_ai_analysis_complete(analysis_data: dict):
    """Broadcast when AI budget analysis is complete."""
    event = {
        "type": "AI_ANALYSIS_COMPLETE",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "message": f"🤖 AI Analysis Complete: {analysis_data.get('analysis_type')}",
            "analysis_type": analysis_data.get("analysis_type"),
            "department": analysis_data.get("department"),
            "confidence_score": analysis_data.get("confidence_score"),
            "key_insights": analysis_data.get("key_insights", []),
            "details": analysis_data
        }
    }
    
    # Send to dashboards
    await manager.broadcast_to_dashboards(event)
