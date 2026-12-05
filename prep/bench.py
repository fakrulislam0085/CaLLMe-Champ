"""Speed test for small vision models on this laptop (CaLLMe Champ prep).

Usage (from prep/):
  .venv/Scripts/python.exe bench.py yolo-pt     yolo11n
  .venv/Scripts/python.exe bench.py yolo-ov     yolo11n  cpu|gpu|npu   (or yolo11n-pose)
  .venv/Scripts/python.exe bench.py focoos-onnx fai-detr-m-coco

Runs the model on one photo: 5 warm-up runs, then 50 timed runs.
Prints one JSON line: median time per image, FPS (= 1 / median), process RAM, model file size.
The time includes the library's own pre- and post-processing, not loading the photo from disk.
"""
import contextlib
import io
import json
import os
import statistics
import sys
import time
from pathlib import Path

import cv2
import psutil

WARMUP, RUNS = 5, 50
HERE = Path(__file__).parent
MODELS = HERE / "models"
MODELS.mkdir(exist_ok=True)


def photo():
    from ultralytics.utils import ASSETS
    return cv2.imread(str(ASSETS / "bus.jpg"))  # 810x1080 street photo shipped with ultralytics


def time_it(fn):
    for _ in range(WARMUP):
        fn()
    times = []
    for _ in range(RUNS):
        t = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t)
    return times


def dir_size_mb(p: Path):
    p = Path(p)
    files = [p] if p.is_file() else [f for f in p.rglob("*") if f.is_file()]
    return round(sum(f.stat().st_size for f in files) / 1e6, 1)


def main():
    mode, name = sys.argv[1], sys.argv[2]
    device = sys.argv[3] if len(sys.argv) > 3 else "cpu"
    img = photo()
    os.chdir(MODELS)  # weights download here

    if mode == "yolo-pt":
        from ultralytics import YOLO
        m = YOLO(f"{name}.pt")
        fn = lambda: m.predict(img, imgsz=640, device="cpu", verbose=False)
        size, label = dir_size_mb(MODELS / f"{name}.pt"), f"{name} · PyTorch · CPU"
    elif mode == "yolo-ov":
        from ultralytics import YOLO
        ov_dir = MODELS / f"{name}_openvino_model"
        if not ov_dir.exists():
            YOLO(f"{name}.pt").export(format="openvino", imgsz=640, dynamic=False, half=False)
        m = YOLO(str(ov_dir), task="pose" if "pose" in name else "detect")
        fn = lambda: m.predict(img, imgsz=640, device=f"intel:{device}", verbose=False)
        size, label = dir_size_mb(ov_dir), f"{name} · OpenVINO · {device.upper()}"
    elif mode == "focoos-onnx":
        from focoos import ModelManager
        from focoos.ports import RuntimeType
        out = MODELS / f"focoos_{name}_onnx"
        with contextlib.redirect_stdout(io.StringIO()):
            m = ModelManager.get(name).export(runtime_type=RuntimeType.ONNX_CPU, out_dir=str(out))
        def fn():
            with contextlib.redirect_stdout(io.StringIO()):
                m.infer(img, threshold=0.5)
        size, label = dir_size_mb(out / "model.onnx"), f"{name} · Focoos ONNX · CPU"
    else:
        raise SystemExit(f"unknown mode {mode}")

    times = time_it(fn)
    med = statistics.median(times)
    print(json.dumps({
        "model": label,
        "ms_per_image": round(med * 1000, 1),
        "fps": round(1 / med, 1),
        "fps_p90_slowest": round(1 / sorted(times)[int(0.9 * len(times))], 1),
        "ram_mb": round(psutil.Process().memory_info().rss / 1e6),
        "model_mb": size,
    }))


if __name__ == "__main__":
    main()
