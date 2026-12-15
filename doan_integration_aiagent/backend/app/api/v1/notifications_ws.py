"""WebSocket notification endpoint — per-user real-time push"""
import logging
from uuid import UUID

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from jose import JWTError

from app.core.notification_ws import notification_manager

logger = logging.getLogger(__name__)

router = APIRouter()


@router.websocket("/ws/notifications/{user_id}")
async def ws_notifications(
    websocket: WebSocket,
    user_id: str,
    token: str = Query(..., description="JWT bearer token"),
):
    """
    WebSocket endpoint for real-time notifications.

    Connect with:
        ws://<host>/api/v1/ws/notifications/<user_id>?token=<jwt>

    The server pushes JSON payloads of shape:
        {"type": "...", "title": "...", "message": "...", "data": {...}}
    """
    # Lightweight token verification (no DB call — just signature check)
    try:
        from app.core.security import verify_token
        payload = verify_token(token)
        if payload is None or payload.get("user_id") != user_id or payload.get("type") == "refresh":
            await websocket.close(code=4001, reason="Invalid token")
            return
    except JWTError:
        await websocket.close(code=4001, reason="Invalid token")
        return

    await notification_manager.connect(user_id, websocket)
    logger.info("WS notification connected: user=%s", user_id)

    try:
        while True:
            # Keep the connection alive; we don't expect data from client
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        logger.info("WS notification disconnected: user=%s", user_id)
    finally:
        notification_manager.disconnect(user_id, websocket)
