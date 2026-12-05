"""Compare local chat models for the posture guardian's summary, through the real code path (coach.py).

Usage (LM Studio server on, the model to test loaded alone):
    .venv\\Scripts\\python.exe compare_llm.py qwen2.5-3b-instruct
Writes prep/llm_<model>.json with every answer, so a person can read them too.
"""
from __future__ import annotations

import json
import statistics
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "builds" / "arif"))
import coach  # noqa: E402

URL = "http://127.0.0.1:1234/v1/chat/completions"
REPS = 3
SCENARIOS = {  # the same facts the app would pass (wording made by posture.coaching_facts)
    "slouching": ("good posture 62% of the time at the desk", "slouching for 4.2 min"),
    "sitting too close to the screen": ("took 1 break(s)", "sitting too close to the screen for 2.5 min"),
    "leaning to one side": ("good posture 81% of the time at the desk", "leaning to one side for 1.1 min"),
    "tilting the head": ("kept a drink at the desk", "tilting the head for 0.8 min"),
    "phone in view": ("good posture 90% of the time at the desk", "phone in view for 3.4 min"),
    "sitting too long without a break": ("good posture 75% of the time at the desk",
                                         "sat 52.0 min without a break (the limit is 45.0 min)"),
    "none": ("good posture 96% of the time at the desk", "no problem detected"),
}


def throughput(model: str) -> float:
    """Tokens per second on one longer answer (speed of writing, after the first word)."""
    body = json.dumps({"model": model, "temperature": 0, "max_tokens": 200, "messages": [
        {"role": "user", "content": "Explain in about 150 words why good posture matters when studying."}]}).encode()
    t = time.perf_counter()
    r = json.load(urllib.request.urlopen(urllib.request.Request(URL, body, {"Content-Type": "application/json"}), timeout=120))
    return r["usage"]["completion_tokens"] / (time.perf_counter() - t)


def main(model: str) -> None:
    urllib.request.urlopen(URL.replace("chat/completions", "models"), timeout=5)  # stop here if the server is off
    coach.summarise({"went_well": "x", "main_problem": "y", "main_problem_kind": "none"}, URL, model)  # warm-up
    rows = []
    for kind, (good, main) in SCENARIOS.items():
        for rep in range(REPS):
            t = time.perf_counter()
            text, how = coach.summarise({"went_well": good, "main_problem": main, "main_problem_kind": kind}, URL, model)
            dt = time.perf_counter() - t
            coach_line = text.split("**Coach:** ", 1)[1] if "**Coach:** " in text else None
            rows.append({"kind": kind, "rep": rep, "seconds": round(dt, 2),
                         "first_try": "try 1" in how, "fell_back": coach_line is None,
                         "coach_line": coach_line, "how": how})
            print(f"{dt:5.1f}s  {'ok ' if coach_line else 'FB '} {kind:34s} {coach_line}")
    secs = [r["seconds"] for r in rows]
    summary = {
        "model": model, "answers": len(rows),
        "median_s": round(statistics.median(secs), 2), "max_s": round(max(secs), 2),
        "first_try_ok": sum(r["first_try"] for r in rows),
        "needed_retry": sum((not r["first_try"]) and not r["fell_back"] for r in rows),
        "fell_back_to_code": sum(r["fell_back"] for r in rows),
        "tokens_per_s": round(throughput(model), 1),
    }
    print(json.dumps(summary, indent=2))
    out = Path(__file__).parent / f"llm_{model}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main(sys.argv[1])
