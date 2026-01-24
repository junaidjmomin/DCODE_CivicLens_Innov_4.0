"""
CivicLens WebSocket Router

WebSocket endpoints for real-time updates.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from typing import Optional
import json

from app.services.websocket_service import manager

router = APIRouter()


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    user_id: Optional[str] = Query(None),
    ward_id: Optional[str] = Query(None),
    dashboard: bool = Query(False)
):
    """
    Main WebSocket endpoint for real-time updates.
    
    Query Parameters:
    - user_id: Subscribe to user-specific updates
    - ward_id: Subscribe to ward-specific updates
    - dashboard: Subscribe to all dashboard updates (for officials)
    
    Example connections:
    - ws://localhost:8000/ws?user_id=abc123 (citizen app)
    - ws://localhost:8000/ws?dashboard=true (dashboard)
    - ws://localhost:8000/ws?ward_id=W001 (ward-specific)
    """
    await manager.connect(
        websocket,
        user_id=user_id,
        ward_id=ward_id,
        is_dashboard=dashboard
    )
    
    try:
        # Send connection confirmation
        await websocket.send_json({
            "type": "CONNECTED",
            "message": "WebSocket connection established",
            "subscriptions": {
                "user_id": user_id,
                "ward_id": ward_id,
                "dashboard": dashboard
            }
        })
        
        # Listen for messages from client
        while True:
            data = await websocket.receive_text()
            
            try:
                message = json.loads(data)
                message_type = message.get("type")
                
                # Handle different message types
                if message_type == "PING":
                    await websocket.send_json({"type": "PONG"})
                
                elif message_type == "SUBSCRIBE_WARD":
                    # Allow dynamic ward subscription
                    new_ward_id = message.get("ward_id")
                    if new_ward_id:
                        if new_ward_id not in manager.ward_connections:
                            manager.ward_connections[new_ward_id] = []
                        manager.ward_connections[new_ward_id].append(websocket)
                        await websocket.send_json({
                            "type": "SUBSCRIBED",
                            "ward_id": new_ward_id
                        })
                
                elif message_type == "UNSUBSCRIBE_WARD":
                    old_ward_id = message.get("ward_id")
                    if old_ward_id and old_ward_id in manager.ward_connections:
                        if websocket in manager.ward_connections[old_ward_id]:
                            manager.ward_connections[old_ward_id].remove(websocket)
                        await websocket.send_json({
                            "type": "UNSUBSCRIBED",
                            "ward_id": old_ward_id
                        })
                
                elif message_type == "GET_STATUS":
                    # Return connection statistics
                    stats = manager.get_connection_count()
                    await websocket.send_json({
                        "type": "STATUS",
                        "data": stats
                    })
                
            except json.JSONDecodeError:
                await websocket.send_json({
                    "type": "ERROR",
                    "message": "Invalid JSON format"
                })
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"WebSocket error: {e}")
        manager.disconnect(websocket)


@router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    """
    Dedicated WebSocket endpoint for dashboard real-time updates.
    Receives all issue updates, analytics, and alerts.
    """
    await manager.connect(websocket, is_dashboard=True)
    
    try:
        await websocket.send_json({
            "type": "CONNECTED",
            "message": "Dashboard WebSocket connected",
            "features": [
                "NEW_ISSUE",
                "STATUS_UPDATE", 
                "PRIORITY_ALERT",
                "ANALYTICS_UPDATE"
            ]
        })
        
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "PING":
                await websocket.send_json({"type": "PONG"})
            elif message.get("type") == "GET_STATS":
                await websocket.send_json({
                    "type": "STATS",
                    "data": manager.get_connection_count()
                })
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"Dashboard WebSocket error: {e}")
        manager.disconnect(websocket)


@router.websocket("/ws/mobile/{user_id}")
async def mobile_websocket(websocket: WebSocket, user_id: str):
    """
    Dedicated WebSocket endpoint for mobile app users.
    Receives personal notifications and issue updates.
    """
    await manager.connect(websocket, user_id=user_id)
    
    try:
        await websocket.send_json({
            "type": "CONNECTED",
            "message": f"Mobile WebSocket connected for user {user_id}",
            "user_id": user_id
        })
        
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            if message.get("type") == "PING":
                await websocket.send_json({"type": "PONG"})
                
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        print(f"Mobile WebSocket error: {e}")
        manager.disconnect(websocket)
