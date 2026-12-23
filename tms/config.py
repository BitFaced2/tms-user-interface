"""Validated, per-user settings. No production address is shipped as a default."""
import json
import math
import os
import secrets
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from urllib.parse import urlsplit


def data_directory():
    override = os.environ.get("TMS_DATA_DIR")
    return Path(override) if override else Path(os.environ.get("LOCALAPPDATA", Path.home())) / "TMS User Interface"


@dataclass
class Settings:
    role: str = "both"
    playout_url: str = "http://127.0.0.1:81/"
    receiver_url: str = "http://127.0.0.1:5050"
    listen_host: str = "127.0.0.1"
    listen_port: int = 5050
    connection_key: str = ""
    vmix_url: str = "http://127.0.0.1:8088/api/"
    ads_input: str = "5"
    studio_input: str = "1"
    poll_seconds: float = 0.5
    play_delay_seconds: float = 0.0
    idle_delay_seconds: float = 8.0
    resend_seconds: float = 30.0
    frozen_polls: int = 3
    connection_timeout: float = 45.0
    grace_ms: int = 100
    end_margin_ms: int = 700

    @classmethod
    def from_dict(cls, values):
        if not isinstance(values, dict):
            raise ValueError("Settings must be an object.")
        allowed = {field.name for field in fields(cls)}
        if set(values) - allowed:
            raise ValueError("Unknown settings were supplied.")
        obj = cls(**values)
        if obj.role not in ("both", "client", "server"):
            raise ValueError("Choose a valid computer role.")
        for name in ("playout_url", "receiver_url", "vmix_url"):
            value = getattr(obj, name)
            if not isinstance(value, str):
                raise ValueError("Connection addresses must be text.")
            try:
                parsed = urlsplit(value)
                port = parsed.port
            except ValueError:
                raise ValueError("Enter a valid connection address.") from None
            if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
                raise ValueError("Use an http:// or https:// address without credentials, a query, or a fragment.")
            if port is not None and not 1 <= port <= 65535:
                raise ValueError("Ports must be between 1 and 65535.")
        if obj.listen_host not in ("127.0.0.1", "0.0.0.0"):
            raise ValueError("Receiver access must be this computer or the local network.")
        ranges = {
            "listen_port": (1024, 65535, int), "poll_seconds": (0.2, 10, float),
            "play_delay_seconds": (0, 60, float), "idle_delay_seconds": (0, 60, float),
            "resend_seconds": (5, 60, float),
            "frozen_polls": (1, 20, int), "connection_timeout": (15, 180, float),
            "grace_ms": (0, 5000, int), "end_margin_ms": (0, 5000, int),
        }
        for name, (minimum, maximum, kind) in ranges.items():
            value = getattr(obj, name)
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not minimum <= value <= maximum or (kind is int and type(value) is not int):
                raise ValueError(f"{name.replace('_', ' ').capitalize()} must be between {minimum} and {maximum}.")
        if obj.connection_timeout <= max(obj.resend_seconds, obj.poll_seconds + 5):
            raise ValueError("Connection timeout must exceed the resend interval and poll interval + 5 seconds.")
        for name in ("ads_input", "studio_input"):
            value = getattr(obj, name)
            if not isinstance(value, str) or not value.isascii() or not value.isdigit() or not 1 <= int(value) <= 1000:
                raise ValueError("vMix inputs must be numbers between 1 and 1000.")
        if obj.ads_input == obj.studio_input:
            raise ValueError("Ads and studio must use different inputs.")
        if not isinstance(obj.connection_key, str) or not 16 <= len(obj.connection_key) <= 128 or not obj.connection_key.isascii() or not all(c.isalnum() or c in "-_" for c in obj.connection_key):
            raise ValueError("The connection key must contain 16–128 letters, numbers, hyphens, or underscores.")
        if obj.role == "both":
            parsed = urlsplit(obj.receiver_url)
            if parsed.hostname not in ("localhost", "127.0.0.1") or (parsed.port or 80) != obj.listen_port:
                raise ValueError("For both roles, the receiver address must use localhost and the receiver listening port.")
        return obj

    def to_dict(self):
        return asdict(self)


def load_settings(directory):
    path = directory / "settings.json"
    if path.exists():
        original = path.read_bytes()
        values = json.loads(original.decode("utf-8"))
        legacy = isinstance(values, dict) and "dry_run" in values
        if legacy:
            if type(values.pop("dry_run")) is not bool:
                raise ValueError("Saved settings are invalid. Restore a valid settings file.")
        timing_upgrade = isinstance(values, dict) and "delay_seconds" in values
        if timing_upgrade:
            delay = values.pop("delay_seconds")
            if (type(delay) not in (int, float) or not math.isfinite(delay) or not 0 <= delay <= 60
                    or "play_delay_seconds" in values or "idle_delay_seconds" in values):
                raise ValueError("Saved timing settings are invalid. Restore a valid settings file.")
            # Upgrade the old defaults; retain deliberately different timing values.
            values["play_delay_seconds"] = 0.0 if delay == 5 else delay
            values["idle_delay_seconds"] = 8.0 if delay == 5 else delay
            if type(values.get("poll_seconds")) in (int, float) and values["poll_seconds"] == 1:
                values["poll_seconds"] = 0.5
            if type(values.get("frozen_polls")) is int and values["frozen_polls"] == 2:
                values["frozen_polls"] = 3
        settings = Settings.from_dict(values)
        if legacy or timing_upgrade:
            for name, needed in (("settings.pre-0.1.2.json", legacy), ("settings.pre-0.1.5.json", timing_upgrade)):
                backup = directory / name
                if needed and not backup.exists():
                    backup.write_bytes(original)
            save_settings(directory, settings)
        return settings
    settings = Settings(connection_key=secrets.token_urlsafe(24))
    save_settings(directory, settings)
    return settings


def save_settings(directory, settings):
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / "settings.json"
    temporary = directory / "settings.json.tmp"
    temporary.write_text(json.dumps(settings.to_dict(), indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, destination)

