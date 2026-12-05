"""Full-engine benchmark on an identical fixture video: baseline vs optimized configs.
Hand path is SCRIPTED (same for all configs); YOLO11n + hand-landmark inference are REAL; camera is a fixture file.
Run: .venv/bin/python bench_pipeline.py [seconds]  -> evidence/reach_pipeline_bench.json"""
import json, math, sys, threading, time
from pathlib import Path
import numpy as np, psutil
import tracker as T
from tracker import Config, Engine, Detector, HandTracker

HERE = Path(__file__).parent
VID = str(HERE / "evidence" / "fixture_bus.mp4")
DUR = float(sys.argv[1]) if len(sys.argv) > 1 else 20


class RealHandOnFixture(HandTracker):
    """Real MediaPipe inference is run (cost measured) but the fingertip returned is scripted,
    because the fixture contains no hand."""
    def __init__(self, path_fn): super().__init__(); self.path_fn = path_fn
    name = "mediapipe inference (timed) + scripted fingertip"
    def fingertip(self, frame):
        super().fingertip(frame)
        return self.path_fn()


def run(label, imgsz, det_every):
    t0 = [None]; box = [None]
    def path():
        if box[0] is None or t0[0] is None: return (0.5, 0.5)
        tx, ty = T.target_point(box[0]); a = (time.monotonic() - t0[0]) * 1.2
        r = 170 if (int(a / (2 * math.pi)) % 2 == 0) else 120
        return ((tx + r * math.cos(a)) / 640, (ty + r * math.sin(a)) / 480)
    cfg = Config(source=VID, imgsz=imgsz, det_every=det_every, mirror=False)
    hand = RealHandOnFixture(path)
    eng = Engine(cfg, audio=None, hand=hand).begin()
    eng.select_target("bus")
    while eng.state != T.PAUSED: time.sleep(0.05)
    box[0] = eng.box
    proc = psutil.Process(); peak = [0]; stop = [False]
    def samp():
        while not stop[0]:
            try:
                m = proc.memory_info().rss + sum(c.memory_info().rss for c in proc.children(recursive=True))
                peak[0] = max(peak[0], m)
            except Exception: pass
            time.sleep(0.05)
    threading.Thread(target=samp, daemon=True).start()
    for k in ("det_ms", "hand_ms", "e2e_ms", "frame_ms"): eng.stats[k].clear()
    eng.counters.update(frames=0, det_calls=0, loss_events=0, dropped_frames=0)
    eng.start(); t0[0] = time.monotonic(); start = time.monotonic()
    ok = tot = 0; bad_guid = 0
    while time.monotonic() - start < DUR:
        time.sleep(0.05)
        g = eng.g
        if eng.state == T.GUIDING and g.valid and box[0] is not None:
            h = path(); tx, ty = T.target_point(box[0]); dx, dy = tx - h[0] * 640, -(ty - h[1] * 480)
            tru = ("right" if dx > 0 else "left") if abs(dx) >= abs(dy) else ("forward" if dy > 0 else "back")
            tot += 1; ok += (g.direction == tru)
        if eng.state in (T.LOST, T.OCCLUDED) and eng.g.valid: bad_guid += 1
    el = time.monotonic() - start; s = eng.summary(); c = eng.counters; eng.shutdown(); stop[0] = True
    return {"label": label, "imgsz": imgsz, "det_every": det_every, "duration_s": round(el, 1),
            "fps": c["frames"] / el, "frames": c["frames"], "det_calls": c["det_calls"], "dropped_frames": c["dropped_frames"],
            "frame_ms": s["frame_ms"], "det_ms": s["det_ms"], "hand_ms": s["hand_ms"], "e2e_ms": s["e2e_ms"],
            "peak_rss_mb_process_tree": round(peak[0] / 1e6), "direction_checks": tot,
            "direction_agreement": (ok / tot if tot else None), "tracking_loss_events": c["loss_events"],
            "guidance_while_invalid": bad_guid}


out = {"hardware": "Apple M1, 8GB, torch CPU (ultralytics), mediapipe hand landmarker", "input": "fixture_bus.mp4 640x480 30fps (looped still image)",
       "caveat": "scripted fingertip path; fixture is a static image so detection-stability/accuracy under motion is NOT measured; direction agreement checks logic consistency, not physical correctness",
       "configs": []}
for lab, sz, ev in [("baseline: 640px, detect every frame", 640, 1), ("optimized: 320px, detect every frame", 320, 1),
                    ("optimized+cadence: 320px, detect every 3rd frame", 320, 3)]:
    r = run(lab, sz, ev); out["configs"].append(r)
    print(lab, round(r["fps"], 1), "fps", "frame p50", round(r["frame_ms"]["p50"], 1), "e2e p95", round(r["e2e_ms"]["p95"], 1),
          "peakMB", r["peak_rss_mb_process_tree"], "dir", r["direction_agreement"], "n", r["direction_checks"], "loss", r["tracking_loss_events"])
json.dump(out, open(HERE / "evidence" / "reach_pipeline_bench.json", "w"), indent=1)
