# REACH — the audio cursor for the physical world

Local, hands-free tabletop guidance: pick an object, the camera locks that instance, tracks the index fingertip, and
audio (pulse rate = proximity, pan = left/right, pitch = forward/back, chime = projected alignment, falling beeps = lost)
guides the hand. Projected alignment only — no 3D distance, no contact verification.

## Run
```bash
cd builds/uluhan
.venv/bin/python app.py --source 0 --imgsz 320              # live camera (needs camera permission for the launching app)
.venv/bin/python app.py --source evidence/fixture_bus.mp4   # file fixture (no hand => LOST)
.venv/bin/python test_reach.py       # 29 scenario tests (real YOLO, scripted fingertip) + 640/320 detector bench -> evidence/
.venv/bin/python test_vlm.py         # 23 connector/phrase tests (MOCK server + synthetic crops) -> evidence/vlm_logic_tests.json
.venv/bin/python bench_pipeline.py 20  # full-engine baseline vs optimized -> evidence/reach_pipeline_bench.json
.venv/bin/python offline_guard.py test_reach.py   # same, with all non-loopback network blocked + logged
```
Deps: `requirements.txt` (venv freeze). Models: `models/yolo11n.pt`, `models/hand_landmarker.task` (gitignored; download once, then offline).
Keys (not while typing): Space start/resume, Esc pause, R repeat status. UI binds 127.0.0.1 only.

## Files
- `tracker.py` camera (latest-frame buffer), YOLO11n + MediaPipe fingertip run concurrently, IoU identity lock, occlusion memory, state machine.
- `audio_cursor.py` sounddevice callback tones; no queue; `off` silences within one block; macOS `say` for status.
- `vlm.py` one-shot semantic selection among duplicate objects (acquisition path only, never in the real-time loop).
- `app.py` Gradio UI with colour-coded state banner.

## Semantic target selection (`vlm.py`)
Type a description ("the blue one", "the leftmost", "the second one", "candidate number 2") and press
**Choose by description**. Order of attempts, always labelled in the UI:
1. **Local VLM** — OpenAI-compatible endpoints `REACH_VLM_URLS` (default LM Studio `:1234`, Ollama `:11434`).
   Only a model whose id looks image-capable is used (a text-only model is never treated as a VLM). One request with a numbered
   contact sheet; strict JSON validation (id inside the submitted set, `ambiguous` must be `false`); timeout `REACH_VLM_TIMEOUT` (20 s).
2. **Model-free phrase matcher** — colour (HSV of the crop centre), ordinal, left/right/near/far/size words. Abstains on ties,
   unknown words, or no match. This is deterministic code, **not** a VLM.
3. Otherwise manual candidate number.

**Honest status:** the VLM path has only been exercised against a mock server (logic tests). No real vision model was loaded,
so there is no VLM latency, token or accuracy measurement and no VLM-bonus claim. The phrase matcher is tested on synthetic
colour crops and on real YOLO candidates from a fixture; not on real mugs.

## Evidence index (`evidence/`)
| file | what it is |
|---|---|
| `reach_tests.json` | scenario tests: real YOLO11n, **scripted** fingertip, fixture video (simulation) |
| `reach_bench.json`, `reach_pipeline_bench*.json` | detector / full-engine benchmark on the fixture; `_sequential` = before concurrency |
| `vlm_logic_tests.json` | connector tests against a MOCK server (logic only) |
| `offline_guard_*.json` | software-level offline check (Python sockets blocked); not a Wi-Fi-off run |
| `live_125036.json`, `live_125309.json` | single teammate live sessions (real camera/hand/audio), before later fixes; not a user study |

## Known limitations
- Identity is class + overlap/position continuity only (no appearance model): two identical objects swapped in place cannot be told apart.
- Target point is the box centre, not a grasp point; no 3D depth; projected alignment only.
- Guidance never uses a verified box older than 0.5 s, and audio falls silent if guidance is not refreshed for 0.5 s (dead-man's switch).
- Counters `id_switches` / `guidance_while_invalid` in older evidence JSON were constants (never incremented): ignore them. See `evidence/NOTES.md`.
