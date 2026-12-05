"""LabelGuard evaluation: runs every test photo through the real pipeline and measures it.

    python eval.py --config base_4b_full     # one config -> testset/results_base_4b_full.json
    python eval.py --config 4b_896 --limit 3 # smoke test on 3 photos (file gets a _limit3 suffix)
    python eval.py --report                  # print the comparison table from all results_*.json
    python eval.py --details 4b_896          # every miss, false alarm and retake of one config, with the transcript
    python eval.py --qc --config base_4b_full  # check the ground truth (dictionary vs truth, transcript vs OFF text)
    python eval.py --rescore                 # recompute allergens + metrics from the SAVED transcripts
                                             # (no model calls; use after the dictionary or truth.json changes)

Pipeline per photo:  reader.read_label (local VLM, LM Studio)  ->  allergens.find_allergens (plain code)
                     ->  check.verdict with a profile of all 14 allergens, no second look.

Nothing here is estimated: every number is measured in this run or computed from the saved rows.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TESTSET = HERE / "testset"

KEYS = ["gluten", "crustaceans", "eggs", "fish", "peanuts", "soy", "milk", "nuts",
        "celery", "mustard", "sesame", "sulphites", "lupin", "molluscs"]

MODEL_4B = "qwen3-vl-4b-instruct"
MODEL_2B = "qwen3-vl-2b-instruct"
CONFIGS = {
    "base_4b_full":  {"model": MODEL_4B, "max_side": 1600, "double": False, "note": "BASELINE: big image, same prompt"},
    "4b_896":        {"model": MODEL_4B, "max_side": 896,  "double": False, "note": "smaller image"},
    "4b_640":        {"model": MODEL_4B, "max_side": 640,  "double": False, "note": "smaller image"},
    "4b_448":        {"model": MODEL_4B, "max_side": 448,  "double": False, "note": "smallest image"},
    "2b_896":        {"model": MODEL_2B, "max_side": 896,  "double": False, "note": "smaller model"},
    "4b_896_double": {"model": MODEL_4B, "max_side": 896,  "double": True,
                      "note": "check_photo(double_check=True), profile = allergens NOT in the truth"},
}
ORDER = list(CONFIGS)


# ---------------------------------------------------------------- memory sampling
class MemSampler:
    """Samples memory of the LM Studio processes while a config runs.

    - RSS (normal RAM) with psutil, once per second.
    - GPU memory per process from the Windows counter "GPU Process Memory" (typeperf).
      On this laptop the GPU is built in, so GPU memory is taken from the same 16 GB of RAM.
    If a part cannot be measured, it is reported as None ("not measured"), never guessed.
    """

    NAMES = ("lm studio", "lms", "llama")

    def __init__(self) -> None:
        self.peak_rss = None
        self.peak_gpu = None
        self.samples = 0
        self._stop = threading.Event()
        self._thread = None
        self._tp = None
        self._csv = None
        self.pids: dict[int, str] = {}

    def _procs(self):
        import psutil
        out = []
        for p in psutil.process_iter(["name", "pid"]):
            n = (p.info.get("name") or "").lower()
            if any(k in n for k in self.NAMES):
                out.append(p)
        return out

    def _loop(self):
        import psutil
        while not self._stop.is_set():
            total = 0
            for p in self._procs():
                try:
                    total += p.memory_info().rss
                    self.pids[p.pid] = p.name()
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    pass
            if total:
                self.peak_rss = max(self.peak_rss or 0, total)
                self.samples += 1
            self._stop.wait(1.0)

    def start(self):
        try:
            import psutil  # noqa: F401
            self._thread = threading.Thread(target=self._loop, daemon=True)
            self._thread.start()
        except Exception:
            self._thread = None
        try:
            self._csv = Path(tempfile.gettempdir()) / f"labelguard_gpumem_{int(time.time())}.csv"
            self._tp = subprocess.Popen(
                ["typeperf", r"\GPU Process Memory(*)\Dedicated Usage", r"\GPU Process Memory(*)\Shared Usage",
                 "-si", "2", "-f", "CSV", "-o", str(self._csv), "-y"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            self._tp = None
        return self

    def stop(self) -> dict:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=3)
        if self._tp:
            try:
                self._tp.terminate()
                self._tp.wait(timeout=5)
            except Exception:
                pass
            self.peak_gpu = self._parse_gpu()
        mb = lambda b: None if b is None else round(b / 1024 / 1024)  # noqa: E731
        return {
            "peak_rss_mb": mb(self.peak_rss),
            "peak_gpu_mem_mb": mb(self.peak_gpu),
            "rss_samples": self.samples,
            "processes": sorted(set(self.pids.values())),
            "how": "RSS: psutil, sum over processes named LM Studio/lms/llama, 1 sample/s. "
                   "GPU memory: Windows counter 'GPU Process Memory' (dedicated + shared) for the same "
                   "process ids, 1 sample/2 s. Built-in GPU: this memory is part of the 16 GB system RAM.",
        }

    def _parse_gpu(self):
        try:
            with open(self._csv, newline="", encoding="utf-8", errors="replace") as f:
                rows = list(csv.reader(f))
            if len(rows) < 2:
                return None
            head = rows[0]
            cols = [i for i, h in enumerate(head) if any(f"pid_{pid}_" in h for pid in self.pids)]
            if not cols:
                return None
            peak = None
            for r in rows[1:]:
                tot, ok = 0.0, False
                for i in cols:
                    try:
                        tot += float(r[i])
                        ok = True
                    except (ValueError, IndexError):
                        pass
                if ok:
                    peak = max(peak or 0, tot)
            return peak
        except Exception:
            return None
        finally:
            try:
                self._csv.unlink(missing_ok=True)
            except Exception:
                pass


# ---------------------------------------------------------------- scoring
def predicted(found: dict) -> tuple[list[str], list[str]]:
    contains = sorted(k for k in (found.get("contains") or {}) if k in KEYS)
    traces = sorted(k for k in (found.get("traces") or {}) if k in KEYS and k not in contains)
    return contains, traces


def score_row(row: dict, item: dict) -> None:
    """Adds the per-photo comparison with the truth to a row (in place)."""
    tc, tt = set(item["truth_contains"]), set(item["truth_traces"])
    pc, pt = set(row.get("pred_contains") or []), set(row.get("pred_traces") or [])
    answered = row.get("status") != "retake" and not row.get("error")
    row["answered"] = answered
    if not answered:
        row.update(tp=[], fn=[], fn_silent=[], fp=[], fp_is_truth_trace=[], unanswered=sorted(tc),
                   traces_tp=[], traces_fn=[], traces_fp=[], fully_correct=False, fully_correct_with_traces=False)
        return
    row["tp"] = sorted(tc & pc)
    row["fn"] = sorted(tc - pc)                                  # missed as "contains"
    row["fn_silent"] = sorted(tc - pc - pt)                      # not mentioned at all: the dangerous case
    row["fp"] = sorted(pc - tc)                                  # false alarms
    row["fp_is_truth_trace"] = sorted((pc - tc) & tt)            # said "contains", label says "may contain"
    row["unanswered"] = []
    row["traces_tp"] = sorted(tt & (pt | pc))
    row["traces_fn"] = sorted(tt - pt - pc)
    row["traces_fp"] = sorted(pt - tt - tc)
    row["fully_correct"] = pc == tc
    row["fully_correct_with_traces"] = pc == tc and (pt - tc) == (tt - tc)


def pct(a: int, b: int):
    return None if b == 0 else round(100.0 * a / b, 1)


def p90(xs: list[float]):
    if not xs:
        return None
    s = sorted(xs)
    k = 0.9 * (len(s) - 1)
    lo, hi = int(k), min(int(k) + 1, len(s) - 1)
    return round(s[lo] + (s[hi] - s[lo]) * (k - lo), 2)


def _double_summary(rows: list[dict], items: dict) -> dict:
    """Extra numbers for the config that runs check_photo(double_check=True)."""
    d = [r for r in rows if "status_first_look" in r]
    if not d:
        return {}
    two = [r for r in d if r.get("model_calls") == 2]
    changed = [r for r in d if r.get("status") != r.get("status_first_look")]
    sec2 = [r["second_look"]["seconds"] for r in two if r.get("second_look")]
    tok2 = [(r["second_look"].get("prompt_tokens") or 0) + (r["second_look"].get("completion_tokens") or 0)
            for r in two if r.get("second_look")]
    return {"double": {
        "profile": "per photo: the allergens that are NOT in the truth, so the right answer is 'none_found'",
        "photos": len(d),
        "first_look_status_counts": {s: sum(1 for r in d if r.get("status_first_look") == s)
                                     for s in sorted({str(r.get("status_first_look")) for r in d})},
        "final_status_counts": {s: sum(1 for r in d if r.get("status") == s)
                                for s in sorted({str(r.get("status")) for r in d})},
        "second_looks_run": len(two),
        "second_look_seconds_median": round(statistics.median(sec2), 2) if sec2 else None,
        "second_look_seconds_mean": round(statistics.mean(sec2), 2) if sec2 else None,
        "second_look_tokens_mean": round(statistics.mean(tok2), 1) if tok2 else None,
        "verdicts_changed_by_second_look": [
            {"code": r["code"], "product": items[r["code"]]["name"], "from": r.get("status_first_look"),
             "to": r.get("status"), "second_found": (r.get("second_look") or {}).get("found")} for r in changed],
    }}


def summarise(rows: list[dict], items: dict) -> dict:
    n = len(rows)
    ans = [r for r in rows if r["answered"]]
    tp = sum(len(r["tp"]) for r in rows)
    fn = sum(len(r["fn"]) for r in rows)
    fns = sum(len(r["fn_silent"]) for r in rows)
    fp = sum(len(r["fp"]) for r in rows)
    fp_tr = sum(len(r["fp_is_truth_trace"]) for r in rows)
    un = sum(len(r["unanswered"]) for r in rows)
    ttp = sum(len(r["traces_tp"]) for r in rows)
    tfn = sum(len(r["traces_fn"]) for r in rows)
    tfp = sum(len(r["traces_fp"]) for r in rows)
    secs = [r["seconds"] for r in rows if isinstance(r.get("seconds"), (int, float)) and not r.get("error")]
    ptok = [r["prompt_tokens"] for r in rows if isinstance(r.get("prompt_tokens"), (int, float))]
    ctok = [r["completion_tokens"] for r in rows if isinstance(r.get("completion_tokens"), (int, float))]
    asecs = [r["seconds"] for r in ans if isinstance(r.get("seconds"), (int, float))]
    rsecs = [r["seconds"] for r in rows if not r["answered"] and isinstance(r.get("seconds"), (int, float))]
    clean = [r for r in rows if not items[r["code"]]["truth_contains"] and not items[r["code"]]["truth_traces"]]
    clean_alarm = [r for r in clean if r["answered"] and (r["pred_contains"] or r["pred_traces"])]

    def name(r):
        return items[r["code"]]["name"]

    return {
        "photos": n,
        "answered": len(ans),
        "retakes": sum(1 for r in rows if r.get("status") == "retake"),
        "errors": sum(1 for r in rows if r.get("error")),
        "retake_rate_pct": pct(sum(1 for r in rows if r.get("status") == "retake"), n),
        "truncated": sum(1 for r in rows if r.get("truncated")),
        "contains_pairs_in_truth": tp + fn + un,
        "tp": tp, "fn_missed": fn, "fn_silent": fns, "fp_false_alarms": fp,
        "fp_where_label_says_traces": fp_tr, "pairs_unanswered_retake": un,
        "recall_pct": pct(tp, tp + fn),                       # over answered photos
        "recall_incl_retakes_pct": pct(tp, tp + fn + un),      # a retake counts as "not found"
        "precision_pct": pct(tp, tp + fp),
        "traces_pairs_in_truth": ttp + tfn,
        "traces_found": ttp, "traces_missed": tfn, "traces_false_alarms": tfp,
        "fully_correct_pct": pct(sum(1 for r in rows if r["fully_correct"]), n),
        "fully_correct_with_traces_pct": pct(sum(1 for r in rows if r["fully_correct_with_traces"]), n),
        "clean_products": len(clean),
        "clean_products_with_any_alarm": len(clean_alarm),
        "seconds_median": round(statistics.median(secs), 2) if secs else None,
        "seconds_p90": p90(secs),
        "seconds_mean": round(statistics.mean(secs), 2) if secs else None,
        # a "retake" answer is short and fast, so the time of ANSWERED photos is reported on its own
        "seconds_median_answered": round(statistics.median(asecs), 2) if asecs else None,
        "seconds_p90_answered": p90(asecs),
        "seconds_median_retake": round(statistics.median(rsecs), 2) if rsecs else None,
        "seconds_total": round(sum(secs), 1) if secs else None,
        "prompt_tokens_mean": round(statistics.mean(ptok), 1) if ptok else None,
        "completion_tokens_mean": round(statistics.mean(ctok), 1) if ctok else None,
        "tokens_per_photo_mean": round(statistics.mean(ptok) + statistics.mean(ctok), 1) if ptok and ctok else None,
        "model_calls_mean": round(statistics.mean([r.get("model_calls", 1) for r in rows]), 2) if rows else None,
        "missed_list": [{"code": r["code"], "product": name(r), "allergen": a, "silent": a in r["fn_silent"]}
                        for r in rows for a in r["fn"]],
        "false_alarm_list": [{"code": r["code"], "product": name(r), "allergen": a,
                              "label_says_traces": a in r["fp_is_truth_trace"]} for r in rows for a in r["fp"]],
        "traces_missed_list": [{"code": r["code"], "product": name(r), "allergen": a}
                               for r in rows for a in r["traces_fn"]],
        "traces_false_alarm_list": [{"code": r["code"], "product": name(r), "allergen": a}
                                    for r in rows for a in r["traces_fp"]],
        "retake_list": [{"code": r["code"], "product": name(r), "error": r.get("error")}
                        for r in rows if not r["answered"]],
        **_double_summary(rows, items),
    }


# ---------------------------------------------------------------- running
def load_truth() -> list[dict]:
    return json.loads((TESTSET / "truth.json").read_text(encoding="utf-8"))


def lm_loaded_models() -> list[str]:
    try:
        out = subprocess.run(["lms", "ps"], capture_output=True, text=True, timeout=30,
                             encoding="utf-8", errors="replace").stdout
        return [ln.split()[0] for ln in out.splitlines() if ln.strip() and "qwen" in ln.split()[0].lower()]
    except Exception:
        return []


def server_requests_between(a: dt.datetime, b: dt.datetime):
    """How many chat requests the LM Studio server logged between two moments (None if the log is not found).
    Used to see whether ANOTHER program was using the model while we were timing it."""
    import re
    try:
        root = Path.home() / ".lmstudio" / "server-logs"
        logs = sorted(root.glob("*/*.log"), key=lambda q: q.stat().st_mtime)
        if not logs:
            return None
        n = 0
        rx = re.compile(r"\[(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)\]\[DEBUG\] Received request: POST to /v1/chat/completions")
        for log in logs[-2:]:
            with open(log, encoding="utf-8", errors="replace") as f:
                for ln in f:
                    if "Received request: POST to /v1/chat/completions" not in ln:
                        continue
                    m = rx.match(ln)
                    if m and a <= dt.datetime.fromisoformat(m.group(1)) <= b:
                        n += 1
        return n
    except Exception:
        return None


def run_one(item: dict, cfg: dict) -> dict:
    import allergens
    import check
    import reader
    img = str(TESTSET / item["image"])
    row: dict = {"code": item["code"], "status": None, "pred_contains": [], "pred_traces": [],
                 "seconds": None, "prompt_tokens": None, "completion_tokens": None,
                 "truncated": None, "error": None, "transcript": "", "model_calls": 1}
    profile_not_truth = [k for k in KEYS if k not in item["truth_contains"] and k not in item["truth_traces"]]
    t0 = time.perf_counter()
    try:
        if cfg["double"]:
            v = check.check_photo(img, profile_not_truth, max_side=cfg["max_side"], model=cfg["model"],
                                  double_check=True)
            row["wall_seconds"] = round(time.perf_counter() - t0, 3)
            row["status"] = v.get("status")
            row["seconds"] = v.get("total_seconds")
            row["total_tokens"] = v.get("total_tokens")
            row["model_calls"] = v.get("model_calls")
            row["profile"] = profile_not_truth
            read = v.get("read") or {}
            second = v.get("second")
            row["prompt_tokens"] = v.get("tokens_in")
            row["completion_tokens"] = v.get("tokens_out")
            row["truncated"] = read.get("truncated")
            row["readable"] = read.get("readable")
            row["error"] = read.get("error")
            row["read_seconds"] = read.get("seconds")
            row["status_first_look"] = check.verdict(read, profile_not_truth, None).get("status")
            row["second_look"] = None if second is None else {
                "seconds": second.get("seconds"), "found": second.get("found"), "error": second.get("error"),
                "prompt_tokens": second.get("prompt_tokens"), "completion_tokens": second.get("completion_tokens")}
            row["reasons"] = v.get("reasons")
            text = read.get("text") or ""
            row["transcript"] = text
            found = allergens.find_allergens(text) if text else {"contains": {}, "traces": {}}
            row["pred_contains"], row["pred_traces"] = predicted(found)
            return row
        read = reader.read_label(img, max_side=cfg["max_side"], model=cfg["model"], max_tokens=500)
        row["wall_seconds"] = round(time.perf_counter() - t0, 3)
        text = read.get("text") or ""
        row.update(seconds=read.get("seconds"), prompt_tokens=read.get("prompt_tokens"),
                   completion_tokens=read.get("completion_tokens"), truncated=read.get("truncated"),
                   error=read.get("error"), transcript=text, readable=read.get("readable"))
        found = allergens.find_allergens(text)
        row["pred_contains"], row["pred_traces"] = predicted(found)
        row["found_words"] = {"contains": found.get("contains"), "traces": found.get("traces"),
                              "claims": found.get("claims")}
        row["status"] = check.verdict(read, KEYS, None).get("status")
        # what one look says for the profile used by the "double" config (allergens NOT in the truth)
        row["status_profile_not_in_truth"] = check.verdict(read, profile_not_truth, None).get("status")
    except Exception as e:  # keep going; the error is part of the result
        row["wall_seconds"] = round(time.perf_counter() - t0, 3)
        row["error"] = f"{type(e).__name__}: {e}"
    return row


def run_config(name: str, limit: int | None, model_override: str | None) -> Path:
    cfg = dict(CONFIGS[name])
    if model_override:
        cfg["model"] = model_override
    truth = load_truth()
    if limit:
        truth = truth[:limit]
    items = {t["code"]: t for t in truth}
    print(f"== {name}: {cfg['model']} max_side={cfg['max_side']} double={cfg['double']} on {len(truth)} photos", flush=True)

    # one warm-up call, not counted (first call after a load is slower)
    warm = run_one(truth[0], {**cfg, "double": False})
    print(f"   warm-up: {warm.get('seconds')} s, error={warm.get('error')}", flush=True)

    sampler = MemSampler().start()
    t_begin = dt.datetime.now()
    started = t_begin.isoformat(timespec="seconds")
    rows = []
    t0 = time.perf_counter()
    for i, item in enumerate(truth, 1):
        stamp = dt.datetime.now().isoformat(timespec="seconds")
        row = run_one(item, cfg)
        row["started"] = stamp
        score_row(row, item)
        rows.append(row)
        print(f"   {i:>2}/{len(truth)} {item['code']:<14} {str(row['status']):<10} {row['seconds']}s "
              f"contains={row['pred_contains']} missed={row['fn']} false={row['fp']}"
              + (f" ERROR {row['error']}" if row.get("error") else ""), flush=True)
    wall = round(time.perf_counter() - t0, 1)
    mem = sampler.stop()
    t_finish = dt.datetime.now()
    time.sleep(1.5)                       # let the server flush its log
    seen = server_requests_between(t_begin.replace(microsecond=0), t_finish + dt.timedelta(seconds=1))
    mine = sum(int(r.get("model_calls") or 1) for r in rows)

    out = {
        "config": name, **cfg, "started": started, "wall_seconds_total": wall,
        "warmup_seconds": warm.get("seconds"),
        "server_requests_seen": seen, "own_requests": mine,
        "other_requests_during_run": None if seen is None else max(0, seen - mine),
        "models_loaded_at_end": lm_loaded_models(),
        "memory": mem,
        "summary": summarise(rows, items),
        "rows": rows,
    }
    suffix = f"_limit{limit}" if limit else ""
    path = TESTSET / f"results_{name}{suffix}.json"
    path.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    s = out["summary"]
    print(f"   -> {path.name}: median {s['seconds_median']} s, recall {s['recall_pct']}%, precision {s['precision_pct']}%, "
          f"missed {s['fn_missed']}, false alarms {s['fp_false_alarms']}, retakes {s['retakes']}, "
          f"peak RSS {mem['peak_rss_mb']} MB, peak GPU mem {mem['peak_gpu_mem_mb']} MB, "
          f"other programs' requests during the run: {out['other_requests_during_run']}, "
          f"models loaded at the end: {out['models_loaded_at_end']}", flush=True)
    return path


def rescore() -> None:
    """Recompute allergens and metrics from the saved transcripts (no model call)."""
    import allergens
    import check
    truth = load_truth()
    items = {t["code"]: t for t in truth}
    for path in sorted(TESTSET.glob("results_*.json")):
        if "_limit" in path.name:
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        for row in data["rows"]:
            item = items.get(row["code"])
            if item is None:
                continue
            if not data.get("double"):
                found = allergens.find_allergens(row.get("transcript") or "")
                row["pred_contains"], row["pred_traces"] = predicted(found)
                row["found_words"] = {"contains": found.get("contains"), "traces": found.get("traces"),
                                      "claims": found.get("claims")}
                read = {"readable": row.get("readable", bool(row.get("transcript"))), "text": row.get("transcript") or "",
                        "truncated": row.get("truncated"), "error": row.get("error"),
                        "seconds": row.get("seconds"), "prompt_tokens": row.get("prompt_tokens"),
                        "completion_tokens": row.get("completion_tokens")}
                try:
                    row["status"] = check.verdict(read, KEYS, None).get("status")
                except Exception as e:
                    row["rescore_error"] = f"{type(e).__name__}: {e}"
            score_row(row, item)
        data["rows"] = [r for r in data["rows"] if r["code"] in items]
        data["summary"] = summarise(data["rows"], items)
        data["rescored"] = dt.datetime.now().isoformat(timespec="seconds")
        path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"rescored {path.name}")


def _words(text: str) -> set[str]:
    import re
    import unicodedata
    t = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z]{4,}", t)}


def qc(config: str | None) -> None:
    """Quality check of the ground truth. No model call.

    1. Runs the dictionary on the ingredients text stored on Open Food Facts and lists every
       disagreement with the truth (so a person can look and decide who is right).
    2. With --config: compares each transcript with the OFF text (share of OFF words found in the
       transcript). A low share flags a photo that shows something else than the OFF text.
    """
    import allergens
    truth = load_truth()
    out = {"dictionary_vs_truth": [], "photo_vs_off_text": []}
    print("## Dictionary on the OFF ingredients text vs truth")
    for t in truth:
        f = allergens.find_allergens(t["ingredients_text"].replace("_", ""))
        pc, pt = predicted(f)
        tc, tt = set(t["truth_contains"]), set(t["truth_traces"])
        d = {"code": t["code"], "name": t["name"],
             "dict_only_contains": sorted(set(pc) - tc), "truth_only_contains": sorted(tc - set(pc)),
             "dict_only_traces": sorted(set(pt) - tt - tc), "truth_only_traces": sorted(tt - set(pt) - set(pc)),
             "dict_words": {"contains": f["contains"], "traces": f["traces"]}}
        if d["dict_only_contains"] or d["truth_only_contains"] or d["dict_only_traces"] or d["truth_only_traces"]:
            out["dictionary_vs_truth"].append(d)
            print(f"- {t['code']} {t['name']}: dict-only contains {d['dict_only_contains']}, truth-only contains "
                  f"{d['truth_only_contains']}, dict-only traces {d['dict_only_traces']}, truth-only traces "
                  f"{d['truth_only_traces']}\n    words: {d['dict_words']}\n    text: {t['ingredients_text'][:600]}")
    if config:
        path = TESTSET / f"results_{config}.json"
        rows = {r["code"]: r for r in json.loads(path.read_text(encoding="utf-8"))["rows"]}
        print(f"\n## Transcript ({config}) vs OFF text: share of OFF words (4+ letters) found in the transcript")
        for t in truth:
            r = rows.get(t["code"])
            if not r:
                continue
            a, b = _words(t["ingredients_text"]), _words(r.get("transcript") or "")
            share = round(100 * len(a & b) / len(a)) if a else None
            out["photo_vs_off_text"].append({"code": t["code"], "name": t["name"], "share_pct": share,
                                             "status": r.get("status")})
            flag = "  <-- LOOK" if share is not None and share < 60 else ""
            print(f"- {t['code']} {share}% {r.get('status')} {t['name'][:50]}{flag}")
    (TESTSET / "qc.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


def details(config: str) -> None:
    """Every missed allergen, false alarm and retake of one config, with the transcript snippet."""
    import unicodedata
    d = json.loads((TESTSET / f"results_{config}.json").read_text(encoding="utf-8"))
    items = {t["code"]: t for t in load_truth()}

    def snippet(text: str, word: str | None) -> str:
        flat = " ".join((text or "").split())
        if not flat:
            return "(empty transcript)"
        if word:
            i = unicodedata.normalize("NFC", flat).lower().find(word.lower())
            if i >= 0:
                return ("..." if i > 60 else "") + flat[max(0, i - 60): i + len(word) + 60] + "..."
        return flat[:200] + ("..." if len(flat) > 200 else "")

    print(f"### {config}: missed allergens")
    for r in d["rows"]:
        for a in r["fn"]:
            how = "said 'may contain' instead" if a not in r["fn_silent"] else "NOT mentioned at all"
            print(f"- {r['code']} {items[r['code']]['name']} — **{a}** ({how}). Transcript: \"{snippet(r['transcript'], None)}\"")
    print(f"\n### {config}: false alarms")
    for r in d["rows"]:
        for a in r["fp"]:
            words = ((r.get("found_words") or {}).get("contains") or {}).get(a) or []
            print(f"- {r['code']} {items[r['code']]['name']} — **{a}** from {words}. "
                  f"Transcript: \"{snippet(r['transcript'], words[0] if words else None)}\"")
    print(f"\n### {config}: traces missed / traces false alarms")
    for r in d["rows"]:
        if r["traces_fn"] or r["traces_fp"]:
            print(f"- {r['code']} {items[r['code']]['name']} — missed traces {r['traces_fn']}, extra traces {r['traces_fp']}")
    print(f"\n### {config}: retakes")
    for r in d["rows"]:
        if not r["answered"]:
            t = items[r["code"]]
            print(f"- {r['code']} {t['name']} — truth contains {t['truth_contains']}; readable={r.get('readable')}, "
                  f"truncated={r.get('truncated')}, error={r.get('error')}, {r.get('completion_tokens')} completion tokens")


def report() -> None:
    res = {}
    for path in sorted(TESTSET.glob("results_*.json")):
        if "_limit" in path.name:
            continue
        d = json.loads(path.read_text(encoding="utf-8"))
        res[d["config"]] = d
    names = [n for n in ORDER if n in res]
    if not names:
        print("no results yet")
        return

    def f(v, unit=""):
        return "not measured" if v is None else f"{v}{unit}"

    print("| Config | Model | Image max side | Seconds median | Seconds p90 | Seconds median, answered photos only | "
          "Prompt tokens | Completion tokens | Recall | Precision | Missed allergens (silent) | False alarms | "
          "Retake rate | Fully correct photos | Peak RAM (RSS) | Peak GPU memory |")
    print("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for n in names:
        d, s, m = res[n], res[n]["summary"], res[n]["memory"]
        print(f"| `{n}` | {d['model']} | {d['max_side']} | {f(s['seconds_median'])} | {f(s['seconds_p90'])} | "
              f"{f(s.get('seconds_median_answered'))} | "
              f"{f(s['prompt_tokens_mean'])} | {f(s['completion_tokens_mean'])} | {f(s['recall_pct'], '%')} | "
              f"{f(s['precision_pct'], '%')} | {s['fn_missed']} ({s['fn_silent']}) | {s['fp_false_alarms']} | "
              f"{f(s['retake_rate_pct'], '%')} | {f(s['fully_correct_pct'], '%')} | "
              f"{f(m['peak_rss_mb'], ' MB')} | {f(m['peak_gpu_mem_mb'], ' MB')} |")
    base = res.get("base_4b_full")
    if base:
        b = base["summary"]
        print("\nSavings vs base_4b_full:")
        for n in names:
            if n == "base_4b_full":
                continue
            s = res[n]["summary"]

            def sv(k):
                if s.get(k) is None or b.get(k) is None or not b[k]:
                    return "not measured"
                return f"{round(b[k] - s[k], 2)} ({round(100 * (b[k] - s[k]) / b[k], 1)}%)"
            print(f"- {n}: median seconds saved {sv('seconds_median')}; p90 saved {sv('seconds_p90')}; "
                  f"prompt tokens saved {sv('prompt_tokens_mean')}; tokens/photo saved {sv('tokens_per_photo_mean')}; "
                  f"recall {b['recall_pct']}% -> {s['recall_pct']}%; missed {b['fn_missed']} -> {s['fn_missed']}; "
                  f"false alarms {b['fp_false_alarms']} -> {s['fp_false_alarms']}; retakes {b['retakes']} -> {s['retakes']}")
        print("\nPaired comparison (only the photos BOTH configs answered, so fast 'retake' answers do not flatter a config):")
        brow = {r["code"]: r for r in base["rows"] if r["answered"]}
        for n in names:
            if n == "base_4b_full" or res[n].get("double"):
                continue
            both = [(brow[r["code"]], r) for r in res[n]["rows"] if r["answered"] and r["code"] in brow]
            if not both:
                continue
            bs = statistics.median([a["seconds"] for a, _ in both]); cs = statistics.median([c["seconds"] for _, c in both])
            bt = statistics.mean([a["prompt_tokens"] + a["completion_tokens"] for a, _ in both])
            ct = statistics.mean([c["prompt_tokens"] + c["completion_tokens"] for _, c in both])
            bp = statistics.mean([a["prompt_tokens"] for a, _ in both]); cp = statistics.mean([c["prompt_tokens"] for _, c in both])
            same = sum(1 for a, c in both if a["pred_contains"] == c["pred_contains"])
            print(f"- {n}: {len(both)} photos; median seconds {round(bs, 2)} -> {round(cs, 2)} "
                  f"(saved {round(bs - cs, 2)} s, {round(100 * (bs - cs) / bs, 1)}%); prompt tokens {round(bp)} -> {round(cp)} "
                  f"({round(100 * (bp - cp) / bp, 1)}% fewer); tokens per photo {round(bt)} -> {round(ct)} "
                  f"({round(100 * (bt - ct) / bt, 1)}% fewer); same 'contains' answer on {same} of {len(both)}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", choices=ORDER)
    ap.add_argument("--limit", type=int, default=None, help="only the first N photos (smoke test)")
    ap.add_argument("--model", default=None, help="override the model id of the config")
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--rescore", action="store_true")
    ap.add_argument("--qc", action="store_true", help="ground-truth quality check (no model call)")
    ap.add_argument("--details", metavar="CONFIG", help="list every miss, false alarm and retake of a config")
    a = ap.parse_args()
    if a.rescore:
        rescore()
    if a.qc:
        qc(a.config)
        return 0
    if a.config:
        run_config(a.config, a.limit, a.model)
    if a.report:
        report()
    if a.details:
        details(a.details)
    if not (a.config or a.report or a.rescore or a.qc or a.details):
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
