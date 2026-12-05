"""Run several pipelines on identical inputs (one subprocess each) and print a comparison table.
  python -m bench.compare --examples ex.jsonl baseline=mod:A optimized=mod:B [--repeats 3]
Quality = mean score over ALL rows (failures count as 0). Latency stats are over successful rows only; failures reported."""
import argparse, json, statistics, subprocess, sys
from pathlib import Path


def pct(xs, q):
    xs = sorted(xs); return xs[min(len(xs) - 1, int(round(q * (len(xs) - 1))))] if xs else None


def summarize(path):
    lines = [json.loads(l) for l in Path(path).read_text().splitlines()]
    meta, rows = lines[0]["_meta"], lines[1:]
    ok = [r for r in rows if r["ok"]]; ms = [r["ms"] for r in ok]
    scored = [r for r in rows if r["score"] is not None or not r["ok"]]
    quality = (sum(float(r["score"] or 0) for r in scored) / len(scored)) if scored else None
    tp = sum(r["llm"]["prompt"] for r in rows); tc = sum(r["llm"]["completion"] for r in rows)
    return {"label": meta["label"], "n": len(rows), "fail": len(rows) - len(ok),
            "p50_ms": round(statistics.median(ms), 1) if ms else None, "p95_ms": round(pct(ms, .95), 1) if ms else None,
            "min_ms": round(min(ms), 1) if ms else None, "max_ms": round(max(ms), 1) if ms else None,
            "quality": round(quality, 3) if quality is not None else None, "peak_mb": meta["peak_rss_mb"],
            "setup_ms": meta["setup_ms"], "llm_calls": sum(r["llm"]["calls"] for r in rows),
            "tok_prompt": tp, "tok_compl": tc, "tok_total_per_ex": round((tp + tc) / len(rows), 1) if rows else None,
            "config": meta["config"]}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--examples", required=True)
    ap.add_argument("--repeats", type=int, default=1); ap.add_argument("--outdir", default="evidence")
    ap.add_argument("pipes", nargs="+", help="label=module:Class")
    a = ap.parse_args(); sums = []
    for spec in a.pipes:
        label, pipe = spec.split("=", 1); out = f"{a.outdir}/raw_{label}.jsonl"
        subprocess.run([sys.executable, "-m", "bench.run", "--pipeline", pipe, "--examples", a.examples,
                        "--label", label, "--out", out, "--repeats", str(a.repeats)], check=True)
        sums.append(summarize(out))
    cols = ["label", "n", "fail", "p50_ms", "p95_ms", "min_ms", "max_ms", "quality", "peak_mb", "setup_ms",
            "llm_calls", "tok_prompt", "tok_compl", "tok_total_per_ex"]
    print("\n" + " | ".join(cols))
    for s in sums: print(" | ".join(str(s[c]) for c in cols))
    Path(a.outdir, "summary.json").write_text(json.dumps(sums, indent=1))
    print(f"\nwrote {a.outdir}/summary.json (raw rows in raw_<label>.jsonl)")


if __name__ == "__main__":
    main()
