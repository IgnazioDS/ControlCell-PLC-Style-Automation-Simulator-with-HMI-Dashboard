# ControlCell — PLC-Style Automation Simulator with HMI Dashboard

A software simulation of an industrial automation cell, built the way a real
one is controlled: a PLC-style scan engine (20 Hz input-scan → logic → output
latch) drives a conveyor, photo-eyes, a clamp-and-process station, interlocks,
and an ISA-18.2 alarm lifecycle. A web HMI shows a live mimic of the cell and
gives the operator pushbuttons, fault injection, a live ladder-logic viewer,
and an event log.

## Demo

![ControlCell live dashboard](docs/screenshots/dashboard.png)

[Watch the recorded fault-and-recovery demo](docs/demo.mp4) (accelerated 2.5×):
start the cell, open the safety guard, observe the latched alarm, close the guard,
acknowledge the alarm, reset, and restart.
[Step-by-step walkthrough](docs/DEMO.md).

This is a software training simulator. It has not been validated as an industrial
safety controller or connected to physical machinery.

## Architecture

```
┌────────────────────────────┐        ┌─────────────────────────────┐
│ backend/  (Python/FastAPI) │        │ frontend/  (React + Vite)   │
│                            │        │                             │
│  sim/engine    20 Hz scan  │  REST  │  ConveyorView   SVG mimic   │
│  sim/ladder    IEC 61131-3 │◄──────►│  LadderView     live rungs  │
│  sim/alarms    ISA-18.2    │        │  ControlPanel   pushbuttons │
│  sim/faults    watchdogs   │   WS   │  AlarmPanel     ack/ack-all │
│  services/     events,MQTT │───────►│  EventLog       live feed   │
└────────────────────────────┘ 10 Hz  └─────────────────────────────┘
```

- **REST** (`/api/state`, `/api/meta`, `/api/ladder`, `/api/events`,
  `/api/command`) for bootstrap and operator commands.
- **WebSocket** (`/ws`) pushes state snapshots at 10 Hz and events immediately.
- **MQTT bridge** (optional) republishes state/events for external systems —
  set `CONTROLCELL_MQTT_BROKER` to enable.

## Running

Backend (Python 3.12+):

```bash
python3.12 -m venv "$HOME/.venvs/controlcell"
source "$HOME/.venvs/controlcell/bin/activate"
cd backend
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

Frontend (Node 20+):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173 — proxies /api and /ws to :8000
```

## Tests

```bash
cd backend && pytest            # engine, ladder, safety, faults, API
cd frontend && npm test         # event merge, ladder semantics, API client
```

> If a parent directory contains `:`, invoke the Node entry points directly:
> `node node_modules/vitest/vitest.mjs run` for tests and
> `node node_modules/vite/bin/vite.js` for development (from `frontend/`).
> Set `VITE_API_PROXY=http://127.0.0.1:8002` if the backend uses another port.

## Things to try from the HMI

1. **START** — the horn sounds for 1.5 s (STARTING), then the belt runs and
   parts flow in, get clamped and processed at the station, and exit as good
   parts.
2. **Open the guard while running** — the safety chain (`SAFETY_OK` rung)
   drops, the cell faults, and a CRITICAL alarm latches until acknowledged
   and reset.
3. **Inject `PART_JAM`** — the jam watchdog trips after 3 s of no part
   movement; watch the jammed part blink red on the mimic.
4. **Watch the ladder viewer** — every wire segment shows real power flow
   from the PLC's own tag snapshot, so you can see exactly which contact
   blocks a rung.

## Repository layout

```
backend/
  app/config.py        # every tunable in one place
  app/sim/             # scan engine, model, ladder, faults, alarms, parts
  app/api/             # REST routes, WS fan-out, serializers, validation
  app/services/        # event log (ring + JSONL), MQTT bridge
  tests/               # 68 tests: engine, ladder, safety, faults, API
frontend/
  src/api/             # typed REST client
  src/hooks/           # WebSocket link (reconnect), static plant data
  src/lib/             # pure logic: event merge, ladder eval, formatting
  src/components/      # StatusBar, ConveyorView, ControlPanel, FaultPanel,
                       # AlarmPanel, KpiPanel, EventLog, LadderView
```
