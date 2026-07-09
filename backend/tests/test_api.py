"""HTTP + WebSocket integration tests against the real app."""
import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr("app.services.event_log.config.LOG_DIR", str(tmp_path))
    with TestClient(app) as test_client:
        yield test_client


class TestRest:
    def test_health(self, client):
        body = client.get("/api/health").json()
        assert body["ok"] is True

    def test_state_envelope(self, client):
        body = client.get("/api/state").json()
        assert body["success"] is True
        assert body["error"] is None
        data = body["data"]
        assert data["mode"] == "STOPPED"
        assert "sensors" in data and "counters" in data and "tags" in data

    def test_meta_exposes_plant_geometry(self, client):
        data = client.get("/api/meta").json()["data"]
        assert data["belt_length"] == 100.0
        assert "PE2_STATION" in data["sensors"]
        assert "MOTOR_OVERLOAD" in data["injectable_faults"]

    def test_ladder_endpoint(self, client):
        data = client.get("/api/ladder").json()["data"]
        assert any(r["coil"] == "MOTOR_RUN" for r in data)

    def test_command_start_accepted_and_logged(self, client):
        res = client.post("/api/command", json={"type": "START"})
        assert res.status_code == 200
        events = client.get("/api/events").json()["data"]
        assert any(e["type"] == "command" for e in events)

    def test_unknown_command_type_rejected(self, client):
        res = client.post("/api/command", json={"type": "SELF_DESTRUCT"})
        assert res.status_code == 422

    def test_inject_fault_validates_code(self, client):
        res = client.post(
            "/api/command", json={"type": "INJECT_FAULT", "payload": {"code": "NOT_A_FAULT"}}
        )
        assert res.status_code == 422
        res = client.post(
            "/api/command", json={"type": "INJECT_FAULT", "payload": {"code": "ESTOP_PRESSED"}}
        )
        assert res.status_code == 422  # not operator-injectable

    def test_set_speed_validates_range(self, client):
        res = client.post("/api/command", json={"type": "SET_SPEED", "payload": {"speed": 999}})
        assert res.status_code == 422
        res = client.post(
            "/api/command", json={"type": "SET_SPEED", "payload": {"speed": "fast"}}
        )
        assert res.status_code == 422
        res = client.post("/api/command", json={"type": "SET_SPEED", "payload": {"speed": 10}})
        assert res.status_code == 200

    def test_ack_alarm_validates_id_type(self, client):
        res = client.post(
            "/api/command", json={"type": "ACK_ALARM", "payload": {"alarm_id": "seven"}}
        )
        assert res.status_code == 422

    def test_events_limit_validated(self, client):
        assert client.get("/api/events?limit=0").status_code == 422
        assert client.get("/api/events?limit=100").status_code == 200


class TestWebSocket:
    def test_ws_streams_state(self, client):
        with client.websocket_connect("/ws") as ws:
            message = ws.receive_json()
            assert message["type"] in ("state", "events")
            # Wait until a state frame arrives (events may interleave).
            while message["type"] != "state":
                message = ws.receive_json()
            assert message["data"]["mode"] in ("STOPPED", "STARTING", "RUNNING")

    def test_estop_roundtrip_via_api(self, client):
        client.post("/api/command", json={"type": "START"})
        client.post("/api/command", json={"type": "ESTOP_PRESS"})
        with client.websocket_connect("/ws") as ws:
            # The command may take a scan + broadcast cycle to appear; read a
            # bounded number of frames instead of trusting the first one.
            for _ in range(30):
                message = ws.receive_json()
                if message["type"] == "state" and message["data"]["mode"] == "ESTOP":
                    break
            assert message["data"]["mode"] == "ESTOP"
            assert message["data"]["estop_pressed"] is True
