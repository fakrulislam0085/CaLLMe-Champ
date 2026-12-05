# Evidence notes (read before quoting numbers)
- `id_switches` and `guidance_while_invalid` in `live_*.json` / `reach_pipeline_bench*.json` produced before the `ambiguity_events` change were
  constants (the code never incremented them). They are NOT measurements; do not cite "0 identity switches" or "0 invalid guidance" from them.
  Current counters: `ambiguity_events`, `stale_frame_events`, `stale_box_events`, `loss_events`, `dropped_frames`.
- `live_125036.json`, `live_125309.json`: single teammate sessions on a real camera before the flicker/dropout/alignment/concurrency fixes.
- `reach_tests.json`, `reach_*bench*.json`: real YOLO11n + MediaPipe inference on a fixture video with a SCRIPTED fingertip (simulation).
- `vlm_logic_tests.json`: mock OpenAI-compatible server + synthetic crops (logic only).
- `offline_guard_test_reach.py.json` was produced in MASKED mode (HF_HUB_OFFLINE, GRADIO_ANALYTICS_ENABLED=False, ULTRALYTICS_OFFLINE set before the run),
  so it does not show whether the libraries' default behaviour makes outside calls. Use `offline_guard.py --as-is` for that; newer files carry a `mode` field.
  Neither mode is a Wi-Fi-off run, and native code that opens its own sockets is not seen.
