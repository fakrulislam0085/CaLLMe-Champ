# Speed test: how fast are small vision models on your laptop?

Run this once on your own laptop so we know which models each of us can run live.
Model weights download into `prep/models/` (git-ignored, never commit them).

## 1 · Install (Python 3.10–3.12)
From this `prep/` folder:

```
python -m venv .venv
# Windows:          .venv\Scripts\activate
# macOS / Linux:    source .venv/bin/activate
pip install -r requirements.txt
```

No NVIDIA GPU is needed. On a Mac, skip the OpenVINO lines if they fail to install; the PyTorch and Focoos tests still work.

## 2 · Run the 3 main tests
```
python bench.py yolo-pt      yolo11n            # YOLO detection, CPU
python bench.py yolo-pt      yolo11n-pose       # YOLO pose (17 body points), CPU
python bench.py focoos-onnx  fai-detr-m-coco    # Focoos detection, CPU
```

Intel laptops only (OpenVINO), try each chip you have:
```
python bench.py yolo-ov yolo11n-pose cpu
python bench.py yolo-ov yolo11n-pose gpu
python bench.py yolo-ov yolo11n-pose npu
```

Each run uses one photo, 5 warm-up runs, then 50 timed runs, and prints one JSON line:
median ms per image, FPS, RAM of the process and model size.

## 3 · Send your results
Paste the JSON lines in the team chat with your laptop model, CPU, GPU and RAM.
Compare with Arif's numbers in `RESULTS.md`.

## Other files
- `bench_raw.py`: model-only speed of an exported Focoos ONNX file on onnxruntime / OpenVINO.
- `bench_ov_llm.py`, `compare_llm.py`, `test_coach_check.py`: chat-model tests. They import `coach.py` from Arif's build, which is not in the repo yet, so they won't run on their own.
- `RESULTS.md`, `*.json`, `ov_*.txt`: Arif's measured results (3–5 Dec 2026).
