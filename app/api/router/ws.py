from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status

from app.config import admin_settings
from app.core.ws import ws_manager
from app.database.redis import is_jti_blacklisted
from app.utils import decode_access_token

router = APIRouter(tags=["WebSockets"])


@router.websocket("/ws/products/{product_id}")
async def product_tracking_ws(websocket: WebSocket, product_id: UUID) -> None:
    channel = f"product:{product_id}"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)


@router.websocket("/ws/admin")
async def admin_events_ws(websocket: WebSocket, token: str) -> None:
    data = decode_access_token(token)
    user = data.get("user") if data else None
    if (
        data is None
        or await is_jti_blacklisted(data["jti"])
        or not isinstance(user, dict)
        or user.get("role") != "admin"
        or user.get("email") != admin_settings.ADMIN_EMAIL
    ):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = "admin"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)


@router.websocket("/ws/support/{thread_id}")
async def support_thread_ws(
    websocket: WebSocket,
    thread_id: str,
    token: str,
) -> None:
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    user = data.get("user")
    if not isinstance(user, dict):
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    channel = f"support:{thread_id}"
    await ws_manager.connect(channel, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(channel, websocket)
