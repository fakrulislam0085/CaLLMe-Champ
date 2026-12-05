"""LabelGuard - the reading part.

The local vision-language model (LM Studio, on this laptop) only TRANSCRIBES
the label. It never decides anything: allergens.py and check.py do that.

Standard library only (urllib). Nothing leaves 127.0.0.1.
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import time
import urllib.error
import urllib.request

from PIL import Image, ImageOps

# 127.0.0.1, never "localhost" (name lookup costs ~2 s on Windows here).
LM_URL = os.environ.get("LABELGUARD_LM_URL", "http://127.0.0.1:1234/v1/chat/completions")
DEFAULT_MODEL = os.environ.get("LABELGUARD_MODEL", "qwen3-vl-4b-instruct")
TIMEOUT_S = float(os.environ.get("LABELGUARD_TIMEOUT", "120"))
JPEG_QUALITY = 90

# no system proxy for a local call
_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}))

_SYSTEM = ("You are a careful label reader. You copy printed text exactly as it is printed. "
           "You never translate, summarise, correct, complete or guess.")

_READ_PROMPT = (
    "This is a photo of a food package.\n"
    "Copy WORD FOR WORD the ingredients list and any allergen statement "
    "(for example \"Contains ...\", \"May contain traces of ...\") exactly as printed, "
    "in the original language. Do not translate. Do not add anything that is not printed. "
    "Do not guess words you cannot read.\n"
    "If the same list is printed in several languages, copy only one language, completely.\n"
    "If no ingredients list is legible in the photo, answer readable=false with an empty text."
)

_READ_SCHEMA = {
    "type": "object",
    "properties": {
        "readable": {"type": "boolean"},
        "text": {"type": "string"},
    },
    "required": ["readable", "text"],
    "additionalProperties": False,
}

_SECOND_SCHEMA = {
    "type": "object",
    "properties": {
        "found": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["found"],
    "additionalProperties": False,
}


def _to_image(img) -> Image.Image:
    if isinstance(img, Image.Image):
        im = img
    elif isinstance(img, (str, os.PathLike)):
        im = Image.open(img)
    else:  # numpy array or similar
        im = Image.fromarray(img)
    try:
        im = ImageOps.exif_transpose(im)      # phone photos: respect rotation
    except Exception:
        pass
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


def encode_image(img, max_side: int = 896):
    """Downscale so the longest side <= max_side (never upscale), JPEG, base64.
    Returns (data_url, (width, height))."""
    im = _to_image(img)
    w, h = im.size
    longest = max(w, h)
    if max_side and longest > max_side:
        scale = max_side / float(longest)
        im = im.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="JPEG", quality=JPEG_QUALITY)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode("ascii"), im.size


def _call(model: str, prompt: str, data_url: str, schema_name: str, schema: dict, max_tokens: int) -> dict:
    """One chat completion. Raises on transport errors; the callers catch."""
    body = {
        "model": model,
        "temperature": 0,
        "max_tokens": int(max_tokens),
        "stream": False,
        "messages": [
            {"role": "system", "content": _SYSTEM},
            {"role": "user", "content": [
                {"type": "text", "text": prompt},
                {"type": "image_url", "image_url": {"url": data_url}},
            ]},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": schema_name, "strict": True, "schema": schema},
        },
    }
    req = urllib.request.Request(
        LM_URL, data=json.dumps(body).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    with _OPENER.open(req, timeout=TIMEOUT_S) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _describe_error(exc: Exception) -> str:
    if isinstance(exc, urllib.error.HTTPError):
        try:
            detail = exc.read().decode("utf-8", "replace")[:300]
        except Exception:
            detail = ""
        return f"model server answered HTTP {exc.code}: {detail}".strip()
    if isinstance(exc, urllib.error.URLError):
        return f"cannot reach the local model server at {LM_URL} ({exc.reason}). Is LM Studio's server running?"
    if isinstance(exc, TimeoutError):
        return f"the local model did not answer within {TIMEOUT_S:.0f} s"
    return f"{type(exc).__name__}: {exc}"


def _salvage_text(raw: str) -> str:
    """Pull whatever is inside "text": "... out of cut-off JSON."""
    m = re.search(r'"text"\s*:\s*"((?:[^"\\]|\\.)*)', raw or "", flags=re.S)
    if not m:
        return ""
    frag = re.sub(r"\\u[0-9a-fA-F]{0,3}$", "", m.group(1))   # half an escape at the cut
    frag = re.sub(r"\\$", "", frag)
    try:
        return json.loads('"' + frag + '"')
    except Exception:
        return frag.replace('\\"', '"').replace("\\n", "\n").replace("\\\\", "\\")


def _usage(resp: dict):
    u = resp.get("usage") or {}
    return int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0)


def read_label(img, max_side: int = 896, model: str = DEFAULT_MODEL, max_tokens: int = 500) -> dict:
    """Ask the local VLM to transcribe the ingredients + allergen statement.
    Never raises on model / server errors: returns readable False with "error" set."""
    out = {"readable": False, "text": "", "truncated": False, "seconds": 0.0,
           "prompt_tokens": 0, "completion_tokens": 0, "max_side": int(max_side),
           "model": model, "error": None, "image_size": None}
    t0 = time.perf_counter()
    try:
        data_url, size = encode_image(img, max_side)
        out["image_size"] = list(size)
    except Exception as exc:
        out["error"] = f"cannot open the image ({type(exc).__name__}: {exc})"
        out["seconds"] = round(time.perf_counter() - t0, 3)
        return out
    try:
        resp = _call(model, _READ_PROMPT, data_url, "label", _READ_SCHEMA, max_tokens)
        out["prompt_tokens"], out["completion_tokens"] = _usage(resp)
        choice = (resp.get("choices") or [{}])[0]
        raw = ((choice.get("message") or {}).get("content")) or ""
        if choice.get("finish_reason") == "length":
            out["truncated"] = True
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("not a JSON object")
            out["text"] = str(data.get("text") or "").strip()
            out["readable"] = bool(data.get("readable")) and bool(out["text"])
        except Exception:
            # cut-off or broken JSON: keep what we can, and say so
            out["truncated"] = True
            out["text"] = _salvage_text(raw).strip()
            out["readable"] = bool(out["text"])
    except Exception as exc:
        out["error"] = _describe_error(exc)
        out["readable"] = False
    out["seconds"] = round(time.perf_counter() - t0, 3)
    return out


def second_look(img, words: list, max_side: int = 896, model: str = DEFAULT_MODEL) -> dict:
    """A targeted re-read, used ONLY when we are about to say "nothing found"."""
    out = {"found": [], "seconds": 0.0, "prompt_tokens": 0, "completion_tokens": 0,
           "error": None, "words": list(words or [])}
    t0 = time.perf_counter()
    prompt = (
        "Look at this food label again. Is any of these words, or a translation of them, "
        "printed anywhere on this label?\n"
        "Words: " + ", ".join(out["words"]) + "\n"
        "Quote exactly what is printed, with the two or three words around it. "
        "Only quote text you can actually see printed in the photo. "
        "If none of them is printed, return an empty list."
    )
    try:
        data_url, _ = encode_image(img, max_side)
        resp = _call(model, prompt, data_url, "second_look", _SECOND_SCHEMA, 160)
        out["prompt_tokens"], out["completion_tokens"] = _usage(resp)
        choice = (resp.get("choices") or [{}])[0]
        raw = ((choice.get("message") or {}).get("content")) or ""
        try:
            data = json.loads(raw)
            found = data.get("found") if isinstance(data, dict) else []
        except Exception:
            # cut-off JSON: keep the complete quoted strings
            found = [json.loads('"' + s + '"') for s in re.findall(r'"((?:[^"\\]|\\.)*)"', raw)
                     if s != "found"]
        out["found"] = [str(s).strip() for s in (found or []) if str(s).strip()][:12]
    except Exception as exc:
        out["error"] = _describe_error(exc)
    out["seconds"] = round(time.perf_counter() - t0, 3)
    return out


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("usage: python reader.py <photo>")
        raise SystemExit(2)
    print(json.dumps(read_label(sys.argv[1]), ensure_ascii=False, indent=2))
