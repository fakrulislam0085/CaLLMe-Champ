"""Run ONE pipeline over an examples file, in its own process (so peak RSS is per-pipeline).
  python -m bench.run --pipeline mod:Class --examples ex.jsonl --label baseline --out evidence/raw_baseline.jsonl
Pipeline contract: class with config()->dict, setup(), run(example)->output, optional score(example, output)->bool|float.
Every example is recorded; exceptions are kept as failures, never dropped."""
import argparse, importlib, json, platform, resource, sys, time
from pathlib import Path
from . import llm


def load(spec):
    mod, cls = spec.split(":")
    return getattr(importlib.import_module(mod), cls)()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pipeline", required=True); ap.add_argument("--examples", required=True)
    ap.add_argument("--label", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--repeats", type=int, default=1)
    a = ap.parse_args()
    examples = [json.loads(l) for l in Path(a.examples).read_text().splitlines() if l.strip()]
    p = load(a.pipeline)
    t = time.perf_counter(); p.setup(); setup_ms = (time.perf_counter() - t) * 1000
    rows = []
    for rep in range(a.repeats):
        for ex in examples:
            before = llm.snapshot(); t = time.perf_counter(); out = err = None
            try:
                out = p.run(ex)
            except Exception as e:  # keep failures
                err = f"{type(e).__name__}: {e}"
            ms = (time.perf_counter() - t) * 1000
            score = None
            if err is None and hasattr(p, "score"):
                try: score = p.score(ex, out)
                except Exception as e: err = f"score failed: {e}"
            rows.append({"label": a.label, "rep": rep, "id": ex.get("id"), "ok": err is None, "error": err,
                         "ms": round(ms, 2), "output": out, "score": score, "llm": llm.delta(before)})
    peak_mb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1048576  # bytes on macOS
    meta = {"label": a.label, "pipeline": a.pipeline, "config": p.config(), "setup_ms": round(setup_ms, 1),
            "peak_rss_mb": round(peak_mb, 1), "n_examples": len(examples), "repeats": a.repeats,
            "python": platform.python_version(), "machine": platform.machine(), "ts": time.strftime("%F %T")}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w") as f:
        f.write(json.dumps({"_meta": meta}) + "\n")
        for r in rows: f.write(json.dumps(r, default=str) + "\n")
    print(f"{a.label}: {len(rows)} rows -> {a.out} (peak RSS {meta['peak_rss_mb']} MB)")


if __name__ == "__main__":
    main()
