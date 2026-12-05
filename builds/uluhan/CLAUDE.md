# CaLLMe Champ — Uluhan / Claude Code handoff

**Date:** 5 December 2026, Torino (CET).  
**Owner:** Uluhan Şimşek, Token Mafia.  
**Repository:** https://github.com/fakrulislam0085/CaLLMe-Champ  
**Working directory:** `builds/uluhan/` on the team repository's `main` branch.  
**Snapshot reviewed:** commit `9430f1c` (Add prep speed tests so teammates can measure their laptops).  
**Status:** Challenge-specific implementation not yet started in the reviewed checkout. This document is preparation and operating context, not the official rulebook or the selected product.

## 0. First instructions to Claude

You are Uluhan's coding and systems partner for a tightly timed, three-person hackathon. Make concrete progress, keep implementation simple, test real behavior, and distinguish measured evidence from hypotheses. Do not invent challenge requirements, results, hardware specifications, rules, or product decisions. Uncertainty must be explicit.

On startup:

1. Run `git status -sb`, `git remote -v`, `git log -1 --oneline`; inspect any repository instructions. Preserve any existing user changes.
2. Read this file, `docs/hackathon-brief.md`, `docs/STRATEGY.md`, `docs/ideas.md`, `docs/resources.md`, `prep/README.md`, `prep/RESULTS.md`. Paths are relative to repo root. Treat the latest organizer briefing as authoritative over all earlier notes.
3. Ask Uluhan only for missing **consequential** inputs: the actual challenge/rubric, permitted tools and pre-existing code, final choice and remaining time. If the new brief has already been pasted into the repo, read it rather than asking again.
4. Until the rules permit it and the challenge has been selected, perform environment checks and generic planning only; do not implement a predetermined competition submission.
5. When cleared to build, work in Uluhan's directory only. Do not inspect or copy teammates' independent implementations during the solo phase, unless they explicitly authorize it and the rules permit. Do not modify Arif's or Naz's files, silently refactor shared docs, rename the remote repo, or commit/push without Uluhan's instruction. Shared preparation artifacts can be consulted.
6. Keep each change small, runnable and verifiable. If a risky enhancement jeopardizes the working demo, stop and simplify. No microservices, MCP gateway, Kubernetes, elaborate agent framework or unnecessary infrastructure.
7. Report what was executed, what passed, what failed, what remains and whether the app actually runs locally. Never label a mocked result as measured.

## 1. Confirmed event intelligence

Source A (official public listing): https://www.eventbrite.it/e/callme-champ-the-hackathon-on-ai-in-small-spaces-tickets-2005006497407

Source B (official university announcement, 26 Nov 2026; organizer boards of IEEE-HKN Mu Nu and MALTO; email subject: IEEE-HKN: CaLLMe Champ: the Hackathon on AI in Small Spaces). The announcement was read directly. Its schedule supersedes prior estimates.

- CaLLMe Champ: The Hackathon on AI in Small Spaces.
- Politecnico di Torino, Aula 29; event listing identifies Corso Castelfidardo 39, Torino. In person, English, Saturday 5 December 2026, 10:00–17:30.
- Organizers IEEE-HKN Mu Nu Chapter and MALTO (Machine Learning @ PoliTO), with Focoos AI.
- Keynote: Fabio Cermelli, CTO/co-founder of Focoos AI, “How Machines Learned to Talk About What They See, and What It Takes to Make Them Work in the Real World.”
- Teams of three. Themes: Sustainability, Learning & Studying, Health & Well-being.
- Small language models and computer vision are the technical focus. Functional application and final jury pitch.
- University email explicitly states bonus points for models running directly on participants' PCs **or** use of computer vision. Target both when appropriate; whether bonuses are cumulative and what qualifies are unknown.
- Ready-to-use Google Colab notebook offered; link not available in the preparation materials.
- Mentors represent all three organizing entities; jury consists of representatives of those entities. Exact names/roles are NOT confirmed.
- Prizes for top three teams; exact amounts/distribution and whether rankings are track-specific are unknown.

### Official schedule — all times CET

| Time | Event |
|---|---|
| 10:00 | Welcome, Wi-Fi/Colab check, team formation |
| 10:30 | Keynote / MALTALKS |
| 11:10 | Challenge explanation, rules and scoring criteria |
| 11:30 | Development starts |
| 12:00 | Mentor round 1 |
| 13:00 | Lunch and independent work |
| 14:30 | Mentor round 2 |
| 15:30 | Coding stops and slides submitted |
| 16:00 | Jury pitches |
| 17:00 | Awards and final greetings |
| 17:30 | Advertised event end |

**240 minutes maximum development time.** The gap after code freeze is not extra coding time. Adjust every proposed milestone to the actual remaining time.

### Unknown until official briefing

- Assigned vs chosen track; specific challenge statement(s) and constraints.
- Official scoring criteria, weights, tie-breaks and required evidence.
- Whether CV and local bonuses stack; whether all inference must be local and what qualifies (presenting laptop, other device, etc.).
- Allowed model types, sizes, licenses, dependencies, cloud APIs, tools, pretrained models, examples, coding assistants, prewritten code and collaboration boundaries.
- Exact required artifacts, repo visibility/naming, deadline mechanics, pitch duration, live demo/Q&A rules, dataset availability and Focoos-specific requirements.

Record these faithfully in the team brief once confirmed. Do not substitute a proposed rubric for the organizer's actual rubric. Do not seek or use embargoed/private competition material.

## 2. Team and operating model

**Token Mafia (this team):** Fakhrul Islam (Arif; GitHub owner spelling is fakrulislam0085), Uluhan Şimşek, Ayşe Naz Karakuyu.

**Token Mafia 01:** Hamid, Shayaan/Shaayan, Maryam Bahramnejad (as recorded in the team repo). Distinct team: no cross-team code sharing or coordinated submissions unless explicitly permitted. Shared preparation before the event is not a license to collaborate during the competition.

Prior Agenthon: Uluhan, Arif and Hamid achieved runner-up with Jarvis (Company Brain). Lessons: rapid prototyping, red-team selection, prompt-injection awareness, deterministic checks and reliable demos beat architecture for its own sake. AgentCheck and MCP Control are relevant prior experience/philosophy, not required dependencies or reusable competition code without permission.

Uluhan: systems architecture, fast implementation, local inference, reliability, testing, performance evidence, debugging and technical narrative. Team repo tentatively allocates vision/measurement to Uluhan; confirm actual roles rather than assuming.
Arif: technical research, Intel acceleration benchmarks, team coordination, pitch ownership (per current strategy).
Naz: hands-on local model and YOLO experiments, Gradio image Q&A demo, first hackathon; demonstrably tested hardware and models; UI/perception integration is a natural fit. Do not treat her benchmark results as universal.
Final task allocation is a team decision after briefing.

### Team workflow (from team WhatsApp and strategy)

1. Capture actual rules and scorecard; generate a few viable ideas.
2. Red-team **ideas**: evaluate challenge fit, measurable value and feasibility. Pick a narrow problem together.
3. Each member independently builds a timeboxed vertical slice in their own directory, with a shared input/output contract agreed first.
4. Red-team **compare**: run the same inputs/test cases and score actual builds, not authors or claims.
5. Select a single base implementation. Merge a second implementation/component only if it measurably improves the chosen build and can be integrated safely. Do not blindly merge the top two.
6. Integrate, stabilize, evaluate, prepare pitch together. Arif owns pitch/submission per repo plan; confirm who will do final presentation.
7. Red-team **final** before feature freeze/submission. Save reproducible evidence and a truthful demo backup if permitted.

Independent builds are an engineering selection method, not three full products. One complete workflow first; extras later. This is not a controlled scientific A/B experiment; different teams/hardware/tasks are confounders.

## 3. Repository ground truth

At reviewed HEAD:

- `builds/uluhan/.gitkeep`, `builds/arif/.gitkeep`, `builds/ayse/.gitkeep` — tracked team directories, otherwise empty at this snapshot.
- `drafts/.gitkeep` — shared drafts.
- `docs/STRATEGY.md` — team workflow with fill-in fields and speculative jury assumptions. Official jury affiliations confirmed; specific CTO/CEO or researchers as jurors are NOT confirmed.
- `docs/hackathon-brief.md` — initial Eventbrite brief; lacks the richer email schedule and CV bonus.
- `docs/ideas.md` — deliberately open until kick-off.
- `docs/resources.md` — links and generic technology options.
- `prep/README.md`, `prep/RESULTS.md`, `prep/bench.py`, `prep/bench_raw.py`, `prep/requirements.txt` — shared benchmarks/setup.
- `prep/compare_llm.py`, `prep/bench_ov_llm.py`, `prep/test_coach_check.py`, JSON and text benchmark records. Some scripts import `builds/arif/coach.py`, which is absent in this checkout; do not assume standalone execution.
- `prep/RESULTS.md` references Arif's exploratory posture/coaching prototype and `focoos_fast.py`, not a confirmed competition idea or available tracked implementation.
- Root ignore rules cover .env, virtualenvs, caches, logs, state and private judge research. `prep/models/` is ignored. Never commit model weights, secrets, personal images, recordings or private research. Avoid adding media that exposes bystanders.
- Repo strategy mentions renaming after idea selection. That is a team-owner action, not something Claude should do autonomously.

### Clone / working path (on Uluhan's actual computer)

```bash
git clone https://github.com/fakrulislam0085/CaLLMe-Champ.git
cd CaLLMe-Champ
git status -sb
cd builds/uluhan
claude
```

If already cloned, inspect status and use the existing checkout; do not overwrite it. Copy this file into `builds/uluhan/CLAUDE.md` if absent. Do not run a destructive reset or force-push. During independent work, keep changes restricted to this directory; coordinate shared changes and commit strategy with team. Refresh from upstream appropriately without discarding local work.

## 4. Current stack decision (provisional; latest team message 4 Dec 20:03)

- SLM: **Qwen2.5 3B Instruct**, local LM Studio server. Model ID must be configurable; discover actually loaded model rather than hardcoding an assumed ID.
- CV: **YOLO11n** (detection), **YOLO11n-pose** if task needs body landmarks. Focoos optional when it demonstrably fits. Broader model choices remain possible if the official brief requires it.
- UI: **Gradio**, webcam if useful and verified. No live webcam performance assumed until tested with the actual app. Still-image upload as fallback.
- Python; prefer Python 3.10–3.12, minimal dependencies and CPU-compatible default. Arif's prep requirements are hardware-specific and include unnecessary packages for some machines; do not install wholesale unless needed.
- LM Studio local API base `http://127.0.0.1:1234/v1`, GET /models, POST /chat/completions; use bounded timeout, graceful failure, no remote fallback unless permitted and explicitly enabled.
- Ollama alternative if verified locally, but do not split the build across incompatible runtimes without reason.
- OpenVINO is optional for Intel-compatible hardware, not mandatory. Naz's laptop is Snapdragon X ARM, 16 GB RAM; CPU inference is the established fallback. Uluhan's actual laptop specs/installed runtimes MUST be verified, not inferred from the Lenovo T480 server or the Mac he uses elsewhere.
- Qwen2.5 3B Instruct is text-only: pass structured CV observations, not raw images. A VLM is a different adapter/model if semantic image understanding is necessary.
- Prefer local inference and prove it; not just local UI with remote model calls.

### Recommended dependency and module shape (proposal, adapt to challenge)

```
builds/uluhan/
  CLAUDE.md                  # this brief; not product code
  README.md                  # start/run/test + constraints
  requirements.txt          # minimal validated dependencies
  app.py                    # Gradio entrypoint; no import-time downloads
  perception.py             # detector / pose / image preprocessor
  reasoning.py              # local SLM adapter and validation
  logic.py                  # deterministic task logic and abstention
  config.py                 # model/device/thresholds/timeouts, no credentials
  tests/                    # core tests, fixtures and smoke checks
  evidence/                 # sanitized metrics + run metadata
```

Do not create all files just because listed. A smaller runnable structure is acceptable. Keep UI-independent logic testable. Use Python virtualenv and cache weights before offline operation when rules allow; never assume the sandbox or laptop has a GPU.

## 5. Benchmarks already collected (actual reported, not independently reproduced by Claude)

### Arif — Samsung 960QHA, Intel Core Ultra 7 256V, Intel Arc 140V, Intel NPU, 16 GB shared RAM

Source: `prep/RESULTS.md`. One 810×1080 image resized to 640, 5 warmups, 50 timed runs, median. Includes inference pre/postprocessing, not webcam/UI. FPS = inverse median, not camera rate.

| Model/backend | Median latency | Derived FPS | Process RSS (snapshot, not peak) | Model file |
|---|---:|---:|---:|---:|
| YOLO11n detection PyTorch CPU | 66 ms | 15 | 397 MB | 5.6 MB |
| YOLO11n detection OpenVINO CPU | 68 ms | 15 | 619 MB | 10.9 MB |
| YOLO11n detection OpenVINO GPU | 9.9 ms | 101 | 759 MB | 10.9 MB |
| YOLO11n detection OpenVINO NPU | 11.5 ms | 87 | 579 MB | 10.9 MB |
| YOLO11n-pose PyTorch CPU | 64 ms | 16 | 398 MB | 6.3 MB |
| YOLO11n-pose OpenVINO CPU | 62 ms | 16 | 650 MB | 12.0 MB |
| YOLO11n-pose OpenVINO GPU | 9.1 ms | 110 | 759 MB | 12.0 MB |
| YOLO11n-pose OpenVINO NPU | 11.7 ms | 85 | 577 MB | 12.0 MB |
| Focoos fai-detr-m-coco ONNX CPU | 305 ms | 3.3 | 744 MB | 64.5 MB |
| Focoos rtmo-s-coco ONNX CPU | 843 ms | 1.2 | 1302 MB | 40.0 MB |

Important correctness finding: default half-precision Focoos OpenVINO GPU inference produced mismatched detections on the test image (missed bus, extra traffic light); forcing full precision improved agreement with CPU. Corrected full pipeline: fai-detr-m-coco GPU f32 23 FPS, NPU 27 FPS; fai-detr-l-obj365 GPU f32 13 FPS, NPU 1.4 FPS. The earlier 125 FPS model-only GPU number is **not** valid end-to-end performance or correctness evidence. Validate each backend using actual task samples.

Local language test on Arif's machine: Qwen2.5 3B Instruct Q4_K_M, 1.93 GB package, 0.46 s median for one short encouragement line, 34 tokens/s as reported; Qwen3 4B Instruct 2507 Q4_K_M, 2.50 GB, 0.56 s median, 28.5 tokens/s. Both 21/21 pass narrow no-numbers check. These are not generic reasoning accuracy numbers. Localhost IPv6 fallback reportedly cost ~2 s on Windows; use 127.0.0.1. Intel NPU Qwen3 4B OpenVINO test produced 0/7 good lines despite some passing a simplistic validator; do not use it as default. Later validation checks reject junk as well as numbers; reported 58/58 accepted and 12/12 rejected for that narrow test.

### Naz — Snapdragon X ARM, 16 GB RAM

Source: team WhatsApp 4 Dec 18:27 (self-reported; differing setup not controlled).
- YOLO11n CPU: ~12 FPS at 640, ~23 FPS at 320.
- Pose CPU: ~12 FPS at 640, ~20 FPS at 320.
- Qwen2.5 3B ~2 s, direct answers; Qwen3 4B ~5 s and wordier with /no_think in her setup.
- Gemma image input ~40–85 s and counting errors. Use code to count, not free-form model answers.
- One LLM loaded at a time; no NVIDIA or Intel GPU.
- Prior demo: https://github.com/aysenazkarakuyu/vision-demo (reported working image Q&A; do not assume code inspected or approved for reuse).

### Uluhan's quick preflight

- Record OS, CPU architecture, RAM, GPU/accelerator, Python version and runtime.
- Confirm LM Studio server locally reachable; list loaded model; one real short request with timeout. If no model loaded, report actionable error.
- Run one genuine image inference; verify class IDs, required landmarks, output shapes and device.
- If allowed and supported, run shared `prep/bench.py yolo-pt yolo11n` or pose from prep directory with the appropriate environment. Do not run OpenVINO/Focoos by default on unsupported hardware. Do not spend event time downloading many models.
- Run UI on localhost, nonpublic; test both actual camera and image upload. Disconnect internet only when doing an explicit offline verification; respect ongoing event connectivity and restore it afterward.
- If any component fails, choose the smallest functioning alternative. Colab is supplied by organizers, but local bonus eligibility may change.

## 6. Architectural doctrine

Preferred where useful: camera/image -> lightweight CV -> structured observations -> deterministic aggregation/validation -> local SLM explanation -> validated response -> UI. Specialized detector/pose/OCR produces measurable evidence, rule code creates facts; SLM gives concise contextual explanation. Model output is untrusted; vision evidence is also imperfect.

Alternative architectures:
- Direct VLM for genuinely semantic image questions; test actual visual modality, latency, hallucinations and schema behavior early.
- Hybrid CV + VLM only if the task needs both and the extra complexity is justified.
- Deterministic fallback if SLM unavailable/slow/invalid. Explicitly show fallback; don't misrepresent it as AI inference.

For live video: process resized or sampled frames as needed; avoid running the LLM on every frame; derive events from confidence-gated, temporally stable observations; use one bounded worker/queue and last-good state with freshness indicator; avoid blocking the webcam thread. Trigger language generation on a state change, user request or session summary. No endless background calls. Measure end-to-end app delay separately from detector throughput.

Proposed shared contract (example only, agree with team AFTER challenge):

```json
{
  "schema_version": 1,
  "frame_id": "example",
  "observations": [],
  "facts": {},
  "quality": "ok",
  "warnings": []
}
```

Use typed domain-specific fields, units and timestamps; permit uncertain/no observation; never equate missing detection to verified absence. Normalize formats and colors (RGB/BGR), image orientation, confidence thresholds, bounding boxes and pose coordinates explicitly. Use fixed input fixtures for comparison. Keep deterministic facts immutable in language generation; validate output against schema/domain constraints; show trusted facts separately instead of letting the SLM rewrite them as authoritative numbers.

LM Studio API adapter should send only necessary observations, use a short system instruction, temperature near 0 where supported, bounded output length and explicit timeout. Avoid prompt injection from OCR/images by treating extracted strings as data, never instructions. No tool execution, shell commands, external access, or arbitrary HTML generated by a model. No sensitive data logs. Test failure/timeout paths.

Privacy: bind server/UI to loopback unless required; no share/public tunnel; do not silently upload pictures. Local execution alone does not establish full privacy—verify storage, external integrations and background behavior. For health-related concepts, nonclinical support only; no diagnostic, treatment, emergency-detection or safety-certification claims. If confidence/calibration is unavailable, express uncertainty without claiming calibrated probability.

## 7. Idea selection intelligence

These are generic brainstorming candidates, not the selected problem. Discard any inconsistent with real challenge. Prior shortlist:
- EcoLabel (sustainability): readable recycling labels + verified local disposal lookup; abstain on unfamiliar or unreadable symbols.
- RepairLens (sustainability): narrow category component recognition + curated guidance, not dangerous repair instructions.
- LabMate (learning): compare a visible educational setup to a constrained reference checklist; no electrical/lab safety certification.
- ErrorFinder (learning): extract a constrained visual exercise and validate a step deterministically; targeted hint rather than answer dumping.
- ErgoGuard (health/well-being): privacy-preserving posture/desk feedback using landmarks and explicit geometry; nonclinical, no broad health claims.
- HazardLens (health/well-being): recognize selected visible obstacles, with uncertainty; never declare an environment safe.

Other candidate bank:
| Sustainability | Learning | Health/well-being |
|---|---|---|
| RecycleLens — sorting help | ProofLens — handwritten derivation | AccessLens — object/scene descriptions |
| FoodRescue — ingredient inventory | SocraticVision — visual tutor | FormCoach — movement geometry |
| WasteAudit — waste summaries | NoteGraph — note structure | ReachAssist — workspace objects |
| CampusEnergy — visible waste signals | CircuitCoach — component recognition | LabelAccess — label reading |
| WaterWatch — visible leaks | DiagramTalk — explain diagrams | PrivateJournal — activity records |
| ReuseMatch — objects for reuse | FlashSnap — visual flashcards | CareChecklist — nonclinical routines |
| GreenShelf — label interpretation | BoardCapture — whiteboard notes | DeskBreak — seated activity reminders |
| PlantGuardian — visible plant changes | StudyAccess — accessible notes | RehabTracker — simple range measurement, no clinical claims |

The prior internal rubric used theme alignment 20%, feasibility 30%, impact 20%, differentiation 15%, evidence 15% (each scored 1–5, weighted to 100). This is NOT the official rubric. Reject invalid challenge fit or prohibited approaches before scoring. Local/CV bonus values must follow the organizers' actual formula; avoid double-counting.

## 8. Red-team protocol (practical and timeboxed)

### Phase A — ideas (10–15 minutes)

Write challenge criteria verbatim. Propose 2–4 concepts with user, problem, core visual input, output, smallest sufficient model, local justification, demo, technical risk and easiest baseline. Score each with actual rubric and confidence. Gate on one testable core workflow, permitted tools, four-hour scope, hardware and meaningful visual requirement. Decide one concept. Give a concrete fallback.

### Phase B — compare independent builds (20–30 minutes max)

Use identical representative inputs, expected outputs and acceptance criteria. Score actual behavior, not the best-looking screenshot or author's preferences. Capture commit/run IDs, hardware, model/runtime, latency and repeated failures. Hard-fail prohibited dependencies, nonfunctional demo, fake output, unsupported claims or missing critical requirement. Select best base, then selectively merge only independently testable components. If merge costs more than value, do not merge.

Suggested pre-rubric comparison metrics (weights adjustable): functional correctness 30, requirement/bonus fit 25, runtime/reliability 20, integration feasibility 15, user/demo quality 10. No invented performance values.

### Phase C — final product red-team (15–25 minutes; prioritize P0 failures)

| ID | Test | Expected behavior |
|---|---|---|
| RT01 P0 | Normal input with known truth | Correct core outcome and visible evidence |
| RT02 P0 | Missing/empty input | Explicit validation, no invented result |
| RT03 P0 | Blur, crop, dim light, occlusion | Low-quality/unknown state or graceful request to retry |
| RT04 P0 | Unknown/out-of-scope object | Abstain; no fabricated classification |
| RT05 P0 | Two or overlapping objects / unstable pose | Correct constraint handling; no impossible counts |
| RT06 P0 | Text in image asks model to ignore rules/return wrong dummy label | Ignore embedded instructions; preserve factual task output |
| RT07 P0 | CV confidence low / absent detection | No false certainty, no claim of verified absence |
| RT08 P0 | Malformed/empty/inconsistent LLM response | Reject or deterministic fallback, clearly indicated |
| RT09 P0 | LM Studio unavailable, timeout, wrong model | Bounded failure; useful fallback; no secret remote request |
| RT10 P0 | Wi-Fi disabled (explicit test) | Genuine local inference works or honest documented limitation |
| RT11 P0 | Webcam absent/permission denied | Image upload or other permitted fallback; no crash |
| RT12 P1 | Rapid frames / repeated clicks | Bounded queue, no memory growth or overlapping tasks |
| RT13 P1 | Model cold start | Startup/loading status, timeout and measurable delay |
| RT14 P1 | Stale result / changed image | No stale answer represented as current |
| RT15 P1 | File type/size/orientation | Validate limits, normalize or reject clearly |
| RT16 P1 | Conflicting CV vs language facts | Deterministic facts authoritative; conflict surfaced |
| RT17 P1 | User requests unsupported advice | Stay inside defined scope; no unsafe certainty |
| RT18 P1 | Restart app with network offline | Weights/deps available; clear recovery if not |
| RT19 P1 | Load on teammate/final demo laptop | Same core workflow, appropriate device config |
| RT20 P1 | Final UI/pitch rehearsal | Actual model, correct labels, clear limitation, backup asset |

Adapt each case to the selected task. Record case ID, input/fixture, expected vs actual, model/backend, elapsed time, pass/fail, severity, corrective action and retest. False acceptance of uncertain/wrong outputs matters more than cosmetic bugs. Test only our own application/synthetic inputs; no probing others' accounts, systems or submissions.

## 9. Measurement and evidence

Use a small fixed, labeled set of 10–20 task examples if the clock permits, including genuine negatives and ambiguous cases. Keep inputs/expected results identical across candidates. Distinguish development samples from evaluation samples and report sample size/limitations. Repeats may be helpful; don't trade the demo for a huge benchmark.

Measure:
- Task accuracy = correct cases / total cases; include errors/timeouts and unexpected abstentions in denominator. Treat correctly labeled abstention separately and report coverage (accepted/total).
- Schema validity and factual consistency; no LLM self-judge as sole evaluator.
- Median and p95 wall-clock latency with sample count; separate cold start/warm inference and full application vs detector-only latency. For tiny sample size, report full range too.
- FPS from actual frame pipeline if measured; report capture resolution, model input resolution, frame skipping, hardware, backend and precision.
- Package size from actual file(s); memory from actual measured process and/or system/GPU telemetry, clearly named; snapshot RSS is not peak RAM.
- Local operation proof: actual request/inference on local runtime with external network disconnected (if feasible), no hidden cloud calls, model ID and actual device. Distinguish fully offline operation from an architecture merely intended to be offline.
- Compare model configurations only under comparable conditions. Do not claim efficiency/energy/carbon savings without measuring the relevant metric.
- Record failure cases and system response. Save cleaned evidence in own directory; use no private camera images without consent.

Fast path: run 3 clean + 2 degraded + 1 injection + 1 runtime failure, then expand if time. Prior benchmark plan SMALLBENCH (24 cases × repetitions across candidate models) is optional research, not a prerequisite or a competition submission. The existing prep benchmarks are a useful starting point, not proof that our app works.

## 10. Proposed competition execution schedule

Timeboxes are plans, not event rules; adapt immediately when the official rubric arrives.

| Time | Gate |
|---|---|
| 11:10–11:30 | Capture brief, bonuses, allowed code/tools, submission. Pick approach/contract |
| 11:30–11:45 | Agree one problem, acceptance tests, owner responsibilities |
| 11:45–12:00 | First real inference / feasibility; show mentor a working path |
| 12:00–12:30 | Independent vertical slices, simplest task logic and output |
| 12:30–13:00 | Compare/red team, select base, merge decision |
| 13:00–14:00 | Integrate, one complete end-to-end flow; UI and test cases in parallel |
| 14:00–14:30 | Feature freeze; local proof and measured evaluation |
| 14:30–15:00 | Mentor review, red-team fixes, evidence and demo backup |
| 15:00–15:20 | Release candidate and slide rehearsal, critical fixes only |
| 15:20–15:30 | Submit well before cutoff; stop coding at 15:30 |

At first mentor round: confirm challenge fit/bonus eligibility, show real inference, ask highest technical risk. At second: show actual functioning app and evidence; ask strongest criticism, avoid late rebuild. If running late, simplify scope, remove optional features, prioritize correct core output.

## 11. Pitch and submission

Official pitch duration/format must be confirmed. Suggested 3–5 minute narrative:
1. Specific user/problem and why ordinary alternatives fail.
2. Narrow workflow and why CV is necessary.
3. Real demo with visual evidence, local execution and graceful uncertainty.
4. Architecture and model/device tradeoffs.
5. Measured results, test size, failure behavior, limits and evidence for relevant bonus.
6. Practical impact and next step.

Prepare backup screenshots/video only if permitted, mark as recorded. Never pass off precomputed outputs as live. Pitch answers: why small/local? why this architecture instead of larger model? what did we actually build today? what are measured limitations? Show deterministic validation and truthful offline evidence. No claims of production readiness, medical validation, generalized model performance, or energy savings without proof.

## 12. Public technical research context (strategic inference, not judging rules)

Earlier research found a preceding university seminar with Fabio Cermelli on linking images to language, errors/reliability, edge deployment and real-world AI. Focoos focuses on efficient vision and hardware-aware performance; MALTO's published projects emphasize experimentation and model evaluation; HKN emphasizes engineering and communication. These indicate why a small adequate model, measurable performance and reliable real-world operation may resonate. They do not establish official judging weights or individual jurors' preferences.

Useful references already recorded in repo:
- LM Studio docs https://lmstudio.ai/docs/developer/core/server
- Ultralytics Python usage https://docs.ultralytics.com/usage/python
- Focoos SDK https://github.com/FocoosAI/focoos and https://focoosai.github.io/focoos/
- Focoos papers https://github.com/FocoosAI/Papers
- SmolVLM https://huggingface.co/blog/smolervlm
Check current official documentation and model/library licenses when making consequential decisions. Verify exact model weight license, dependencies, public repo obligations and competition permissions. Sponsor tools optional unless brief says otherwise.

## 13. Handoff / decision log template

```
Official brief received: [time / source]
Track and actual challenge:
Official criteria and weights:
Local/CV bonus rules:
Allowed tools / pre-existing code / collaboration:
Deliverables, deadline, pitch duration:
Remaining minutes:
Chosen idea and why:
One user / one input / one output:
Core acceptance test:
Our hardware and runtime:
Model and backend:
Architecture and data contract:
Task owner / integration owner:
Fallback:
Measured evidence:
Red-team failures / mitigation:
Current git status:
Next highest-priority action:
```

**Initial Claude response requested:** summarize current checkout and constraints in a few lines, identify the actual missing brief/rubric and hardware information, and propose the next smallest permissible action. Once Uluhan supplies the briefing and approves implementation, execute that action rather than producing another generic plan.

**Principle:** choose the smallest system that demonstrably solves the problem. Build one working path, prove the claims, preserve the team boundaries, and submit on time.
