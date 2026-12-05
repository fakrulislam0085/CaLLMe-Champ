"""OpenAI-compatible client for the local LM Studio server, with a token ledger.
Every call is counted, so efficiency reports cover ALL LLM calls. No remote fallback."""
import time
import requests

BASE = "http://127.0.0.1:1234/v1"  # 127.0.0.1, not localhost (IPv6 fallback cost ~2 s on Arif's Windows box)
LEDGER = {"calls": 0, "prompt": 0, "completion": 0, "errors": 0, "llm_ms": 0.0}


def snapshot():
    return dict(LEDGER)


def delta(before):
    return {k: round(LEDGER[k] - before[k], 1) if k == "llm_ms" else LEDGER[k] - before[k] for k in LEDGER}


def loaded_model(timeout=3):
    """Return the id of the first loaded model; raise with an actionable message otherwise."""
    try:
        r = requests.get(f"{BASE}/models", timeout=timeout)
        r.raise_for_status()
        data = r.json().get("data", [])
    except requests.RequestException as e:
        raise RuntimeError(f"LM Studio server not reachable at {BASE}: {e}") from e
    if not data:
        raise RuntimeError("LM Studio is up but no model is loaded")
    return data[0]["id"]


def chat(messages, model=None, max_tokens=200, temperature=0.0, timeout=30, response_format=None):
    """One chat completion. Returns {text, prompt_tokens, completion_tokens, ms, tok_per_s}. Raises on failure."""
    body = {"model": model or loaded_model(), "messages": messages, "max_tokens": max_tokens,
            "temperature": temperature}
    if response_format:
        body["response_format"] = response_format
    t = time.perf_counter()
    LEDGER["calls"] += 1
    try:
        r = requests.post(f"{BASE}/chat/completions", json=body, timeout=timeout)
        r.raise_for_status()
        j = r.json()
    except Exception:
        LEDGER["errors"] += 1
        LEDGER["llm_ms"] += (time.perf_counter() - t) * 1000
        raise
    ms = (time.perf_counter() - t) * 1000
    u = j.get("usage") or {}
    p, c = u.get("prompt_tokens", 0), u.get("completion_tokens", 0)
    LEDGER["prompt"] += p; LEDGER["completion"] += c; LEDGER["llm_ms"] += ms
    return {"text": j["choices"][0]["message"]["content"], "prompt_tokens": p, "completion_tokens": c,
            "ms": round(ms, 1), "tok_per_s_e2e": round(c / (ms / 1000), 1) if c and ms else None,
            "model": body["model"]}
