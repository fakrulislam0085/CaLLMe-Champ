# Speed test · Arif's laptop · 3 Dec 2026

**Laptop:** Samsung 960QHA · Intel Core Ultra 7 256V (8 cores) · Intel Arc 140V GPU (built in) · Intel NPU · 16 GB RAM shared by CPU and GPU. Plugged in, Samsung power mode. No NVIDIA GPU, so no CUDA.
**Software:** Python 3.12 venv in `prep/.venv` · focoos 0.25.0 `[onnx-cpu]` · ultralytics 8.4.226 · openvino 2026.5 · torch 2.7.1 (CPU build).
**How we measured:**
- one 810×1080 street photo (`bus.jpg`, shipped with ultralytics), resized to 640
- 5 warm-up runs, then the median of 50 timed runs
- FPS = 1 / median time
- **Not a webcam test:** reading frames from a camera and drawing on screen will lower these numbers. Most webcams give at most 30 FPS anyway.

## Full pipeline (what an app gets: pre-processing + model + post-processing)
Script: `bench.py`

| Model | Task | Runs on | ms / image | FPS | RAM of the process | Model size |
|---|---|---|---|---|---|---|
| YOLO11n | detection | CPU (PyTorch) | 66 | **15** | 397 MB | 5.6 MB |
| YOLO11n | detection | CPU (OpenVINO) | 68 | 15 | 619 MB | 10.9 MB |
| YOLO11n | detection | **GPU** (OpenVINO) | 9.9 | **101** | 759 MB | 10.9 MB |
| YOLO11n | detection | **NPU** (OpenVINO) | 11.5 | **87** | 579 MB | 10.9 MB |
| YOLO11n-pose | pose (17 points) | CPU (PyTorch) | 64 | 16 | 398 MB | 6.3 MB |
| YOLO11n-pose | pose | CPU (OpenVINO) | 62 | 16 | 650 MB | 12.0 MB |
| YOLO11n-pose | pose | **GPU** (OpenVINO) | 9.1 | **110** | 759 MB | 12.0 MB |
| YOLO11n-pose | pose | **NPU** (OpenVINO) | 11.7 | **85** | 577 MB | 12.0 MB |
| Focoos fai-detr-m-coco | detection | CPU (Focoos ONNX) | 305 | **3.3** | 744 MB | 64.5 MB |
| Focoos rtmo-s-coco | pose (17 points) | CPU (Focoos ONNX) | 843 | **1.2** | 1302 MB | 40.0 MB |

## Model only (forward pass, no pre/post-processing), Focoos models
Script: `bench_raw.py`. These show what the model itself can do on each chip. They are **not** app numbers.

| Model | onnxruntime CPU | OpenVINO CPU | OpenVINO **GPU** | OpenVINO **NPU** |
|---|---|---|---|---|
| fai-detr-m-coco | 3.8 FPS | 4.8 FPS | **125 FPS** | 56 FPS |
| rtmo-s-coco | 2.9 FPS | 3.4 FPS | **19 FPS** | failed to run |

## What it means
1. **The Intel GPU is the fastest chip:** YOLO detection and pose run at about 100 FPS there, against 15 on the CPU.
2. **Focoos on the CPU is slow,** as the focoos library runs it: 3.3 FPS for detection and 1.2 FPS for pose. The library only offers CPU or NVIDIA runtimes, and this laptop has no NVIDIA.
3. **The Focoos detection model is fast on the Intel GPU** when we load its exported file in OpenVINO: 125 FPS for the model alone. To use it in an app we would have to write our own pre- and post-processing around it.
4. **Focoos pose (rtmo-s) is the weakest:**
   - It reaches 19 FPS model-only even on the GPU, and the NPU fails.
   - On the CPU, the Focoos library's own processing adds about 0.5 s per image on top of the model (843 ms full vs 345 ms model-only).
   - YOLO11n-pose runs at 110 FPS on the GPU.
5. These are the numbers for one laptop. Ayşe's and Uluhan's laptops will differ: run the same scripts there.

## Run it again
```
cd "D:\Token Mafia\2026-12-05 CaLLMe Champ\prep"
.venv\Scripts\python.exe bench.py yolo-pt yolo11n
.venv\Scripts\python.exe bench.py yolo-ov yolo11n gpu        # cpu | gpu | npu, or yolo11n-pose
.venv\Scripts\python.exe bench.py focoos-onnx fai-detr-m-coco
.venv\Scripts\python.exe bench_raw.py models/focoos_rtmo-s-coco_onnx/model.onnx 640
```
Model weights are in `prep/models/` (git-ignored, already downloaded, so they work offline).

## Correction and Focoos on Intel chips, 4 Dec 2026 (full pipeline, script `builds/arif/focoos_fast.py`)
**The "model only" GPU numbers above (125 / 19 FPS) used the GPU's default half precision, and with it Focoos fai-detr-m gives wrong answers on the test photo:** it missed the bus and reported a traffic light that isn't there. On the GPU we force full precision (f32). The NPU gives the same answers as the CPU without any change.

| Model | CPU (focoos library) | NPU | GPU (f32) | Same answers as the CPU? |
|---|---|---|---|---|
| fai-detr-m-coco (80 classes) | ~1–6.5 FPS (varied between runs) | **27 FPS** | 23 FPS | ✅ NPU and GPU f32 · ❌ GPU default (34 FPS) |
| fai-detr-l-obj365 (365 classes) | 0.5 FPS | 1.4 FPS | **13 FPS** | ✅ both |

Plan for the build: YOLO11n-pose on the NPU (85 FPS), Focoos obj365 on the GPU (13 FPS, checked about once a second), so the two models use different chips.

## Language model for the summary, 5 Dec 2026 (script `prep/compare_llm.py`)
Same laptop, LM Studio, Q4_K_M files, context 8192, one model loaded at a time. Each model ran through the app's real summary code (`builds/arif/coach.py`): 7 kinds of problem × 3 runs = 21 answers. The code writes every number and the tip; the model writes one line of encouragement, which the code rejects if it contains any number. Every answer is saved in `prep/llm_<model>.json`.

| | Qwen 2.5 3B Instruct | Qwen3 4B Instruct 2507 |
|---|---|---|
| File size | 1.93 GB | 2.50 GB |
| Passed the no-numbers check on the first try | **21 / 21** | **21 / 21** |
| Time per answer (median · slowest) | **0.46 s** · 0.67 s | 0.56 s · 0.87 s |
| Writing speed | **34 tokens/s** | 28.5 tokens/s |
| Variety | different wording in most answers | all 21 start "You've got this—", most add emojis |

**Pick: Qwen 2.5 3B.** It's smaller and about 20% faster, and its lines vary more. Both are reliable, because the code does the counting and checks the model's words. (Load time is not a fair comparison: Qwen3 took 24 s on its first, cold load and Qwen 2.5 took 4 s with its file already in memory.)
This is a narrow test, one short sentence: it says nothing about which model is better at longer or harder answers.

**Speed fix found during this test:** the app called LM Studio at `localhost`. On this Windows laptop "localhost" tries IPv6 first, and LM Studio listens only on IPv4 (127.0.0.1), so every call lost about 2 s (2,140 ms vs 11 ms for the same request). The app now uses `127.0.0.1`: a summary went from about 2.7 s (4 Dec) to about 0.5 s.

## Chat model on the Intel chips with OpenVINO GenAI (no LM Studio), 5 Dec 2026 (script `prep/bench_ov_llm.py`)
Model: `OpenVINO/Qwen3-4B-int4-ov` (Intel's ready-made file, 2.1 GB, with `/no_think`). Intel publishes no ready-made OpenVINO file of Qwen 2.5 3B or Qwen3 4B Instruct 2507, so this is the closest. 7 encouragement lines (same prompt and number check as the app) + one 150-word answer. Raw output: `prep/ov_npu.txt`, `ov_gpu.txt`, `ov_cpu.txt`.

| | NPU | GPU | CPU | LM Studio, Qwen3 4B Instruct 2507 (for comparison) |
|---|---|---|---|---|
| Good answers | **0 / 7** (empty, "<think>", rows of `**`) | 7 / 7 | 7 / 7 | 21 / 21 |
| Time per line (median) | 1.5 s | 1.4 s | 6.0 s | **0.56 s** |
| Writing speed | 13 tokens/s | 23 tokens/s | 7 tokens/s | **28.5 tokens/s** |
| First word after | 1.3 s | **0.13 s** | 1.3 s | not measured |
| Load (after the first, cached) | 16 s | 71 s | 43 s | 24 s (cold) |

**What it means:**
1. **The NPU runs the model but its answers are broken** with this file. The same file answers well on the CPU and GPU, so the problem is the NPU, most likely how the file is compressed: the NPU wants a different kind of 4-bit compression. Fix (not tried): convert the original Qwen ourselves with symmetric, channel-wise int4 (`optimum-cli export openvino --weight-format int4 --sym --group-size -1`), an ~8 GB download plus about 30 minutes.
2. **LM Studio is faster than OpenVINO on the GPU** for this job on this laptop, so the build keeps LM Studio.
3. Lesson for the app: the number check alone let junk through (4 of the broken NPU answers "passed" because they had no digits). LM Studio never produced junk in 42 answers, but a stricter check would also reject empty, `<think>` and non-English text. **Done, 5 Dec:** `coach.what_is_wrong` also rejects empty, tags and markup, other alphabets, under 4 or over 40 words, and repetition. Tested with `prep/test_coach_check.py` on today's real output: 58/58 good lines accepted, 12/12 broken or number lines rejected. With the app's summary code and Qwen 2.5 in LM Studio: 21/21 still pass on the first try.

## Vision-language model: Qwen3-VL-4B in LM Studio, 5 Dec 2026 11:55 (script `prep/vlm_smoke.py`)
File: `lmstudio-community/Qwen3-VL-4B-Instruct-GGUF`, Q4_K_M (2.50 GB) + vision part mmproj F16 (0.84 GB); LM Studio shows 3.33 GB loaded, context 8192. Downloaded straight from Hugging Face (LM Studio's catalogue was rate-limited at the venue).
Test: `bus.jpg` (810×1080), prompt "Describe this photo in one sentence, then list the objects you see.", temperature 0, max 120 output tokens. 3 runs.

| Run | Seconds | Prompt tokens (photo + text) | Output tokens |
|---|---|---|---|
| 1 (cold) | 10.79 | 874 | 120 |
| 2 | 4.42 | 874 | 120 |
| 3 | 4.39 | 874 | 120 |

- **About 4.4 s per photo once warm**, for ~874 input tokens and 120 output tokens. One photo costs ~1,000 tokens.
- The answer was cut at 120 tokens: shorter answers (or JSON) will be faster.
- Quality: read the text on the bus ("EMT MADRID", "cero emisiones") correctly, but said "two men": check the people count against YOLO on the same photo before trusting VLM counts. **Counts should come from the detector or the code, not the VLM.**
- Not measured yet: RAM of the LM Studio process, which chip it ran on (GPU or CPU), speed with a smaller image.
