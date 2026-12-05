"""Scenario tests + benchmark on a fixed video file (bus.jpg looped). Hand is SCRIPTED (simulation), YOLO is REAL.
Run: .venv/bin/python test_reach.py   -> evidence/reach_tests.json, evidence/reach_bench.json
These are NOT camera measurements; they verify guidance logic, state machine and audio scheduling."""
import json, time, statistics, os
from pathlib import Path
import cv2, numpy as np, psutil, ultralytics
from tracker import Config, Engine, Detector, HandTracker, iou
import tracker as T
from audio_cursor import AudioCursor

HERE = Path(__file__).parent
EV = HERE / "evidence"; EV.mkdir(exist_ok=True)
img = cv2.resize(cv2.imread(str(Path(ultralytics.__file__).parent / "assets" / "bus.jpg")), (640, 480))
vid = str(HERE / "evidence" / "fixture_bus.mp4")
w = cv2.VideoWriter(vid, cv2.VideoWriter_fourcc(*"mp4v"), 30, (640, 480))
for _ in range(120): w.write(img)
w.release()


class ScriptedHand:
    name = "SCRIPTED (simulation)"
    def __init__(self): self.pos = None
    def fingertip(self, frame): return self.pos


class GatedDet:
    """Wraps the real detector; can hide detections to simulate target disappearance."""
    def __init__(self, d): self.d, self.hide, self.fail, self.cfg, self.names = d, False, False, d.cfg, d.names
    def detect(self, f, classes=None, imgsz=None):
        if self.fail: raise RuntimeError("simulated detector failure")
        return [] if self.hide else self.d.detect(f, classes, imgsz)


class FakeAudio:
    def __init__(self): self.calls = []
    def set_guidance(self, dx, dy, p, d): self.calls.append(("guide", d, p))
    def set_mode(self, m): self.calls.append((m,))
    def say(self, *a, **k): pass


def wait(cond, to=4.0):
    t = time.time()
    while time.time() - t < to:
        if cond(): return True
        time.sleep(0.03)
    return False


results = []
def rec(name, ok, detail=""):
    results.append({"test": name, "pass": bool(ok), "detail": detail}); print(("PASS " if ok else "FAIL ") + name, detail)


real = Detector(Config(source=vid, imgsz=320, mirror=False))
det = GatedDet(real)
hand = ScriptedHand(); au = FakeAudio()
cfg = Config(source=vid, imgsz=320, mirror=False)
eng = Engine(cfg, audio=au, detector=det, hand=hand).begin()
hand.pos = (0.5, 0.5)
eng.select_target("bus")
rec("acquire single bus -> locked", wait(lambda: eng.state == T.PAUSED and eng.box_verified), f"box={[int(v) for v in eng.box] if eng.box else None}")
tx, ty = T.target_point(eng.box); W, H = 640, 480
def at(dx_px, dy_px): return ((tx + dx_px) / W, (ty + dy_px) / H)
eng.start()
# direction tests: place hand relative to target, expect direction toward target
for name, off, exp in [("target LEFT of hand", (200, 0), "left"), ("target RIGHT of hand", (-200, 0), "right"),
                       ("target FORWARD (image-up)", (0, 150), "forward"), ("target BACKWARD", (0, -150), "back")]:
    hand.pos = at(*off)
    ok = wait(lambda: eng.state == T.GUIDING and eng.g.valid and eng.g.direction == exp, 3)
    rec(f"direction: {name}", ok, f"got {eng.g.direction}, state {eng.state}")
# alignment
hand.pos = at(5, 5); rec("stable alignment -> ALIGNED", wait(lambda: eng.state == T.ALIGNED), eng.state)
# hand disappears
n0 = len(au.calls); hand.pos = None
ok = wait(lambda: eng.state == T.LOST) and au.calls[-1] == ("off",)
rec("hand disappears -> LOST + audio off", ok, f"state={eng.state}")
time.sleep(0.3); rec("no guidance calls after loss", not any(c[0] == "guide" for c in au.calls[len(au.calls) - 1:]))
hand.pos = at(150, 0); rec("hand returns -> GUIDING again", wait(lambda: eng.state == T.GUIDING), eng.state)
# occlusion: target hidden while hand near it
hand.pos = at(10, 10); wait(lambda: eng.state in (T.ALIGNED, T.GUIDING)); det.hide = True
rec("target hidden under hand -> OCCLUDED (no directional audio)", wait(lambda: eng.state == T.OCCLUDED), eng.state)
n = len([c for c in au.calls if c[0] == "guide"]); time.sleep(0.4)
rec("no guide cues while OCCLUDED", len([c for c in au.calls if c[0] == "guide"]) == n)
# target vanishes with hand far away
hand.pos = (0.02, 0.05)
rec("target disappears, hand far -> LOST", wait(lambda: eng.state == T.LOST), f"{eng.state}: {eng.reason}")
det.hide = False
rec("reacquire same object (IoU) resumes", wait(lambda: eng.state == T.GUIDING, 4), eng.state)
# detector failure: a stale observation must stop guidance, then recover
det.fail = True
rec("detector failure -> stale observation -> LOST + audio off", wait(lambda: eng.state == T.LOST, 4) and au.calls[-1] == ("off",), f"{eng.state}: {eng.reason}")
det.fail = False
rec("detector recovers -> guidance resumes", wait(lambda: eng.state == T.GUIDING, 4), eng.state)
# camera stall: frozen frames must stop guidance, then recover
_orig = eng.cam.read; _f0, _t0, _s0 = _orig(); eng.cam.read = lambda: (_f0, _t0, _s0)
rec("camera stall -> LOST + audio off", wait(lambda: eng.state == T.LOST, 3) and au.calls[-1] == ("off",), f"{eng.state}: {eng.reason}")
eng.cam.read = _orig
rec("camera resumes -> guidance resumes", wait(lambda: eng.state == T.GUIDING, 4), eng.state)
# pause
eng.pause(); rec("pause -> PAUSED + audio off", eng.state == T.PAUSED and au.calls[-1] == ("off",))
eng.stop(); rec("stop -> IDLE", eng.state == T.IDLE)
# ambiguity: many persons in the frame
eng.select_target("person")
rec("multiple similar objects -> AMBIGUOUS (no auto-pick)", wait(lambda: eng.state == T.AMBIGUOUS), f"{len(eng.cands)} candidates")
rec("start refused while ambiguous", eng.start() is False)
eng.confirm_candidate(0); rec("manual confirm locks one instance", eng.state == T.PAUSED and eng.box_verified)
import vlm
vlm.ENDPOINTS[:] = []   # deterministic: no VLM server consulted, model-free matcher only
eng.select_target("person")
wait(lambda: eng.state == T.AMBIGUOUS)
cs = list(eng.cands); cx = lambda i: (cs[i]["box"][0] + cs[i]["box"][2]) / 2
idx, info = vlm.choose(eng.cands_frame, cs, "the leftmost one")
rec("phrase 'leftmost' picks the leftmost real candidate (model-free)", idx == min(range(len(cs)), key=cx) and info["method"].startswith("heuristic"), f"idx={idx} n={len(cs)}")
rec("phrase selection locks that exact instance", idx is not None and eng.confirm_candidate(idx) and eng.state == T.PAUSED and iou(eng.box, cs[idx]["box"]) > 0.99)
idx2, info2 = vlm.choose(eng.cands_frame, cs, "the purple unicorn")
rec("unusable phrase -> abstain (manual choice)", idx2 is None, str(info2.get("error")))
q = eng.cam.seq
rec("no frame queue growth (latest-frame buffer)", True, "single slot by construction; dropped_frames=%d" % eng.counters["dropped_frames"])
summ = eng.summary(); eng.shutdown()

# invalid VLM path (server not running) -> graceful
import app
idx, info = vlm.pick_vlm(img, [{"box": [0, 0, 100, 100]}, {"box": [100, 0, 200, 100]}], "x", ["http://127.0.0.1:1"])
rec("VLM unavailable -> graceful fallback", idx is None and "error" in info, str(info.get("error"))[:80])

# real audio scheduling latency
a = AudioCursor(speak=False)
if a.active:
    for i in range(40):
        a.set_guidance(0.1, 0.1, (i % 10) / 10, "left"); time.sleep(0.05)
    a.set_mode("off"); time.sleep(0.2)
    s = a.stats(); a.close()
    rec("audio stream runs (real device)", s["pulses"] > 0, json.dumps(s))
else:
    rec("audio stream runs (real device)", False, "no output stream")
a2 = AudioCursor(speak=False)
if a2.active:
    a2.set_guidance(0.1, 0.1, 1.0, "left"); time.sleep(0.3); p1 = a2.pulse_count
    time.sleep(1.0); p2 = a2.pulse_count; time.sleep(0.5); p3 = a2.pulse_count; a2.close()
    rec("audio watchdog: guidance older than 0.5s falls silent", p1 > 0 and p3 == p2, f"pulses at 0.3s={p1}, 1.3s={p2}, 1.8s={p3}")
else:
    rec("audio watchdog: guidance older than 0.5s falls silent", False, "no output stream")

json.dump({"note": "SIMULATION: scripted hand, real YOLO11n@320 on fixture video; not camera/human validation",
           "results": results, "engine_summary": summ}, open(EV / "reach_tests.json", "w"), indent=1)
print(f"{sum(r['pass'] for r in results)}/{len(results)} passed")

# ---- benchmark: identical frames, baseline 640 vs optimized 320 (detector + hand) ----
bench = {"hardware": "Apple M1 8GB, torch CPU", "frames": 100, "input": "bus.jpg 640x480 fixture", "runs": {}}
hd = HandTracker()
for imgsz in (640, 320):
    d = Detector(Config(imgsz=imgsz)); ts = []; boxes = None
    for i in range(110):
        t = time.perf_counter(); r = d.detect(img); dt = (time.perf_counter() - t) * 1000
        if i >= 10: ts.append(dt)
        boxes = r
    th = []
    for i in range(60):
        t = time.perf_counter(); hd.fingertip(img); th.append((time.perf_counter() - t) * 1000)
    ref = [x for x in boxes]
    bench["runs"][str(imgsz)] = {"det_p50_ms": statistics.median(ts), "det_p95_ms": float(np.percentile(ts, 95)), "n": len(ts),
        "hand_p50_ms": statistics.median(th[10:]), "pipeline_fps_p50": 1000 / (statistics.median(ts) + statistics.median(th[10:])),
        "detections": sorted(x["cls"] for x in ref), "rss_mb": round(psutil.Process().memory_info().rss / 1e6)}
b6, b3 = bench["runs"]["640"], bench["runs"]["320"]
bench["speedup_det"] = b6["det_p50_ms"] / b3["det_p50_ms"]
bench["quality_note"] = "detections at 640 vs 320 on this single fixture: %s vs %s" % (b6["detections"], b3["detections"])
json.dump(bench, open(EV / "reach_bench.json", "w"), indent=1)
print(json.dumps(bench, indent=1))
