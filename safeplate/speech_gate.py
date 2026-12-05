"""Decides WHETHER a spoken message may be played now. Pure (no audio, no clock): the caller passes `now`.

Rules: a global minimum gap, a per-kind cooldown, tracking-loss speech only after the loss has lasted a while
(no chatter on flicker), and no queue: a message that is not allowed right now is dropped, never delayed.
Wording is neutral and comes from the caller (configured reminders, event confirmations); nothing here invents advice.
"""
from __future__ import annotations

COOLDOWN_S = {"gesture": 6.0, "cup": 6.0, "reminder": 12.0, "lost": 20.0, "summary": 0.0}
MIN_GAP_S = 1.5            # between any two spoken messages
LOST_MIN_DURATION_S = 2.0  # tracking must stay unavailable this long before we say so
PRIORITY = {"summary": 3, "lost": 2, "reminder": 2, "gesture": 1, "cup": 1}


class SpeechGate:
    def __init__(self, confirmations: bool = False):
        self.confirmations = confirmations      # neutral "gesture recorded" speech is OFF unless chosen
        self._last_kind: dict[str, float] = {}
        self._last_any = -1e9
        self._last_pri = 0

    def allow(self, kind: str, now: float, lost_for_s: float = 0.0) -> bool:
        if kind in ("gesture", "cup") and not self.confirmations:
            return False
        if kind == "lost" and lost_for_s < LOST_MIN_DURATION_S:
            return False
        gap = now - self._last_any
        if gap < MIN_GAP_S and PRIORITY.get(kind, 1) <= self._last_pri:
            return False
        if now - self._last_kind.get(kind, -1e9) < COOLDOWN_S.get(kind, 5.0):
            return False
        self._last_kind[kind] = now
        self._last_any, self._last_pri = now, PRIORITY.get(kind, 1)
        return True

    def reset(self):
        self._last_kind.clear()
        self._last_any, self._last_pri = -1e9, 0
