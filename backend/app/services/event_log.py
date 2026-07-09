"""Event logging: in-memory ring buffer for the HMI + JSONL file for audit.

Every simulation event (mode changes, alarms, production counts) gets a
wall-clock timestamp on top of its sim-time so post-mortem analysis can be
correlated with the outside world.
"""
import json
import logging
import os
import threading
from collections import deque
from datetime import datetime, timezone

from .. import config

logger = logging.getLogger("controlcell.eventlog")


class EventLog:
    def __init__(self, log_dir: str | None = None, ring_size: int | None = None) -> None:
        # Read config at call time (not import time) so tests/deployments can
        # redirect the log directory before the app starts.
        log_dir = log_dir if log_dir is not None else config.LOG_DIR
        ring_size = ring_size if ring_size is not None else config.EVENT_RING_SIZE
        self._ring: deque[dict] = deque(maxlen=ring_size)
        self._seq = 0
        self._lock = threading.Lock()
        self._path: str | None = None
        try:
            os.makedirs(log_dir, exist_ok=True)
            self._path = os.path.join(log_dir, config.EVENT_LOG_FILE)
        except OSError:
            logger.exception("Cannot create log dir %s; file logging disabled", log_dir)

    def record(self, events: list[dict]) -> list[dict]:
        """Stamp, buffer, and persist a batch of events; return stamped copies."""
        stamped = []
        with self._lock:
            for event in events:
                self._seq += 1
                stamped.append({
                    **event,
                    "seq": self._seq,
                    "wall_time": datetime.now(timezone.utc).isoformat(),
                })
            self._ring.extend(stamped)
        self._append_to_file(stamped)
        return stamped

    def recent(self, limit: int = 100) -> list[dict]:
        with self._lock:
            items = list(self._ring)
        return items[-max(1, min(limit, len(items) or 1)):] if items else []

    def _append_to_file(self, events: list[dict]) -> None:
        if self._path is None or not events:
            return
        try:
            with open(self._path, "a", encoding="utf-8") as fh:
                for event in events:
                    fh.write(json.dumps(event, default=str) + "\n")
        except OSError:
            logger.exception("Failed writing event log file %s", self._path)
