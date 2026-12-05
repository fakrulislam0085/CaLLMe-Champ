"""SYNTHETIC pipelines to test the harness itself. Their numbers say NOTHING about real models."""
import time
from . import llm


class Slow:
    def config(self): return {"kind": "synthetic", "sleep_ms": 40}
    def setup(self): pass
    def run(self, ex):
        time.sleep(0.04)
        if ex["id"] == "bad": raise ValueError("deliberate failure")
        return ex["x"] * 2
    def score(self, ex, out): return out == ex["expect"]


class Fast(Slow):
    def config(self): return {"kind": "synthetic", "sleep_ms": 5}
    def run(self, ex):
        time.sleep(0.005)
        if ex["id"] == "bad": raise ValueError("deliberate failure")
        return ex["x"] * 2 + (1 if ex["id"] == "e3" else 0)  # one deliberate quality regression


class LlmDown(Slow):
    def config(self): return {"kind": "llm-failure-path"}
    def run(self, ex): return llm.chat([{"role": "user", "content": "hi"}], model="x", timeout=2)
