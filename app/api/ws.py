"""WebSocket endpoint for real-time notifications."""

import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)

router = APIRouter(tags=["websocket"])

# Simple in-memory connection store
_connections: dict[int, list[WebSocket]] = {}


async def notify_user(user_id: int, event_type: str, data: dict):
    """Send notification to all connected WebSockets for a user."""
    conns = _connections.get(user_id, [])
    message = json.dumps({"type": event_type, **data})
    dead = []
    for ws in conns:
        try:
            await ws.send_text(message)
        except Exception:
            dead.append(ws)
    for ws in dead:
        conns.remove(ws)


@router.websocket("/ws/notifications")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()

    # Get user_id from session cookie
    user_id = None
    try:
        session = websocket.session
        user_id = session.get("user_id")
    except Exception:
        pass

    if not user_id:
        await websocket.close(code=4001)
        return

    if user_id not in _connections:
        _connections[user_id] = []
    _connections[user_id].append(websocket)

    try:
        while True:
            # Keep connection alive, handle pings
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"type": "pong"}))
    except WebSocketDisconnect:
        pass
    finally:
        if user_id in _connections:
            try:
                _connections[user_id].remove(websocket)
            except ValueError:
                pass
