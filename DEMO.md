# SafePlate demo (60–90 s) and pre-presentation checklist

**Rule: say "live" only for what is running live. Say "recorded" for anything pre-recorded.** Never present a fixed result as live inference.

## Script (live, on the demo laptop, ~75 s)
| s | Do | Say | If it fails |
|---|---|---|---|
| 0–10 | Slide/voice: one sentence of the problem | "After a stroke, eating too fast can send food the wrong way. Today people have a printed sheet and, at best, a carer." | — |
| 10–35 | Tab **1 · Before the meal**: photo of a real plate (known-good photo, 2–3 foods) → **Look at my plate** | "A small vision-language model reads the plate **on this laptop**. It says what it sees; **code** checks it against the care plan. Nothing is called safe: the best answer is 'review required'." Point at the state banner, the "Needs your review" tags, and the seconds + tokens line | Model server down → card says **Model unavailable**: show it, say "it refuses to guess", switch to the recorded clip |
| 35–60 | Tab **2 · During the meal** → **Start meal** → camera. Do 2 hand-to-mouth gestures, 1 cup gesture | "Only a small pose model and plain rules run here. No language model in the camera loop. These are **estimated gestures**, not swallows." | Missing weights → "Tracking unavailable" card; fix before the pitch, not during |
| 60–75 | Cover the camera / step out of frame for 2 s | "When tracking is lost it says so, stops the timer, and does **not** invent a count." | — |
| 75–90 | **End meal and show summary** | "Estimates, plus what it threw away as uncertain. It does not replace the care plan or a clinician." | — |

Evidence to show on one slide (all from `EVIDENCE.md`): plate read 896 px vs 448 px (seconds, tokens, foods missed), 120 checks passing,
paired simulation (old 10/16 → new 15/16 scenarios; precision 0.68 → 1.00; recall 1.00 → 0.92), offline log "0 outside attempts in our logged runs".

## Backup
A screen recording of the full script on the demo laptop, saved before the pitch and labelled **"recorded"** on screen and aloud. Use it only if the live run fails.

## Checklist (tick on the demo laptop, ~10 min before)
- [ ] Right model loaded: Ollama `gemma3:4b` **or** LM Studio `qwen3-vl-4b-instruct`; `SAFEPLATE_VLM` and `SAFEPLATE_LM_URL` set for this laptop (Ayşe's: port 1235)
- [ ] Local server reachable (the plate card is the test); **warm-up**: run one plate photo before going on stage (first call loads the model)
- [ ] `yolo11n.pt` and `yolo11n-pose.pt` in `models/`; press **Start meal** once: no "Tracking unavailable"
- [ ] Camera permission allowed in the browser, correct camera selected, face and both shoulders in frame, one person in frame
- [ ] `python bite_test.py --selftest` and `python plate.py --selftest` pass
- [ ] Browser tab: http://127.0.0.1:7860 only; page zoom / resolution readable on the projector; light theme
- [ ] Audio: volume up, "Speak reminders" on or off as intended
- [ ] Network state decided: Wi-Fi on or off, and say which. Do not claim "verified offline" unless Wi-Fi is off during the run
- [ ] Known-good plate photo ready; app freshly started (a new meal = a fresh session); no old tabs open
- [ ] Recorded backup open in another window
