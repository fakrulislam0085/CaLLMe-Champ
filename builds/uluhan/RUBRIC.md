# Official rubric (as relayed by Uluhan, 5 Dec 2026) — SUPERSEDES earlier assumed criteria
Source: organizer slides, relayed secondhand by Uluhan. Verify wording at the briefing. Bonus allocation and technical-quality bands NOT confirmed.

| Criterion | Points |
|---|---|
| Efficiency | 30 |
| Technical quality | 20 |
| Presentation | 20 |
| Novelty and impact | 20 |
| Base total | 90 |
| Genuine VLM | bonus (health-track slides; amount unknown) |

## Efficiency high band (22–30)
- Realistic target device + workload; measured vs a baseline on affordable hardware
- Quantify cost, peak memory and/or latency improvement
- Count tokens across ALL LLM calls
- Explain optimization vs output-quality trade-offs; practicality for daily workload

## Presentation high band (15–20)
- One concrete example, problem -> outcome; clear value for real users
- Honest split between measured and expected results; explain the main design decision

## Novelty & impact high band (15–20)
- What users rely on today; our meaningful improvement; why switching is worth it

## Technical reference
OpenAI-compatible API · structured JSON · 20–50 annotated test examples · tokens/s where applicable · Gradio demo · Colab for prototyping, final run on an edge device.

## Rules we set ourselves
- Benchmark harness exists from the start (bench/); baseline vs optimized on identical inputs/hardware.
- No invented numbers; failed cases are kept in raw results; no accessibility-validation claims without target-user testing.
- Candidate optimizations to test: selective VLM invocation, reference caching, resolution reduction, deterministic reasoning.
