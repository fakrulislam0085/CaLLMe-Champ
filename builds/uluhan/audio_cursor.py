"""REACH audio cursor: non-blocking generated tones via a sounddevice callback.

Mapping (deliberately simple): pulse RATE = proximity (900ms far -> 100ms near),
PAN = left/right, PITCH = forward (high) / back (low). Aligned = rising chime once; lost = falling beeps once.
Control calls only set a few floats (no blocking, no queue). 'off' silences within one audio block.
"""
from __future__ import annotations

import math
import subprocess
import time
from collections import deque

import numpy as np

try:
    import sounddevice as sd
except Exception:  # pragma: no cover
    sd = None

PITCH = {"forward": 880.0, "back": 440.0, "left": 660.0, "right": 660.0, "none": 660.0}


class AudioCursor:
    def __init__(self, volume=0.25, min_ms=100, max_ms=900, blocksize=256, enabled=True, speak=True, max_age_s=0.5):
        self.volume, self.min_ms, self.max_ms = volume, min_ms, max_ms
        self.max_age_s = max_age_s              # dead-man's switch: guidance not refreshed for this long -> silence
        self.mode = "off"
        self.pan, self.freq, self.prox = 0.0, 660.0, 0.0
        self.version = 0
        self.set_t = 0.0
        self.sched_lat = deque(maxlen=500)      # control->callback pickup latency (ms), NOT speaker latency
        self.pulse_count = 0
        self._seen = 0
        self._pulse_pos = None                  # samples into current pulse
        self._next_in = 0
        self._event = None                      # ("aligned"|"lost", samples_done)
        self._phase = 0.0
        self.speak_enabled = speak
        self._say = None
        self._last_say = 0.0
        self.stream = None
        self.sr = 48000
        if enabled and sd is not None:
            try:
                self.sr = int(sd.query_devices(kind="output")["default_samplerate"])
                self.stream = sd.OutputStream(samplerate=self.sr, channels=2, dtype="float32",
                                              blocksize=blocksize, callback=self._cb)
                self.stream.start()
            except Exception as e:
                self.stream = None
                self.error = str(e)

    @property
    def active(self):
        return self.stream is not None

    # ---- control (non-blocking) ----
    def set_guidance(self, dx, dy, proximity, direction):
        self.pan = float(np.clip(dx / 0.3, -1, 1))
        self.freq = PITCH.get(direction, 660.0)
        self.prox = float(proximity)
        self._touch("guide")

    def set_mode(self, mode):
        if mode == "off":
            self._pulse_pos, self._event = None, None
        if mode in ("aligned", "lost"):
            self._event = (mode, 0)
        self._touch(mode)

    def _touch(self, mode):
        if mode != self.mode or mode == "guide":
            self.set_t = time.perf_counter()
            self.version += 1
        self.mode = mode if mode in ("off", "guide") else "off"

    def say(self, text, cooldown=1.2):
        """Short local speech via macOS `say`; replaces any in-flight utterance (no queue)."""
        now = time.monotonic()
        if not self.speak_enabled or now - self._last_say < cooldown:
            return
        self._last_say = now
        self.cancel_speech()
        try:
            self._say = subprocess.Popen(["say", "-r", "220", text])
        except Exception:
            self._say = None

    def cancel_speech(self):
        if self._say and self._say.poll() is None:
            self._say.terminate()

    def close(self):
        self.mode = "off"
        self.cancel_speech()
        if self.stream:
            self.stream.stop(); self.stream.close(); self.stream = None

    # ---- audio thread ----
    def _tone(self, n, f, start):
        t = (np.arange(n) + start) / self.sr
        return np.sin(2 * np.pi * f * t).astype(np.float32)

    def _cb(self, out, frames, tinfo, status):
        out[:] = 0
        if self.version != self._seen:
            self._seen = self.version
            self.sched_lat.append((time.perf_counter() - self.set_t) * 1000)
        if self._event is not None:
            kind, pos = self._event
            seq = [(784, .09), (988, .09), (1319, .18)] if kind == "aligned" else [(330, .15), (262, .25)]
            total = [int(d * self.sr) for _, d in seq]
            n = 0
            for i, (f, d) in enumerate(seq):
                seg0, seg1 = sum(total[:i]), sum(total[:i + 1])
                lo, hi = max(pos, seg0), min(pos + frames, seg1)
                if hi > lo:
                    env = np.hanning(seg1 - seg0)[lo - seg0:hi - seg0].astype(np.float32)
                    s = self._tone(hi - lo, f, lo) * env * self.volume * 1.4
                    out[lo - pos:hi - pos, 0] += s; out[lo - pos:hi - pos, 1] += s
            pos += frames
            self._event = None if pos >= sum(total) else (kind, pos)
            return
        if self.mode != "guide":
            self._pulse_pos = None
            return
        if time.perf_counter() - self.set_t > self.max_age_s:   # stale control data (engine stalled): never keep pulsing
            self._pulse_pos = None
            return
        plen = int(0.06 * self.sr)
        interval = int((self.max_ms - (self.max_ms - self.min_ms) * self.prox) / 1000 * self.sr)
        pos = 0
        while pos < frames:
            if self._pulse_pos is None:
                if self._next_in <= 0:
                    self._pulse_pos = 0; self.pulse_count += 1
                else:
                    step = min(self._next_in, frames - pos); self._next_in -= step; pos += step; continue
            n = min(plen - self._pulse_pos, frames - pos)
            env = np.hanning(plen)[self._pulse_pos:self._pulse_pos + n].astype(np.float32)
            s = self._tone(n, self.freq, self._pulse_pos) * env * self.volume
            lg, rg = math.sqrt((1 - self.pan) / 2), math.sqrt((1 + self.pan) / 2)
            out[pos:pos + n, 0] += s * lg; out[pos:pos + n, 1] += s * rg
            self._pulse_pos += n; pos += n
            if self._pulse_pos >= plen:
                self._pulse_pos = None; self._next_in = max(0, interval - plen)

    def stats(self):
        a = list(self.sched_lat)
        return {"n": len(a), "p50_ms": float(np.percentile(a, 50)) if a else None,
                "p95_ms": float(np.percentile(a, 95)) if a else None, "pulses": self.pulse_count,
                "samplerate": self.sr, "active": self.active}
