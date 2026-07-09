"""Central configuration for the ControlCell simulator.

All tunables live here so the engine, API, and tests share one source of truth.
Values can be overridden through environment variables where it matters for
deployment (ports, MQTT broker); physics constants stay code-level.
"""
import os

# --- Scan cycle -------------------------------------------------------------
SCAN_INTERVAL_S: float = 0.05      # 20 Hz PLC scan
BROADCAST_INTERVAL_S: float = 0.10  # 10 Hz HMI state push

# --- Conveyor geometry (positions in belt units, 0 → 100) --------------------
BELT_LENGTH: float = 100.0
SENSOR_PE1_POS: float = 8.0    # infeed photo-eye
SENSOR_PE2_POS: float = 50.0   # station photo-eye
SENSOR_PE3_POS: float = 92.0   # outfeed photo-eye
SENSOR_WINDOW: float = 2.5     # half-width of a photo-eye detection zone

# --- Conveyor dynamics --------------------------------------------------------
DEFAULT_BELT_SPEED: float = 12.0   # units / second
MIN_BELT_SPEED: float = 4.0
MAX_BELT_SPEED: float = 25.0

# --- Part spawning ------------------------------------------------------------
SPAWN_INTERVAL_S: float = 4.0
MIN_PART_SPACING: float = 12.0   # no spawn if a part sits closer than this

# --- Station (clamp + process) -------------------------------------------------
CLAMP_TIME_S: float = 0.6
PROCESS_TIME_S: float = 2.0
RELEASE_TIME_S: float = 0.5

# --- Mode sequencing ------------------------------------------------------------
START_HORN_S: float = 1.5     # warning horn before motion (STARTING phase)
RESET_HOMING_S: float = 2.0   # homing/purge time during RESETTING

# --- Fault detection -------------------------------------------------------------
JAM_WATCHDOG_S: float = 3.0   # part not advancing while motor runs → PART_JAM

# --- Logging ----------------------------------------------------------------------
EVENT_RING_SIZE: int = 500
LOG_DIR: str = os.environ.get("CONTROLCELL_LOG_DIR", "logs")
EVENT_LOG_FILE: str = "events.jsonl"

# --- Networking ---------------------------------------------------------------------
API_HOST: str = os.environ.get("CONTROLCELL_HOST", "127.0.0.1")
API_PORT: int = int(os.environ.get("CONTROLCELL_PORT", "8000"))

# --- MQTT (optional) -------------------------------------------------------------------
MQTT_BROKER: str = os.environ.get("CONTROLCELL_MQTT_BROKER", "")
MQTT_PORT: int = int(os.environ.get("CONTROLCELL_MQTT_PORT", "1883"))
MQTT_TOPIC_STATE: str = "controlcell/state"
MQTT_TOPIC_EVENTS: str = "controlcell/events"
MQTT_STATE_EVERY_N_BROADCASTS: int = 5  # state topic at ~2 Hz
