"""Raw model speed (forward pass only, no pre/post-processing) of an exported Focoos ONNX file,
on onnxruntime CPU and on OpenVINO CPU / GPU / NPU.

Usage (from prep/): .venv/Scripts/python.exe bench_raw.py models/focoos_rtmo-s-coco_onnx/model.onnx 640
"""
import json
import statistics
import sys
import time

import numpy as np

path, size = sys.argv[1], int(sys.argv[2])
x = (np.random.rand(1, 3, size, size) * 255).astype(np.float32)


def run(fn, warm=5, n=30):
    for _ in range(warm):
        fn()
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        ts.append(time.perf_counter() - t)
    med = statistics.median(ts)
    return {"ms": round(med * 1000, 1), "fps": round(1 / med, 1)}


out = {"model": path.split("/")[-2], "input": size}

import onnxruntime as ort
s = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
name = s.get_inputs()[0].name
out["onnxruntime_cpu"] = run(lambda: s.run(None, {name: x}))

import openvino as ov
core = ov.Core()
for dev in ["CPU", "GPU", "NPU"]:
    try:
        m = core.read_model(path)
        m.reshape({m.inputs[0].any_name: [1, 3, size, size]})  # static shape (the NPU needs it)
        c = core.compile_model(m, dev)
        req = c.create_infer_request()
        out[f"openvino_{dev.lower()}"] = run(lambda: req.infer({0: x}))
    except Exception as e:
        out[f"openvino_{dev.lower()}"] = f"failed: {str(e).splitlines()[0][:120]}"

print(json.dumps(out))
