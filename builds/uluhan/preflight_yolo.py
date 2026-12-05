"""Generic preflight: one real YOLO inference per device, with timing. Not a product."""
import json, platform, statistics, sys, time
from pathlib import Path
import torch, ultralytics
from ultralytics import YOLO

root = Path(__file__).parent
weights = sys.argv[1] if len(sys.argv) > 1 else "yolo11n.pt"
img = Path(ultralytics.__file__).parent / "assets" / "bus.jpg"
devices = ["cpu"] + (["mps"] if torch.backends.mps.is_available() else [])
out = {"python": platform.python_version(), "torch": torch.__version__, "ultralytics": ultralytics.__version__,
       "machine": platform.machine(), "weights": weights, "runs": []}
model = YOLO(str(root / "models" / weights)) if (root / "models" / weights).exists() else YOLO(weights)
for dev in devices:
    r = model.predict(str(img), imgsz=640, device=dev, verbose=False)[0]  # warmup/first
    for _ in range(4): model.predict(str(img), imgsz=640, device=dev, verbose=False)
    ts = []
    for _ in range(30):
        t = time.perf_counter(); r = model.predict(str(img), imgsz=640, device=dev, verbose=False)[0]
        ts.append((time.perf_counter() - t) * 1000)
    cls = [r.names[int(c)] for c in r.boxes.cls]
    out["runs"].append({"device": dev, "median_ms": round(statistics.median(ts), 1), "min_ms": round(min(ts), 1),
                        "max_ms": round(max(ts), 1), "n": len(ts), "detections": sorted(cls),
                        "boxes_shape": list(r.boxes.xyxy.shape), "orig_shape": list(r.orig_shape)})
print(json.dumps(out, indent=1))
