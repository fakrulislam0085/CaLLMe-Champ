# REACH — the audio cursor for the physical world

Local, hands-free tabletop guidance: pick an object, the camera locks that instance, tracks the index fingertip, and
audio (pulse rate = proximity, pan = left/right, pitch = forward/back, chime = projected alignment, falling beeps = lost)
guides the hand. Projected alignment only — no 3D distance, no contact verification.

## Run
```bash
cd builds/uluhan
.venv/bin/python app.py --source 0 --imgsz 320        # live camera (needs macOS camera permission for the launching app)
.venv/bin/python app.py --source evidence/fixture_bus.mp4   # file fixture (no hand => LOST)
.venv/bin/python test_reach.py        # 21 scenario tests + 640/320 detector bench -> evidence/
.venv/bin/python bench_pipeline.py 20 # full-engine baseline vs optimized -> evidence/reach_pipeline_bench.json
```
Deps (venv): ultralytics, torch, opencv, mediapipe 1.3 (tasks API), gradio, sounddevice, psutil, requests.
Models: `models/yolo11n.pt`, `models/hand_landmarker.task` (gitignored; downloaded once, then fully offline).
Keys (not while typing): Space start/resume, Esc pause, R repeat status.

## Files
- `tracker.py` camera (latest-frame buffer), YOLO11n, MediaPipe fingertip, IoU identity lock, occlusion memory, state machine.
- `audio_cursor.py` sounddevice callback tones; no queue; `off` silences within one block; macOS `say` for status (one utterance, replaced not queued).
- `app.py` Gradio UI (127.0.0.1 only) + one-shot VLM candidate disambiguation (LM Studio, optional).

## Status honesty
See the handoff report in the session; evidence JSON in `evidence/`. Camera/VLM/human-user results are NOT included unless listed there.
