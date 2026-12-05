"""Run a chat model with OpenVINO GenAI on one Intel chip (no LM Studio) and measure it.

Usage:  .venv\\Scripts\\python.exe bench_ov_llm.py models/ov-qwen3-4b-int4 NPU     (or GPU, CPU)
Prints JSON: load time, time to first token, writing speed, and 7 encouragement lines checked for numbers
(the same prompt and check as builds/arif/coach.py).
"""
from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import openvino_genai as ov_genai

sys.path.insert(0, str(Path(__file__).parent.parent / "builds" / "arif"))
import coach  # noqa: E402  (TIPS and the number check)

SYSTEM = ("You are a warm, brief study coach for a university student. Reply with exactly ONE short, "
          "friendly sentence of encouragement for their next study session. Do not give instructions or "
          "advice, and do not use any numbers, digits, times or percentages.")
THINK = re.compile(r"<think>.*?</think>", re.S)


def chat(pipe, tok, system: str | None, user: str, max_new: int):
    msgs = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user + " /no_think"}]
    prompt = tok.apply_chat_template(msgs, add_generation_prompt=True)
    cfg = ov_genai.GenerationConfig()
    cfg.max_new_tokens = max_new
    cfg.do_sample = False
    cfg.apply_chat_template = False  # we already applied it above; doing it twice confuses the model
    t = time.perf_counter()
    res = pipe.generate([prompt], cfg)
    dt = time.perf_counter() - t
    text = THINK.sub("", res.texts[0]).strip()
    pm = res.perf_metrics
    return text, dt, pm.get_ttft().mean / 1000, pm.get_throughput().mean, pm.get_num_generated_tokens()


def main(model_dir: str, device: str) -> None:
    props = {"CACHE_DIR": str(Path(model_dir) / f".cache_{device.lower()}")}
    if device == "NPU":
        props |= {"MAX_PROMPT_LEN": 512, "MIN_RESPONSE_LEN": 256}
    t = time.perf_counter()
    pipe = ov_genai.LLMPipeline(model_dir, device, **props)
    load_s = time.perf_counter() - t
    tok = pipe.get_tokenizer()

    chat(pipe, tok, SYSTEM, "Today they worked on this: slouching.", 50)  # warm-up
    lines, secs = [], []
    for kind, tip in coach.TIPS.items():
        problem = "no posture problem today" if kind == "none" else kind
        text, dt, *_ = chat(pipe, tok, SYSTEM, f"Today they worked on this: {problem}. Their plan for next time: {tip}.", 50)
        text = " ".join(text.split())
        bad = coach.DIGIT.findall(text) + coach.WORD_NUM.findall(text)
        lines.append({"kind": kind, "seconds": round(dt, 2), "passed": not bad and bool(text), "text": text})
        secs.append(dt)
    _, long_s, ttft, tps, n = chat(pipe, tok, None, "Explain in about 150 words why good posture matters when studying.", 200)
    secs.sort()
    print(json.dumps({
        "model": Path(model_dir).name, "device": device, "load_s": round(load_s, 1),
        "line_median_s": round(secs[len(secs) // 2], 2), "line_max_s": round(secs[-1], 2),
        "passed": sum(x["passed"] for x in lines), "of": len(lines),
        "long_answer": {"tokens": n, "seconds": round(long_s, 1), "first_token_s": round(ttft, 2), "tokens_per_s": round(tps, 1)},
        "lines": lines,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2].upper())
