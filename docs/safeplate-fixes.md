# SafePlate · prioritised fix list · 13:30, 5 Dec 2026

Base: `builds\ayse\` (Ayşe). Freeze 14:30 · slides 15:15 · pitch 16:00. About 60 minutes.
How this was checked: the code was read line by line, and both `--selftest` runs passed (`plate.py`, `bite_test.py`; no model or camera calls). Nothing was run against Ollama, LM Studio or a webcam. "Verified" below means "seen in the code", not "seen at runtime".
Code = a change for the builders (Ayşe). Docs = README, DEMO or pitch only.

## 1 · Demo killers (do these first, ~45 min of code)
| # | What is wrong (file:line) | Exact change | Min | Earns | Code/Docs |
|---|---|---|---|---|---|
| 1 | **Thin liquid, firm or unknown texture gets "OK".** `plate.py:94-97`: only hard/crunchy/dry/stringy (`:42`) become CHECK, so anything else falls to OK. The self-test asserts it: tomato soup, liquid → OK (`plate.py:126-128`). For dysphagia, thin liquid is a classic risk: wrong in the dangerous direction. **Verified.** | Use an allow-list: `SAFE_TEXTURES = {"soft"}`. Any texture that is not on it (liquid, firm, empty, an unknown word) → CHECK, "ask your therapist (thin drinks may need thickening)". Change the self-test to expect CHECK for the soup and add `{"texture": ""}` → CHECK. | 10 | Tech Quality (the edge case: uncertain → abstain) | Code |
| 2 | **Plate check crashes when Ollama is down.** `post()` (`plate.py:56-58`) and the call at `:70` have no try. `check_plate` (`bite_test.py:247`) does not catch either. A missing model (HTTP 404) or a bad image (`cv2.imread` → None, then `pic.shape` at `:65`) also crashes. Gemma answers in the wrong shape, e.g. `{"foods": ["rice"]}`: `x.get` raises AttributeError, which the except at `:79` does not catch. The card stays on "Gemma is looking…" and Gradio shows an error. **Verified in the code, not run.** | Arif's pattern (`builds\arif\reader.py:151-187`, `:119-130`): wrap all of `read_plate` in `try/except Exception`. Return `[], seconds, "<plain reason>"`, e.g. "cannot reach Ollama at 127.0.0.1:11434. Is it running?". The UI already shows "Could not read the plate… take the photo again" (`bite_test.py:248-249`). Add `if pic is None` and `isinstance(x, dict)` checks. | 10 | Tech Quality | Code |
| 3 | **The app needs the internet to start if the YOLO files are missing.** `weights()` looks only in `builds\` (`bite_test.py:117-120`), and otherwise ultralytics downloads at import (`:123-124`). The files sit in `prep\models\` (checked), and `*.pt` is git-ignored, so a fresh clone or Wi-Fi off means no app. **Verified.** | Look in `os.environ.get("SAFEPLATE_MODELS")`, then `HERE\..\..\prep\models\`, then `HERE`. If the file is missing, `sys.exit("put yolo11n.pt in prep/models")`. Never download. | 5 | Tech Quality (on-device), local bonus | Code |
| 4 | **Can't run from the repo.** README run steps use `a personal Windows folder` and `.venv-focoos` (`README.md:66-72`); docstrings say `hack_day\safeplate` (`plate.py:8,10`, `bite_test.py:9-12`). Qwen port hard-coded to 1235 (`plate.py:21`): on 1234 the Qwen step **silently** falls back to "Careful: …" (`plate.py:121-122`), so it doesn't crash but the LLM disappears from the demo. No `requirements.txt` in the folder. **Verified.** | `LLM_URL = os.environ.get("SAFEPLATE_LLM_URL", …1234…)`, same for `OLLAMA`. README: repo-relative commands, the env vars, and `requirements.txt` (gradio, ultralytics, opencv-python, numpy). Pin them from `pip freeze` in Ayşe's venv. | 10 | Presentation, Tech Quality | Code + Docs |
| 5 | **Cold model on stage.** The first Gemma call loads the model, and Ollama unloads it after idle time. We don't know if "53–64 s" (`README.md:47`) includes loading. | Send `"keep_alive": "30m"` in the body at `plate.py:70`. Make one warm-up plate check before going on stage. Don't run a plate check while the camera stream runs: both share the CPU. | 5 | Presentation | Code + rehearsal |
| 6 | **Tracker goes silent when it can't see the person.** With low nose or shoulder confidence, `wrist_info` returns None (`bite_test.py:142-143`), and nothing is counted or said. **Verified.** | Uluhan's "abstain, don't guess" rule. When no pose has been seen for more than 2 s, the card says "I can't see your face and shoulders: counting paused". | 10 | Tech Quality (second edge case) | Code |
| 7 | **The camera stream stops after 10 minutes** (`time_limit=600`, `bite_test.py:291`). | Press "New meal" and restart the camera just before the demo. Don't claim whole meals (see section 4). | 0 | none | Rehearsal |

## 2 · Then the most points per minute
| # | Fix | Min | Earns | Code/Docs |
|---|---|---|---|---|
| 8 | **Count tokens.** The Ollama answer at `plate.py:70` already holds `prompt_eval_count`, `eval_count`, `load_duration` and `total_duration`, but the code drops them. Return them from `read_plate`, and read `usage` from the Qwen answer (`plate.py:112-120`). Show them in the card footer (`bite_test.py:256-257`): "Gemma: N tokens in, M out, S s". | 10 | Efficiency ("tokens counted") | Code |
| 9 | **Tasks/day row** in the README: 3 meals a day × 1 plate check × the measured seconds and tokens (from M2). Live tracking uses YOLO only: 0 LLM tokens per frame, and Qwen runs only on a warning. | 5 | Efficiency (practical at tasks/day) | Docs |
| 10 | **README says "next bite in 12 s"** (`README.md:19`), but the code waits 15 s (`MIN_GAP_S = 15`, `bite_test.py:24`). Fix the README. | 1 | Presentation | Docs |
| 11 | **The drink reminder says "sip of water"** (`bite_test.py:76`, `:216`). Many people with dysphagia are prescribed thickened drinks. Change it to "time for a sip of your drink (as your therapist advised)". | 2 | Impact (shows domain care) | Code |
| 12 | **Force the JSON shape.** Pass a JSON schema as Ollama `format` instead of `"json"` (`plate.py:70`), with texture as an enum of the 7 words (`plate.py:49`). This needs a recent Ollama: test once, and keep `"json"` if it fails. | 10 | Tech Quality | Code, if time |

## 3 · Measure this before 14:30 (smallest honest set)
| # | Measurement | How to run | Who / min |
|---|---|---|---|
| M1 | **Bite counting, observed vs expected** (the core claim; never measured). | Hands mode, one person at the webcam. **10 bites at a steady pace, 3 sips from a cup, 5 decoys** (touch nose, scratch chin, rest chin 5 s, glasses, wave). A second person writes down what happened and reads the card counts after each block. Table: expected bites/sips/too-fast/decoys vs counted. Repeat once in spoon mode if there is time. Film it on a phone as backup. Put the table in README, with "1 person, 1 session, our laptop". | Uluhan + Ayşe, 15 |
| M2 | **Plate check against a baseline, with tokens.** Baseline = today's config (Gemma 3 4B, 896 px). Candidate = 448 px. | 5 phone photos of real plates (include a soup, a glass of water, crackers, mashed potato). Write the expected verdict per food in `testset\plates\truth.json` **before** running. After fix 8, run `python -B plate.py <photo>` per photo at 896, then at 448 (change `896` at `plate.py:65`). Record seconds, `load_duration`, tokens in/out, verdicts vs expected. Note: the code's own comment (`plate.py:65`) says Gemma works at ~896 px anyway, so image tokens may not drop. If `prompt_eval_count` stays the same, say so: that *is* the trade-off finding. The real levers are then the output length (`num_predict`), a warm model, or a smaller VLM. Add the smaller VLM as a third config only if `ollama list` shows one already on the laptop. Otherwise say "smaller model not measured". | Arif, 25 (about 10 of it is model time) |
| M3 | **Offline proof.** | Graft G4 below: run `plate.py <photo>` and `bite_test.py` under `offline_guard.py`. It must report `blocked_external_attempts: []`. | Uluhan, 10 |
| M4 | **Battery vs plugged in:** already measured (YOLO 14.2 → 4.6 FPS, `README.md:49`). | Nothing new. Optional: one plate check on battery. | 0 |

All runs on **Ayşe's laptop** (Zenbook A14, Snapdragon X), where the README numbers come from. Don't mix in numbers from Arif's laptop (`prep\RESULTS.md`).

## 4 · Grafts into SafePlate (each under 30 min, credit by name)
| # | From | What | Into | Min |
|---|---|---|---|---|
| G1 | **Arif** · `reader.py:119-130, 151-187` | "Never raise on model errors": every failure becomes a readable "can't read, retake" result with a plain reason | `plate.read_plate` (fix 2) | 10 |
| G2 | **Arif** · `reader.py:146-148`, `app.py` card | Tokens and seconds returned with every model call, and shown on the result card | fix 8 | 10 |
| G3 | **Arif** · `eval.py:39-47` (`CONFIGS`: baseline vs candidates) | A small `plate_eval.py`: configs `gemma_896` (baseline) and `gemma_448`, over `testset\plates\` + `truth.json`. Writes JSON and a table (seconds median, tokens, verdict matches) | M2 | 25 |
| G4 | **Uluhan** · `offline_guard.py` | Blocks and logs every non-local network attempt. Create `builds\ayse\evidence\` first: it writes `evidence/offline_guard_<script>.json` relative to the current folder (`offline_guard.py:15`) and fails if that folder is missing | M3 | 10 |
| G5 | **Uluhan** · `DEMO.md` | Step table (action / say / expected / fallback). Every spoken number points to a file. A "do not say" list (section 5) | `builds\ayse\DEMO.md` | 15 |
| G6 | **Uluhan** · AMBIGUOUS state, `tracker.py:23-24, 325, 415-418` | "Abstain, never silently pick" as one design rule across the app: the plate (fix 1: unknown → Ask first) and the tracker (fix 6: can't see you → paused) | slide + fixes 1 and 6 | 5 (slide) |

## 5 · Do not say in the pitch (not measured or not true)
- Any bite-counting accuracy ("counts bites reliably", "x %"), until M1 is done. After it, say only the M1 table.
- "Runs at 15 FPS live." The 14–16 FPS was measured on a test image (`README.md:46`). The app takes a camera frame every 0.1 s (`bite_test.py:291`), so at most 10 updates a second.
- "Checks a plate in seconds." Measured: about 53–64 s (`README.md:47`).
- "Fully offline / zero network", until M3 produces the evidence file and fix 3 is in.
- "Nothing is ever saved." The plate photo uses `gr.Image(type="filepath")` (`bite_test.py:272`), which most likely writes it to Gradio's temp folder (not checked at runtime). Say "the video is never saved".
- "Report for the carer or therapist after the meal." No such code: the counts are shown live only (`README.md:20`).
- "Works for a whole 20–40 minute meal." The stream stops at 10 min (`bite_test.py:291`).
- "Detects swallowing / prevents choking / clinically validated." The README itself says no (`README.md:60`). The food list and timings are example values.
- "Thin liquids are fine" (today's behaviour), and "sip water" for everyone (fix 11).
- Any token saving from a smaller image, until M2 shows it.
- Arif's LabelGuard numbers (6.12 s, 57.6 % fewer tokens, 41 photos): another task, model and laptop.
- "Next bite in 12 s": the code says 15 s.

## 6 · Privacy note
`README.md:67` contains `a personal Windows folder`, a personal Windows user name. The repo is public, and the "Why SafePlate" tab shows this README inside the app on the projector (`bite_test.py:292-294`). Replace it with repo-relative paths (fix 4) **before any push**. If it was already pushed, it stays in the git history. Ask Ayşe if that matters, and don't rewrite history without Arif's OK.

## Suggested split (13:35–14:30)
- **Ayşe:** fixes 1 → 2 → 3 → 5 → 8 → 6 → 11.
- **Arif:** fixes 4, 9 and 10, then M2 + G3, after fix 8 lands.
- **Uluhan:** M1, then G4 (M3), then G5.
- **14:25:** rerun both `--selftest`, do one full meal rehearsal, and freeze.
