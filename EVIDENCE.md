# SafePlate evidence (what is measured, what is not)

Every number below traces to a file in `evidence/` or to a command you can re-run. Nothing here is a clinical result.
Written 5 Dec 2026 by Uluhan on a MacBook (Apple M1, 8 GB, Python 3.13, Gradio 6.33). **That Mac has no Ollama / LM Studio and no
`yolo11n-pose.pt`, so the real VLM and the real pose model were NOT run by me.** Their numbers come from teammates' laptops and are labelled.

## Claims

| Claim | Evidence | Conditions | Limitations |
|---|---|---|---|
| The plate check never crashes and never guesses on a model problem (server down, timeout, HTTP error, broken / empty / cut-off / oversized JSON, wrong types, missing photo) | `python plate.py --selftest` → 71 checks pass; `python bite_test.py --selftest` → 49 tests pass (incl. state cards, escaping of model text) | Mocked servers and fake responses, on my Mac | Not run against a real VLM by me. A real model can still be wrong about what it sees |
| No food is ever shown as "OK / safe": best case is "Observation available - review required"; liquid, firm, unknown, unsure, or invented textures need review | `safeplate/tests/test_render.py`, `plate.py --selftest` | Rule logic | Texture comes from a photo; the VLM can call a hard food "soft" and it would only get "No care-plan flag found". That error is **not measured** |
| The care-plan sentence is built by code; no language model is called by default (1 model call per plate instead of up to 2) | `test_sentence_is_deterministic_and_makes_no_model_call`; `plate.explain` code (LLM only with `SAFEPLATE_LLM_SENTENCE=1`) | By construction | Token count of the removed Qwen call was not measured |
| No language model runs in the camera loop | Code: `bite_test.process` calls only `Perception.observe` and `Meal.update` | By construction | A reading of the code, not a runtime measurement |
| Live logic fixes: noisy single frame, tracking loss, camera gap, several people, cup left at the face, resume/recovery no longer produce false counts | `evidence/gesture_sim.json` / `.csv`; re-run `python -m safeplate.eval.gesture_sim` | **Scripted simulation** of the decision logic, 16 scenarios, old `Meal` (commit 79c95ef) vs new. Old 10/16 correct, new 15/16. Gesture-level precision 0.68 → 1.00, recall 1.00 → 0.92 | Scenarios written by the people who wrote the fix. Says nothing about detector accuracy on real meals. The one new miss is deliberate: a real bite caught in a single frame is now discarded (see "Trade-off") |
| Plate photo of 896 px reads all foods; 448 px is faster but misses foods, so 896 px is kept | `evidence/measure_plate_lmstudio_896px_133257.json`, `..._448px_133319.json` (Arif) | Arif's Intel Core Ultra 7, 16 GB, iGPU, LM Studio `qwen3-vl-4b-instruct`, 3 photos × 3 runs, **contended** (another app running) | Small sample; 896 px: 3.43 s median / 4.64 s p90; 448 px: 2.22 s / 3.06 s; tokens in 783 vs 335 |
| Gemma 3 4B plate read takes ~53–64 s on a CPU-only Snapdragon X laptop | `README.md` (Ayşe, self-reported) | Ayşe's Zenbook A14, plugged in | Not reproduced by us; different model and laptop from the row above, so **not a like-for-like speed comparison** |
| Live loop ~14–16 FPS (pose every frame, detector 1 frame in 3, 320 px); battery drops YOLO from 14.2 to 4.6 FPS | `README.md` (Ayşe, self-reported) | Still test image, not a recorded meal | No per-frame p50/p95 on a real meal; effect of 4.6 FPS on counts not measured on real video (only simulated at 4 FPS) |
| Our code makes no outside connection in the logged runs | `evidence/offline_check_*.json` (Arif: 0 attempts; app 6 local connections) and `offline_check_app_uluhan_m1_launch_only.json` (mine: UI served, 0 attempts, **no model inference**) | `offline_guard.py` watches Python-level sockets only | Not a Wi-Fi-off run; native code and the browser are not watched. Say "no outside connection attempts in our logged runs", not "verified offline" |
| Missing model files / servers give a status card, not a crash; weights are never downloaded | Clicked "Start meal" with no `yolo11n-pose.pt` → "Tracking unavailable: Missing model file…" (manual, Gradio 6.33 on my Mac) | One manual check | — |

## Not measured (do not claim)
- Bite / sip counting accuracy on real eating video (no annotated recordings exist). Only simulated logic.
- Pose model behaviour on my Mac (weights not present); latency, FPS and peak RAM of the **integrated** app.
- Peak RAM of the app; GPU memory.
- A Wi-Fi-off run of the full app with a real VLM.
- Anything about people with swallowing difficulties: no user testing, no clinician review. The food list and timings are example values.
- Whether the VLM's texture word is right.

## Trade-off we chose (live counting)
A gesture needs **2 near-mouth frames**. This removes one-frame noise (6 false counts in the simulation) but a real bite seen in only one frame
(e.g. very fast, at ~4 FPS) is discarded, so counts can be **too low**. Discarded events are listed in the meal summary instead of vanishing.

## Why local matters (argument, not measurement)
Meal video of a vulnerable person is sensitive; a pacing reminder is only useful before the next bite; a 20–40 min meal three times a day is a lot to
stream; and the core features must not stop when Wi-Fi does. The expensive semantic step (VLM) runs once per plate; the continuous part is a small pose model plus plain rules.

## Against realistic alternatives (what we can and cannot say)
| Alternative | What SafePlate may add | Not shown |
|---|---|---|
| Printed rules sheet | Reminders during the meal, in the person's own language, spoken | That people follow reminders better |
| A kitchen timer | Starts from the person's own movement, not a fixed interval | That it is more accurate or preferred |
| A carer at the table | Support when no carer is there | It does not replace a carer or clinician |

## Rubric coverage (my conservative estimate, not the organisers' score)
| Criterion | Max | Evidence available | Remaining gaps | Estimate |
|---|---:|---|---|---:|
| Efficiency | 30 | VLM seconds + tokens at 2 resolutions with the quality trade-off (Arif); one LM call removed; 320 px / 1-in-3 detector (Ayşe); battery effect | No integrated-app p50/p95, RAM, or baseline-vs-optimised on one device; Gemma vs Qwen3-VL not like-for-like | 18–22 |
| Technical quality | 20 | Failure handling, 120 checks, deterministic rules, paired simulation | Detector accuracy on real meals; pose path not run by me; UI only partly exercised | 12–15 |
| Presentation | 20 | Clear problem/outcome; honest limits | Live demo not yet rehearsed end to end on the demo laptop | 12–16 |
| Novelty and impact | 20 | Real need; during-meal support vs printed sheet | No user test; no measured comparison with alternatives | 11–15 |
| **Base total** | **90** | | | **≈ 53–68** |
| Genuine VLM bonus | ? | A real VLM (Gemma 3 4B or Qwen3-VL 4B) reads the plate, once per meal | Bonus amount unconfirmed | — |
