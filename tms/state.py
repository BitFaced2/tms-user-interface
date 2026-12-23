import copy
import logging
import threading
from collections import deque
from datetime import datetime, timezone
from logging.handlers import RotatingFileHandler


class State:
    def __init__(self, directory):
        directory.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.events = deque(maxlen=200)
        self.sequence = 0
        self.values = {"running": False, "stopping": False, "playout": "inactive", "receiver": "inactive", "client": "inactive", "vmix": "inactive", "playback": None, "requested": None, "active_input": None, "active_title": None, "waiting_for_ad": False, "last_signal": None, "last_switch": None, "warnings": {}}
        self.logger = logging.getLogger(f"tms.{id(self)}")
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self.handler = RotatingFileHandler(directory / "activity.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8")
        self.handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        self.logger.addHandler(self.handler)

    def set(self, **values):
        with self.lock:
            self.values.update(values)

    def event(self, message, level="info"):
        with self.lock:
            self.sequence += 1
            entry = {"id": self.sequence, "time": datetime.now(timezone.utc).isoformat(), "message": message, "level": level}
            self.events.appendleft(entry)
            self.logger.log(logging.WARNING if level == "warning" else logging.INFO, message)

    def warning(self, key, message):
        with self.lock:
            old = self.values["warnings"].get(key)
            if message:
                self.values["warnings"][key] = message
                if old != message:
                    self.event(message, "warning")
            elif old:
                del self.values["warnings"][key]
                self.event(f"{key.capitalize()} connection recovered.")

    def snapshot(self):
        with self.lock:
            return {**copy.deepcopy(self.values), "events": list(self.events)}

    def close(self):
        self.handler.close()
        self.logger.removeHandler(self.handler)

