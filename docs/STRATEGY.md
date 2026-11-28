# Strategy · CaLLMe Champ
Team **Token Mafia**: Arif (Fakrul Islam), Uluhan Simsek, Ayşe Naz Karakuyu.
Stack: [decided from the brief at kick-off; no default]. Note: small models plus computer vision, with a bonus for running locally.

Repo: `CaLLMe-Champ` for now, renamed to `CaLLMe-Champ-<Product>` right after the idea pick, before any link is submitted.

## Timeline (Sat 5 Dec 2026, event 10:00–17:30)
| Time | What | Who |
|---|---|---|
| 10:00 | Welcome + keynote (Focoos AI). Ask the organiser questions in docs/hackathon-brief.md | all |
| [FILL] | Paste rules, criteria and brief into docs/hackathon-brief.md; write ideas in docs/ideas.md | Arif |
| [FILL] | Idea pick (red team in ideas mode) → rename the repo | all |
| [FILL] | Solo builds in builds/<name>/ until [FILL] | each alone |
| [FILL] | Compare (red team compare mode) + merge into one build | all |
| [FILL] | FEATURE FREEZE | all |
| [FILL] | Pitch work: facts sheet → script → deck; rehearse | Arif + [FILL] |
| deadline − 45 min | Red team final | Arif |
| deadline − 15 min at the latest | SUBMIT | Arif |
| [FILL] | Final jury pitch | Arif |

## Proposed plan (from docs/research.md; the team decides, track may be assigned)
- **Track:** Health & Well-being (backup: Sustainability). Privacy makes local a necessity, and Focoos has a pose model.
- **Build:** Focoos `rtmo` pose on the laptop camera → events (rep counted, angle wrong) → a small language model coaches in plain words. Offline, CPU only.
- **Tech:** Python · `focoos[onnx-cpu]` · a local SLM via LM Studio's local server (Uluhan's suggestion; Ollama as fallback) · Ultralytics YOLO as the vision fallback · links in docs/resources.md · a simple UI (`focoos gradio` / Streamlit, decide after a speed test).
- **Proof:** Wi-Fi off on stage · FPS, response time, model size and RAM measured on our laptop · rep-count accuracy on ~10 recorded clips · failure cases shown · backup video.
- **Jury:** technical (Focoos CTO, MALTO/DAUIN researchers) plus probably one product voice (Focoos CEO). Go deep on tech, with one clear "who pays" slide.

## Who does what (proposed: confirm with Uluhan and Ayşe)
| Part | Who |
|---|---|
| Vision: Focoos pose model, events, measuring FPS and accuracy | Uluhan [confirm] |
| Language: local SLM, prompts, coaching text, offline setup | [FILL: Arif or Ayşe] |
| App/UI + demo flow + backup video | [FILL] |
| Pitch: facts sheet, script, deck, rehearsal | Arif (starts at research, not at the end) |
| Ayşe's strengths | [ask her: ML, design, front end, health background?] |

## The one-line idea
[FILL after the idea pick]

## Demo moments (3)
1. [FILL]
2. [FILL]
3. [FILL]
