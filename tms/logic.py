"""Pure versions of the original playback detector and ad-finish gate."""
import re


class PlaybackDetector:
    def __init__(self, frozen_polls=3):
        self.frozen_polls = frozen_polls
        self.last_pos = None
        self.frozen = 0
        self.is_playing = False

    def read(self, raw):
        fields = raw.strip().split("\t")
        pos = fields[1].strip() if len(fields) > 1 else None
        if pos is None or not re.fullmatch(r"-?\d+", pos):
            pos = None
            self.frozen, self.is_playing = 0, False
        elif self.last_pos is not None:
            if pos != self.last_pos:
                self.frozen, self.is_playing = 0, True
            else:
                self.frozen += 1
                if self.frozen >= self.frozen_polls:
                    self.is_playing = False
        self.last_pos = pos
        return "playing" if self.is_playing else "idle"


class Confirmation:
    def __init__(self, play_delay, idle_delay=None):
        self.play_delay = play_delay
        self.idle_delay = play_delay if idle_delay is None else idle_delay
        self.reset()

    def reset(self):
        self.candidate = None
        self.since = 0.0
        self.confirmed = None

    def read(self, state, now):
        if state != self.candidate:
            self.candidate, self.since = state, now
        delay = self.play_delay if self.candidate == "playing" else self.idle_delay
        if now - self.since >= delay:
            self.confirmed = self.candidate
        return self.confirmed


class AdGate:
    def __init__(self, grace_ms=100, end_margin_ms=700):
        self.grace_ms = grace_ms
        self.end_margin_ms = end_margin_ms
        self.hold = None

    def reset(self):
        self.hold = None

    def ready(self, ad, now):
        if ad is None or ad["state"] != "Running" or ad["dur"] <= 0:
            self.reset()
            return True
        if self.hold is None:
            if ad["pos"] <= self.grace_ms:
                return True
            left = (ad["dur"] - ad["pos"]) / 1000
            self.hold = {"title": ad["title"], "pos": ad["pos"], "deadline": now + left + 5}
            return False
        finished = (ad["title"] != self.hold["title"] or ad["pos"] < self.hold["pos"] or ad["dur"] - ad["pos"] <= self.end_margin_ms or now > self.hold["deadline"])
        self.hold["pos"] = ad["pos"]
        if finished:
            self.reset()
        return finished

