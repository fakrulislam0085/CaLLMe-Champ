"""One-shot semantic target selection (acquisition path only; never in the real-time loop).

Two selectors, both return (candidate_index | None, info). None = refuse to guess -> manual choice.
  pick_vlm       local OpenAI-compatible server (LM Studio :1234, Ollama :11434) with an image-capable model.
                 Untested against a real VLM unless info["model"] is set by an actual run. Mock-server tests only.
  pick_heuristic NO model: parses the phrase (colour / ordinal / left-right-near-far) and matches against
                 crop colour (HSV) and box geometry. Deterministic; abstains on ties or unknown words.
"""
from __future__ import annotations

import base64
import json
import os
import time

import cv2
import numpy as np
import requests

ENDPOINTS = [u for u in os.environ.get("REACH_VLM_URLS", "http://127.0.0.1:1234/v1,http://127.0.0.1:11434/v1").split(",") if u]
VLM_HINTS = ("vl", "llava", "smolvlm", "gemma-3", "gemma3", "pixtral", "moondream", "minicpm-v", "internvl", "bakllava", "qwen2.5-vl", "qwen3-vl")
TIMEOUT_S = float(os.environ.get("REACH_VLM_TIMEOUT", "20"))

# ---- phrases (no model) ------------------------------------------------------
HUES = {  # OpenCV hue 0-179
    "red": [(0, 8), (172, 179)], "orange": [(9, 20)], "yellow": [(21, 35)], "green": [(36, 85)],
    "blue": [(95, 130)], "purple": [(131, 160)], "pink": [(161, 171)],
}
ORDINALS = {"first": 0, "second": 1, "third": 2, "fourth": 3, "1st": 0, "2nd": 1, "3rd": 2, "4th": 3}
SPATIAL = {"left": "x", "leftmost": "x", "right": "-x", "rightmost": "-x", "top": "y", "far": "y", "back": "y",
           "bottom": "-y", "near": "-y", "front": "-y", "closest": "-y", "nearest": "-y", "largest": "-area", "biggest": "-area",
           "smallest": "area"}
NUM = {"one": 0, "two": 1, "three": 2, "four": 3}


def parse_phrase(text: str) -> dict:
    words = [w.strip(".,!?;:").lower() for w in (text or "").split()]
    out = {"colors": [w for w in words if w in HUES or w in ("white", "black", "gray", "grey")],
           "ordinal": next((ORDINALS[w] for w in words if w in ORDINALS), None),
           "spatial": next((SPATIAL[w] for w in words if w in SPATIAL), None),
           "candidate_number": None}
    for i, w in enumerate(words):
        if w in ("number", "candidate", "no") and i + 1 < len(words):
            n = words[i + 1]
            out["candidate_number"] = int(n) if n.isdigit() else NUM.get(n)
    out["recognized"] = bool(out["colors"] or out["ordinal"] is not None or out["spatial"] or out["candidate_number"] is not None)
    return out


def dominant_color(crop_bgr) -> str:
    h, w = crop_bgr.shape[:2]
    core = crop_bgr[int(h * .2):int(h * .8), int(w * .2):int(w * .8)]
    if core.size == 0:
        return "unknown"
    hsv = cv2.cvtColor(core, cv2.COLOR_BGR2HSV).reshape(-1, 3)
    s, v = hsv[:, 1], hsv[:, 2]
    n = len(hsv)
    if (v < 50).mean() > .5:
        return "black"
    sat = hsv[s > 70]
    if len(sat) < 0.2 * n:
        return "white" if np.median(v) > 170 else "gray"
    hue = np.median(sat[:, 0])
    for name, rngs in HUES.items():
        if any(a <= hue <= b for a, b in rngs):
            return name
    return "unknown"


def pick_heuristic(frame, cands, request):
    info = {"ok": False, "method": "heuristic (no model)", "latency_s": 0.0}
    t0 = time.perf_counter()
    p = parse_phrase(request)
    info["parsed"] = {k: p[k] for k in ("colors", "ordinal", "spatial", "candidate_number")}
    try:
        if not cands:
            info["error"] = "no candidates"; return None, info
        if not p["recognized"]:
            info["error"] = "phrase has no colour/ordinal/position word I can use"; return None, info
        idx = list(range(len(cands)))
        if p["candidate_number"] is not None:
            n = p["candidate_number"]
            if 0 <= n < len(cands):
                info.update(ok=True, reason="explicit candidate number"); return n, info
            info["error"] = "candidate number out of range"; return None, info
        if p["colors"]:
            cols = []
            for c in cands:
                x1, y1, x2, y2 = [int(v) for v in c["box"]]
                cols.append(dominant_color(frame[max(0, y1):y2, max(0, x1):x2]))
            info["candidate_colors"] = cols
            idx = [i for i in idx if cols[i] in p["colors"]]
            if not idx:
                info["error"] = f"no candidate looks {p['colors']}"; return None, info
        if p["ordinal"] is not None:   # ordinal counts left-to-right among remaining candidates
            order = sorted(idx, key=lambda i: cands[i]["box"][0])
            if p["ordinal"] >= len(order):
                info["error"] = "ordinal out of range"; return None, info
            idx = [order[p["ordinal"]]]
        if p["spatial"] and len(idx) > 1:
            def key(i):
                b = cands[i]["box"]; cx, cy, area = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, (b[2] - b[0]) * (b[3] - b[1])
                return {"x": cx, "-x": -cx, "y": cy, "-y": -cy, "area": area, "-area": -area}[p["spatial"]]
            idx = [min(idx, key=key)] if len(set(round(key(i), 1) for i in idx)) == len(idx) else idx
        if len(idx) != 1:
            info["error"] = f"{len(idx)} candidates still match - ambiguous"; return None, info
        info.update(ok=True, reason="phrase matched"); return idx[0], info
    finally:
        info["latency_s"] = round(time.perf_counter() - t0, 4)


# ---- VLM connector -----------------------------------------------------------
def contact_sheet(frame, cands, size=224):
    crops = []
    for i, c in enumerate(cands):
        x1, y1, x2, y2 = [int(v) for v in c["box"]]
        cr = cv2.resize(frame[max(0, y1):y2, max(0, x1):x2], (size, size))
        cv2.rectangle(cr, (0, 0), (46, 40), (255, 255, 255), -1)
        cv2.putText(cr, str(i), (8, 32), cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 0, 255), 3)
        crops.append(cr)
    return np.hstack(crops)


def discover(endpoint, timeout=2):
    """Return (model_id|None, all_ids). Picks an image-capable-looking model by name; no guess otherwise."""
    ids = [m["id"] for m in requests.get(f"{endpoint}/models", timeout=timeout).json().get("data", [])]
    vl = [i for i in ids if any(h in i.lower() for h in VLM_HINTS)]
    return (vl[0] if vl else None), ids


def validate_answer(txt, n):
    """Strict structured-answer validation. Returns (idx|None, info)."""
    try:
        j = json.loads(txt[txt.index("{"):txt.rindex("}") + 1])
    except Exception:
        return None, {"error": "not valid JSON"}
    cid = j.get("candidate_id")
    if not isinstance(cid, int) or isinstance(cid, bool) or not 0 <= cid < n:
        return None, {"error": f"candidate_id {cid!r} outside submitted set 0..{n - 1}"}
    if j.get("ambiguous") is not False:
        return None, {"error": "model reported ambiguity (or omitted flag)"}
    return cid, {"description": str(j.get("description", ""))[:120]}


def pick_vlm(frame, cands, request, endpoints=None, timeout=TIMEOUT_S):
    info = {"ok": False, "method": "vlm", "latency_s": 0.0}
    t0 = time.perf_counter()
    try:
        if len(cands) < 2:
            info["error"] = "need >= 2 candidates"; return None, info
        last = "no endpoint reachable"
        for ep in (endpoints or ENDPOINTS):
            try:
                model, ids = discover(ep)
            except Exception as e:
                last = f"{ep}: {type(e).__name__}"; continue
            if not model:
                last = f"{ep}: no image-capable model loaded (models: {ids[:5]})"; continue
            b64 = base64.b64encode(cv2.imencode(".jpg", contact_sheet(frame, cands))[1]).decode()
            prompt = (f"Image: numbered candidate crops 0..{len(cands) - 1}, left to right. User request: \"{request}\". "
                      'Choose the crop that matches. If unsure, set "ambiguous": true. '
                      'Reply ONLY JSON: {"candidate_id": <int>, "description": "<short>", "ambiguous": <bool>}')
            r = requests.post(f"{ep}/chat/completions", timeout=timeout, json={
                "model": model, "temperature": 0, "max_tokens": 120,
                "messages": [{"role": "user", "content": [{"type": "text", "text": prompt},
                             {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{b64}"}}]}]}).json()
            info.update(model=model, endpoint=ep, usage=r.get("usage"))
            idx, v = validate_answer(r["choices"][0]["message"]["content"], len(cands))
            info.update(v)
            if idx is None:
                return None, info
            info["ok"] = True
            return idx, info
        info["error"] = last
        return None, info
    except Exception as e:
        info["error"] = f"{type(e).__name__}: {e}"
        return None, info
    finally:
        info["latency_s"] = round(time.perf_counter() - t0, 3)


def choose(frame, cands, request):
    """VLM first (if a real one is up), else model-free phrase matcher, else None -> manual. Always labelled."""
    idx, info = pick_vlm(frame, cands, request)
    if idx is not None:
        return idx, info
    idx2, info2 = pick_heuristic(frame, cands, request)
    info2["vlm_attempt"] = info.get("error")
    return idx2, info2
