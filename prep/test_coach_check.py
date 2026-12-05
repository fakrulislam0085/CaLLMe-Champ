"""Test coach.what_is_wrong on real model output: every broken NPU answer must be rejected, and every
good line from LM Studio (42) and OpenVINO GPU/CPU (14) must pass.
Usage: .venv\\Scripts\\python.exe test_coach_check.py
"""
import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "builds" / "arif"))
import coach  # noqa: E402

good = []
for f in HERE.glob("llm_*.json"):
    good += [r["coach_line"] for r in json.loads(f.read_text(encoding="utf-8"))["rows"]]
for name in ("ov_gpu.txt", "ov_cpu.txt"):
    good += [x["text"] for x in json.loads((HERE / name).read_text(encoding="utf-8-sig"))["lines"]]
good += ["Think of each session as a fresh start, and enjoy it!", "Bravo, café break earned! 😊"]

bad = [x["text"] for x in json.loads((HERE / "ov_npu.txt").read_text(encoding="utf-8-sig"))["lines"]]
bad += ["<think> 用户现在需要帮助他们完成任务，所以我要帮他们完成任务。", "Keep going for 10 more minutes!",
        "Two breaks next time!", "Great!", "good good good good good good good good good"]

fails = 0
for text in good:
    if coach.what_is_wrong(text):
        fails += 1
        print("WRONGLY REJECTED:", text, coach.what_is_wrong(text))
for text in bad:
    if not coach.what_is_wrong(text):
        fails += 1
        print("WRONGLY ACCEPTED:", repr(text))
print(f"good lines accepted: {len(good) - sum(bool(coach.what_is_wrong(t)) for t in good)}/{len(good)} · "
      f"broken lines rejected: {sum(bool(coach.what_is_wrong(t)) for t in bad)}/{len(bad)}")
sys.exit(1 if fails else 0)
