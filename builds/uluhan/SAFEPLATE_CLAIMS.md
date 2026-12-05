# SafePlate claims audit (read-only review of `builds/ayse` at 05aa255; nothing in that folder was changed)

Purpose: every number or claim we may say on stage, with what backs it. Written 5 Dec ~13:35 for the pitch and the fix list.
Status: **CODE** = enforced by code (read it) · **SELF-REPORTED** = Ayşe's README number, not reproduced by us ·
**NOT MEASURED** = no evidence yet · **UNVERIFIED** = plausible, never checked.

| # | Claim (where) | Status | What backs it / what is missing | Safe wording until proven |
|---|---|---|---|---|
| 1 | "Runs fully offline" (README:3, 34) | UNVERIFIED | Models are local (Ollama / LM Studio on 127.0.0.1), but `weights()` downloads the YOLO files if no local copy exists (bite_test.py:117-120) and the run commands are Windows paths from Ayşe's Desktop (README:67-71). Default Gradio network behaviour never logged. | "The models run on this laptop." After `offline_guard.py --as-is` shows 0 attempts: "no outside connection attempts in a logged run". |
| 2 | "Video never leaves the laptop; nothing is recorded" (README:35; bite_test.py:266) | PARTLY CODE | The code saves and uploads no live frames (frames are numpy). But the plate photo uses `type="filepath"` (bite_test.py:272), so Gradio writes it to a temp file: "nothing is recorded" is not accurate for the plate check. | "SafePlate's code does not upload video." Drop "nothing is recorded" or say "the plate photo is a temporary file". |
| 3 | YOLO11n 70 ms / 14.2 FPS / 489 MB; pose 71 ms / 14.0 FPS / 475 MB (README:44-45) | SELF-REPORTED | Ayşe's Zenbook A14 (Snapdragon X, plugged in). Benchmark processes, not the app's memory. | "Measured by Ayşe on that laptop." Never compare with other laptops' numbers. |
| 4 | Live loop "~14–16 FPS on a test image" (README:46) | SELF-REPORTED, weak | One still image; no recorded meal; no p50/p95; no app memory. | "~14–16 FPS on a still test image", not "live meal FPS". |
| 5 | Gemma 3 4B ~53–64 s per plate; Qwen 2.5 3B 2.5–8.7 s (README:47-48) | SELF-REPORTED | Run counts unknown; Qwen's first call includes model load. No token counts. | Give the range and "provisional". |
| 6 | Battery: 14.2 → 4.6 FPS (README:49) | SELF-REPORTED | Best "device reality" point. Effect on bite detection at 4.6 FPS (MIN_EVENT_S = 0, so a one-frame bite counts) not measured. | Keep it, add "effect on counts not measured". |
| 7 | "Counts bites and sips and applies the pacing rules" (README:19) — **the core claim** | NOT MEASURED | Rule logic has a selftest (bite_test.py:83-104; passes on this Mac). Detection → counts accuracy on real eating video has no ground truth. Known limit: wrists, not fingers (README:59). | "The pacing rules are unit-tested; counting accuracy on real meals is not measured yet." |
| 8 | "The verdicts come from code, not the models" (bite_test.py:257) | CODE, with a hole | True for AVOID/CHECK/OK, but OK is also given to liquid, firm and unknown textures (plate.py:94-97), so a green OK is not "safe". | "No flag found against the example avoid-list." |
| 9 | "Everything on your plate is on your therapist's list" (plate.py:107) | WRONG as coded | There is only an avoid-list (plate.py:26-41), an example, not written by a therapist (README:60). | Reword before the demo. |
| 10 | "Qwen invented advice; now it only rewrites facts" (README:32) | ANECDOTE | One observation. The code skips the LLM when nothing is risky (plate.py:105-107) and falls back to plain text if LM Studio is off (plate.py:121-122). | "We constrain it and skip it when unnecessary." No accuracy claim. |
| 11 | "Broken JSON → asks for a new photo" (README:54) | CODE for bad answers only | A down server or timeout is not caught: the request (plate.py:70-71) sits outside the try (73-80). | No general failure-handling claim until fixed. |
| 12 | Flicker handling, event ends after 0.7 s (README:56) | CODE + selftest | bite_test.py:26, 89-91. | OK to claim. |
| 13 | "Only the biggest person is tracked" (README:57) | CODE, untested | bite_test.py:137-139; no second-person test. | "Designed to", or test it. |
| 14 | "next bite in 12 s" (README:19) vs `MIN_GAP_S = 15` (bite_test.py:24) | INCONSISTENT | One of the two is wrong. | Fix before the pitch. |
| 15 | Meals last 20–40 min (README:37) vs live stream `time_limit=600` (bite_test.py:291) | UNVERIFIED | How Gradio behaves at the limit not checked. | Run past 10 min once, or set `time_limit=None`. |
| 16 | "Cannot see swallowing, does not prevent choking, values are examples" (README:60) | KEEP | Honest limits. | Say them out loud. |

## Evidence still missing, in rubric order
1. **Bite/sip count accuracy**: ≥3 recorded eating clips with manual counts, replayed through the unmodified SafePlate code (core claim, currently NOT MEASURED).
2. **Offline proof**: `python offline_guard.py --as-is bite_test.py` (weights cached first), plus one real Wi-Fi-off run.
3. **App-level performance** on a recorded clip: p50/p95 per frame, FPS, peak memory, baseline (640 px, detector every frame) vs SafePlate's settings (320 px, every 3rd); token counts from Ollama (`prompt_eval_count`, `eval_count`) and LM Studio (`usage`).
4. **Battery effect on counts**: the same clip at reduced frame rate.
5. **Gemma latency vs image size** (896 / 672 / 448 px) on a few plate photos.

## Do not say
- "safe", "approved", "therapist-approved", "clinically validated", "prevents choking/aspiration".
- "works offline" (until 2), "accurate bite counting" (until 1), "nothing is recorded".
- FPS or latency from different laptops compared side by side.
- "tested with people who have dysphagia", or a recording presented as live.
