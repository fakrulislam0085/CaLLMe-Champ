# Strategy · CaLLMe Champ
Team **Token Mafia**: Arif (Fakrul Islam), Uluhan Simsek, Ayşe Naz Karakuyu.
Game-plan slides (same plan, 3 slides): https://claude.ai/artifact/Cf1G1NG8w9bGRBdiqAekWN
Criteria, tracks and bands word for word: `docs/hackathon-brief.md`.

Repo: `CaLLMe-Champ` for now, renamed to `CaLLMe-Champ-<Product>` right after the idea pick, before any link is submitted.
Stack: Python · LM Studio local server (small LLM + **Qwen3-VL-4B** vision-language model) · YOLO / Focoos for fast vision where needed · a simple local UI (Gradio or Streamlit, decided with the idea). All on the laptop, no cloud.

## Timeline (Sat 5 Dec 2026), updated 11:45
Official times: coding 11:30–15:30, slides due 15:30, mentor rounds 12:00 and 14:30, pitches 16:00, awards 17:00. Everything else is our plan around them. **Submit with a 15-minute buffer.**

| Time | What | Who |
|---|---|---|
| 11:40 | ✓ Details known: tracks, scoring guide, VLM bonus. Brief written. | Arif |
| **11:40–11:55** | **Pick the problem:** track + idea → `docs/ideas.md`, red team **ideas** mode, rename the repo. Start the Qwen3-VL-4B download (started 11:45). | all |
| **11:55–13:00** | **Solo builds**, each alone in `builds/<name>/`, all on the SAME idea. No peeking. | each alone |
| 12:00 | *Official:* mentor round 1. Goal: each build shows the idea is technically possible. | all |
| 11:55 onwards | **Numbers sheet:** every measurement (latency, peak RAM, tokens per task, FPS, accuracy on the test set) with its source file, plus the baseline it beats. | Arif |
| **13:00–13:15** | **Red team compare:** rank the 3 builds on the 4 criteria, pick the base, graft list. | all |
| **13:15–14:30** | **Merge and develop** one build. Credit who each part came from. Build the 20–50 example test set and measure against the baseline. | builders |
| 14:00 | **Deck starts** from the numbers sheet (Slides artifact). | Arif |
| **14:30** | *Official:* mentor round 2. **FEATURE FREEZE:** red team **build** mode, then fix demo killers only, record the backup video. | all |
| 14:45 | Red team **final** mode: checklist + last jury score. Fix what it finds. | Arif |
| **15:15** | **SUBMIT the slides** (our deadline). | Arif |
| 15:30 | *Official:* coding stops, slides due. | all |
| 15:30–16:00 | Rehearse the pitch, timed; one demo run with Wi-Fi off. | all |
| 16:00 | *Official:* pitches. | Arif |
| 17:00 | *Official:* awards. | all |

## How we score (90 points + VLM bonus): what every build must aim at
| Criterion | Pts | What we must show |
|---|---|---|
| **Efficiency** | **30** | The device (an ordinary student laptop) and the workload (tasks per day). **Baseline vs ours**, measured: latency, peak RAM, tokens across all model calls. Which optimisation (quantisation, smaller model, right chip, fewer tokens) and what it cost in quality. Practical at the expected tasks per day? |
| **Technical quality** | 20 | Pipeline: which model does which job and why. Almost everything on-device, works offline. **One realistic edge case:** how we detect a wrong or uncertain output and what happens next. |
| **Presentation** | 20 | One user, one example from problem to outcome. Results observed vs only expected. Why the main design choice. |
| **Novelty & impact** | 20 | What users rely on today, how ours differs, why it's worth switching. Don't copy the organisers' example ideas as they are: remix them. |
| VLM bonus | ? | A vision-language model in the loop (Qwen3-VL-4B, local). |

**Team rule:** the code counts, checks and measures; the AI only explains; the code checks the AI's output. That is our answer to the edge-case question.

**What we already have measured on Arif's laptop** (`prep/RESULTS.md`): YOLO11n on GPU 101 FPS vs CPU 15 FPS; Qwen 2.5 3B 0.46 s per answer vs Qwen3 4B 0.56 s; localhost → 127.0.0.1 fix took a summary from ~2.7 s to ~0.5 s. Same style of baseline-vs-ours today.

## The track and idea
- **Track:** [FILL at 11:55]
- **Idea (one line):** [FILL at 11:55]
- **Who benefits / the moment it helps:** [FILL]
- **Why local:** [FILL]
- **Baseline we measure against:** [FILL, e.g. the same task on the CPU / a bigger model / no small-model filter]
- **Edge case we show:** [FILL]

Options proposed (11:40, see the chat and `docs/ideas.md`): "Show your working" tutor (Learning, VLM reads handwritten steps, code finds the first wrong step, SLM asks a guiding question) · Empty-room energy watch (Sustainability) · Posture/rehab coach + VLM (Health).

## Who does what (confirm with Uluhan and Ayşe at 11:55)
| Part | Who |
|---|---|
| Solo build of the chosen idea | Arif, Uluhan, Ayşe (each alone) |
| Vision: VLM and camera models, speed and RAM on his laptop | Uluhan [confirm] |
| After the merge: UI and demo flow, or the test set | Ayşe [ask her strength] |
| Red team, numbers sheet, deck, pitch | Arif |

## Demo moments (3)
1. [FILL: the one example, end to end]
2. [FILL: the edge case caught by the code]
3. Wi-Fi off, numbers on screen (latency, RAM, tokens)

## How we make the pitch deck
- **Tool:** the Slides artifact type in Claude (like the practice deck https://claude.ai/artifact/G5Yn5mNVpVzWNT6oHReBqU).
- **Steps:** facts sheet (every number with its source) → slides, one idea each, script in the speaker notes → check every slide by eye.
- **Order (built on the scoring guide):** the user and the problem → one example end to end (demo) → pipeline: which model does which job → **efficiency: device, baseline vs ours, trade-offs** → edge case and how the code catches it → why switch (today's option vs ours) → honest limits → next.
