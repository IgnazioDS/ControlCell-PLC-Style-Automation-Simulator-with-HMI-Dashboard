"""WebSocket fan-out: state snapshots at a fixed rate + events immediately."""
import asyncio
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger("controlcell.ws")

router = APIRouter()


class WsManager:
    def __init__(self) -> None:
        self._clients: set[WebSocket] = set()

    @property
    def client_count(self) -> int:
        return len(self._clients)

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._clients.add(ws)
        logger.info("HMI client connected (%d total)", len(self._clients))

    def disconnect(self, ws: WebSocket) -> None:
        self._clients.discard(ws)
        logger.info("HMI client disconnected (%d total)", len(self._clients))

    async def broadcast(self, message: dict) -> None:
        if not self._clients:
            return
        text = json.dumps(message, default=str)
        dead: list[WebSocket] = []
        for client in tuple(self._clients):
            try:
                await client.send_text(text)
            except Exception:
                dead.append(client)
        for client in dead:
            self.disconnect(client)

    def broadcast_soon(self, message: dict) -> None:
        """Schedule a broadcast from synchronous code on the event loop."""
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return
        loop.create_task(self.broadcast(message))


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket) -> None:
    manager: WsManager = ws.app.state.ws_manager
    await manager.connect(ws)
    try:
        while True:
            # The HMI only listens; consume pings/keepalives and ignore them.
            await ws.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(ws)
    except Exception:
        logger.exception("WebSocket receive error")
        manager.disconnect(ws)
