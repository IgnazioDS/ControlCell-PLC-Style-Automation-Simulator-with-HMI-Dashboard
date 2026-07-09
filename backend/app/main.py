"""ControlCell application entry point.

Wires the scan runtime, event log, MQTT bridge, and WebSocket manager into a
FastAPI app. Run with:  uvicorn app.main:app --port 8000
"""
import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .api import routes, ws
from .api.serialize import serialize_state
from .services.event_log import EventLog
from .services.mqtt_bridge import MqttBridge
from .sim.runtime import SimulationRuntime

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger("controlcell.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    runtime = SimulationRuntime()
    event_log = EventLog()
    mqtt = MqttBridge()
    ws_manager = ws.WsManager()

    app.state.runtime = runtime
    app.state.event_log = event_log
    app.state.mqtt = mqtt
    app.state.ws_manager = ws_manager

    def on_events(events: list[dict]) -> None:
        stamped = event_log.record(events)
        mqtt.publish_events(stamped)
        ws_manager.broadcast_soon({"type": "events", "data": stamped})

    runtime.add_listener(on_events)
    runtime.start()

    async def broadcaster() -> None:
        tick = 0
        while True:
            payload = serialize_state(runtime.state)
            await ws_manager.broadcast({"type": "state", "data": payload})
            tick += 1
            if tick % config.MQTT_STATE_EVERY_N_BROADCASTS == 0:
                mqtt.publish_state(payload)
            await asyncio.sleep(config.BROADCAST_INTERVAL_S)

    broadcast_task = asyncio.get_running_loop().create_task(broadcaster(), name="hmi-broadcast")
    logger.info("ControlCell simulator up (scan %.0f ms)", config.SCAN_INTERVAL_S * 1000)

    try:
        yield
    finally:
        broadcast_task.cancel()
        try:
            await broadcast_task
        except asyncio.CancelledError:
            pass
        await runtime.stop()
        mqtt.close()
        logger.info("ControlCell simulator shut down")


app = FastAPI(title="ControlCell PLC Simulator", version="1.0.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes.router)
app.include_router(ws.router)
