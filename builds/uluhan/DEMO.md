# REACH demo script (~3 min, deterministic)

Setup: laptop on a stable stand, camera sees the tabletop and the presenter's right hand. Three harmless, similar objects
(e.g. 3 cups: one blue, one white, one red) spaced ~20 cm apart. Headphones on the presenter. Run:
`.venv/bin/python app.py --source 0 --imgsz 320` -> http://127.0.0.1:7860. Wi-Fi off for the offline segment.

Every number said aloud must come from `evidence/*.json`. Say "simulation" for anything from the fixture benchmark.

| # | Action | Say | Expected / fallback |
|---|---|---|---|
| 1 | Show the 3 cups, one hand visible | "A low-vision user knows the table, but not which cup is where. Existing apps describe locations; REACH guides the hand." | Overlay shows fingertip dot |
| 2 | Class = cup, press **Select target** | "Three similar cups: REACH refuses to guess." | State AMBIGUOUS, numbered boxes |
| 3 | Type "the blue one" (or "the leftmost") and press **Choose by description**, or pick a number | "I describe it; REACH matches the description, then I confirm." | Label on screen says VLM vs phrase match. Say "phrase/colour matcher, not a VLM" unless a real VLM was run live. Manual number is the fallback |
| 4 | **Start** (Space), move hand toward the target | "Pulse rate rises as I get closer; pitch and pan give direction." | Status left/right/forward/back; cues |
| 5 | Park fingertip on the cup | "Chime = projected alignment, not verified contact." | ALIGNED chime |
| 6 | Intentional loss: pull hand out of view | "Hand gone: audio stops immediately, no stale guidance." | LOST, silence |
| 7 | Hand back, then cover the cup with the hand | "Occluded: it says last-known, no directional claims." | OCCLUDED |
| 8 | Take the target cup off the table (hand away) | "If the target vanishes it stops; it never guides toward a guess." | LOST "target not visible" (logic tested in simulation; confirm live first). Swapping two IDENTICAL cups in place is NOT detected (identity = class + overlap continuity) - do not claim it |
| 9 | Esc | "Pause works instantly." | PAUSED, silent |
| 10 | Open Developer diagnostics | Quote ONLY measured values (FPS, p50/p95, RSS) from the live panel/`live_*.json` | |

Offline segment: Wi-Fi off, repeat steps 2-6, then restore Wi-Fi. State plainly: models run on this M1 CPU, no cloud calls.

Efficiency slide (fixture benchmark, labelled simulation of the hand): 640px baseline 13.9 FPS / 467 MB vs 320px 21.6 FPS / 319 MB vs
320px + detect every 3rd frame 25.5 FPS / 206 MB. Quality under motion not measured.

Do not say: first-ever, validated with blind users, centimetre accuracy, verified grasp, VLM-enabled (unless demonstrated).
Backup: record steps 1-9 with screen capture, label it "recorded".
