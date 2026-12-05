"""LabelGuard - the verdict.

verdict() is pure code: it takes what the model read and the user's allergen
profile and decides contains / traces / none_found / retake, with reasons.
check_photo() runs the whole pipeline on one photo.
"""
from __future__ import annotations

import re
import time

from allergens import (ALLERGENS, MAIN_KEYWORDS, _dedup, _normalise, custom_synonyms,
                       find_allergens, find_allergens_quoted, find_custom_quoted, find_custom_split)
from reader import DEFAULT_MODEL, _to_image, read_label, second_look

MIN_TEXT_CHARS = 25
_MARKER = re.compile(r"ingredi|ingr\.|zutaten|inhaltsstoffe|contiene|contains|enthalt|contient|allergen")

TITLES = {
    "contains": "NOT SAFE FOR YOU",
    "traces": "MAY CONTAIN TRACES",
    "none_found": "NONE OF YOUR ALLERGENS FOUND",
    "retake": "CAN'T READ IT",
}
SPOKEN_NONE = "I found none of your allergens in what I could read. Check the label yourself if in doubt."
SPOKEN_RETAKE = "I can't read this label. Take a closer photo of the ingredients."


def label_of(key: str) -> str:
    """Plain name of a hit: an EU-14 key -> its label; a custom trigger -> the user's own word."""
    return ALLERGENS[key]["label"].lower() if key in ALLERGENS else str(key)


def _names(keys) -> str:
    names = [label_of(k) for k in keys]
    if len(names) <= 1:
        return "".join(names)
    return ", ".join(names[:-1]) + " and " + names[-1]


def _ordered(d: dict) -> dict:
    return {k: d[k] for k in ALLERGENS if k in d}


def _clean_custom(custom) -> list:
    return [str(w).strip() for w in (custom or []) if str(w).strip()]


def _merge(eu: dict, extra: dict, skip=()) -> dict:
    """EU-14 hits first (fixed order), then the user's own triggers, keyed by the user's word."""
    out = dict(eu)
    for k, words in extra.items():
        if k not in skip:
            out[k] = _dedup(out.get(k, []) + list(words))
    return out


def verdict(read: dict, profile: list, second: dict | None = None, custom: list | None = None) -> dict:
    """Decide the status from a read_label() result. No model involved.

    custom: optional list of the user's own trigger words outside the EU 14
    (e.g. ["eggplant"]). None = the 14 allergens only."""
    profile = [k for k in ALLERGENS if k in set(profile or [])]
    custom = _clean_custom(custom)
    text = str(read.get("text") or "").strip()
    out = {"status": "retake", "title": TITLES["retake"], "spoken": SPOKEN_RETAKE,
           "hits": {}, "traces": {}, "other": [], "claims": [], "reasons": []}

    # ---- can we trust the read at all? --------------------------------------
    if read.get("error"):
        out["reasons"].append(f"The reader failed: {read['error']}")
        return out
    if not read.get("readable"):
        out["reasons"].append("The reader found no legible ingredient list in the photo.")
        return out
    if len(text) < MIN_TEXT_CHARS:
        out["reasons"].append(f"Only {len(text)} characters were read; too short to be an ingredient list.")
        return out
    norm, _ = _normalise(text)
    if not _MARKER.search(norm) and text.count(",") < 2:
        out["reasons"].append("What was read does not look like an ingredient list "
                              "(no 'ingredients' word and fewer than 2 commas).")
        return out

    # ---- deterministic matching --------------------------------------------
    found = find_allergens(text)
    own = find_custom_split(text, custom) if custom else {"contains": {}, "traces": {}}
    own_keys = set(own["contains"]) | set(own["traces"])
    hits = _merge(_ordered({k: v for k, v in found["contains"].items() if k in profile}), own["contains"])
    traces = _merge(_ordered({k: v for k, v in found["traces"].items() if k in profile and k not in hits}),
                    own["traces"], skip=hits)
    out["claims"] = found["claims"]
    out["other"] = [k for k in ALLERGENS
                    if k not in profile and (k in found["contains"] or k in found["traces"])]
    truncated = bool(read.get("truncated"))

    if not profile and not custom:
        out["reasons"].append("No allergens are ticked, so there is nothing to check against.")

    if truncated and not hits and not traces:
        out["reasons"].append("I could only read part of the label")
        return out

    if not hits and second is not None:
        if second.get("error"):
            out["reasons"].append(f"The second look failed ({second['error']}); the result rests on one read.")
        else:
            quotes = [str(q) for q in (second.get("found") or [])]
            joined = " . ".join(quotes)
            # A quote is evidence the word is printed, so negation is OFF here: a quote like
            # "senza zucchero e nocciole" must count the nuts. One exception, so that every
            # gluten-free product does not turn NOT SAFE: when the first read already saw the word
            # only inside a "free from" claim, and the quote itself is that claim ("Senza glutine"),
            # the quote adds nothing new and is not counted.
            f2 = find_allergens_quoted(joined)
            own2 = find_custom_quoted(joined, custom) if custom else {"contains": {}, "traces": {}}
            plain = find_allergens_quoted(text)
            as_claim = set(plain["contains"]) - set(found["contains"]) - set(found["traces"])
            f2_neg = find_allergens(joined)
            for k in as_claim - set(f2_neg["contains"]) - set(f2_neg["traces"]):
                f2["contains"].pop(k, None)
            if custom:
                own_plain = find_custom_quoted(text, custom)
                own_claim = set(own_plain["contains"]) - own_keys
                own2_neg = find_custom_split(joined, custom)
                for k in own_claim - set(own2_neg["contains"]) - set(own2_neg["traces"]):
                    own2["contains"].pop(k, None)
            own_keys |= set(own2["contains"]) | set(own2["traces"])
            hits2 = _merge(_ordered({k: v for k, v in f2["contains"].items() if k in profile}),
                           own2["contains"])
            traces2 = _merge(_ordered({k: v for k, v in f2["traces"].items()
                                       if k in profile and k not in hits2}), own2["traces"], skip=hits2)
            if hits2:
                hits = hits2
                out["reasons"].append("second look found: " + "; ".join(quotes))
            elif traces2 and not traces:
                traces = traces2
                out["reasons"].append("second look found: " + "; ".join(quotes))
            elif not traces:
                out["reasons"].append("A second, targeted look at the photo found none of your allergens either.")

    out["hits"], out["traces"] = hits, traces

    if hits:
        out["status"] = "contains"
        spoken = f"Not safe for you. This contains {_names(hits)}."
        if traces:
            spoken += f" It may also contain traces of {_names(traces)}."
        out["spoken"] = spoken
        for k, words in hits.items():
            out["reasons"].append(f"{_cap(k)}: the label says " + ", ".join(f'"{w}"' for w in words))
        for k, words in traces.items():
            out["reasons"].append(f"{_cap(k)} (traces): " + ", ".join(f'"{w}"' for w in words))
        if truncated:
            out["reasons"].append("I could only read part of the label; there may be more.")
    elif traces:
        out["status"] = "traces"
        out["spoken"] = f"Careful. This may contain traces of {_names(traces)}."
        for k, words in traces.items():
            out["reasons"].append(f"{_cap(k)} (traces): the label says "
                                  + ", ".join(f'"{w}"' for w in words))
        if truncated:
            out["reasons"].append("I could only read part of the label; take another photo to be sure.")
    else:
        out["status"] = "none_found"
        out["spoken"] = SPOKEN_NONE
        out["reasons"].append("None of your allergens' keywords appear in the text I read. "
                              "This is not a guarantee: a word may be missing from the photo or from my list.")
    if out["claims"]:
        out["reasons"].append("Claims on the label (not counted as ingredients): "
                              + ", ".join(f'"{c}"' for c in out["claims"]))
    out["title"] = TITLES[out["status"]]
    shown = hits if hits else traces
    if any(k in own_keys for k in shown):
        # one of the user's own triggers (outside the EU 14) is involved: name it in the title
        out["title"] += ": " + _names(shown)
    return out


def _cap(key: str) -> str:
    name = label_of(key)
    return name[:1].upper() + name[1:]


def second_look_words(profile: list, custom: list | None = None) -> list:
    """The few plain words the second look asks about: the ticked allergens' main
    keywords, plus the synonyms of the user's own triggers (at most 6 each)."""
    words = []
    for k in ALLERGENS:
        if k in set(profile or []):
            words.extend(MAIN_KEYWORDS.get(k, []))
    for w in _clean_custom(custom):
        words.extend(custom_synonyms(w)[:6])
    return _dedup(words)


def check_photo(img, profile: list, max_side: int = 896, model: str = DEFAULT_MODEL,
                double_check: bool = True, custom: list | None = None) -> dict:
    """Photo -> read_label -> verdict (-> second_look -> verdict). Never raises on model errors.
    custom: optional list of the user's own trigger words outside the EU 14."""
    t0 = time.perf_counter()
    try:
        img = _to_image(img)          # open / rotate once, reuse for the second look
    except Exception:
        pass                          # read_label reports the error
    read = read_label(img, max_side=max_side, model=model)
    out = verdict(read, profile, custom=custom)
    second = None
    calls = 1
    words = second_look_words(profile, custom)
    if out["status"] == "none_found" and double_check and words:
        second = second_look(img, words, max_side=max_side, model=model)
        calls = 2
        out = verdict(read, profile, second, custom=custom)
    tokens_in = int(read.get("prompt_tokens") or 0) + int((second or {}).get("prompt_tokens") or 0)
    tokens_out = int(read.get("completion_tokens") or 0) + int((second or {}).get("completion_tokens") or 0)
    out.update({
        "read": read,
        "second": second,
        "total_seconds": round(time.perf_counter() - t0, 3),
        "total_tokens": tokens_in + tokens_out,
        "tokens_in": tokens_in,
        "tokens_out": tokens_out,
        "model_calls": calls,
    })
    return out


if __name__ == "__main__":
    import json
    import sys
    if len(sys.argv) < 2:
        print("usage: python check.py <photo> [allergen ...]   e.g. python check.py label.jpg milk nuts")
        raise SystemExit(2)
    prof = sys.argv[2:] or ["milk", "nuts", "gluten"]
    print(json.dumps(check_photo(sys.argv[1], prof), ensure_ascii=False, indent=2))
